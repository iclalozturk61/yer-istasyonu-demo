from pathlib import Path

from PySide6.QtCore import Qt, QPoint, QPointF, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

KAYNAK_KLASORU = Path(__file__).parent / "kaynaklar"

KENAR_YUVARLAKLIGI = 12                 # tema.qss'teki border-radius ile aynı olmalı
PANEL_UST_BOSLUK = 14                   # tema.qss'teki QGroupBox margin-top ile aynı olmalı


class ArkaPlan(QWidget):
    """Pencerenin zemini: dışarıda net resim (ya da düz renk geçişi),
    kayıtlı panellerin arkasında aynı resmin bulanık hali + yarı saydam örtü (buzlu cam)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.paneller = []              # (widget, üst boşluk, şekil)
        self.net = QPixmap()
        self.bulanik = QPixmap()
        self.zemin = (QColor("#4A0E17"), QColor("#2A0A10"))
        self.ortu = QColor(42, 11, 17, 182)
        self.daire_kenari = QColor(212, 168, 87, 160)
        self._onbellek = None
        self._onbellek_anahtari = None

    def panel_ekle(self, widget, ust_bosluk=0, sekil="dikdortgen"):
        """sekil: "dikdortgen" (yuvarlak köşeli kutu) ya da "daire" (widget'ın içine sığan daire)."""
        self.paneller.append((widget, ust_bosluk, sekil))

    def tema_uygula(self, ayar):
        """ayar: temalar.py'deki "arka_plan" sözlüğü. Resim yoksa ya da bulunamazsa düz renk geçişi kullanılır."""
        self.net = QPixmap(str(KAYNAK_KLASORU / ayar["net"])) if ayar["net"] else QPixmap()
        self.bulanik = QPixmap(str(KAYNAK_KLASORU / ayar["bulanik"])) if ayar["bulanik"] else QPixmap()
        self.zemin = ayar["zemin"]
        self.ortu = ayar["ortu"]
        self.daire_kenari = ayar["daire_kenari"]
        self._onbellek_anahtari = None      # önbelleği geçersiz kıl
        self.update()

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

    def _duz_zemin(self):
        """Yukarıdan aşağı iki renk arasında yumuşak geçiş."""
        zemin = QPixmap(self.size())
        gecis = QLinearGradient(QPointF(0, 0), QPointF(0, self.height()))
        gecis.setColorAt(0, self.zemin[0])
        gecis.setColorAt(1, self.zemin[1])
        p = QPainter(zemin)
        p.fillRect(zemin.rect(), gecis)
        p.end()
        return zemin

    def _kaplayacak_sekilde(self, resim):
        """Resmi oranını bozmadan pencereyi tamamen kaplayacak kadar büyütür, taşanı keser."""
        if resim.isNull():
            return self._duz_zemin()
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
            p.fillRect(d, self.ortu)
            if sekil == "daire":                     # dikdörtgenlerin kenarını QSS çiziyor, dairenin kenarını biz
                p.setClipping(False)
                p.setPen(QPen(self.daire_kenari, 1))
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
