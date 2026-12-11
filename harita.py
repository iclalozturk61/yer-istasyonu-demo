from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView

HTML_YOLU = Path(__file__).parent / "harita.html"


class Harita(QWebEngineView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.hazir = False
        self.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.loadFinished.connect(self._yuklendi)
        self.load(QUrl.fromLocalFile(str(HTML_YOLU)))

    def _yuklendi(self, basarili):
        self.hazir = basarili

    def _js(self, kod):
        if self.hazir:
            self.page().runJavaScript(kod)

    # ---- Arayüzün çağıracağı metotlar ----
    def ucak_guncelle(self, enlem, boylam, yaw):
        self._js(f"ucakGuncelle({enlem}, {boylam}, {yaw});")

    def baglanti_koptu(self):
        self._js("baglantiKoptu();")

    def temizle(self):
        self._js("temizle();")