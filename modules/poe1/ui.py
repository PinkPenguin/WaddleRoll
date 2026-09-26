"""
modules/poe1/ui.py

PoE1 module screen. Same core mechanic as PoE2 -- a skill roll using the
shared SlotMachine spin reveal, plus an optional (off by default)
ascendancy class roll, independent of the skill roll -- same shape as
PoE2's, full parity. Skills can also be flagged is_ascendancy_skill
(granted by an ascendancy tree), same as is_vaal_skill/is_item_skill,
filterable and colored the same way -- that's a separate thing from the
ascendancy *class* roll below.

Distinct palette/font from every other module: ash + iron -- near-black
background, muted steel-silver accent, warm bone-white text. Kept
deliberately desaturated/monochrome rather than picking yet another
saturated hue, so the blue (item) / red (vaal) / gold (ascendancy)
skill-type colors read clearly against it instead of blending in.
Trebuchet MS -- not used by any other module (others are
Cambria/Georgia/Segoe UI/Courier New).
"""

from pathlib import Path
from urllib.parse import quote_plus

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QFrame,
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

from modules.poe1.roller import (
    load_skills, save_skills, load_classes, save_classes,
    load_settings, save_settings, roll_skill, roll_ascendancy,
    eligible_skill_pool,
)
from ui.last_roll import load_last_roll, save_last_roll
from ui.roll_history import append_roll_history, load_roll_history, open_roll_history_dialog
from ui.manage_menu import open_manage_menu
from modules.poe1.editor import open_skills_editor, open_classes_editor
from ui.slot_machine import SlotMachine
from ui.fade_label import FadeLabel
from ui.version_badge import VersionBadge
from ui.config_folder import open_config_folder
from ui.background_widget import BackgroundWidget
from ui.assets import find_module_background
from ui.colors import hex_to_rgba

# ── Palette: ash + iron (deliberately desaturated) ────────────────────
BG          = "#0b0b0c"
BG_PANEL    = "#18181b"
ACCENT      = "#9a9d9f"   # muted steel-silver -- borders, buttons, kicker
ACCENT_DIM  = "#55575a"
TEXT        = "#dedcd4"   # warm bone-white
WARN        = "#d9954e"

WIKI_SEARCH_URL = "https://www.poewiki.net/index.php?title=Special:Search&search=%s"

# Skill-type colors -- same semantic mapping as PoE2. Vaal reuses PoE2's
# exact red (per the plan already noted in PoE2's own code).
ITEM_SKILL_COLOR       = "#7fb8d9"  # light blue
VAAL_SKILL_COLOR       = "#e0483c"  # red -- same value as PoE2's
ASCENDANCY_SKILL_COLOR = "#e8c34a"  # gold -- same value as PoE2's

FONT_FAMILY = "Trebuchet MS"


def _divider() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(f"background-color: {ACCENT_DIM}; max-height: 1px; border: none;")
    return line


def _tool_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {ACCENT}; background-color: {BG};
            border: 1px solid {ACCENT}; padding: 6px 12px;
            font-family: '{FONT_FAMILY}'; font-size: 11px;
        }}
        QPushButton:hover {{ background-color: {ACCENT_DIM}; color: {TEXT}; }}
    """)
    return btn


def _action_button(text: str, color: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {color}; background-color: {BG};
            border: 2px solid {color}; border-radius: 3px; padding: 8px 24px;
            font-family: '{FONT_FAMILY}'; font-size: 13px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {ACCENT_DIM}; color: {TEXT}; }}
    """)
    return btn


