import sys

from PySide6.QtWidgets import QApplication

from arayuz import AnaPencere


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")      # her sistemde aynı görünen Qt stili; tema (QSS) bunun üstüne uygulanır
    pencere = AnaPencere()      # tema, pencere açılırken seçili temaya göre uygulanır
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
