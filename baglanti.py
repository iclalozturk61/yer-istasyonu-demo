import math
import queue
import time

from pymavlink import mavutil
from PySide6.QtCore import QThread, Signal

VARSAYILAN_ADRES = "udp:127.0.0.1:14550"
KAYNAK_SISTEM = 254          # bizim MAVLink kimliğimiz (MAVProxy 255 kullanıyor, karışmasın)

# AUTOLAND iniş yaklaşması: evin (kalkış noktasının) arkasında iki nokta, sonra eve iniş.
# Süzülme açısı ≈ irtifa / mesafe: 50/600 ≈ 4.8°, 20/300 ≈ 3.8°. Çok kısaltmak açıyı dikleştirir,
# uçak hızlanır ve pisti geçip ileriye iner.
INIS_UZAK_MESAFE = 600       # m, ilk yaklaşma noktası
INIS_UZAK_IRTIFA = 50        # m
INIS_YAKIN_MESAFE = 300      # m, son yaklaşma noktası
INIS_YAKIN_IRTIFA = 20       # m


# ---------- Bağlantı ----------
def baglan(adres, zaman_asimi=5, iptal_mi=None):
    """Adrese bağlanır ve ilk heartbeat'i bekler.
    Heartbeat gelirse bağlantıyı, gelmezse ya da iptal edilirse None döndürür.
    iptal_mi: çağrılınca True dönerse beklemeyi bırakan bir fonksiyon (opsiyonel)."""
    baglanti = mavutil.mavlink_connection(adres, source_system=KAYNAK_SISTEM)
    bitis = time.time() + zaman_asimi

    while time.time() < bitis:
        if iptal_mi is not None and iptal_mi():
            break
        if baglanti.wait_heartbeat(timeout=0.2) is not None:
            baglanti.mav.request_data_stream_send(
                baglanti.target_system,
                baglanti.target_component,
                mavutil.mavlink.MAV_DATA_STREAM_ALL,
                4,   # Hz
                1,   # 1 = başlat
            )
            return baglanti

    baglanti.close()
    return None


def mesaji_cevir(mesaj, veri):
    """Gelen MAVLink mesajındaki işimize yarayan alanları 'veri' sözlüğüne yazar."""
    tip = mesaj.get_type()

    if tip == "HEARTBEAT":
        # Yer istasyonlarının (MAVProxy gibi) heartbeat'lerini atla, sadece uçağınkini al
        if mesaj.autopilot == mavutil.mavlink.MAV_AUTOPILOT_INVALID:
            return
        veri["mod"] = mavutil.mode_string_v10(mesaj)
        veri["armed"] = bool(mesaj.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)

    elif tip == "GLOBAL_POSITION_INT":
        veri["enlem"] = mesaj.lat / 1e7
        veri["boylam"] = mesaj.lon / 1e7
        veri["irtifa"] = mesaj.relative_alt / 1000   # mm → m, kalkış noktasına göre

    elif tip == "VFR_HUD":
        veri["hava_hizi"] = mesaj.airspeed      # m/s
        veri["yer_hizi"] = mesaj.groundspeed    # m/s

    elif tip == "ATTITUDE":
        veri["roll"] = math.degrees(mesaj.roll)
        veri["pitch"] = math.degrees(mesaj.pitch)
        veri["yaw"] = math.degrees(mesaj.yaw)

    elif tip == "SYS_STATUS":
        if mesaj.voltage_battery != 65535:          # 65535 = bilinmiyor
            veri["voltaj"] = mesaj.voltage_battery / 1000   # mV → V
        if mesaj.battery_remaining != -1:           # -1 = bilinmiyor
            veri["batarya_yuzde"] = mesaj.battery_remaining


# ---------- Coğrafi hesaplar (kısa mesafeler için düz dünya yaklaşımı) ----------
def nokta_kaydir(enlem, boylam, yon_derece, mesafe_m):
    """Bir noktadan verilen yönde (0 = kuzey, 90 = doğu) mesafe kadar gidilen noktayı döndürür."""
    dunya_yaricapi = 6378137.0
    yon = math.radians(yon_derece)
    d_enlem = mesafe_m * math.cos(yon) / dunya_yaricapi
    d_boylam = mesafe_m * math.sin(yon) / (dunya_yaricapi * math.cos(math.radians(enlem)))
    return enlem + math.degrees(d_enlem), boylam + math.degrees(d_boylam)


