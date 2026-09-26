"""
ui/options_dialog.py

Shared machinery for a small "which of these should actually happen"
settings dialog -- a handful of independent on/off checkboxes, Save/
Cancel. Same "generic machinery, module supplies its own shape" split
as ui/roll_history.py (which knows nothing about what's INSIDE a
history entry, just a format_entry() callable) and ui/manage_menu.py
(which knows nothing about what its actions actually DO, just a list
of (label, callback) pairs): this dialog knows nothing about what a
given toggle actually controls, just its key and its label.

First use: WoW's "roll spec / roll race / roll professions" toggles.
Built generic from the start rather than WoW-specific, since "which
optional results should this module actually roll" is a shape other
modules could reasonably want too (Last Epoch's own notable roll is
already independently toggleable via a plain checkbox in its own UI,
for instance -- this is the same idea, just formalized as reusable
machinery instead of every module hand-rolling its own small dialog
for it).
"""

from PySide6.QtWidgets import QDialog, QVBoxLayout, QCheckBox, QPushButton, QLabel

# Same neutral dark styling as ui/roll_history.py and ui/manage_menu.py
# -- explicit regardless of system theme, rather than leaving colors
# unset and risking the white-on-white issue those files were already
# built to avoid.
_BG = "#1c1c1e"
_BG_ITEM = "#28282a"
_TEXT = "#e8e8e8"
_TEXT_DIM = "#9a9a9a"
_ACCENT = "#5a8fd6"
_BORDER = "#3a3a3c"


def open_options_dialog(parent, title: str, options: list[tuple[str, str]],
                         current_values: dict, hint: str = None) -> dict | None:
    """
    options: list of (key, label) pairs, e.g. [("roll_spec", "Roll Spec"),
    ("roll_race", "Roll Race")] -- one checkbox per entry, in the order
    given.
    current_values: dict of key -> bool, the current checked state for
    each key in options. A key missing from this dict defaults to
    checked (True) -- matches every existing on/off setting elsewhere
    in this project defaulting to "on" the first time it's ever seen.
    hint: optional one-line description shown above the checkboxes
    (e.g. "Class is always rolled. Choose what else to include:") --
    omitted entirely (no blank line left behind) when not given.

    Returns a dict of key -> bool on Save, or None on Cancel (or
    closing via the window's own X) -- same truthy/None convention
    EditableTableDialog's own get_result() already uses elsewhere in
    this project, so a caller can tell "nothing changed, backed out"
    apart from "saved, here's the new state" without a separate flag.
    """
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.resize(320, 140 + 32 * len(options))
    dlg.setStyleSheet(f"QDialog {{ background-color: {_BG}; }}")

    layout = QVBoxLayout(dlg)

    if hint:
        hint_lbl = QLabel(hint)
        hint_lbl.setWordWrap(True)
        hint_lbl.setStyleSheet(f"color: {_TEXT_DIM}; background: transparent; font-size: 11px; padding: 2px;")
        layout.addWidget(hint_lbl)

    checkbox_style = f"""
        QCheckBox {{ color: {_TEXT}; background: transparent; font-size: 13px; padding: 6px 2px; }}
        QCheckBox::indicator {{
            width: 14px; height: 14px;
            border: 1px solid {_BORDER}; border-radius: 3px;
            background-color: {_BG_ITEM};
        }}
        QCheckBox::indicator:checked {{
            background-color: {_ACCENT}; border: 1px solid {_ACCENT};
        }}
    """

    checkboxes = {}
    for key, label in options:
        cb = QCheckBox(label)
        cb.setChecked(current_values.get(key, True))
        cb.setStyleSheet(checkbox_style)
        layout.addWidget(cb)
        checkboxes[key] = cb

    layout.addStretch()

    result = {}

    def handle_save():
        for key, cb in checkboxes.items():
            result[key] = cb.isChecked()
        dlg.accept()

    save_btn = QPushButton("Save")
    save_btn.setStyleSheet(f"""
        QPushButton {{
            color: {_TEXT}; background-color: {_ACCENT};
            border: none; border-radius: 4px; padding: 6px 16px;
        }}
        QPushButton:hover {{ background-color: #6f9fe0; }}
    """)
    save_btn.clicked.connect(handle_save)
    layout.addWidget(save_btn)

    cancel_btn = QPushButton("Cancel")
    cancel_btn.setStyleSheet(f"""
        QPushButton {{
            color: {_TEXT}; background-color: {_BG_ITEM};
            border: 1px solid {_BORDER}; border-radius: 4px; padding: 6px 16px;
        }}
        QPushButton:hover {{ background-color: {_BORDER}; }}
    """)
    cancel_btn.clicked.connect(dlg.reject)
    layout.addWidget(cancel_btn)

    if dlg.exec():
        return result
    return None