def _quiet_link_button(text: str) -> QPushButton:
    """Small translucent backing (no border) -- reads fine on a flat
    background but disappears against busy art if left fully
    transparent."""
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {ACCENT_DIM}; background-color: {hex_to_rgba(BG, 170)};
            border: none; border-radius: 4px; padding: 4px 8px;
            font-family: '{FONT_FAMILY}'; font-size: 11px;
        }}
        QPushButton:hover {{ color: {ACCENT}; text-decoration: underline; }}
    """)
    return btn


class PoE1Widget(QWidget):
    def __init__(self, config_dir: Path, assets_dir: Path = None, parent=None):
        super().__init__(parent)
        self.config_dir = Path(config_dir)
        self.setObjectName("poe1_root")
        self.setStyleSheet(f"QWidget#poe1_root {{ background-color: {BG}; }}")

        # No-op until modules/poe1/assets/background.png (or .jpg) actually
        # exists -- BackgroundWidget paints nothing at all if given None,
        # so this is always safe to construct regardless of whether real
        # art has been added yet.
        bg_path = find_module_background(assets_dir)
        self._background = BackgroundWidget(bg_path, parent=self)
        self._background.setGeometry(self.rect())
        self._background.lower()

        self.skills = load_skills(self.config_dir / "skills.yaml")
        self.classes = load_classes(self.config_dir / "classes.yaml")
        self.settings = load_settings(self.config_dir / "settings.yaml")

        self.last_skill_result = None
        self.last_ascendancy_result = None

        self._build_ui()
        self._restore_last_roll()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._background.setGeometry(self.rect())

    def showEvent(self, event):
        # resizeEvent alone isn't reliable here -- Qt's resize() is a
        # no-op (fires NO event at all) if the target size happens to
        # already match the widget's current size, which can leave the
        # background stuck at whatever geometry existed at __init__
        # time (before this widget was ever placed in its real parent
        # layout). showEvent is guaranteed to fire whenever the widget
        # actually becomes visible, with its geometry already finalized
        # by then, so this catches the case resizeEvent can silently miss.
        super().showEvent(event)
        self._background.setGeometry(self.rect())

    # ── UI construction ───────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 24, 30, 24)
        root.setSpacing(14)

        # Kicker + title + short accent rule, centered. Plain local
        # widgets, same approach as PoE2 -- not a shared component, so
        # it's free to be replaced with a logo/banner asset later without
        # touching anything else.
        title_wrap = QWidget()
        title_wrap.setObjectName("poe1_title_wrap")
        title_wrap.setStyleSheet(f"""
            QWidget#poe1_title_wrap {{
                background-color: {hex_to_rgba(BG, 230)};
                border: 1px solid {ACCENT_DIM}; border-radius: 6px;
            }}
        """)
        title_layout = QVBoxLayout(title_wrap)
        title_layout.setContentsMargins(20, 12, 20, 12)
        title_layout.setSpacing(4)

        kicker_lbl = QLabel("PATH OF EXILE")
        kicker_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        kicker_lbl.setStyleSheet(f"color: {ACCENT}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 12px; font-weight: bold; letter-spacing: 3px;")
        title_layout.addWidget(kicker_lbl)

        title_lbl = QLabel("SKILL ROLLER")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet(f"color: {TEXT}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 28px; font-weight: bold; letter-spacing: 1px;")
        title_layout.addWidget(title_lbl)

        title_rule = QFrame()
        title_rule.setFrameShape(QFrame.Shape.HLine)
        title_rule.setFixedWidth(70)
        title_rule.setStyleSheet(f"background-color: {ACCENT}; max-height: 2px; border: none;")
        title_layout.addWidget(title_rule, alignment=Qt.AlignmentFlag.AlignCenter)

        root.addWidget(title_wrap, alignment=Qt.AlignmentFlag.AlignCenter)

        self.version_badge = VersionBadge(self.config_dir, ACCENT_DIM, ACCENT_DIM, BG, FONT_FAMILY)
        root.addWidget(self.version_badge)

        # Tool row
        tools = QHBoxLayout()
        tools.setSpacing(10)
        tools.addStretch(1)
        manage_btn = _tool_button("Manage Config")
        manage_btn.clicked.connect(self._open_manage_config)
        tools.addWidget(manage_btn)
        root.addLayout(tools)

        root.addWidget(_divider())

        # Filter toggles
        filters = QHBoxLayout()
        filters.setSpacing(16)
        self.allow_vaal_cb = QCheckBox("Allow Vaal Skills")
        self.allow_item_cb = QCheckBox("Allow Item Skills")
        self.allow_ascendancy_skill_cb = QCheckBox("Allow Ascendancy Skills")
        self.allow_vaal_cb.setChecked(self.settings.get("allow_vaal_skills", True))
        self.allow_item_cb.setChecked(self.settings.get("allow_item_skills", True))
        self.allow_ascendancy_skill_cb.setChecked(self.settings.get("allow_ascendancy_skills", True))
        for cb in (self.allow_vaal_cb, self.allow_item_cb, self.allow_ascendancy_skill_cb):
            cb.setStyleSheet(f"""
                QCheckBox {{
                    color: {TEXT}; background-color: {hex_to_rgba(BG, 230)};
                    border: 1px solid {ACCENT_DIM}; border-radius: 6px; padding: 2px 8px;
                    font-family: '{FONT_FAMILY}'; font-size: 11px;
                }}
                QCheckBox::indicator {{
                    width: 14px; height: 14px;
                    border: 1px solid {ACCENT}; border-radius: 2px;
                    background: transparent;
                }}
                QCheckBox::indicator:checked {{
                    background-color: {ACCENT}; border: 1px solid {ACCENT};
                }}
            """)
            cb.toggled.connect(self._persist_settings)
            cb.toggled.connect(self._refresh_idle_pool)
            filters.addWidget(cb)
        filters.addStretch(1)
        root.addLayout(filters)

        # Skill slot machine panel
        panel = QFrame()
        panel.setObjectName("poe1_panel")
        panel.setStyleSheet(f"""
            QFrame#poe1_panel {{
                background-color: {BG_PANEL};
                border: 1px solid {ACCENT_DIM};
                border-radius: 6px;
            }}
        """)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 28, 24, 28)
        panel_layout.setSpacing(12)

        skill_label = QLabel("SKILL")
        skill_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        skill_label.setStyleSheet(f"color: {ACCENT}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 10px; letter-spacing: 2px;")
        panel_layout.addWidget(skill_label)

        self.slot_machine = SlotMachine(text_color=TEXT, dim_color=ACCENT_DIM, font_family=FONT_FAMILY, bordered_rows=True)
        self.slot_machine.clicked.connect(self._open_wiki)
        panel_layout.addWidget(self.slot_machine)

        root.addWidget(panel)

        # Ascendancy toggle + result (optional, off by default)
        asc_row = QHBoxLayout()
        asc_row.setSpacing(14)
        self.ascendancy_roll_cb = QCheckBox("Also Roll Ascendancy")
        self.ascendancy_roll_cb.setChecked(self.settings.get("ascendancy_roll_enabled", False))
        self.ascendancy_roll_cb.setStyleSheet(f"""
            QCheckBox {{
                color: {TEXT}; background-color: {hex_to_rgba(BG, 230)};
                border: 1px solid {ACCENT_DIM}; border-radius: 6px; padding: 2px 8px;
                font-family: '{FONT_FAMILY}'; font-size: 11px;
            }}
            QCheckBox::indicator {{
                width: 14px; height: 14px;
                border: 1px solid {ACCENT}; border-radius: 2px;
                background: transparent;
            }}
            QCheckBox::indicator:checked {{
                background-color: {ACCENT}; border: 1px solid {ACCENT};
            }}
        """)
        self.ascendancy_roll_cb.toggled.connect(self._persist_settings)
        self.ascendancy_roll_cb.toggled.connect(self._update_ascendancy_visibility)
        asc_row.addWidget(self.ascendancy_roll_cb)

        asc_row.addStretch(1)
        root.addLayout(asc_row)

        # Class appears instantly; ascendancy fades in after it, same
        # "primary result settles first, secondary refinement follows"
        # pattern as WoW's class->spec reveal. Two widgets side by side
        # rather than one combined label -- FadeLabel only owns its own
        # fade, so the part that should appear instantly (class) has to
        # be a separate widget from the part that should fade (ascendancy).
        asc_result_row = QHBoxLayout()
        asc_result_row.setSpacing(6)
        asc_result_row.addStretch(1)

        self.ascendancy_class_lbl = QLabel("")
        self.ascendancy_class_lbl.setStyleSheet(f"color: {TEXT}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 15px;")
        asc_result_row.addWidget(self.ascendancy_class_lbl)

        self.ascendancy_lbl = FadeLabel(fade_delay_ms=400, fade_duration_ms=500)
        self.ascendancy_lbl.setStyleSheet(f"color: {ACCENT}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 15px;")
        asc_result_row.addWidget(self.ascendancy_lbl)

        asc_result_row.addStretch(1)
        root.addLayout(asc_result_row)

        self.warning_lbl = QLabel("")
        self.warning_lbl.setWordWrap(True)
        self.warning_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.warning_lbl.setStyleSheet(f"color: {WARN}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 11px;")
        root.addWidget(self.warning_lbl)

        root.addStretch(1)

        # Lock row
        locks = QHBoxLayout()
        locks.setSpacing(16)
        lock_label = QLabel("LOCK:")
        lock_label.setStyleSheet(f"""
            color: {ACCENT_DIM}; background-color: {hex_to_rgba(BG, 230)};
            border: 1px solid {ACCENT_DIM}; border-radius: 6px; padding: 2px 8px;
            font-family: '{FONT_FAMILY}'; font-size: 11px;
        """)
        locks.addWidget(lock_label)
        self.lock_skill = QCheckBox("Skill")
        self.lock_class = QCheckBox("Class")
        self.lock_ascendancy = QCheckBox("Ascendancy")
        for cb in (self.lock_skill, self.lock_class, self.lock_ascendancy):
            cb.setStyleSheet(f"""
                QCheckBox {{
                    color: {ACCENT_DIM}; background-color: {hex_to_rgba(BG, 230)};
                    border: 1px solid {ACCENT_DIM}; border-radius: 6px; padding: 2px 8px;
                    font-family: '{FONT_FAMILY}'; font-size: 11px;
                }}
                QCheckBox::indicator {{
                    width: 14px; height: 14px;
                    border: 1px solid {ACCENT}; border-radius: 2px;
                    background: transparent;
                }}
                QCheckBox::indicator:checked {{
                    background-color: {ACCENT}; border: 1px solid {ACCENT};
                }}
            """)
            locks.addWidget(cb)
        locks.addStretch(1)
        root.addLayout(locks)

        self._update_ascendancy_visibility()
        self._refresh_idle_pool()

        # Footer
        footer = QHBoxLayout()
        footer.setSpacing(14)
        history_btn = _quiet_link_button("View History")
        history_btn.clicked.connect(self._view_history)
        footer.addWidget(history_btn)
        footer.addStretch(1)
        clear_btn = _action_button("Clear", ACCENT_DIM)
        clear_btn.clicked.connect(self._clear)
        footer.addWidget(clear_btn)
        roll_btn = _action_button("ROLL", ACCENT)
        roll_btn.clicked.connect(self._do_roll)
        footer.addWidget(roll_btn)
        root.addLayout(footer)

    def _update_ascendancy_visibility(self):
        """Uses setEnabled rather than setVisible -- setVisible(False) called
        before the widget's top-level window has ever been shown doesn't
        reliably survive a later show() call (a real Qt quirk, same one
        PoE2 works around the same way), whereas setEnabled is unaffected
        by that timing issue."""
        enabled = self.ascendancy_roll_cb.isChecked()
        self.ascendancy_class_lbl.setEnabled(enabled)
        self.ascendancy_lbl.setEnabled(enabled)
        self.lock_class.setEnabled(enabled)
        self.lock_ascendancy.setEnabled(enabled)

    # ── Skill color ──────────────────────────────────────────────────

    def _skill_color(self, skill: dict) -> str | None:
        """Display-only color for a skill dict. Priority when multiple
        flags are set: ascendancy > vaal > item, matching PoE2 -- vaal
        and item are exclusive in practice, so this mostly only matters
        for an ascendancy skill that also happens to be vaal/item."""
        if skill.get("is_ascendancy_skill", False):
            return ASCENDANCY_SKILL_COLOR
        if skill.get("is_vaal_skill", False):
            return VAAL_SKILL_COLOR
        if skill.get("is_item_skill", False):
            return ITEM_SKILL_COLOR
        return None

    def _skill_color_by_name(self, name: str) -> str | None:
        for s in self.skills:
            if s.get("name") == name:
                return self._skill_color(s)
        return None

    def _refresh_idle_pool(self, *_args):
        pool = eligible_skill_pool(
            self.skills,
            allow_vaal_skills=self.allow_vaal_cb.isChecked(),
            allow_item_skills=self.allow_item_cb.isChecked(),
            allow_ascendancy_skills=self.allow_ascendancy_skill_cb.isChecked(),
        )
        entries = [(s["name"], self._skill_color(s)) for s in pool]
        self._idle_pool_entries = entries
        if self.last_skill_result is None or self.slot_machine._mode == "idle":
            self.slot_machine.start_idle(entries)

    # ── Actions ──────────────────────────────────────────────────────

    def _restore_last_roll(self):
        """Called once after the UI is built. Shows whatever was saved as
        a static result (not an animated spin -- this is a restore, not a
        new roll) if the setting's on and something's actually there."""
        if not self.settings.get("remember_last_roll", True):
            return
        saved = load_last_roll(self.config_dir / "last_roll.yaml")
        if not saved:
            return

        skill_result = saved.get("skill_result")
        if skill_result and skill_result.get("skill"):
            self.last_skill_result = skill_result
            self.warning_lbl.setText(skill_result.get("warning") or "")
            color = self._skill_color_by_name(skill_result["skill"])
            self.slot_machine.set_static(skill_result["skill"], color)

        asc_result = saved.get("ascendancy_result")
        if asc_result and "error" not in asc_result:
            self.last_ascendancy_result = asc_result
            self.ascendancy_class_lbl.setText(asc_result["class"])
            if asc_result.get("ascendancy"):
                self.ascendancy_lbl.set_static(f"→ {asc_result['ascendancy']}")
            else:
                self.ascendancy_lbl.set_static("")

    def _save_last_roll(self):
        if not self.settings.get("remember_last_roll", True):
            return
        data = {
            "skill_result": self.last_skill_result,
            "ascendancy_result": self.last_ascendancy_result,
        }
        save_last_roll(self.config_dir / "last_roll.yaml", data)

    def _record_roll_history(self):
        """Records if EITHER the independent skill or ascendancy roll
        produced a genuine result -- these two rolls don't depend on
        each other, so a roll where one succeeded and the other didn't
        (or wasn't even enabled) is still worth keeping, not just the
        case where both came back with something."""
        skill_ok = bool(self.last_skill_result and self.last_skill_result.get("skill"))
        asc_ok = bool(
            self.last_ascendancy_result
            and "error" not in self.last_ascendancy_result
            and self.last_ascendancy_result.get("class")
        )
        if not skill_ok and not asc_ok:
            return
        entry = {
            "skill_result": self.last_skill_result,
            "ascendancy_result": self.last_ascendancy_result,
        }
        append_roll_history(self.config_dir / "roll_history.yaml", entry)

    def _view_history(self):
        history = load_roll_history(self.config_dir / "roll_history.yaml")

        def format_entry(entry: dict) -> str:
            skill_result = entry.get("skill_result") or {}
            skill_name = skill_result.get("skill") or "(no skill)"
            asc_result = entry.get("ascendancy_result") or {}
            asc_text = ""
            if asc_result and "error" not in asc_result and asc_result.get("class"):
                asc_text = f" | {asc_result['class']}"
                if asc_result.get("ascendancy"):
                    asc_text += f" → {asc_result['ascendancy']}"
            return f"{skill_name}{asc_text}"

        def restore_entry(entry: dict):
            """Mirrors _restore_last_roll's own logic exactly, since
            restoring an arbitrary history entry is the same operation
            as restoring the single most recent one -- just with an
            explicit "—" fallback for the skill slot, since a history
            restore can be replacing an existing displayed result
            (unlike the launch-time restore, which starts from a fresh,
            still-idling slot with nothing to clear away)."""
            self.last_skill_result = None
            self.last_ascendancy_result = None
            self.warning_lbl.setText("")
            self.ascendancy_class_lbl.setText("")
            self.ascendancy_lbl.set_static("")

            skill_result = entry.get("skill_result")
            if skill_result and skill_result.get("skill"):
                self.last_skill_result = skill_result
                self.warning_lbl.setText(skill_result.get("warning") or "")
                color = self._skill_color_by_name(skill_result["skill"])
                self.slot_machine.set_static(skill_result["skill"], color)
            else:
                self.slot_machine.set_static("—")

            asc_result = entry.get("ascendancy_result")
            if asc_result and "error" not in asc_result:
                self.last_ascendancy_result = asc_result
                self.ascendancy_class_lbl.setText(asc_result["class"])
                if asc_result.get("ascendancy"):
                    self.ascendancy_lbl.set_static(f"→ {asc_result['ascendancy']}")

            self._save_last_roll()

        open_roll_history_dialog(self, "Roll History", history, format_entry, on_restore=restore_entry)

    def _do_roll(self):
        locked_skill = self.last_skill_result.get("skill") if (self.lock_skill.isChecked() and self.last_skill_result) else None

        skill_result = roll_skill(
            self.skills,
            allow_vaal_skills=self.allow_vaal_cb.isChecked(),
            allow_item_skills=self.allow_item_cb.isChecked(),
            allow_ascendancy_skills=self.allow_ascendancy_skill_cb.isChecked(),
            locked_skill=locked_skill,
        )
        self.last_skill_result = skill_result

        if skill_result["skill"] is None:
            self.warning_lbl.setText(skill_result.get("warning") or "")
            self.slot_machine.set_static("—")
        else:
            self.warning_lbl.setText("")
            if locked_skill:
                color = self._skill_color_by_name(skill_result["skill"])
                self.slot_machine.set_static(skill_result["skill"], color)
            else:
                pool = eligible_skill_pool(
                    self.skills,
                    allow_vaal_skills=self.allow_vaal_cb.isChecked(),
                    allow_item_skills=self.allow_item_cb.isChecked(),
                    allow_ascendancy_skills=self.allow_ascendancy_skill_cb.isChecked(),
                )
                entries = [(s["name"], self._skill_color(s)) for s in pool]
                self.slot_machine.spin(entries, skill_result["skill"])

        if self.ascendancy_roll_cb.isChecked():
            locked_class = self.last_ascendancy_result.get("class") if (self.lock_class.isChecked() and self.last_ascendancy_result) else None
            locked_asc = self.last_ascendancy_result.get("ascendancy") if (self.lock_ascendancy.isChecked() and self.last_ascendancy_result) else None
            asc_result = roll_ascendancy(self.classes, locked_class=locked_class, locked_ascendancy=locked_asc)
            self.last_ascendancy_result = asc_result
            if "error" in asc_result:
                self.ascendancy_class_lbl.setText(asc_result["error"])
                self.ascendancy_lbl.set_static("")
            else:
                # Class appears immediately -- ascendancy fades in after
                # it, same "primary settles first, secondary refinement
                # follows" pattern as WoW's class->spec reveal. Static
                # (no fade) specifically when ascendancy itself was
                # locked -- there's no "just landed" moment to fade in
                # from then, same convention every other locked/
                # restored result in this project follows.
                self.ascendancy_class_lbl.setText(asc_result["class"])
                if asc_result.get("ascendancy"):
                    if locked_asc:
                        self.ascendancy_lbl.set_static(f"→ {asc_result['ascendancy']}")
                    else:
                        self.ascendancy_lbl.fade_in_with_text(f"→ {asc_result['ascendancy']}")
                else:
                    self.ascendancy_lbl.set_static("")
                if asc_result.get("warning"):
                    self.warning_lbl.setText(asc_result["warning"])

        self._save_last_roll()
        self._record_roll_history()

    def _clear(self):
        self.last_skill_result = None
        self.last_ascendancy_result = None
        self.lock_skill.setChecked(False)
        self.lock_class.setChecked(False)
        self.lock_ascendancy.setChecked(False)
        self.ascendancy_class_lbl.setText("")
        self.ascendancy_lbl.set_static("")
        self.warning_lbl.setText("")
        self.slot_machine.start_idle(self._idle_pool_entries)
        save_last_roll(self.config_dir / "last_roll.yaml", None)

    def _manage_skills(self):
        result = open_skills_editor(self, self.skills)
        if result is not None:
            self.skills = result
            save_skills(self.config_dir / "skills.yaml", self.skills)
            self._refresh_idle_pool()

    def _manage_classes(self):
        result = open_classes_editor(self, self.classes)
        if result is not None:
            self.classes = result
            save_classes(self.config_dir / "classes.yaml", self.classes)

    def _open_manage_config(self):
        """One entry point replacing the old three separate buttons --
        same consolidation WoW/Dota/FO4/Last Epoch's own tool rows
        already got. The existing _manage_skills/_manage_classes/
        _open_config_folder methods are unchanged; this just presents
        them differently."""
        open_manage_menu(self, "Manage Config", [
            ("Skills...", self._manage_skills),
            ("Classes...", self._manage_classes),
            ("Open Config Folder", self._open_config_folder),
        ])

    def _persist_settings(self, *_args):
        self.settings = {
            "allow_vaal_skills": self.allow_vaal_cb.isChecked(),
            "allow_item_skills": self.allow_item_cb.isChecked(),
            "allow_ascendancy_skills": self.allow_ascendancy_skill_cb.isChecked(),
            "ascendancy_roll_enabled": self.ascendancy_roll_cb.isChecked(),
            "remember_last_roll": self.settings.get("remember_last_roll", True),
        }
        save_settings(self.config_dir / "settings.yaml", self.settings)

    def _open_wiki(self, skill_name: str):
        url = WIKI_SEARCH_URL.replace("%s", quote_plus(skill_name))
        QDesktopServices.openUrl(QUrl(url))

    def _open_config_folder(self):
        open_config_folder(self.config_dir)