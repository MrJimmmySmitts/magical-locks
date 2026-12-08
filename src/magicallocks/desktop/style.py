"""The desktop's look: a stylesheet from a theme's colours, for arcadeshell's widgets and ours.

arcadeshell's page marks its widgets by object name (``#pageTitle``, ``#card``,
``#faint``, ``#tiny``, ``#coinCount``) and buttons by kind (``primary``,
``secondary``, ``choice``); the window's own use the same.
"""

from __future__ import annotations

from sketchkit.palette import Palette, mix

SANS = '"Segoe UI", "Helvetica Neue", "DejaVu Sans", sans-serif'
SERIF = 'Georgia, "DejaVu Serif", serif'


def stylesheet(p: Palette) -> str:
    """Return the stylesheet for theme ``p``."""
    return f"""
    QWidget {{ font-family: {SANS}; font-size: 10pt; color: {p.text}; }}
    QMainWindow, QWidget#locks {{ background: {p.bg}; }}
    QFrame#card {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 18px; }}
    QLabel#pageTitle {{ font-family: {SERIF}; font-size: 24pt; }}
    QLabel#faint {{ color: {p.faint}; font-size: 9pt; }}
    QLabel#tiny {{ color: {p.faint}; font-size: 8pt; font-weight: 700; }}
    QLabel#coinCount {{ font-size: 15pt; font-weight: 700; }}
    QLabel#arcanist {{ color: {p.muted}; font-size: 9pt; }}
    QPushButton {{
        border-radius: 10px; padding: 8px 16px; font-weight: 600; border: 1px solid transparent;
    }}
    QPushButton:focus {{ border: 1px solid {mix(p.primary, p.surface, 0.4)}; }}
    QPushButton[kind="primary"] {{ background: {p.primary}; color: {p.on_primary}; }}
    QPushButton[kind="primary"]:hover {{ background: {p.primary_hover}; }}
    QPushButton[kind="secondary"] {{ background: {p.primary_soft}; color: {p.primary}; }}
    QPushButton[kind="secondary"]:hover {{ background: {mix(p.primary_soft, p.primary, 0.12)}; }}
    QPushButton[kind="choice"] {{
        background: {p.field}; color: {p.text}; border: 1px solid {p.border}; padding: 6px 14px;
    }}
    QPushButton[kind="choice"]:hover {{ background: {p.hover}; border: 1px solid {p.primary}; }}
    QPushButton[kind="choice"]:checked {{
        background: {p.primary_soft}; color: {p.primary}; border: 1px solid {p.primary};
    }}
    QPushButton[size="small"] {{ padding: 5px 12px; font-size: 9pt; }}
    QMessageBox {{ background: {p.surface}; }}
    """
