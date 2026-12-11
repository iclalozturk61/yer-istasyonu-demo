import math
import queue
import time

from pymavlink import mavutil
from PySide6.QtCore import QThread, Signal

VARSAYILAN_ADRES = "udp:127.0.0.1:14550"

def baglan(adres, zaman_asimi=5, iptal_mi=None):
    """Adrese bağlanır ve ilk heartbeat'i bekler.
    Heartbeat gelirse bağlantıyı, gelmezse ya da iptal edilirse None döndürür.
    iptal_mi: çağrılınca True dönerse beklemeyi bırakan bir fonksiyon (opsiyonel)."""
    baglanti = mavutil.mavlink_connection(adres)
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

        # ---- Arayüzün çağıracağı metotlar (ana thread'de çalışır) ----
    def durdur(self):
        self._calisiyor = False

    def mod_degistir(self, mod_adi):
        self.komut_kuyrugu.put(("mod", mod_adi))

    def arm(self, arm_et):
        self.komut_kuyrugu.put(("arm", arm_et))

    def zorla_disarm(self):
        self.komut_kuyrugu.put(("zorla_disarm", None))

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
        sebep = "Bağlantı kullanıcı tarafından kesildi"

        while self._calisiyor:
            self._komutlari_isle(baglanti)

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

            if time.time() - son_heartbeat > 3:
                sebep = "3 sn'dir heartbeat gelmiyor, bağlantı koptu"
                break

            if time.time() - son_gonderim >= 0.1:
                self.telemetri.emit(dict(veri))
                son_gonderim = time.time()

        baglanti.close()
        self.baglanti_kesildi.emit(sebep)

    def _komutlari_isle(self, baglanti):
        while True:
            try:
                komut, deger = self.komut_kuyrugu.get_nowait()
            except queue.Empty:
                return

            if komut == "mod":
                modlar = baglanti.mode_mapping()
                if deger not in modlar:
                    self.log.emit(f"Bu araçta '{deger}' modu yok")
                    continue
                baglanti.set_mode(modlar[deger])
                self.log.emit(f"Mod isteği gönderildi: {deger}")

            elif komut == "arm":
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