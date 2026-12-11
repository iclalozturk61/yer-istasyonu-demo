from datetime import datetime

from PySide6.QtCore import QSettings, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication, QComboBox, QMainWindow, QLabel, QLineEdit, QPushButton, QPlainTextEdit,
    QGroupBox, QHBoxLayout, QVBoxLayout, QGridLayout, QCheckBox, QMessageBox,
    QSpinBox, QFrame, QAbstractSpinBox,
)

from arka_plan import ArkaPlan, PANEL_UST_BOSLUK
from baglanti import VARSAYILAN_ADRES, MavlinkThread
from harita import Harita
from kamera_gorunumu import KameraGorunumu
from levha import Levha
from temalar import KAYNAK_KLASORU, TEMALAR, VARSAYILAN_TEMA, qss_olustur
from video import VideoThread, VARSAYILAN_VIDEO_PORTU
from yapay_ufuk import YapayUfuk

# (sözlükteki anahtar, ekranda görünecek başlık) — ikişer ikişer yan yana dizilir
TELEMETRI_ALANLARI = [
    ("mod", "Aktif mod"),       ("armed", "ARM durumu"),
    ("irtifa", "İrtifa"),       ("batarya", "Batarya"),
    ("hava_hizi", "Hava hızı"), ("yer_hizi", "Yer hızı"),
    ("roll", "Roll"),           ("pitch", "Pitch"),
    ("yaw", "Yaw"),             ("konum", "GPS konumu"),
]

MOD_BUTONLARI = ["MANUAL", "LOITER", "RTL", "TAKEOFF"]

DIS_BOSLUK = 22     # pencere kenarı ile paneller arası (halı burada görünür)
ARA_BOSLUK = 16     # paneller arası