def yon_hesapla(enlem1, boylam1, enlem2, boylam2):
    """1. noktadan 2. noktaya bakış yönü (derece, 0 = kuzey)."""
    kuzey = math.radians(enlem2 - enlem1)
    dogu = math.radians(boylam2 - boylam1) * math.cos(math.radians(enlem1))
    return math.degrees(math.atan2(dogu, kuzey)) % 360


# ---------- Görev yükleme ----------
def gorev_yukle(baglanti, ogeler, zaman_asimi=5):
    """ogeler: (komut, enlem, boylam, irtifa) listesi. Başına 0. öğe (ev için yer tutucu) eklenir.
    MAVLink görev protokolü: biz sayıyı söyleriz → uçak her öğeyi tek tek ister → biz göndeririz
    → uçak sonunda MISSION_ACK ile kabul ya da ret bildirir."""
    tum_ogeler = [(mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0, 0, 0)] + ogeler
    baglanti.mav.mission_count_send(baglanti.target_system, baglanti.target_component,
                                    len(tum_ogeler))

    bitis = time.time() + zaman_asimi
    while time.time() < bitis:
        mesaj = baglanti.recv_match(type=["MISSION_REQUEST_INT", "MISSION_REQUEST", "MISSION_ACK"],
                                    blocking=True, timeout=0.5)
        if mesaj is None:
            continue
        if mesaj.get_type() == "MISSION_ACK":
            return mesaj.type == mavutil.mavlink.MAV_MISSION_ACCEPTED

        komut, enlem, boylam, irtifa = tum_ogeler[mesaj.seq]
        baglanti.mav.mission_item_int_send(
            baglanti.target_system, baglanti.target_component, mesaj.seq,
            mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, komut,
            0, 1,             # current, autocontinue
            0, 0, 0, 0,       # param1-4
            int(enlem * 1e7), int(boylam * 1e7), irtifa)
    return False


