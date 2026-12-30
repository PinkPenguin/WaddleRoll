"""
ui/main_window.py

The shell's main window. Owns a QStackedWidget with:
  index 0 -> the game picker
  index 1+ -> one page per discovered game module

Back navigation just flips the stack back to index 0. This file has zero
game-specific knowledge -- everything about a game lives in its own module.
"""

from PySide6.QtWidgets import (
    QMainWindow, QStackedWidget, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QFileDialog, QMessageBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from core.discovery import discover_modules
from core.launcher_settings import (
    load_hidden_module_ids, save_hidden_module_ids,
    load_module_visual_settings, save_module_background_ignored,
)
from core.paths import get_app_root
from ui.assets import find_background_art, set_custom_background
from ui.background_widget import BackgroundWidget
from ui.game_picker import GamePicker, compute_picker_size
from ui.module_visibility import open_module_visibility_dialog

BG = "#F280A1"
# Floor the window can't shrink below, regardless of module count --
# a separate concern from the picker's IDEAL size (that's computed
# per-count by compute_picker_size), this just keeps it from being
# resized down to something unusably small.
PICKER_MIN_SIZE = (420, 720)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("WaddleRoll, A build randomizer")
        self.setMinimumSize(*PICKER_MIN_SIZE)
        self.setStyleSheet(f"background-color: {BG};")

        self.modules = {m.id: m for m in discover_modules()}
        self._module_pages = {}  # id -> QWidget, built lazily on first visit
        self.hidden_module_ids = load_hidden_module_ids()

        self.resize(*self._picker_size())

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.picker = self._build_picker()
        self.stack.addWidget(self.picker)  # index 0

    def _visible_modules(self) -> list:
        return [m for m in self.modules.values() if m.id not in self.hidden_module_ids]

    def _build_picker(self) -> GamePicker:
        picker = GamePicker(self._visible_modules())
        picker.game_selected.connect(self._open_module)
        picker.manage_visibility_requested.connect(self._manage_visibility)
        return picker

    def _manage_visibility(self):
        result = open_module_visibility_dialog(self, list(self.modules.values()), self.hidden_module_ids)
        if result is None:
            return
        self.hidden_module_ids = result
        save_hidden_module_ids(self.hidden_module_ids)

        old_picker = self.picker
        self.picker = self._build_picker()
        self.stack.removeWidget(old_picker)
        self.stack.insertWidget(0, self.picker)
        old_picker.deleteLater()
        self.stack.setCurrentWidget(self.picker)
        self.resize(*self._picker_size())

    def _open_module(self, module_id: str):
        module = self.modules[module_id]

        if module_id not in self._module_pages:
            page = self._wrap_with_back_button(module_id, module.get_widget(), module.background_color)
            self._module_pages[module_id] = page
            self.stack.addWidget(page)

        self.setMinimumSize(*module.min_size)
        self.resize(*module.default_size)
        self.stack.setCurrentWidget(self._module_pages[module_id])

    def _show_picker(self):
        self.setMinimumSize(*PICKER_MIN_SIZE)
        self.resize(*self._picker_size())
        self.stack.setCurrentWidget(self.picker)

    def _picker_size(self) -> tuple:
        return compute_picker_size(len(self._visible_modules()))

    def _wrap_with_back_button(self, module_id: str, module_widget: QWidget,
                               background_color: str) -> QWidget:
        wrapper = QWidget()
        wrapper.setStyleSheet(f"background-color: {background_color};")
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        bar = QHBoxLayout()
        bar.setContentsMargins(12, 8, 12, 0)
        back_btn = QPushButton("← Back to games")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(
            "QPushButton { color: #8888a0; background: transparent; border: none; font-size: 11px; }"
            "QPushButton:hover { color: #e4e4f0; }"
        )
        back_btn.clicked.connect(self._show_picker)
        bar.addWidget(back_btn)
        bar.addStretch(1)
        for button in self._background_buttons(module_id, module_widget, back_btn.styleSheet()):
            bar.addWidget(button)
        layout.addLayout(bar)

        layout.addWidget(module_widget, stretch=1)
        return wrapper

    def _background_buttons(self, module_id: str, module_widget: QWidget,
                            style: str) -> list[QPushButton]:
        """"Load background..." and "Background: On/Off" for a module that
        draws background art. Both apply straight away, nothing is
        reloaded. The switch is hidden until there is art to switch."""
        background = module_widget.findChild(BackgroundWidget)
        if background is None:
            return []
        assets_dir = get_app_root() / "modules" / module_id / "assets"

        load, switch = QPushButton("Load background..."), QPushButton()
        for button in (load, switch):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(style)

        def refresh():
            art = find_background_art(assets_dir)
            ignored = load_module_visual_settings(module_id)["ignore_background"]
            switch.setText("Background: Off" if ignored else "Background: On")
            switch.setHidden(art is None)
            background.set_image(None if ignored else art)

        def toggle():
            ignored = load_module_visual_settings(module_id)["ignore_background"]
            save_module_background_ignored(module_id, not ignored)
            refresh()

        def pick():
            path, _ = QFileDialog.getOpenFileName(
                self, "Load background", "", "Images (*.png *.jpg *.jpeg)")
            if not path:
                return
            if QImage(path).isNull():
                QMessageBox.warning(self, "Load background", "That file couldn't be read as an image.")
                return
            set_custom_background(assets_dir, path)
            save_module_background_ignored(module_id, False)
            refresh()

        load.clicked.connect(pick)
        switch.clicked.connect(toggle)
        refresh()
        return [load, switch]