def ozellik_ayarla(widget, ad, deger):
    """QSS'te [ad="deger"] ile seçilen bir özelliği değiştirir ve stili yeniden uygular.
    Değer aynıysa hiçbir şey yapmaz (saniyede 10 kez çağrıldığı için)."""
    if widget.property(ad) == deger:
        return
    widget.setProperty(ad, deger)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def degerleri_bicimle(veri):
    """Ham telemetri sözlüğünü ekranda gösterilecek metinlere çevirir.
    Sözlükte olmayan (henüz gelmemiş) her alan '—' olur."""

    def sayi(anahtar, birim):
        if anahtar not in veri:
            return "—"
        return f"{veri[anahtar]:.1f}{birim}"

    metinler = {
        "mod": veri.get("mod", "—"),
        "irtifa": sayi("irtifa", " m"),
        "hava_hizi": sayi("hava_hizi", " m/s"),
        "yer_hizi": sayi("yer_hizi", " m/s"),
        "roll": sayi("roll", "°"),
        "pitch": sayi("pitch", "°"),
    }

    if "armed" in veri:
        metinler["armed"] = "ARMED" if veri["armed"] else "DISARMED"
    else:
        metinler["armed"] = "—"

    if "yaw" in veri:
        metinler["yaw"] = f"{veri['yaw'] % 360:.0f}°"
    else:
        metinler["yaw"] = "—"

    batarya = []
    if "batarya_yuzde" in veri:
        batarya.append(f"%{veri['batarya_yuzde']}")
    if "voltaj" in veri:
        batarya.append(f"{veri['voltaj']:.1f} V")
    metinler["batarya"] = " · ".join(batarya) if batarya else "—"

    if "enlem" in veri and "boylam" in veri:
        metinler["konum"] = f"{veri['enlem']:.6f}, {veri['boylam']:.6f}"
    else:
        metinler["konum"] = "—"

    return metinler


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Yer İstasyonu Demo")
        self.resize(1400, 850)

        # Zemin: halı deseni + panellerin arkasında buzlu cam
        self.arka_plan = ArkaPlan()
        self.setCentralWidget(self.arka_plan)
        ana_duzen = QVBoxLayout(self.arka_plan)
        ana_duzen.setContentsMargins(DIS_BOSLUK, DIS_BOSLUK, DIS_BOSLUK, DIS_BOSLUK)
        ana_duzen.setSpacing(ARA_BOSLUK)

        ana_duzen.addWidget(self._ust_bar_olustur())

        # Orta bölüm: sol sütun | kamera | harita
        orta = QHBoxLayout()
        orta.setSpacing(ARA_BOSLUK)
        sol_sutun = QVBoxLayout()
        sol_sutun.setSpacing(ARA_BOSLUK)
        self.levha = Levha()                       # hat levhası: yalnızca "levha" olan temalarda görünür
        sol_sutun.addWidget(self.levha)
        sol_sutun.addWidget(self._ufuk_olustur(), 1)
        sol_sutun.addWidget(self._panel(self._kontrol_kutusu_olustur()))
        orta.addLayout(sol_sutun, 1)
        kamera_sutunu = QVBoxLayout()
        kamera_sutunu.addWidget(self._panel(self._kamera_kutusu_olustur()))
        kamera_sutunu.addStretch(1)          # kutunun altında kalan yer: halı görünsün
        orta.addLayout(kamera_sutunu, 2)
        orta.addWidget(self._panel(self._harita_kutusu_olustur()), 2)
        ana_duzen.addLayout(orta, 3)

        # Alt bölüm: telemetri | log
        alt = QHBoxLayout()
        alt.setSpacing(ARA_BOSLUK)
        alt.addWidget(self._panel(self._telemetri_kutusu_olustur()), 1)
        alt.addWidget(self._panel(self._log_kutusu_olustur()), 1)
        ana_duzen.addLayout(alt, 1)

        # Bağlantı ve kontroller
        self.mav_thread = None
        self.baglan_butonu.clicked.connect(self._baglan_kes_tiklandi)
        for mod, buton in self.mod_butonlari.items():
            buton.setCheckable(True)
            buton.clicked.connect(lambda _, m=mod: self._mod_sec(m))
        self.mod_butonlari["TAKEOFF"].setToolTip("Kalkış için önce ARM edin")
        self.autoland_butonu.clicked.connect(self._otomatik_inis)
        self.arm_butonu.clicked.connect(lambda: self._arm_gonder(True))
        self.disarm_butonu.clicked.connect(lambda: self._arm_gonder(False))
        self.acil_kilit.toggled.connect(lambda _: self._zorla_disarm_durumunu_guncelle())
        self.zorla_disarm_butonu.clicked.connect(self._zorla_disarm_tiklandi)
        self._kontrolleri_etkinlestir(False)
        self._durum_ayarla("Bağlı değil", "yok")
        self.log_yaz("Program başladı")

        # Kamera
        self.video_port_butonu.clicked.connect(self._video_portunu_uygula)
        self._video_baslat(self.video_port_kutusu.value())

        # Tema müziği için çalar (QMediaPlayer çalar, QAudioOutput sesi hoparlöre verir)
        self.muzik_calar = QMediaPlayer(self)
        self.ses_cikisi = QAudioOutput(self)
        self.ses_cikisi.setVolume(0.6)
        self.muzik_calar.setAudioOutput(self.ses_cikisi)

        # Tema: en son seçilen tema hatırlanır
        self.ayarlar = QSettings("YerIstasyonuDemo", "YerIstasyonuDemo")
        kayitli = self.ayarlar.value("tema", VARSAYILAN_TEMA)
        if kayitli not in TEMALAR:
            kayitli = VARSAYILAN_TEMA
        self.tema_kutusu.setCurrentIndex(self.tema_kutusu.findData(kayitli))
        self.tema_kutusu.currentIndexChanged.connect(
            lambda _: self.tema_uygula(self.tema_kutusu.currentData()))
        self.tema_uygula(kayitli, acilis=True)

    # ---------- Yerleşim ----------
    def _panel(self, kutu):
        """Kutuyu buzlu cam zemini alacak paneller listesine ekler."""
        self.arka_plan.panel_ekle(kutu, PANEL_UST_BOSLUK)
        return kutu

    def _ust_bar_olustur(self):
        bar = QFrame()
        bar.setObjectName("ustBar")
        self.arka_plan.panel_ekle(bar, 0)

        satir = QHBoxLayout(bar)
        satir.setContentsMargins(18, 10, 18, 10)
        satir.setSpacing(10)

        baslik = QLabel("Yer İstasyonu")
        baslik.setObjectName("uygulamaBasligi")
        satir.addWidget(baslik)
        satir.addSpacing(28)

        satir.addWidget(QLabel("Adres"))
        self.adres_kutusu = QLineEdit(VARSAYILAN_ADRES)
        satir.addWidget(self.adres_kutusu, 1)

        self.baglan_butonu = QPushButton("Bağlan")
        self.baglan_butonu.setMinimumWidth(90)
        satir.addWidget(self.baglan_butonu)

        self.durum_etiketi = QLabel()
        self.durum_etiketi.setObjectName("durumEtiketi")
        satir.addWidget(self.durum_etiketi)

        satir.addSpacing(28)
        satir.addWidget(QLabel("Video portu"))
        self.video_port_kutusu = QSpinBox()
        self.video_port_kutusu.setRange(1, 65535)
        self.video_port_kutusu.setValue(VARSAYILAN_VIDEO_PORTU)
        self.video_port_kutusu.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.video_port_kutusu.setMinimumWidth(70)
        satir.addWidget(self.video_port_kutusu)
        self.video_port_butonu = QPushButton("Uygula")
        satir.addWidget(self.video_port_butonu)

        satir.addSpacing(28)
        satir.addWidget(QLabel("Tema"))
        self.tema_kutusu = QComboBox()
        for anahtar, tema in TEMALAR.items():
            self.tema_kutusu.addItem(tema["ad"], anahtar)   # görünen ad + arkada saklanan anahtar
        satir.addWidget(self.tema_kutusu)
        return bar

    def _ufuk_olustur(self):
        # Kutu yok: gösterge kendi yuvarlak çerçevesini çiziyor, arkasına yuvarlak buzlu cam geliyor
        self.yapay_ufuk = YapayUfuk()
        self.arka_plan.panel_ekle(self.yapay_ufuk, 0, "daire")
        return self.yapay_ufuk

    def _kontrol_kutusu_olustur(self):
        kutu = QGroupBox("Kontrol")
        duzen = QVBoxLayout(kutu)
        duzen.setSpacing(8)

        mod_basligi = QLabel("UÇUŞ MODU")
        mod_basligi.setProperty("rol", "altbaslik")
        duzen.addWidget(mod_basligi)
        mod_izgara = QGridLayout()
        mod_izgara.setSpacing(8)
        self.mod_butonlari = {}
        for i, mod in enumerate(MOD_BUTONLARI):
            buton = QPushButton(mod)
            mod_izgara.addWidget(buton, i // 2, i % 2)
            self.mod_butonlari[mod] = buton
        self.autoland_butonu = QPushButton("AUTOLAND")
        self.autoland_butonu.setToolTip(
            "Kalktığı yere, kalkış yönünde otomatik iner.\n"
            "İniş görevini kendisi hazırlayıp yükler (uçak ARMED olmalı).")
        mod_izgara.addWidget(self.autoland_butonu, 2, 0, 1, 2)   # 3. satır, iki sütunu kaplar
        duzen.addLayout(mod_izgara)

        duzen.addSpacing(6)
        motor_basligi = QLabel("MOTOR")
        motor_basligi.setProperty("rol", "altbaslik")
        duzen.addWidget(motor_basligi)
        arm_satiri = QHBoxLayout()
        arm_satiri.setSpacing(8)
        self.arm_butonu = QPushButton("ARM")
        self.arm_butonu.setObjectName("armButonu")
        self.disarm_butonu = QPushButton("DISARM")
        arm_satiri.addWidget(self.arm_butonu)
        arm_satiri.addWidget(self.disarm_butonu)
        duzen.addLayout(arm_satiri)

        acil_satiri = QHBoxLayout()
        acil_satiri.setSpacing(8)
        self.acil_kilit = QCheckBox("Kilidi aç")
        self.zorla_disarm_butonu = QPushButton("ZORLA DISARM")
        self.zorla_disarm_butonu.setObjectName("zorlaDisarmButonu")
        self.zorla_disarm_butonu.setToolTip("Havadayken motoru keser! Önce kilidi açın.")
        acil_satiri.addWidget(self.acil_kilit)
        acil_satiri.addWidget(self.zorla_disarm_butonu, 1)
        duzen.addLayout(acil_satiri)

        duzen.addStretch()
        return kutu

    def _kamera_kutusu_olustur(self):
        kutu = QGroupBox("Kamera")
        duzen = QVBoxLayout(kutu)
        self.kamera = KameraGorunumu()
        duzen.addWidget(self.kamera)
        return kutu

    def _harita_kutusu_olustur(self):
        kutu = QGroupBox("Harita")
        duzen = QVBoxLayout(kutu)
        self.harita = Harita()
        duzen.addWidget(self.harita)
        return kutu

    def _telemetri_kutusu_olustur(self):
        kutu = QGroupBox("Telemetri")
        izgara = QGridLayout(kutu)
        izgara.setHorizontalSpacing(14)
        izgara.setVerticalSpacing(6)

        self.deger_etiketleri = {}
        for i, (anahtar, baslik) in enumerate(TELEMETRI_ALANLARI):
            satir, cift = i // 2, i % 2
            baslik_etiketi = QLabel(baslik)
            baslik_etiketi.setProperty("rol", "baslik")
            izgara.addWidget(baslik_etiketi, satir, cift * 3)
            deger = QLabel("—")
            deger.setProperty("rol", "deger")
            izgara.addWidget(deger, satir, cift * 3 + 1)
            self.deger_etiketleri[anahtar] = deger

        # Sütunlar: başlık | değer | boşluk | başlık | değer
        izgara.setColumnMinimumWidth(2, 36)
        izgara.setColumnStretch(1, 1)
        izgara.setColumnStretch(4, 1)
        return kutu

    def _log_kutusu_olustur(self):
        kutu = QGroupBox("Olay günlüğü")
        duzen = QVBoxLayout(kutu)
        self.log_kutusu = QPlainTextEdit()
        self.log_kutusu.setReadOnly(True)
        duzen.addWidget(self.log_kutusu)
        return kutu

    # ---------- Tema ----------
    def tema_uygula(self, anahtar, acilis=False):
        tema = TEMALAR[anahtar]
        QApplication.instance().setStyleSheet(qss_olustur(tema))   # butonlar, yazılar, kutular
        self.arka_plan.tema_uygula(tema["arka_plan"])               # zemin resmi ve panel örtüsü
        self.yapay_ufuk.renkleri_ayarla(*tema["ufuk"])              # göstergenin çerçevesi
        self.levha.setVisible(tema.get("levha", False))             # hat levhası (Geleneksel)
        self.ayarlar.setValue("tema", anahtar)                      # bir sonraki açılış için

        # Sürprizler yalnızca kullanıcı temayı değiştirdiğinde; program açılırken değil
        self.muzik_calar.stop()
        if acilis:
            return
        if "harita" in tema:
            self.harita.yere_git(*tema["harita"])     # takip durur, sağ üstteki ✈ ile uçağa dönülür
        else:
            self.harita.ucaga_don()                   # özel yeri olmayan temada harita uçağa döner
        if "muzik" in tema:
            self._muzik_cal(tema["muzik"])

    def _muzik_cal(self, dosya_adi):
        dosya = KAYNAK_KLASORU / dosya_adi
        if not dosya.exists():
            self.log_yaz(f"Müzik dosyası bulunamadı: kaynaklar/{dosya_adi}")
            return
        self.muzik_calar.setSource(QUrl.fromLocalFile(str(dosya)))
        self.muzik_calar.play()

    # ---------- Log ve durum ----------
    def log_yaz(self, metin):
        saat = datetime.now().strftime("%H:%M:%S")
        self.log_kutusu.appendPlainText(f"[{saat}] {metin}")

    def _durum_ayarla(self, metin, durum):
        self.durum_etiketi.setText(f"● {metin}")
        ozellik_ayarla(self.durum_etiketi, "durum", durum)

    # ---------- Bağlan / Kes ----------
    def _baglan_kes_tiklandi(self):
        if self.mav_thread is None:
            self._baglan()
        else:
            self.mav_thread.durdur()
            self.baglan_butonu.setEnabled(False)
            self._durum_ayarla("Kesiliyor...", "bekliyor")

    def _baglan(self):
        adres = self.adres_kutusu.text().strip()
        self.mav_thread = MavlinkThread(adres)

        self.mav_thread.log.connect(self.log_yaz)
        self.mav_thread.baglandi.connect(self._baglandi)
        self.mav_thread.baglanti_kesildi.connect(self._baglanti_kesildi)
        self.mav_thread.telemetri.connect(self._telemetri_guncelle)
        self.mav_thread.finished.connect(self._thread_bitti)
        self.mav_thread.start()

        self.baglan_butonu.setText("Kes")
        self.adres_kutusu.setEnabled(False)
        self._durum_ayarla("Bağlanıyor...", "bekliyor")

    def _baglandi(self):
        self._durum_ayarla("Bağlı", "bagli")
        self.log_yaz("Bağlantı kuruldu")
        self._kontrolleri_etkinlestir(True)
        self.harita.temizle()

    def _baglanti_kesildi(self, sebep):
        self._durum_ayarla("Bağlı değil", "yok")
        self.log_yaz(sebep)
        self._telemetriyi_temizle()
        self._kontrolleri_etkinlestir(False)

    def _thread_bitti(self):
        self.mav_thread = None
        self.baglan_butonu.setText("Bağlan")
        self.baglan_butonu.setEnabled(True)
        self.adres_kutusu.setEnabled(True)

    # ---------- Telemetri ----------
    def _telemetri_guncelle(self, veri):
        for anahtar, metin in degerleri_bicimle(veri).items():
            self.deger_etiketleri[anahtar].setText(metin)

        aktif_mod = veri.get("mod")
        for mod, buton in self.mod_butonlari.items():
            buton.setChecked(mod == aktif_mod)

        armed = veri.get("armed")
        self.mod_butonlari["TAKEOFF"].setEnabled(armed is True)
        self.autoland_butonu.setEnabled(armed is True)
        self.arm_butonu.setEnabled(armed is False)
        self.disarm_butonu.setEnabled(armed is True)

        self._armed = armed
        self.acil_kilit.setEnabled(armed is True)
        if armed is not True:
            self.acil_kilit.setChecked(False)
        self._zorla_disarm_durumunu_guncelle()

        if armed is True:
            ozellik_ayarla(self.deger_etiketleri["armed"], "armed", "evet")
        elif armed is False:
            ozellik_ayarla(self.deger_etiketleri["armed"], "armed", "hayir")

        if "roll" in veri and "pitch" in veri:
            self.yapay_ufuk.degerleri_ayarla(veri["roll"], veri["pitch"])

        if "enlem" in veri and "boylam" in veri and "yaw" in veri:
            self.harita.ucak_guncelle(veri["enlem"], veri["boylam"], veri["yaw"])

    def _telemetriyi_temizle(self):
        for etiket in self.deger_etiketleri.values():
            etiket.setText("—")
        ozellik_ayarla(self.deger_etiketleri["armed"], "armed", "")
        self.yapay_ufuk.veriyi_temizle()
        self.harita.baglanti_koptu()

    # ---------- Kontrol ----------
    def _mod_sec(self, mod):
        if self.mav_thread is not None:
            self.mav_thread.mod_degistir(mod)

    def _otomatik_inis(self):
        if self.mav_thread is not None:
            self.mav_thread.otomatik_inis()

    def _arm_gonder(self, arm_et):
        if self.mav_thread is not None:
            self.mav_thread.arm(arm_et)

    def _kontrolleri_etkinlestir(self, etkin):
        for buton in self.mod_butonlari.values():
            buton.setEnabled(etkin)
            buton.setChecked(False)
        self.arm_butonu.setEnabled(etkin)
        self.disarm_butonu.setEnabled(etkin)
        self.autoland_butonu.setEnabled(etkin)
        if not etkin:
            self._armed = None
            self.acil_kilit.setChecked(False)
            self.acil_kilit.setEnabled(False)
            self.zorla_disarm_butonu.setEnabled(False)

    def _zorla_disarm_durumunu_guncelle(self):
        etkin = self._armed is True and self.acil_kilit.isChecked()
        self.zorla_disarm_butonu.setEnabled(etkin)

    def _zorla_disarm_tiklandi(self):
        cevap = QMessageBox.warning(
            self, "Zorla DISARM",
            "Motor havada kesilecek, uçak düşebilir.\n\nEmin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No)
        if cevap == QMessageBox.Yes and self.mav_thread is not None:
            self.mav_thread.zorla_disarm()
        self.acil_kilit.setChecked(False)

    # ---------- Kamera ----------
    def _video_baslat(self, port):
        self.video_thread = VideoThread(port)
        self.video_thread.yeni_kare.connect(self.kamera.resmi_goster)
        self.video_thread.goruntu_kesildi.connect(self.kamera.temizle)
        self.video_thread.log.connect(self.log_yaz)
        self.video_thread.start()

    def _video_portunu_uygula(self):
        port = self.video_port_kutusu.value()
        self.video_thread.durdur()
        self.video_thread.wait()
        self.kamera.temizle()
        self.log_yaz(f"Kamera portu {port} olarak değiştirildi")
        self._video_baslat(port)

    # ---------- Kapanış ----------
    def closeEvent(self, event):
        if self.mav_thread is not None:
            self.mav_thread.durdur()
            self.mav_thread.wait()
        self.video_thread.durdur()
        self.video_thread.wait()
        event.accept()
