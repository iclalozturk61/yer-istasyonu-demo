from pathlib import Path

from PySide6.QtCore import Qt, QPoint, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

KAYNAK_KLASORU = Path(__file__).parent / "kaynaklar"
NET_RESIM = KAYNAK_KLASORU / "arka_plan.jpg"
BULANIK_RESIM = KAYNAK_KLASORU / "arka_plan_bulanik.jpg"

PANEL_ORTUSU = QColor(42, 11, 17, 182)    # bulanık zeminin üstüne koyu, sıcak bir örtü (okunurluk için)
YEDEK_ZEMIN = QColor(74, 14, 23)        # resim bulunamazsa düz bordo
DAIRE_KENARI = QColor(212, 168, 87, 160)  # yuvarlak panellerin altın kenarı (QSS'teki kenarlıkla aynı)
KENAR_YUVARLAKLIGI = 12                 # tema.qss'teki border-radius ile aynı olmalı
PANEL_UST_BOSLUK = 14                   # tema.qss'teki QGroupBox margin-top ile aynı olmalı


class ArkaPlan(QWidget):
    """Pencerenin zemini: dışarıda net halı deseni,
    kayıtlı panellerin arkasında aynı desenin bulanık hali (buzlu cam etkisi)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.net = QPixmap(str(NET_RESIM))
        self.bulanik = QPixmap(str(BULANIK_RESIM))
        self.paneller = []              # (widget, üst boşluk, şekil)
        self._onbellek = None
        self._onbellek_anahtari = None

    def panel_ekle(self, widget, ust_bosluk=0, sekil="dikdortgen"):
        """sekil: "dikdortgen" (yuvarlak köşeli kutu) ya da "daire" (widget'ın içine sığan daire)."""
        self.paneller.append((widget, ust_bosluk, sekil))

    # ---------- Hesaplar ----------
    def _panel_dikdortgenleri(self):
        dikdortgenler = []
        for widget, ust_bosluk, sekil in self.paneller:
            sol_ust = widget.mapTo(self, QPoint(0, 0))
            d = QRectF(sol_ust.x(), sol_ust.y() + ust_bosluk,
                       widget.width(), widget.height() - ust_bosluk)
            if sekil == "daire":
                kenar = min(d.width(), d.height())
                d = QRectF(d.center().x() - kenar / 2, d.center().y() - kenar / 2, kenar, kenar)
            dikdortgenler.append((d, sekil))
        return dikdortgenler

    def _kaplayacak_sekilde(self, resim):
        """Resmi oranını bozmadan pencereyi tamamen kaplayacak kadar büyütür, taşanı keser."""
        if resim.isNull():
            yedek = QPixmap(self.size())
            yedek.fill(YEDEK_ZEMIN)
            return yedek
        olcekli = resim.scaled(self.size(), Qt.KeepAspectRatioByExpanding,
                               Qt.SmoothTransformation)
        x = (olcekli.width() - self.width()) // 2
        y = (olcekli.height() - self.height()) // 2
        return olcekli.copy(x, y, self.width(), self.height())

    def _onbellegi_olustur(self, dikdortgenler):
        sonuc = self._kaplayacak_sekilde(self.net)
        bulanik = self._kaplayacak_sekilde(self.bulanik)

        p = QPainter(sonuc)
        p.setRenderHint(QPainter.Antialiasing)
        for d, sekil in dikdortgenler:
            yol = QPainterPath()
            if sekil == "daire":
                yol.addEllipse(d)
            else:
                yol.addRoundedRect(d, KENAR_YUVARLAKLIGI, KENAR_YUVARLAKLIGI)
            p.setClipPath(yol)
            p.drawPixmap(d.topLeft(), bulanik, d)   # bulanık resmin AYNI bölgesi
            p.fillRect(d, PANEL_ORTUSU)
            if sekil == "daire":                     # dikdörtgenlerin kenarını QSS çiziyor, dairenin kenarını biz
                p.setClipping(False)
                p.setPen(QPen(DAIRE_KENARI, 1))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(d.adjusted(0.5, 0.5, -0.5, -0.5))
        p.end()
        return sonuc

    # ---------- Çizim ----------
    def paintEvent(self, event):
        if self.width() < 1 or self.height() < 1:
            return

        dikdortgenler = self._panel_dikdortgenleri()
        anahtar = (self.width(), self.height(),
                   tuple((d.x(), d.y(), d.width(), d.height(), s) for d, s in dikdortgenler))
        if anahtar != self._onbellek_anahtari:
            self._onbellek = self._onbellegi_olustur(dikdortgenler)
            self._onbellek_anahtari = anahtar
            self.update()   # paneller yer değiştirdiyse bütün zemini yeniden çiz

        p = QPainter(self)
        p.drawPixmap(0, 0, self._onbellek)
        p.end()
