from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

GOK_RENGI = QColor(70, 130, 200)
YER_RENGI = QColor(140, 90, 50)
SEMBOL_RENGI = QColor(255, 200, 0)
PASIF_RENGI = QColor(70, 70, 70)

class YapayUfuk(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.roll = 0.0
        self.pitch = 0.0
        self.veri_var = False
        self.setMinimumSize(180, 180)

    def degerleri_ayarla(self, roll, pitch):
        self.roll = roll
        self.pitch = pitch
        self.veri_var = True
        self.update()

    def veriyi_temizle(self):
        self.veri_var = False
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2              # merkez
        r = min(w, h) / 2 - 4              # dairenin yarıçapı

        # Her şey dairenin içinde kalsın
        daire = QPainterPath()
        daire.addEllipse(QPointF(cx, cy), r, r)
        p.setClipPath(daire)

        if not self.veri_var:
            p.fillRect(self.rect(), PASIF_RENGI)
            p.setPen(Qt.white)
            p.drawText(self.rect(), Qt.AlignCenter, "Veri yok")
        else:
            self._ufku_ciz(p, cx, cy, r)
            self._sembolu_ciz(p, cx, cy, r)

        # Çerçeve
        p.setClipping(False)
        p.setPen(QPen(Qt.white, 2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r, r)
        p.end()

    def _ufku_ciz(self, p, cx, cy, r):
        derece_piksel = r / 45            # 45° pitch = yarıçap kadar kayma

        p.save()
        p.translate(cx, cy)               # kâğıdın merkezini ortaya al
        p.rotate(-self.roll)              # roll kadar ters döndür
        p.translate(0, self.pitch * derece_piksel)   # pitch kadar aşağı kaydır

        buyuk = r * 4                     # dönünce köşeler boş kalmasın diye büyük çiz
        p.fillRect(QRectF(-buyuk, -buyuk, 2 * buyuk, buyuk), GOK_RENGI)
        p.fillRect(QRectF(-buyuk, 0, 2 * buyuk, buyuk), YER_RENGI)

        p.setPen(QPen(Qt.white, 2))
        p.drawLine(QPointF(-buyuk, 0), QPointF(buyuk, 0))   # ufuk çizgisi

        # Pitch merdiveni: ±10° ve ±20° çizgileri
        p.setPen(QPen(Qt.white, 1))
        for aci in (-20, -10, 10, 20):
            y = -aci * derece_piksel
            yari_uzunluk = r * (0.3 if abs(aci) == 20 else 0.2)
            p.drawLine(QPointF(-yari_uzunluk, y), QPointF(yari_uzunluk, y))
            p.drawText(QPointF(yari_uzunluk + 4, y + 4), str(abs(aci)))

        p.restore()

    def _sembolu_ciz(self, p, cx, cy, r):
        p.setPen(QPen(SEMBOL_RENGI, 3))
        kanat = r * 0.5
        p.drawLine(QPointF(cx - kanat, cy), QPointF(cx - kanat * 0.3, cy))
        p.drawLine(QPointF(cx + kanat * 0.3, cy), QPointF(cx + kanat, cy))
        p.drawEllipse(QPointF(cx, cy), 3, 3)

        p.setPen(Qt.white)
        p.drawText(QRectF(cx - r, cy + r * 0.55, 2 * r, 20), Qt.AlignCenter,
                   f"R {self.roll:.0f}°   P {self.pitch:.0f}°")

if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication, QLabel, QSlider, QVBoxLayout

    app = QApplication(sys.argv)
    pencere = QWidget()
    duzen = QVBoxLayout(pencere)

    ufuk = YapayUfuk()
    duzen.addWidget(ufuk, 1)

    roll_kaydirici = QSlider(Qt.Horizontal)
    roll_kaydirici.setRange(-60, 60)
    pitch_kaydirici = QSlider(Qt.Horizontal)
    pitch_kaydirici.setRange(-30, 30)
    duzen.addWidget(QLabel("Roll"))
    duzen.addWidget(roll_kaydirici)
    duzen.addWidget(QLabel("Pitch"))
    duzen.addWidget(pitch_kaydirici)

    def guncelle():
        ufuk.degerleri_ayarla(roll_kaydirici.value(), pitch_kaydirici.value())

    roll_kaydirici.valueChanged.connect(guncelle)
    pitch_kaydirici.valueChanged.connect(guncelle)
    guncelle()

    pencere.resize(320, 420)
    pencere.show()
    sys.exit(app.exec())