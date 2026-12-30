"""
modules/factorio/ui.py

Factorio module screen. Paste your default map exchange string, roll, and
copy the new string back into the game.

Visual identity: acid lime (at least 41 CIE76 delta-E from every other
module accent) on an olive-charcoal, Corbel throughout, and a custom
painted plate with a hazard-stripe band across its top edge.

No SlotMachine here: a roll changes dozens of numbers at once, so the
result is a list to read rather than a single reveal.
"""

from html import escape
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox,
    QPlainTextEdit, QLineEdit, QScrollArea, QApplication,
)
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPainterPath, QPen

from modules.factorio.roller import (
    Exchange, ExchangeError, load_rolls, save_rolls,
    load_settings, save_settings, roll,
)
from modules.factorio.editor import open_rolls_grid
from ui.version_badge import VersionBadge
from ui.config_folder import open_config_folder
from ui.last_roll import load_last_roll, save_last_roll
from ui.roll_history import append_roll_history, load_roll_history, open_roll_history_dialog
from ui.manage_menu import open_manage_menu
from ui.background_widget import BackgroundWidget
from ui.assets import find_module_background
from ui.colors import hex_to_rgba

BG         = "#12140f"
BG_PANEL   = "#1b1e16"
BG_FIELD   = "#0c0e09"
LIME       = "#a8e03a"
LIME_DIM   = "#4d661c"
TEXT       = "#e3e6da"
TEXT_DIM   = "#9ba290"
BTN_TEXT   = "#12140f"
WARN       = "#e8a640"

FONT_FAMILY = "Corbel"

# The shell's unscoped background rule turns native scrollbars into
# checkered blocks, so both scrolling widgets style their own.
SCROLLBAR_QSS = f"""
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {LIME_DIM}; min-height: 24px; }}
    QScrollBar::handle:vertical:hover {{ background: {LIME}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
"""


class HazardPlate(QWidget):
    """A square-edged plate with a diagonal hazard stripe along the top."""

    BAND = 10

    def __init__(self, parent=None):
        super().__init__(parent)
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(16, self.BAND + 12, 16, 12)
        self.content.setSpacing(8)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fill = QColor(BG_PANEL)
        fill.setAlpha(235)
        painter.fillRect(self.rect(), fill)

        band = QPainterPath()
        band.addRect(QRectF(0, 0, self.width(), self.BAND))
        painter.save()
        painter.setClipPath(band)
        painter.setPen(QPen(QColor(LIME_DIM), 7))
        for x in range(-self.BAND, self.width() + self.BAND, 20):
            painter.drawLine(x, self.BAND + 2, x + self.BAND + 4, -2)
        painter.restore()

        painter.setPen(QPen(QColor(LIME_DIM), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))


def _link_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {TEXT_DIM}; background-color: {hex_to_rgba(BG, 200)};
            border: none; padding: 5px 9px;
            font-family: '{FONT_FAMILY}'; font-size: 13px;
        }}
        QPushButton:hover {{ color: {LIME}; text-decoration: underline; }}
    """)
    return btn


def _filled_button(text: str, padding: str = "8px 28px") -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {BTN_TEXT}; background-color: {LIME};
            border: none; padding: {padding};
            font-family: '{FONT_FAMILY}'; font-size: 14px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: #c0f25a; }}
        QPushButton:disabled {{ background-color: {LIME_DIM}; color: {TEXT_DIM}; }}
    """)
    return btn


def _label(text: str, color: str = TEXT_DIM, size: int = 13) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        f"color: {color}; background: transparent; border: none; "
        f"font-family: '{FONT_FAMILY}'; font-size: {size}px;"
    )
    return lbl


