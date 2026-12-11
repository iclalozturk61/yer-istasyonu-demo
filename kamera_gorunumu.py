from PySide6.QtCore import Qt, QRectF, QSize
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget


class KameraGorunumu(QWidget):
    """Kamera görüntüsünü oranını koruyarak çizer.
    Yüksekliği genişliğine göre belirlenir: kutu görüntü kadar uzun olur, fazlası boş kalmaz."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.resim = None
        self.son_boyut = QSize(16, 9)      # henüz görüntü yokken kullanılacak oran
        self.setMinimumSize(160, 90)

        politika = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        politika.setHeightForWidth(True)
        self.setSizePolicy(politika)

    # ---------- Boyut: yükseklik = genişlik × oran ----------
    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, genislik):
        return round(genislik * self.son_boyut.height() / self.son_boyut.width())

    def sizeHint(self):
        return QSize(640, self.heightForWidth(640))

    # ---------- Dışarıdan çağrılanlar ----------
    def resmi_goster(self, resim):
        self.resim = resim
        if resim.size() != self.son_boyut:
            self.son_boyut = resim.size()
            self.updateGeometry()          # oran değişti: layout yüksekliği yeniden hesaplasın
        self.update()

    def temizle(self):
        self.resim = None
        self.update()

    # ---------- Çizim ----------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        boyut = self.son_boyut.scaled(self.size(), Qt.KeepAspectRatio)
        x = (self.width() - boyut.width()) / 2
        hedef = QRectF(x, 0, boyut.width(), boyut.height())

        if self.resim is None:
            p.fillRect(hedef, QColor(20, 20, 20))
            p.setPen(Qt.white)
            p.drawText(hedef, Qt.AlignCenter, "Görüntü yok\n(simülasyonda kamera açık mı?)")
        else:
            p.drawImage(hedef, self.resim)
        p.end()
