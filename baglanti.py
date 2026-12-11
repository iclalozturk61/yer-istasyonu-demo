import math
import time
from pymavlink import mavutil

VARSAYILAN_ADRES = "udp:127.0.0.1:14550"

def baglan(adres, zaman_asimi=5):
    """Adrese bağlanır ve ilk heartbeat'i bekler.
    Heartbeat gelirse bağlantıyı, gelmezse None döndürür."""
    baglanti = mavutil.mavlink_connection(adres)
    heartbeat = baglanti.wait_heartbeat(timeout=zaman_asimi)
    if heartbeat is None:
        baglanti.close()
        return None

    # Uçaktan tüm telemetri mesajlarını saniyede 4 kez göndermesini iste
    baglanti.mav.request_data_stream_send(
        baglanti.target_system,
        baglanti.target_component,
        mavutil.mavlink.MAV_DATA_STREAM_ALL,
        4,   # Hz
        1,   # 1 = başlat
    )
    return baglanti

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
        veri["voltaj"] = mesaj.voltage_battery / 1000   # mV → V
        veri["batarya_yuzde"] = mesaj.battery_remaining  # -1 = bilgi yok

if __name__ == "__main__":
    print(f"{VARSAYILAN_ADRES} adresinde heartbeat bekleniyor...")
    baglanti = baglan(VARSAYILAN_ADRES)

    if baglanti is None:
        print("Heartbeat gelmedi. Sim açık mı? MAVProxy'de 'output add 127.0.0.1:14550' yapıldı mı?")
    else:
        print("Bağlandı! Uçağın sistem numarası:", baglanti.target_system)
        veri = {}
        son_yazdirma = time.time()
        try:
            while True:
                mesaj = baglanti.recv_match(blocking=True, timeout=1)
                if mesaj is None:
                    continue
                mesaji_cevir(mesaj, veri)
                if time.time() - son_yazdirma >= 1:
                    print(veri)
                    son_yazdirma = time.time()
        except KeyboardInterrupt:
            print("\nÇıkılıyor...")
            baglanti.close()