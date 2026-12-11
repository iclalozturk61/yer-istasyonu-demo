from pathlib import Path

from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

YAZI_TIPI_DOSYASI = Path(__file__).parent / "kaynaklar" / "ArefRuqaa-Bold.ttf"   # SIL OFL lisanslı hat yazı tipi

METIN = "كُنْ فَيَكُونُ"          # Kün fe yekûn
ANLAM = "Kün fe yekûn — «Ol» der, o da olur."

ZEMIN_UST = QColor(58, 12, 20)
ZEMIN_ALT = QColor(26, 6, 10)
ALTIN_ACIK = QColor(246, 222, 160)
ALTIN = QColor(212, 168, 87)
ALTIN_KOYU = QColor(150, 108, 40)


class Levha(QWidget):
    """Hat levhası: altın çerçeveli koyu bir pano üzerinde altın renkli Arapça yazı."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.yazi_ailesi = "Aref Ruqaa"
        kimlik = QFontDatabase.addApplicationFont(str(YAZI_TIPI_DOSYASI))
        if kimlik != -1:
            self.yazi_ailesi = QFontDatabase.applicationFontFamilies(kimlik)[0]
        self.setToolTip(ANLAM)
        self.setMinimumHeight(120)
        self.setMaximumHeight(160)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(480, 150)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # Pano: genişliği sütuna göre, oranı yaklaşık 3:1
        genislik = min(self.width() - 8, (self.height() - 8) * 3.2)
        yukseklik = min(self.height() - 8, genislik / 3.2)
        pano = QRectF((self.width() - genislik) / 2, (self.height() - yukseklik) / 2, genislik, yukseklik)

        self._pano_ciz(p, pano)
        self._yazi_ciz(p, pano.adjusted(pano.width() * 0.10, pano.height() * 0.12,
                                        -pano.width() * 0.10, -pano.height() * 0.12))
        p.end()

    # ---------- Pano: zemin ve çift altın çerçeve ----------
    def _pano_ciz(self, p, pano):
        zemin = QLinearGradient(pano.topLeft(), pano.bottomLeft())
        zemin.setColorAt(0, ZEMIN_UST)
        zemin.setColorAt(1, ZEMIN_ALT)
        p.setPen(QPen(ALTIN_KOYU, 3))
        p.setBrush(zemin)
        p.drawRoundedRect(pano, 6, 6)

        ic = pano.adjusted(6, 6, -6, -6)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ALTIN, 1.5))
        p.drawRoundedRect(ic, 4, 4)
        p.setPen(QPen(ALTIN_KOYU, 1))
        p.drawRoundedRect(ic.adjusted(4, 4, -4, -4), 3, 3)

        # Köşe süsleri: küçük altın baklavalar
        p.setPen(Qt.NoPen)
        p.setBrush(ALTIN)
        boy = max(3.0, pano.height() * 0.05)
        for nokta in (ic.topLeft(), ic.topRight(), ic.bottomLeft(), ic.bottomRight()):
            baklava = QPainterPath()
            baklava.moveTo(nokta.x(), nokta.y() - boy)
            baklava.lineTo(nokta.x() + boy, nokta.y())
            baklava.lineTo(nokta.x(), nokta.y() + boy)
            baklava.lineTo(nokta.x() - boy, nokta.y())
            baklava.closeSubpath()
            p.drawPath(baklava)

    # ---------- Yazı: kutuya sığacak kadar büyük, altın geçişli ----------
    def _yazi_ciz(self, p, alan):
        yazi = QFont(self.yazi_ailesi)
        yazi.setPixelSize(100)
        olcu = QFontMetricsF(yazi).tightBoundingRect(METIN)
        oran = min(alan.width() / olcu.width(), alan.height() / olcu.height())
        yazi.setPixelSize(max(8, int(100 * oran)))

        yol = QPainterPath()
        yol.addText(QPointF(0, 0), yazi, METIN)
        sinir = yol.boundingRect()
        yol.translate(alan.center().x() - sinir.center().x(), alan.center().y() - sinir.center().y())
        sinir = yol.boundingRect()

        # Hafif gölge (derinlik)
        golge = QPainterPath(yol)
        golge.translate(1.5, 1.5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 140))
        p.drawPath(golge)

        # Altın renk geçişi
        altin = QLinearGradient(sinir.topLeft(), sinir.bottomLeft())
        altin.setColorAt(0.0, ALTIN_ACIK)
        altin.setColorAt(0.55, ALTIN)
        altin.setColorAt(1.0, ALTIN_KOYU)
        p.setBrush(altin)
        p.setPen(QPen(QColor(90, 60, 20), 0.6))
        p.drawPath(yol)


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    levha = Levha()
    levha.resize(420, 140)
    levha.show()
    sys.exit(app.exec())
