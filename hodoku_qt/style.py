"""Color themes and the Qt style sheet for Hodoku Qt."""

from __future__ import annotations

DARK = {
    "name": "dark",
    "bg": "#11141b",
    "panel": "#181d28",
    "card": "#1e2534",
    "card_hi": "#263047",
    "border": "#2b3447",
    "border_soft": "#232b3c",
    "text": "#e8ecf5",
    "muted": "#8b95aa",
    "accent": "#5b8cff",
    "accent_hi": "#7aa2ff",
    "accent_text": "#ffffff",
    "good": "#4ccf9a",
    "warn": "#f0b45a",
    "danger": "#ff6b6b",
    "board_bg": "#171c27",
    "cell_bg": "#1b2230",
    "cell_hi": "#232d42",
    "cell_same": "#26365a",
    "selected": "#3358b8",
    "given": "#eef1f8",
    "user": "#7fa6ff",
    "note": "#8d98ae",
    "on_note1": "#141821",
    "note2": "#c39bff",
    "on_note2": "#1b1030",
    "line": "#33405a",
    "line_thick": "#5d6f93",
    "conflict": "#ff6b6b",
    "hint": "#4ccf9a",
    "shadow": "#0b0e14",
}

LIGHT = {
    "name": "light",
    "bg": "#eef1f7",
    "panel": "#ffffff",
    "card": "#f4f6fb",
    "card_hi": "#e8edf8",
    "border": "#dbe1ee",
    "border_soft": "#e9edf6",
    "text": "#1b2233",
    "muted": "#6c768c",
    "accent": "#3b6ef5",
    "accent_hi": "#295be0",
    "accent_text": "#ffffff",
    "good": "#18a06c",
    "warn": "#c8841a",
    "danger": "#d94b4b",
    "board_bg": "#ffffff",
    "cell_bg": "#ffffff",
    "cell_hi": "#eef3ff",
    "cell_same": "#dbe7ff",
    "selected": "#b9d0ff",
    "given": "#1b2233",
    "user": "#2563eb",
    "note": "#7b8599",
    "on_note1": "#ffffff",
    "note2": "#7c4dff",
    "on_note2": "#ffffff",
    "line": "#c9d2e4",
    "line_thick": "#6b7a99",
    "conflict": "#d94b4b",
    "hint": "#18a06c",
    "shadow": "#c3cce0",
}


def qss(c: dict[str, str]) -> str:
    return f"""
    QMainWindow, QWidget#root {{
        background: {c["bg"]};
    }}
    QWidget {{
        color: {c["text"]};
        font-family: "Noto Sans", "Inter", "Cantarell", sans-serif;
    }}
    QLabel#title {{
        font-size: 26px;
        font-weight: 800;
        letter-spacing: 0.5px;
    }}
    QLabel#subtitle, QLabel#muted {{
        color: {c["muted"]};
        font-size: 12px;
    }}
    QLabel#section {{
        color: {c["muted"]};
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.2px;
    }}
    QLabel#timer {{
        font-size: 18px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
    }}
    QLabel#status {{
        color: {c["muted"]};
        font-size: 12px;
    }}
    QFrame#panel {{
        background: {c["panel"]};
        border: 1px solid {c["border"]};
        border-radius: 18px;
    }}
    QFrame#pill {{
        background: {c["card"]};
        border: 1px solid {c["border"]};
        border-radius: 12px;
    }}
    QLabel#pillText {{
        color: {c["text"]};
        font-size: 12px;
        font-weight: 600;
        padding: 0 4px;
    }}
    QPushButton {{
        background: {c["card"]};
        border: 1px solid {c["border"]};
        border-radius: 10px;
        padding: 9px 14px;
        font-size: 13px;
        font-weight: 600;
        color: {c["text"]};
    }}
    QPushButton:hover {{
        background: {c["card_hi"]};
        border-color: {c["accent"]};
    }}
    QPushButton:pressed {{
        background: {c["selected"]};
    }}
    QPushButton:disabled {{
        color: {c["muted"]};
        background: {c["border_soft"]};
        border-color: {c["border_soft"]};
    }}
    QPushButton#primary {{
        background: {c["accent"]};
        border-color: {c["accent"]};
        color: {c["accent_text"]};
    }}
    QPushButton#primary:hover {{
        background: {c["accent_hi"]};
        border-color: {c["accent_hi"]};
    }}
    QPushButton#seg {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 8px;
        padding: 7px 6px;
        font-size: 12px;
        color: {c["muted"]};
    }}
    QPushButton#seg:hover {{
        background: {c["card_hi"]};
        color: {c["text"]};
    }}
    QPushButton#seg:checked {{
        background: {c["accent"]};
        color: {c["accent_text"]};
        border-color: {c["accent"]};
    }}
    QPushButton#segFrame {{
        background: transparent;
    }}
    QFrame#segWrap {{
        background: {c["card"]};
        border: 1px solid {c["border"]};
        border-radius: 11px;
    }}
    QPushButton#num {{
        background: {c["card"]};
        border: 1px solid {c["border"]};
        border-radius: 12px;
        font-size: 20px;
        font-weight: 700;
        padding: 0;
        min-height: 52px;
    }}
    QPushButton#num:hover {{
        background: {c["card_hi"]};
        border-color: {c["accent"]};
    }}
    QPushButton#num[noteMode="1"] {{
        background: {c["note"]};
        border-color: {c["note"]};
        color: {c["on_note1"]};
    }}
    QPushButton#num[noteMode="2"] {{
        background: {c["note2"]};
        border-color: {c["note2"]};
        color: {c["on_note2"]};
    }}
    QPushButton#num:disabled {{
        color: {c["muted"]};
        background: transparent;
        border-color: {c["border_soft"]};
    }}
    QPushButton#tool {{
        padding: 9px 4px;
        font-size: 12px;
    }}
    QPushButton#tool:checked {{
        background: {c["accent"]};
        border-color: {c["accent"]};
        color: {c["accent_text"]};
    }}
    """


def theme_for_scheme(dark: bool) -> dict[str, str]:
    return DARK if dark else LIGHT
