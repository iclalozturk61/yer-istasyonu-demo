from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QLabel, QLineEdit, QPushButton, QPlainTextEdit,
    QGroupBox, QHBoxLayout, QVBoxLayout, QGridLayout,
)

from baglanti import VARSAYILAN_ADRES

# (sözlükteki anahtar, ekranda görünecek başlık)
TELEMETRI_ALANLARI = [
    ("mod", "Aktif mod"),
    ("armed", "ARM durumu"),
    ("irtifa", "İrtifa"),
    ("hava_hizi", "Hava hızı"),
    ("yer_hizi", "Yer hızı"),
    ("batarya", "Batarya"),
    ("roll", "Roll"),
    ("pitch", "Pitch"),
    ("yaw", "Yaw"),
    ("konum", "GPS konumu"),
]

MOD_BUTONLARI = ["MANUAL", "LOITER", "RTL", "TAKEOFF"]

class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Yer İstasyonu Demo")
        self.resize(1200, 750)

        merkez = QWidget()
        self.setCentralWidget(merkez)
        ana_duzen = QVBoxLayout(merkez)

        ana_duzen.addLayout(self._baglanti_satiri_olustur())

        orta = QHBoxLayout()
        sol_sutun = QVBoxLayout()
        sol_sutun.addWidget(self._telemetri_kutusu_olustur())
        sol_sutun.addWidget(self._kontrol_kutusu_olustur())
        orta.addLayout(sol_sutun, 1)
        orta.addWidget(self._harita_kutusu_olustur(), 2)
        ana_duzen.addLayout(orta, 3)

        ana_duzen.addWidget(self._log_kutusu_olustur(), 1)

    def _baglanti_satiri_olustur(self):
        satir = QHBoxLayout()
        satir.addWidget(QLabel("Adres:"))

        self.adres_kutusu = QLineEdit(VARSAYILAN_ADRES)
        satir.addWidget(self.adres_kutusu, 1)

        self.baglan_butonu = QPushButton("Bağlan")
        satir.addWidget(self.baglan_butonu)

        self.durum_etiketi = QLabel("● Bağlı değil")
        satir.addWidget(self.durum_etiketi)
        return satir

    def _telemetri_kutusu_olustur(self):
        kutu = QGroupBox("Telemetri")
        izgara = QGridLayout(kutu)

        self.deger_etiketleri = {}
        for satir_no, (anahtar, baslik) in enumerate(TELEMETRI_ALANLARI):
            izgara.addWidget(QLabel(baslik + ":"), satir_no, 0)
            deger = QLabel("—")
            izgara.addWidget(deger, satir_no, 1)
            self.deger_etiketleri[anahtar] = deger

        izgara.setColumnStretch(1, 1)
        return kutu

    def _kontrol_kutusu_olustur(self):
        kutu = QGroupBox("Kontrol")
        duzen = QVBoxLayout(kutu)

        duzen.addWidget(QLabel("Uçuş modu:"))
        mod_izgara = QGridLayout()
        self.mod_butonlari = {}
        for i, mod in enumerate(MOD_BUTONLARI):
            buton = QPushButton(mod)
            mod_izgara.addWidget(buton, i // 2, i % 2)
            self.mod_butonlari[mod] = buton
        duzen.addLayout(mod_izgara)

        arm_satiri = QHBoxLayout()
        self.arm_butonu = QPushButton("ARM")
        self.disarm_butonu = QPushButton("DISARM")
        arm_satiri.addWidget(self.arm_butonu)
        arm_satiri.addWidget(self.disarm_butonu)
        duzen.addLayout(arm_satiri)

        duzen.addStretch()
        return kutu

    def _harita_kutusu_olustur(self):
        kutu = QGroupBox("Harita")
        duzen = QVBoxLayout(kutu)
        yer_tutucu = QLabel("Harita burada olacak")
        yer_tutucu.setAlignment(Qt.AlignCenter)
        duzen.addWidget(yer_tutucu)
        return kutu

    def _log_kutusu_olustur(self):
        kutu = QGroupBox("Olay günlüğü")
        duzen = QVBoxLayout(kutu)
        self.log_kutusu = QPlainTextEdit()
        self.log_kutusu.setReadOnly(True)
        duzen.addWidget(self.log_kutusu)
        return kutu