class MavlinkThread(QThread):
    """MAVLink bağlantısını ayrı bir thread'de yürütür.
    Arayüzle sinyaller (giden veri) ve komut kuyruğu (gelen komut) üzerinden konuşur."""

    baglandi = Signal()
    baglanti_kesildi = Signal(str)   # kesilme sebebi
    telemetri = Signal(dict)         # veri sözlüğü
    log = Signal(str)                # log kutusuna yazılacak metin

    def __init__(self, adres):
        super().__init__()
        self.adres = adres
        self.komut_kuyrugu = queue.Queue()
        self._calisiyor = True
        self._kalkis_yonu = None     # ARM anında uçağın baktığı yön (pist yönü)

    # ---- Arayüzün çağıracağı metotlar (ana thread'de çalışır) ----
    def durdur(self):
        self._calisiyor = False

    def mod_degistir(self, mod_adi):
        self.komut_kuyrugu.put(("mod", mod_adi))

    def arm(self, arm_et):
        self.komut_kuyrugu.put(("arm", arm_et))

    def zorla_disarm(self):
        self.komut_kuyrugu.put(("zorla_disarm", None))

    def otomatik_inis(self):
        self.komut_kuyrugu.put(("otomatik_inis", None))

    # ---- Thread'in içinde çalışan kısım ----
    def run(self):
        self.log.emit(f"{self.adres} adresinde heartbeat bekleniyor...")
        try:
            baglanti = baglan(self.adres, iptal_mi=lambda: not self._calisiyor)
        except Exception as hata:
            self.baglanti_kesildi.emit(f"Bağlantı açılamadı: {hata}")
            return
        if baglanti is None:
            if self._calisiyor:
                self.baglanti_kesildi.emit("5 sn içinde heartbeat gelmedi")
            else:
                self.baglanti_kesildi.emit("Bağlanma iptal edildi")
            return

        self.baglandi.emit()
        veri = {}
        son_heartbeat = time.time()
        son_gonderim = 0.0
        onceki_armed = None
        sebep = "Bağlantı kullanıcı tarafından kesildi"

        while self._calisiyor:
            if self._komutlari_isle(baglanti, veri):
                # Uzun süren bir iş (görev yükleme) bu arada gelen heartbeat'leri tüketmiş olabilir
                son_heartbeat = time.time()

            mesaj = baglanti.recv_match(blocking=True, timeout=0.1)
            if mesaj is not None:
                tip = mesaj.get_type()
                if tip == "HEARTBEAT" and mesaj.autopilot != mavutil.mavlink.MAV_AUTOPILOT_INVALID:
                    son_heartbeat = time.time()
                elif tip == "COMMAND_ACK":
                    komut = mavutil.mavlink.enums["MAV_CMD"].get(mesaj.command)
                    komut_adi = komut.name if komut else str(mesaj.command)
                    sonuc = mavutil.mavlink.enums["MAV_RESULT"][mesaj.result].name
                    self.log.emit(f"Cevap: {komut_adi} → {sonuc}")
                elif tip == "STATUSTEXT":
                    self.log.emit(f"Uçak: {mesaj.text}")
                mesaji_cevir(mesaj, veri)

                # ARM anındaki yön = pistin yönü; AUTOLAND aynı yönde inecek
                armed = veri.get("armed")
                if armed and onceki_armed is False and "yaw" in veri:
                    self._kalkis_yonu = veri["yaw"] % 360
                    self.log.emit(f"Kalkış yönü kaydedildi: {self._kalkis_yonu:.0f}°")
                if armed is not None:
                    onceki_armed = armed

            if time.time() - son_heartbeat > 3:
                sebep = "3 sn'dir heartbeat gelmiyor, bağlantı koptu"
                break

            if time.time() - son_gonderim >= 0.1:
                self.telemetri.emit(dict(veri))
                son_gonderim = time.time()

        baglanti.close()
        self.baglanti_kesildi.emit(sebep)

    def _komutlari_isle(self, baglanti, veri):
        """Kuyruktaki komutları gönderir. Uzun süren bir iş yapıldıysa True döndürür."""
        uzun_is = False
        while True:
            try:
                komut, deger = self.komut_kuyrugu.get_nowait()
            except queue.Empty:
                return uzun_is

            if komut == "mod":
                modlar = baglanti.mode_mapping()
                if deger not in modlar:
                    self.log.emit(f"Bu araçta '{deger}' modu yok")
                    continue
                baglanti.set_mode(modlar[deger])
                self.log.emit(f"Mod isteği gönderildi: {deger}")

            elif komut == "arm":
                if deger:
                    uzun_is = True
                    self._gorevi_sifirla(baglanti, veri)
                baglanti.mav.command_long_send(
                    baglanti.target_system, baglanti.target_component,
                    mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0,
                    1 if deger else 0, 0, 0, 0, 0, 0, 0)
                self.log.emit("ARM isteği gönderildi" if deger else "DISARM isteği gönderildi")

            elif komut == "zorla_disarm":
                baglanti.mav.command_long_send(
                    baglanti.target_system, baglanti.target_component,
                    mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0,
                    0, 21196, 0, 0, 0, 0, 0)
                self.log.emit("ZORLA DISARM isteği gönderildi")

            elif komut == "otomatik_inis":
                uzun_is = True
                self._otomatik_inis(baglanti, veri)

    # ---- ARM öncesi görev temizliği ----
    def _gorevi_sifirla(self, baglanti, veri):
        """Uçaktaki görevi, iniş içermeyen tek noktalı bir görevle değiştirir ve 1. adıma alır.
        Önceki bir AUTOLAND'den kalan "iniş sırasındayım" durumu böylece kesin olarak silinir;
        yoksa ArduPlane "Arm: In landing sequence" diyerek ARM'ı reddeder.
        AUTOLAND her seferinde kendi görevini yeniden yüklediği için bir şey kaybolmaz."""
        if "enlem" not in veri or "boylam" not in veri:
            self.log.emit("ARM öncesi görev sıfırlanamadı: konum henüz bilinmiyor")
            return
        bos_gorev = [(mavutil.mavlink.MAV_CMD_NAV_WAYPOINT,
                      veri["enlem"], veri["boylam"], INIS_UZAK_IRTIFA)]
        if not gorev_yukle(baglanti, bos_gorev):
            self.log.emit("ARM öncesi görev sıfırlanamadı")
            return
        baglanti.mav.mission_set_current_send(
            baglanti.target_system, baglanti.target_component, 1)
        self.log.emit("Önceki iniş görevi temizlendi")

    # ---- AUTOLAND ----
    def _ev_konumunu_al(self, baglanti):
        """Uçaktan ev (kalkış) konumunu ister. (enlem, boylam) ya da None döndürür."""
        baglanti.mav.command_long_send(
            baglanti.target_system, baglanti.target_component,
            mavutil.mavlink.MAV_CMD_REQUEST_MESSAGE, 0,
            mavutil.mavlink.MAVLINK_MSG_ID_HOME_POSITION, 0, 0, 0, 0, 0, 0)
        mesaj = baglanti.recv_match(type="HOME_POSITION", blocking=True, timeout=3)
        if mesaj is None:
            return None
        return mesaj.latitude / 1e7, mesaj.longitude / 1e7

    def _otomatik_inis(self, baglanti, veri):
        ev = self._ev_konumunu_al(baglanti)
        if ev is None:
            self.log.emit("AUTOLAND: ev konumu alınamadı")
            return
        ev_enlem, ev_boylam = ev

        # İniş yönü: kalkıştaki pist yönü; bilinmiyorsa uçağın bulunduğu yerden eve doğru
        if self._kalkis_yonu is not None:
            inis_yonu = self._kalkis_yonu
            self.log.emit(f"AUTOLAND: kalkış yönünde ({inis_yonu:.0f}°) eve inilecek")
        elif "enlem" in veri and "boylam" in veri:
            inis_yonu = yon_hesapla(veri["enlem"], veri["boylam"], ev_enlem, ev_boylam)
            self.log.emit(f"AUTOLAND: kalkış yönü bilinmiyor, eve doğru ({inis_yonu:.0f}°) inilecek")
        else:
            self.log.emit("AUTOLAND: uçağın konumu bilinmiyor")
            return

        # Yaklaşma noktaları evin ARKASINDA: iniş yönünün tersine gidilerek bulunur
        geri = (inis_yonu + 180) % 360
        uzak = nokta_kaydir(ev_enlem, ev_boylam, geri, INIS_UZAK_MESAFE)
        yakin = nokta_kaydir(ev_enlem, ev_boylam, geri, INIS_YAKIN_MESAFE)
        ogeler = [
            # 1. öğe bilerek sıradan bir nokta: ARM öncesi "görev adımı 1" yapıldığında
            # uçak iniş bölümünün DIŞINDA kalsın (yoksa "In landing sequence" der)
            (mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, ev_enlem, ev_boylam, INIS_UZAK_IRTIFA),
            (mavutil.mavlink.MAV_CMD_DO_LAND_START, uzak[0], uzak[1], 0),
            (mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, uzak[0], uzak[1], INIS_UZAK_IRTIFA),
            (mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, yakin[0], yakin[1], INIS_YAKIN_IRTIFA),
            (mavutil.mavlink.MAV_CMD_NAV_LAND, ev_enlem, ev_boylam, 0),
        ]

        self.log.emit("AUTOLAND: iniş görevi yükleniyor...")
        if not gorev_yukle(baglanti, ogeler):
            self.log.emit("AUTOLAND: görev yüklenemedi")
            return

        self.log.emit("AUTOLAND: görev yüklendi, iniş başlatılıyor")
        baglanti.mav.command_long_send(
            baglanti.target_system, baglanti.target_component,
            mavutil.mavlink.MAV_CMD_DO_LAND_START, 0,
            0, 0, 0, 0, 0, 0, 0)


if __name__ == "__main__":
    import sys
    from PySide6.QtCore import QCoreApplication, QTimer

    app = QCoreApplication(sys.argv)
    thread = MavlinkThread(VARSAYILAN_ADRES)

    thread.log.connect(lambda metin: print("LOG:", metin))
    thread.baglandi.connect(lambda: print("BAĞLANDI"))
    thread.baglanti_kesildi.connect(lambda sebep: print("KESİLDİ:", sebep))
    thread.telemetri.connect(lambda veri: print(veri.get("mod"), round(veri.get("irtifa", 0), 2)))
    thread.finished.connect(app.quit)

    thread.start()
    QTimer.singleShot(3000, lambda: thread.mod_degistir("LOITER"))
    QTimer.singleShot(6000, lambda: thread.mod_degistir("MANUAL"))
    QTimer.singleShot(9000, thread.durdur)

    sys.exit(app.exec())
