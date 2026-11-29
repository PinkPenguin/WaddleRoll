"""
modules/diablo2/module.py

Plugin wrapper connecting the Diablo II screen to the launcher shell.
"""

from core.paths import get_app_root

from core.plugin_base import GameModule
from modules.diablo2.ui import Diablo2Widget

CONFIG_DIR = get_app_root() / "modules" / "diablo2" / "config"
ASSETS_DIR = get_app_root() / "modules" / "diablo2" / "assets"


class Module(GameModule):
    id = "diablo2"
    display_name = "Diablo II"
    description = "Class + skill roller, multiple rulesets"

    background_color = "#1a0c12"   # keep in sync with BG in ui.py
    accent_color = "#e0284f"       # keep in sync with RUBY in ui.py
    icon = "👹"

    # Measured via sizeHint(): 373 x 550 including the shell's back-button
    # bar, plus ~60px headroom for a wrapped warning/error line (the longest
    # is the "no rulesets found" hint) and for Constantia's real metrics --
    # measured under Qt's offscreen platform with a fallback serif (Constantia
    # isn't installed there), so treat the exact height as approximate until
    # checked on Windows.
    default_size = (560, 610)
    min_size = (560, 610)

    def get_widget(self, parent=None):
        return Diablo2Widget(config_dir=CONFIG_DIR, assets_dir=ASSETS_DIR, parent=parent)