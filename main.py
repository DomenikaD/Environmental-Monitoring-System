import sys

from PyQt6.QtWidgets import QApplication

from gui.ventana_principal import (
    VentanaPrincipal
)


def main():

    app = QApplication(
        sys.argv
    )

    ventana = (
        VentanaPrincipal()
    )

    ventana.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()