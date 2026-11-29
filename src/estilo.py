"""Apariencia de la aplicación: colores, tamaños de letra y estilos."""

from PySide6.QtGui import QColor, QPalette

VERDE = "#2e7d4f"
VERDE_OSCURO = "#1f5a38"
VERDE_SUAVE = "#e6f2ea"
AZUL = "#2b78b8"
NARANJA = "#d9822b"
FONDO = "#f4f6f1"
BLANCO = "#ffffff"
BORDE = "#d7ded3"
TEXTO = "#24302a"
GRIS = "#66736b"
ROJO = "#b23b3b"

HOJA = f"""
QWidget {{ font-family: "Segoe UI"; font-size: 13px; color: {TEXTO}; }}
QMainWindow, QWidget#pagina {{ background: {FONDO}; }}
QScrollArea {{ border: none; background: {FONDO}; }}

QFrame#encabezado {{ background: {VERDE_OSCURO}; }}
QLabel#marca {{ color: white; font-size: 24px; font-weight: 700; }}
QLabel#lema {{ color: #cfe5d6; font-size: 13px; }}

QLabel#titulo {{ font-size: 20px; font-weight: 700; color: {VERDE_OSCURO}; }}
QLabel#subtitulo {{ font-size: 15px; font-weight: 600; }}
QLabel#ayuda {{ font-size: 12px; color: {GRIS}; }}
QLabel#nota {{ background: {VERDE_SUAVE}; border-left: 4px solid {VERDE};
               border-radius: 4px; padding: 8px 12px; }}

QFrame#tarjeta {{ background: {BLANCO}; border: 1px solid {BORDE}; border-radius: 10px; }}
QFrame#indicador {{ background: {BLANCO}; border: 1px solid {BORDE};
                    border-top: 4px solid {VERDE}; border-radius: 8px; }}
QLabel#valor {{ font-size: 22px; font-weight: 700; color: {VERDE_OSCURO}; }}
QLabel#suma[correcta="true"] {{ color: {VERDE}; font-weight: 600; }}
QLabel#suma[correcta="false"] {{ color: {ROJO}; font-weight: 600; }}

QTabWidget::pane {{ border: none; border-top: 1px solid {BORDE}; background: {FONDO}; }}
QTabBar::tab {{ background: transparent; color: {GRIS}; font-size: 14px; font-weight: 600;
                padding: 10px 20px; border: none; border-bottom: 3px solid transparent; }}
QTabBar::tab:selected {{ color: {VERDE_OSCURO}; border-bottom: 3px solid {VERDE}; }}
QTabBar::tab:hover:!selected {{ background: {VERDE_SUAVE}; }}

QPushButton {{ background: {BLANCO}; border: 1px solid {VERDE}; color: {VERDE_OSCURO};
               border-radius: 6px; padding: 7px 16px; font-weight: 600; }}
QPushButton:hover {{ background: {VERDE_SUAVE}; }}
QPushButton:disabled {{ border-color: {BORDE}; color: #9aa49d; background: #eef0ec; }}
QPushButton#principal {{ background: {VERDE}; color: white; font-size: 15px; padding: 10px 26px; }}
QPushButton#principal:hover {{ background: {VERDE_OSCURO}; }}
QPushButton#principal:disabled {{ background: #a9c3b2; border-color: #a9c3b2; color: white; }}
QPushButton#peligro {{ border-color: {ROJO}; color: {ROJO}; }}
QPushButton#peligro:disabled {{ border-color: {BORDE}; color: #9aa49d; }}

QLineEdit {{ background: {BLANCO}; border: 1px solid {BORDE}; border-radius: 6px; padding: 6px 8px; }}
QLineEdit:focus {{ border: 2px solid {VERDE}; }}

QTableWidget {{ background: {BLANCO}; alternate-background-color: #f7faf6; gridline-color: {BORDE};
                border: 1px solid {BORDE}; selection-background-color: #cfe7d8;
                selection-color: {TEXTO}; }}
QHeaderView::section {{ background: {VERDE_SUAVE}; color: {VERDE_OSCURO}; font-weight: 600;
                        border: none; border-right: 1px solid {BORDE};
                        border-bottom: 1px solid {BORDE}; padding: 6px; }}

QProgressBar {{ background: {BLANCO}; border: 1px solid {BORDE}; border-radius: 8px;
                height: 18px; text-align: center; }}
QProgressBar::chunk {{ background: #7fbf98; border-radius: 7px; }}
QToolTip {{ background: {TEXTO}; color: white; border: none; padding: 6px; }}
"""


def aplicar(app):
    """Tema claro propio, igual aunque el sistema use modo oscuro."""
    if app.styleSheet() == HOJA:
        return  # ya aplicado
    app.setStyle("Fusion")
    paleta = QPalette()
    for rol, color in (
        (QPalette.ColorRole.Window, FONDO), (QPalette.ColorRole.WindowText, TEXTO),
        (QPalette.ColorRole.Base, BLANCO), (QPalette.ColorRole.AlternateBase, "#f7faf6"),
        (QPalette.ColorRole.Text, TEXTO), (QPalette.ColorRole.Button, BLANCO),
        (QPalette.ColorRole.ButtonText, TEXTO), (QPalette.ColorRole.Highlight, VERDE),
        (QPalette.ColorRole.HighlightedText, BLANCO),
        (QPalette.ColorRole.ToolTipBase, TEXTO), (QPalette.ColorRole.ToolTipText, BLANCO),
        (QPalette.ColorRole.PlaceholderText, "#9aa49d"),
    ):
        paleta.setColor(rol, QColor(color))
    app.setPalette(paleta)
    app.setStyleSheet(HOJA)
