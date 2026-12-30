"""
modules/factorio/editor.py

Which settings the roller may touch. A flat on/off list, so it uses the
shared ToggleGridDialog; ranges are edited by hand in rolls.yaml.
"""

from ui.toggle_grid import ToggleGridDialog


def open_rolls_grid(parent, rolls: list[dict]):
    dlg = ToggleGridDialog("Factorio Settings", rolls, columns=4, parent=parent)
    if dlg.exec():
        return dlg.get_result()
    return None