class FactorioWidget(QWidget):
    def __init__(self, config_dir: Path, assets_dir: Path = None, parent=None):
        super().__init__(parent)
        self.config_dir = Path(config_dir)
        self.setObjectName("factorio_root")
        self.setStyleSheet(f"QWidget#factorio_root {{ background-color: {BG}; }}")

        self._background = BackgroundWidget(find_module_background(assets_dir), parent=self)
        self._background.setGeometry(self.rect())
        self._background.lower()

        self.settings = load_settings(self.config_dir / "settings.yaml")
        self.rolls = load_rolls(self.config_dir / "rolls.yaml")
        self.last_result = None

        self._build_ui()
        self._restore_last()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._background.setGeometry(self.rect())

    def showEvent(self, event):
        super().showEvent(event)
        self._background.setGeometry(self.rect())

    # ── UI construction ───────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 16)
        root.setSpacing(10)

        title = _label("FACTORIO", LIME, 34)
        title.setStyleSheet(title.styleSheet() + f"background-color: {hex_to_rgba(BG, 230)}; "
                            "font-weight: bold; letter-spacing: 6px; padding: 0 14px;")
        root.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(VersionBadge(self.config_dir, TEXT_DIM, LIME_DIM, BG, FONT_FAMILY))

        tools = QHBoxLayout()
        tools.addStretch(1)
        manage_btn = _link_button("Manage Config")
        manage_btn.clicked.connect(self._open_manage_config)
        tools.addWidget(manage_btn)
        root.addLayout(tools)

        field_style = f"""
            color: {TEXT}; background-color: {BG_FIELD};
            border: 1px solid {LIME_DIM}; padding: 4px;
            font-family: 'Consolas'; font-size: 11px;
        """

        # Input
        input_plate = HazardPlate()
        input_plate.content.addWidget(_label("Your default map exchange string"))
        self.input_edit = QPlainTextEdit()
        self.input_edit.setPlaceholderText("Paste it here: >>>...<<<")
        self.input_edit.setFixedHeight(70)
        self.input_edit.setStyleSheet(f"QPlainTextEdit {{ {field_style} }}" + SCROLLBAR_QSS)
        self.input_edit.textChanged.connect(self._on_input_changed)
        input_plate.content.addWidget(self.input_edit)
        self.status_lbl = _label("", TEXT_DIM, 12)
        self.status_lbl.setWordWrap(True)
        input_plate.content.addWidget(self.status_lbl)

        checks = QHBoxLayout()
        checks.setSpacing(22)
        self.weighted_cb = self._checkbox("Weighted roll", "weighted",
                                          "Small changes are more likely than extreme ones.")
        self.keep_cb = self._checkbox("Keep achievements", "keep_achievements",
                                      "Settings that can affect achievements only stay put or get harder.\n"
                                      "Checked in game on 2.1.25.")
        checks.addWidget(self.weighted_cb)
        checks.addWidget(self.keep_cb)
        checks.addStretch(1)
        input_plate.content.addLayout(checks)
        root.addWidget(input_plate)

        # Result
        result_plate = HazardPlate()
        self.changes_lbl = _label("", TEXT, 13)
        self.changes_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.changes_lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.changes_lbl.setWordWrap(True)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.changes_lbl)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }" + SCROLLBAR_QSS)
        scroll.viewport().setObjectName("factorio_viewport")
        scroll.viewport().setStyleSheet("QWidget#factorio_viewport { background: transparent; }")
        result_plate.content.addWidget(scroll, stretch=1)

        output_row = QHBoxLayout()
        self.output_edit = QLineEdit()
        self.output_edit.setReadOnly(True)
        self.output_edit.setPlaceholderText("Your rolled string appears here")
        self.output_edit.setStyleSheet(f"QLineEdit {{ {field_style} }}")
        output_row.addWidget(self.output_edit, stretch=1)
        self.copy_btn = _filled_button("Copy", "5px 18px")
        self.copy_btn.clicked.connect(self._copy)
        output_row.addWidget(self.copy_btn)
        result_plate.content.addLayout(output_row)
        root.addWidget(result_plate, stretch=1)

        footer = QHBoxLayout()
        history_btn = _link_button("View History")
        history_btn.clicked.connect(self._view_history)
        footer.addWidget(history_btn)
        footer.addStretch(1)
        clear_btn = _link_button("Clear")
        clear_btn.clicked.connect(self._clear)
        footer.addWidget(clear_btn)
        self.roll_btn = _filled_button("ROLL")
        self.roll_btn.clicked.connect(self._do_roll)
        footer.addWidget(self.roll_btn)
        root.addLayout(footer)

        self._show_result(None)
        self._on_input_changed()

    def _checkbox(self, text: str, key: str, tooltip: str) -> QCheckBox:
        box = QCheckBox(text)
        box.setChecked(self.settings.get(key, True))
        box.setToolTip(tooltip)
        box.setCursor(Qt.CursorShape.PointingHandCursor)
        box.setStyleSheet(f"""
            QCheckBox {{ color: {TEXT}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 13px; }}
            QCheckBox::indicator {{ width: 13px; height: 13px; border: 1px solid {LIME_DIM}; background: {BG_FIELD}; }}
            QCheckBox::indicator:checked {{ background: {LIME}; border: 1px solid {LIME}; }}
        """)

        def changed(checked):
            self.settings[key] = checked
            save_settings(self.config_dir / "settings.yaml", self.settings)

        box.toggled.connect(changed)
        return box

    # ── Input ────────────────────────────────────────────────────────

    def _base_string(self) -> str:
        return "".join(self.input_edit.toPlainText().split())

    def _on_input_changed(self):
        text = self._base_string()
        ok, message, color = False, "In game: New game, set up your defaults, then Export string.", TEXT_DIM
        if text:
            try:
                exchange = Exchange(text)
                ok, message = True, f"Read OK: Factorio {exchange.version_text}."
                color = LIME
            except ExchangeError as e:
                message, color = str(e), WARN
        self.status_lbl.setText(message)
        self.status_lbl.setStyleSheet(
            f"color: {color}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 12px;"
        )
        self.roll_btn.setEnabled(ok)

    # ── Actions ──────────────────────────────────────────────────────

    def _do_roll(self):
        result = roll(self._base_string(), self.rolls,
                      weighted=self.weighted_cb.isChecked(),
                      keep_achievements=self.keep_cb.isChecked())
        if "error" in result:
            self.last_result = None
            self._show_result(None)
            self.changes_lbl.setText(escape(result["error"]))
        else:
            self.last_result = result
            self._show_result(result)
            append_roll_history(self.config_dir / "roll_history.yaml", result)
        self._save_last()

    def _show_result(self, result: dict | None):
        self.copy_btn.setText("Copy")
        self.copy_btn.setEnabled(bool(result))
        if not result:
            self.output_edit.clear()
            self.changes_lbl.setText(f'<span style="color:{TEXT_DIM}">Nothing rolled yet.</span>')
            return
        self.output_edit.setText(result["string"])
        self.output_edit.setCursorPosition(0)

        groups = {}
        for change in result.get("changes", []):
            rows = groups.setdefault(change["group"], {})
            part = f'{change["old"]} &rarr; <b>{change["new"]}</b>'
            if change["field"]:
                part = f'{change["field"]} {part}'
            rows.setdefault(change["name"], []).append(part)

        html = []
        for group, rows in groups.items():
            html.append(f'<p style="margin:6px 0 2px 0; color:{LIME}"><b>{escape(group)}</b></p>')
            for name, parts in rows.items():
                html.append(f'<p style="margin:0">{escape(name)}: '
                            f'<span style="color:{TEXT_DIM}">{", &nbsp;".join(parts)}</span></p>')
        self.changes_lbl.setText("".join(html) or "Nothing changed this time.")

    def _copy(self):
        if self.last_result:
            QApplication.clipboard().setText(self.last_result["string"])
            self.copy_btn.setText("Copied")

    def _clear(self):
        """Clears the roll, keeps the pasted default string."""
        self.last_result = None
        self._show_result(None)
        self._save_last()

    # ── Persistence ──────────────────────────────────────────────────
    # The pasted string lives in last_roll.yaml too, so it stays out of
    # builds and git along with the rest of your own roll data.

    def _save_last(self):
        data = {"base": self._base_string()}
        if self.last_result and self.settings.get("remember_last_roll", True):
            data["result"] = self.last_result
        save_last_roll(self.config_dir / "last_roll.yaml", data)

    def _restore_last(self):
        saved = load_last_roll(self.config_dir / "last_roll.yaml") or {}
        self.input_edit.setPlainText(saved.get("base", ""))
        if saved.get("result") and self.settings.get("remember_last_roll", True):
            self.last_result = saved["result"]
            self._show_result(self.last_result)

    def _view_history(self):
        def format_entry(entry: dict) -> str:
            tags = [t for t, on in (("weighted", entry.get("weighted")),
                                    ("achievements", entry.get("keep_achievements"))) if on]
            suffix = f"  [{', '.join(tags)}]" if tags else ""
            return f"{len(entry.get('changes', []))} changes, {entry.get('version', '?')}{suffix}"

        def restore_entry(entry: dict):
            self.last_result = entry
            self._show_result(entry)
            self._save_last()

        history = load_roll_history(self.config_dir / "roll_history.yaml")
        open_roll_history_dialog(self, "Roll History", history, format_entry, on_restore=restore_entry)

    def _edit_settings(self):
        result = open_rolls_grid(self, self.rolls)
        if result is not None:
            self.rolls = result
            save_rolls(self.config_dir / "rolls.yaml", self.rolls)

    def _open_manage_config(self):
        open_manage_menu(self, "Manage Config", [
            ("Settings to Roll...", self._edit_settings),
            ("Open Config Folder", lambda: open_config_folder(self.config_dir)),
        ])
