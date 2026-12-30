"""
modules/factorio/module.py

Plugin wrapper connecting the Factorio screen to the launcher shell.
"""

from core.paths import get_app_root

from core.plugin_base import GameModule
from modules.factorio.ui import FactorioWidget

CONFIG_DIR = get_app_root() / "modules" / "factorio" / "config"
ASSETS_DIR = get_app_root() / "modules" / "factorio" / "assets"


class Module(GameModule):
    id = "factorio"
    display_name = "Factorio"
    description = "Map settings roller, exchange string in and out"

    background_color = "#12140f"   # keep in sync with BG in ui.py
    accent_color = "#a8e03a"       # keep in sync with LIME in ui.py
    icon = "⚙️"

    default_size = (640, 720)
    min_size = (640, 720)

    def get_widget(self, parent=None):
        return FactorioWidget(config_dir=CONFIG_DIR, assets_dir=ASSETS_DIR, parent=parent)
