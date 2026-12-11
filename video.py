import time

import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

VARSAYILAN_VIDEO_PORTU = 4000

Gst.init(None)


def boru_hatti_metni(port):
    return (
        f'udpsrc port={port} caps="application/x-rtp, media=(string)video, '
        'clock-rate=(int)90000, encoding-name=(string)H264" '
        '! rtph264depay ! avdec_h264 ! videoconvert '
        '! video/x-raw,format=RGB '
        '! appsink name=cikis drop=true max-buffers=1 sync=false'
    )

class VideoThread(QThread):
    yeni_kare = Signal(QImage)
    goruntu_kesildi = Signal()
    log = Signal(str)

    def __init__(self, port=VARSAYILAN_VIDEO_PORTU):
        super().__init__()
        self.port = port
        self._calisiyor = True

    def durdur(self):
        self._calisiyor = False

    def run(self):
        try:
            boru_hatti = Gst.parse_launch(boru_hatti_metni(self.port))
        except Exception as hata:
            self.log.emit(f"Kamera boru hattı kurulamadı: {hata}")
            return

        cikis = boru_hatti.get_by_name("cikis")
        if boru_hatti.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            self.log.emit(f"Kamera: {self.port} portu açılamadı (başka bir program mı kullanıyor?)")
            return
        self.log.emit(f"Kamera: {self.port} portu dinleniyor")

        goruntu_var = False
        son_kare = 0.0
        while self._calisiyor:
            ornek = cikis.emit("try-pull-sample", 200_000_000)   # en fazla 0.2 sn bekle
            if ornek is None:
                if goruntu_var and time.time() - son_kare > 2:
                    goruntu_var = False
                    self.goruntu_kesildi.emit()
                    self.log.emit("Kamera görüntüsü kesildi")
                continue

            resim = self._ornegi_resme_cevir(ornek)
            if resim is None:
                continue
            if not goruntu_var:
                self.log.emit("Kamera görüntüsü geliyor")
            goruntu_var = True
            son_kare = time.time()
            self.yeni_kare.emit(resim)

        boru_hatti.set_state(Gst.State.NULL)

    def _ornegi_resme_cevir(self, ornek):
        yapi = ornek.get_caps().get_structure(0)
        genislik = yapi.get_value("width")
        yukseklik = yapi.get_value("height")

        tampon = ornek.get_buffer()
        basarili, bilgi = tampon.map(Gst.MapFlags.READ)
        if not basarili:
            return None
        try:
            satir_bayt = len(bilgi.data) // yukseklik
            return QImage(bilgi.data, genislik, yukseklik, satir_bayt,
                          QImage.Format_RGB888).copy()
        finally:
            tampon.unmap(bilgi)