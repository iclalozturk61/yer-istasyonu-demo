from PySide6.QtCore import Qt, QRectF, QSize
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget


class KameraGorunumu(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.resim = None
        self.son_boyut = QSize(16, 9)      # henüz görüntü yokken kullanılacak oran
        self.setMinimumSize(160, 90)

    def resmi_goster(self, resim):
        self.resim = resim
        self.son_boyut = resim.size()
        self.update()

    def temizle(self):
        self.resim = None
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        boyut = self.son_boyut.scaled(self.size(), Qt.KeepAspectRatio)
        x = (self.width() - boyut.width()) / 2
        hedef = QRectF(x, 0, boyut.width(), boyut.height())

        if self.resim is None:
            p.fillRect(hedef, QColor(20, 20, 20))
            p.setPen(Qt.white)
            p.drawText(hedef, Qt.AlignCenter, "Görüntü yok\n(sim'i runsim -C ile açın)")
        else:
            p.drawImage(hedef, self.resim)
        p.end()