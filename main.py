import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from arayuz import AnaPencere

TEMA_DOSYASI = Path(__file__).parent / "tema.qss"


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    if TEMA_DOSYASI.exists():
        app.setStyleSheet(TEMA_DOSYASI.read_text(encoding="utf-8"))

    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
