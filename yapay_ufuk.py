import math

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (
    QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

# ---------- Renkler ----------
GOK_KOYU = QColor(16, 70, 150)        # gökyüzünün tepesi
GOK_ACIK = QColor(110, 175, 235)      # ufka yakın gökyüzü
YER_ACIK = QColor(160, 104, 56)       # ufka yakın toprak
YER_KOYU = QColor(78, 44, 20)         # toprağın derinleri
SEMBOL_RENGI = QColor(255, 204, 0)    # sabit uçak sembolü (haritadaki okla aynı sarı)
ALTIN = QColor(232, 194, 119)         # çerçeve süsleri
CERCEVE_KOYU = QColor(26, 8, 12)
CERCEVE_ACIK = QColor(70, 24, 32)
PASIF_RENGI = QColor(62, 56, 56)

EKRAN_DERECE = 35             # camın yarıçapı kaç derece pitch gösterir
ROLL_CIZGILERI = [(0, "ucgen"), (10, "kisa"), (20, "kisa"), (30, "uzun"),
                  (45, "kisa"), (60, "uzun")]   # (açı, çizgi türü); ± iki yanda da çizilir


class YapayUfuk(QWidget):
    """Batı tipi (inside-out) yapay ufuk: uçak sembolü sabit, ufuk hareket eder.
    Sabit roll ölçeği çerçevede, roll işaretçisi ufukla birlikte döner."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.roll = 0.0
        self.pitch = 0.0
        self.veri_var = False
        self.cerceve_koyu = CERCEVE_KOYU
        self.cerceve_acik = CERCEVE_ACIK
        self.sus_rengi = ALTIN
        self.setMinimumSize(200, 200)

    # ---------- Dışarıdan çağrılanlar ----------
    def degerleri_ayarla(self, roll, pitch):
        self.roll = roll
        self.pitch = pitch
        self.veri_var = True
        self.update()

    def veriyi_temizle(self):
        self.veri_var = False
        self.update()

    def renkleri_ayarla(self, cerceve_koyu, cerceve_acik, sus_rengi):
        """Tema değişince çerçeve ve süs (roll ölçeği) renklerini değiştirir."""
        self.cerceve_koyu = cerceve_koyu
        self.cerceve_acik = cerceve_acik
        self.sus_rengi = sus_rengi
        self.update()

    # ---------- Ana çizim ----------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        kenar = min(self.width(), self.height())
        cx, cy = self.width() / 2, self.height() / 2
        R = kenar / 2 - 14            # çerçevenin dış yarıçapı (dışında buzlu cam halkası kalır)
        r = R * 0.82                  # göstergenin camı

        self._cerceve_ciz(p, cx, cy, R, r)

        # Camın içi: dairenin dışına taşmasın
        p.save()
        cam = QPainterPath()
        cam.addEllipse(QPointF(cx, cy), r, r)
        p.setClipPath(cam)
        if self.veri_var:
            self._ufuk_ciz(p, cx, cy, r)
        else:
            self._veri_yok_ciz(p, cx, cy, r)
        self._cam_golgesi_ciz(p, cx, cy, r)
        p.restore()

        self._roll_olcegi_ciz(p, cx, cy, R, r)
        if self.veri_var:
            self._roll_isaretcisi_ciz(p, cx, cy, r)
            self._sembol_ciz(p, cx, cy, r)
            self._okuma_ciz(p, cx, cy, r)
        p.end()

    # ---------- Çerçeve ----------
    def _cerceve_ciz(self, p, cx, cy, R, r):
        dolgu = QRadialGradient(QPointF(cx, cy), R)
        dolgu.setColorAt(r / R, self.cerceve_acik)
        dolgu.setColorAt(1.0, self.cerceve_koyu)
        p.setPen(Qt.NoPen)
        p.setBrush(dolgu)
        p.drawEllipse(QPointF(cx, cy), R, R)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(self.sus_rengi, 2))
        p.drawEllipse(QPointF(cx, cy), R, R)
        p.setPen(QPen(self.sus_rengi, 1.5))
        p.drawEllipse(QPointF(cx, cy), r, r)

    # ---------- Ufuk, gökyüzü, toprak ve pitch merdiveni ----------
    def _ufuk_ciz(self, p, cx, cy, r):
        derece_piksel = r / EKRAN_DERECE

        p.save()
        p.translate(cx, cy)
        p.rotate(-self.roll)
        p.translate(0, self.pitch * derece_piksel)

        buyuk = r * 4
        gok = QLinearGradient(0, -r * 1.5, 0, 0)
        gok.setColorAt(0, GOK_KOYU)
        gok.setColorAt(1, GOK_ACIK)
        p.fillRect(QRectF(-buyuk, -buyuk, 2 * buyuk, buyuk), gok)

        yer = QLinearGradient(0, 0, 0, r * 1.5)
        yer.setColorAt(0, YER_ACIK)
        yer.setColorAt(1, YER_KOYU)
        p.fillRect(QRectF(-buyuk, 0, 2 * buyuk, buyuk), yer)

        p.setPen(QPen(Qt.white, max(2.0, r * 0.012)))
        p.drawLine(QPointF(-buyuk, 0), QPointF(buyuk, 0))

        self._merdiven_ciz(p, r, derece_piksel)
        p.restore()

    def _merdiven_ciz(self, p, r, derece_piksel):
        yazi = QFont("Ubuntu", max(7, int(r * 0.07)))
        yazi.setBold(True)
        p.setFont(yazi)
        kalem = QPen(Qt.white, max(1.5, r * 0.008))
        kalem.setCapStyle(Qt.RoundCap)
        p.setPen(kalem)

        aci = -30.0
        while aci <= 30.0:
            if aci != 0:
                y = -aci * derece_piksel
                if aci % 10 == 0:                       # 10, 20, 30: uzun çizgi + sayı
                    yari = r * 0.30
                    uc = r * 0.05 if aci > 0 else -r * 0.05   # uçlar ufka doğru kıvrılır
                    p.drawLine(QPointF(-yari, y), QPointF(yari, y))
                    p.drawLine(QPointF(-yari, y), QPointF(-yari, y + uc))
                    p.drawLine(QPointF(yari, y), QPointF(yari, y + uc))
                    metin = str(int(abs(aci)))
                    p.drawText(QRectF(yari + 4, y - 10, 40, 20), Qt.AlignLeft | Qt.AlignVCenter, metin)
                    p.drawText(QRectF(-yari - 44, y - 10, 40, 20), Qt.AlignRight | Qt.AlignVCenter, metin)
                elif aci % 5 == 0:                      # 5, 15, 25: orta çizgi
                    yari = r * 0.15
                    p.drawLine(QPointF(-yari, y), QPointF(yari, y))
                else:                                   # 2.5, 7.5...: küçük çentik
                    yari = r * 0.06
                    p.drawLine(QPointF(-yari, y), QPointF(yari, y))
            aci += 2.5

    def _veri_yok_ciz(self, p, cx, cy, r):
        dolgu = QLinearGradient(0, cy - r, 0, cy + r)
        dolgu.setColorAt(0, PASIF_RENGI.lighter(115))
        dolgu.setColorAt(1, PASIF_RENGI.darker(130))
        p.fillRect(QRectF(cx - r, cy - r, 2 * r, 2 * r), dolgu)

        yazi = QFont("Ubuntu", max(9, int(r * 0.11)))
        yazi.setBold(True)
        p.setFont(yazi)
        p.setPen(QColor(243, 230, 200, 200))
        p.drawText(QRectF(cx - r, cy - r, 2 * r, 2 * r), Qt.AlignCenter, "VERİ YOK")

    def _cam_golgesi_ciz(self, p, cx, cy, r):
        # Kenarlara doğru koyulaşan iç gölge: derinlik hissi
        golge = QRadialGradient(QPointF(cx, cy), r)
        golge.setColorAt(0.75, QColor(0, 0, 0, 0))
        golge.setColorAt(1.0, QColor(0, 0, 0, 110))
        p.fillRect(QRectF(cx - r, cy - r, 2 * r, 2 * r), golge)

        # Sol üstte hafif cam parlaması
        parlama = QRadialGradient(QPointF(cx - r * 0.35, cy - r * 0.45), r * 0.9)
        parlama.setColorAt(0.0, QColor(255, 255, 255, 45))
        parlama.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(cx - r, cy - r, 2 * r, 2 * r), parlama)

    # ---------- Roll ölçeği (sabit, çerçevede) ----------
    def _roll_olcegi_ciz(self, p, cx, cy, R, r):
        halka = R - r
        kalem = QPen(self.sus_rengi, max(1.5, r * 0.012))
        kalem.setCapStyle(Qt.RoundCap)
        p.setPen(kalem)
        p.setBrush(self.sus_rengi)

        for aci, tur in ROLL_CIZGILERI:
            for isaret in ((1,) if aci == 0 else (1, -1)):
                a = math.radians(aci * isaret)
                ic = r + 2
                if tur == "ucgen":
                    uc = QPointF(cx, cy - ic)
                    sol = QPointF(cx - halka * 0.35, cy - ic - halka * 0.6)
                    sag = QPointF(cx + halka * 0.35, cy - ic - halka * 0.6)
                    p.drawPolygon(QPolygonF([uc, sol, sag]))
                    continue
                dis = ic + halka * (0.65 if tur == "uzun" else 0.40)
                p.drawLine(QPointF(cx + ic * math.sin(a), cy - ic * math.cos(a)),
                           QPointF(cx + dis * math.sin(a), cy - dis * math.cos(a)))

    # ---------- Roll işaretçisi (ufukla birlikte döner) ----------
    def _roll_isaretcisi_ciz(self, p, cx, cy, r):
        p.save()
        p.translate(cx, cy)
        p.rotate(-self.roll)
        boy = r * 0.09
        ucgen = QPolygonF([QPointF(0, -r + 3), QPointF(-boy * 0.6, -r + 3 + boy),
                           QPointF(boy * 0.6, -r + 3 + boy)])
        p.setPen(QPen(Qt.black, 1.5))
        p.setBrush(SEMBOL_RENGI)
        p.drawPolygon(ucgen)
        p.restore()

    # ---------- Sabit uçak sembolü ----------
    def _sembol_ciz(self, p, cx, cy, r):
        kanat = QPainterPath()
        kanat.moveTo(cx - r * 0.62, cy)
        kanat.lineTo(cx - r * 0.20, cy)
        kanat.lineTo(cx - r * 0.20, cy + r * 0.09)
        kanat.moveTo(cx + r * 0.62, cy)
        kanat.lineTo(cx + r * 0.20, cy)
        kanat.lineTo(cx + r * 0.20, cy + r * 0.09)

        kalin = max(4.0, r * 0.035)
        for renk, kalinlik in ((Qt.black, kalin + 3), (SEMBOL_RENGI, kalin)):
            kalem = QPen(renk, kalinlik)
            kalem.setJoinStyle(Qt.MiterJoin)
            kalem.setCapStyle(Qt.SquareCap)
            p.setPen(kalem)
            p.setBrush(Qt.NoBrush)
            p.drawPath(kanat)

        nokta = max(3.0, r * 0.03)
        p.setPen(QPen(Qt.black, 2))
        p.setBrush(SEMBOL_RENGI)
        p.drawRect(QRectF(cx - nokta, cy - nokta, 2 * nokta, 2 * nokta))

    # ---------- Sayısal okuma ----------
    def _okuma_ciz(self, p, cx, cy, r):
        yazi = QFont("Ubuntu Mono", max(8, int(r * 0.075)))
        yazi.setBold(True)
        p.setFont(yazi)
        metin = f"R {self.roll:+.0f}°   P {self.pitch:+.0f}°"
        genislik = p.fontMetrics().horizontalAdvance(metin) + 16
        yukseklik = p.fontMetrics().height() + 6
        kutu = QRectF(cx - genislik / 2, cy + r * 0.58, genislik, yukseklik)

        p.setPen(QPen(QColor(232, 194, 119, 160), 1))
        p.setBrush(QColor(20, 6, 9, 170))
        p.drawRoundedRect(kutu, 6, 6)
        p.setPen(QColor(255, 244, 218))
        p.drawText(kutu, Qt.AlignCenter, metin)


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

    pencere.resize(360, 460)
    pencere.show()
    sys.exit(app.exec())
