import sys
from PySide6.QtWidgets import QApplication
from arayuz import AnaPencere


def main():
    app = QApplication(sys.argv)
    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()