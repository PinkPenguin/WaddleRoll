"""
modules/diablo2/ui.py

Diablo II module screen. Rolls 1 class, then 1 skill from that class's
own list, out of whichever ruleset (D2/LoD, D2R, Project Diablo 2, Path
of Diablo, ...) is selected in the dropdown. Class can be locked across
re-rolls; skill can't (see roller.py -- it'd pin the class too, leaving
nothing to reroll).

VISUAL DESIGN NOTE (same real design-process pass the other modules got,
checked against CONVENTIONS.md's "pick something that doesn't match any
existing module" rule with actual numbers, not by eye):
- Accent is a bright RUBY, Diablo's health-orb red. The obvious first
  pick, a molten "ember" orange, measured only 13.9 (CIE76 delta-E) from
  Pokemon's accent and 19.5 from Grim Dawn's RUST_TEXT -- too close, so
  it was dropped. Ruby sits at 29+ from every existing accent.
- Two colors in tension, same device as Grim Dawn/Hero Siege: hot RUBY
  against a cold slate ASH (stone and steel) -- no gold at all, since
  WoW, PoE2 and Hero Siege already occupy that hue.
- Contrast checked: plain RUBY as small text measured 4.2:1 (the same
  trap Grim Dawn's RUST fell into), so text uses RUBY_TEXT; the ROLL
  button's fill is RUBY_DEEP so its label clears 4.5:1. RUBY itself is
  only ever a border/fill. ASH_DIM (the reel's idle prev/next labels)
  is intentionally low-contrast -- de-emphasis is its whole job.
- Background is an oxblood-black. Near-blacks are all close to each
  other no matter what (nearest existing: PoE2, delta-E ~5); the
  module's identity comes from accent, panel, and font instead.
- Custom-painted StonePlate panel: a double frame with chamfered
  (cut) corners -- an octagonal silhouette, structurally different from
  WoW's corner accents, Hero Siege's torn edge, and Grim Dawn's rivets.
- Constantia, unused elsewhere in the project. Same font-availability
  caveat as every other module's font: can't verify from here that it's
  installed (it ships with Windows Vista+ and Office).

Reveal mechanic: the class reveal gets the screen to itself. The skill
group (its caption AND its reel) is invisible until the class lands --
focus on one result, then the next -- and then fades in and spins for
noticeably LONGER than the class did (about 3.4s against the class's
2.25s), so the skill feels like the second, slower act rather than an
afterthought. Same hide-then-fade-in idea as WoW's professions. A hidden
group still keeps its space (retain-size-when-hidden), so nothing in the
plate jumps when it appears. A locked class is already revealed, so the
skill group appears and spins right away. Restoring a saved roll shows
both at once, statically: nothing is being decided, so nothing animates.
"""

from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QGraphicsOpacityEffect, QSizePolicy,
)
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QPen, QColor, QPainterPath

from modules.diablo2.roller import (
    discover_rulesets, load_ruleset, save_ruleset,
    load_settings, save_settings, roll,
)
from modules.diablo2.editor import open_classes_editor
from ui.slot_machine import SlotMachine
from ui.version_badge import VersionBadge
from ui.config_folder import open_config_folder
from ui.last_roll import load_last_roll, save_last_roll
from ui.roll_history import append_roll_history, load_roll_history, open_roll_history_dialog
from ui.manage_menu import open_manage_menu
from ui.background_widget import BackgroundWidget
from ui.assets import find_module_background
from ui.colors import hex_to_rgba

# ── Palette: hot ruby against cold ash ───────────────────────────────────
BG         = "#1a0c12"   # oxblood-black
BG_PANEL   = "#241118"
RUBY       = "#e0284f"   # Diablo's health-orb red -- borders/fills only, never small text
RUBY_TEXT  = "#f2587a"   # same hue, brightened for text (5.5:1 on BG_PANEL)
RUBY_DEEP  = "#b01e3c"   # ROLL button fill (BTN_TEXT on it: 5.7:1)
RUBY_DIM   = "#6b1426"   # panel outer frame, subtle borders
ASH        = "#9aa3b2"   # cold slate -- secondary text, 7:1
ASH_DIM    = "#4b5261"   # inner frame line; reel idle labels (intentionally low-contrast)
TEXT       = "#e4dfd6"
BTN_TEXT   = "#f0ebe0"
WARN       = "#e5a63a"

FONT_FAMILY = "Constantia"

CLASS_DURATION_MS = 1200   # + the default fizzle tail = ~2.25s total

# The skill is the second act, so it runs longer than the class did.
# Numbers come from SlotMachine._build_schedule, not guesswork: 2800ms plus
# a short 2-tick wind-down is ~3.4s total (about 1.5x the class's 2.25s).
# base_interval=90 is the same raised floor speed WoW's race reel needed,
# so every tick of a cascaded spin reads as movement from the start
# instead of looking frozen and then catching up at the end.
SKILL_DURATION_MS = 2800
SKILL_FIZZLE_TICKS = 2
SKILL_FIZZLE_MAX_INTERVAL_MS = 320
SKILL_BASE_INTERVAL_MS = 90
SKILL_FADE_MS = 600        # the skill group fading in as the class lands


class StonePlate(QWidget):
    """A double frame with chamfered corners -- an outer RUBY_DIM line and
    a thinner ASH_DIM line inset inside it, evoking a cut stone/iron
    plate. Real QPainter work, not another rounded QFrame."""

    OUTER_INSET, OUTER_CUT = 1, 16
    INNER_INSET, INNER_CUT = 8, 11

    def __init__(self, parent=None):
        super().__init__(parent)
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(34, 30, 34, 28)
        self.content.setSpacing(16)

    def _chamfered(self, inset: int, cut: int) -> QPainterPath:
        x0, y0 = inset, inset
        x1, y1 = self.width() - inset, self.height() - inset
        path = QPainterPath()
        path.moveTo(x0 + cut, y0)
        path.lineTo(x1 - cut, y0)
        path.lineTo(x1, y0 + cut)
        path.lineTo(x1, y1 - cut)
        path.lineTo(x1 - cut, y1)
        path.lineTo(x0 + cut, y1)
        path.lineTo(x0, y1 - cut)
        path.lineTo(x0, y0 + cut)
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        fill = QColor(BG_PANEL)
        fill.setAlpha(230)  # custom-painted, not QSS, so translucency is set here
        painter.setPen(QPen(QColor(RUBY_DIM), 2))
        painter.setBrush(fill)
        painter.drawPath(self._chamfered(self.OUTER_INSET, self.OUTER_CUT))

        painter.setPen(QPen(QColor(ASH_DIM), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self._chamfered(self.INNER_INSET, self.INNER_CUT))


def _tool_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {ASH}; background-color: transparent;
            border: none; padding: 6px 10px;
            font-family: '{FONT_FAMILY}'; font-size: 12px;
        }}
        QPushButton:hover {{ color: {RUBY_TEXT}; text-decoration: underline; }}
    """)
    return btn


def _flat_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {ASH}; background-color: transparent;
            border: none; padding: 4px 6px;
            font-family: '{FONT_FAMILY}'; font-size: 12px;
        }}
        QPushButton:hover {{ color: {RUBY_TEXT}; text-decoration: underline; }}
    """)
    return btn


def _quiet_link_button(text: str) -> QPushButton:
    """Small translucent backing (no border) rather than fully
    transparent -- reads fine on a flat background but disappears
    against busy art, same issue every other exposed label needed the
    chip treatment for."""
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {ASH}; background-color: {hex_to_rgba(BG, 170)};
            border: none; border-radius: 2px; padding: 4px 8px;
            font-family: '{FONT_FAMILY}'; font-size: 12px;
        }}
        QPushButton:hover {{ color: {RUBY_TEXT}; text-decoration: underline; }}
    """)
    return btn


def _primary_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"""
        QPushButton {{
            color: {BTN_TEXT}; background-color: {RUBY_DEEP};
            border: 1px solid {RUBY_DIM}; padding: 9px 28px;
            font-family: '{FONT_FAMILY}'; font-size: 14px; font-weight: bold;
            letter-spacing: 1px;
        }}
        QPushButton:hover {{ background-color: #c4223f; border: 1px solid {RUBY}; }}
    """)
    return btn


class Diablo2Widget(QWidget):
    def __init__(self, config_dir: Path, assets_dir: Path = None, parent=None):
        super().__init__(parent)
        self.config_dir = Path(config_dir)
        self.rulesets_dir = self.config_dir / "rulesets"
        self.setObjectName("diablo2_root")
        self.setStyleSheet(f"QWidget#diablo2_root {{ background-color: {BG}; }}")

        bg_path = find_module_background(assets_dir)
        self._background = BackgroundWidget(bg_path, parent=self)
        self._background.setGeometry(self.rect())
        self._background.lower()

        self.settings = load_settings(self.config_dir / "settings.yaml")
        self.rulesets = discover_rulesets(self.rulesets_dir)
        self.current_ruleset = self._pick_initial_ruleset()
        self.classes = load_ruleset(self.rulesets_dir, self.current_ruleset) if self.current_ruleset else []
        self.last_result = None
        self._skill_fade = None   # in-flight QPropertyAnimation for the skill group's fade-in

        self._build_ui()
        self._restore_last_roll()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._background.setGeometry(self.rect())

    def showEvent(self, event):
        # resizeEvent alone isn't reliable -- Qt's resize() fires no event
        # at all if the target size already matches the current one, which
        # can leave the background stuck at its __init__-time geometry.
        # showEvent is guaranteed to fire when the widget actually becomes
        # visible, with geometry finalized.
        super().showEvent(event)
        self._background.setGeometry(self.rect())

    # ── UI construction ───────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(16)

        title = QLabel("DIABLO II")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"""
            color: {RUBY_TEXT}; background-color: {hex_to_rgba(BG, 230)};
            border: 1px solid {ASH_DIM}; border-radius: 2px; padding: 4px 18px;
            font-family: '{FONT_FAMILY}'; font-size: 34px; letter-spacing: 3px;
        """)
        root.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)

        self.version_badge = VersionBadge(self.config_dir, ASH, ASH_DIM, BG, FONT_FAMILY)
        root.addWidget(self.version_badge)

        # Tool row: ruleset dropdown on the left, Manage Config on the right
        tools = QHBoxLayout()
        tools.setSpacing(14)

        self.ruleset_combo = QComboBox()
        self.ruleset_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ruleset_combo.setStyleSheet(f"""
            QComboBox {{
                color: {TEXT}; background-color: {hex_to_rgba(BG, 230)};
                border: 1px solid {ASH_DIM}; border-radius: 2px; padding: 4px 10px;
                font-family: '{FONT_FAMILY}'; font-size: 12px; min-width: 150px;
            }}
            QComboBox:hover {{ border: 1px solid {RUBY_DIM}; }}
            QComboBox:disabled {{ color: {ASH_DIM}; }}
            QComboBox QAbstractItemView {{
                background-color: {BG_PANEL}; color: {TEXT};
                selection-background-color: {RUBY_DEEP}; selection-color: {BTN_TEXT};
                border: 1px solid {ASH_DIM}; outline: 0;
            }}
        """)
        self._populate_ruleset_combo()
        self.ruleset_combo.currentTextChanged.connect(self._on_ruleset_changed)
        tools.addWidget(self.ruleset_combo)

        tools.addStretch(1)

        manage_btn = _tool_button("Manage Config")
        manage_btn.clicked.connect(self._open_manage_config)
        tools.addWidget(manage_btn)

        root.addLayout(tools)

        # Output plate: class, then skill
        panel = StonePlate()

        class_group, self.class_slot = self._build_slot_group("Class", show_lock=True)
        panel.content.addWidget(class_group)
        self.class_slot.finished.connect(self._on_class_landed)

        self.skill_group, self.skill_slot = self._build_slot_group("Skill", show_lock=False)
        # Keep the skill group's space reserved while it's hidden, so
        # revealing it doesn't shove the warning line (or anything else in
        # the plate) around.
        policy = self.skill_group.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.skill_group.setSizePolicy(policy)
        self.skill_group.setVisible(False)
        panel.content.addWidget(self.skill_group)

        self.warning_lbl = QLabel("")
        self.warning_lbl.setWordWrap(True)
        self.warning_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.warning_lbl.setStyleSheet(
            f"color: {WARN}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 12px; border: none;"
        )
        panel.content.addWidget(self.warning_lbl)

        panel.content.addStretch(1)
        root.addWidget(panel, stretch=1)

        # Footer
        footer = QHBoxLayout()
        footer.setSpacing(14)

        history_btn = _quiet_link_button("View History")
        history_btn.clicked.connect(self._view_history)
        footer.addWidget(history_btn)

        footer.addStretch(1)

        clear_btn = _flat_button("Clear")
        clear_btn.clicked.connect(self._clear)
        footer.addWidget(clear_btn)

        roll_btn = _primary_button("ROLL")
        roll_btn.clicked.connect(self._do_roll)
        footer.addWidget(roll_btn)

        root.addLayout(footer)

        self._start_idle()

    def _build_slot_group(self, caption_text: str, show_lock: bool):
        """A caption stacked directly above its reel, as one widget so the
        two can be hidden and faded in together. Returns (group, slot)."""
        group = QWidget()
        # The shell wraps every module in an UNSCOPED background-color rule
        # (MainWindow._wrap_with_back_button), which cascades into every
        # plain QWidget below it -- without this, each group paints an
        # opaque dark rectangle over the plate. Scoped to this group's own
        # object name so it can't leak into the children.
        group_name = f"diablo2_group_{caption_text.lower()}"
        group.setObjectName(group_name)
        group.setStyleSheet(f"QWidget#{group_name} {{ background: transparent; }}")
        col = QVBoxLayout(group)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(4)

        caption = QLabel(caption_text)
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caption.setStyleSheet(
            f"color: {ASH}; background: transparent; font-family: '{FONT_FAMILY}'; font-size: 12px;"
        )
        col.addWidget(caption)

        slot = SlotMachine(
            text_color=TEXT, dim_color=ASH_DIM, font_family=FONT_FAMILY,
            compact=True, current_font_size=26, show_lock=show_lock,
        )
        col.addWidget(slot)
        return group, slot

    def _populate_ruleset_combo(self):
        self.ruleset_combo.blockSignals(True)
        self.ruleset_combo.clear()
        if self.rulesets:
            self.ruleset_combo.addItems(self.rulesets)
            self.ruleset_combo.setCurrentText(self.current_ruleset)
            self.ruleset_combo.setEnabled(True)
        else:
            self.ruleset_combo.addItem("(no rulesets found)")
            self.ruleset_combo.setEnabled(False)
        self.ruleset_combo.blockSignals(False)

    # ── Pools ────────────────────────────────────────────────────────

    def _class_names(self) -> list[str]:
        return [c["name"] for c in self.classes if not c.get("excluded", False)]

    def _skill_names_for(self, class_name: str) -> list[str]:
        for c in self.classes:
            if c.get("name") == class_name:
                return [s["name"] for s in c.get("skills", []) if not s.get("excluded", False)]
        return []

    def _all_skill_names(self) -> list[str]:
        names = []
        for c in self.classes:
            if c.get("excluded", False):
                continue
            names.extend(s["name"] for s in c.get("skills", []) if not s.get("excluded", False))
        return names

    def _start_idle(self):
        """At rest only the class reel is on screen, idling; the skill
        group stays hidden until a class has actually been revealed."""
        self._hide_skill_group()
        self.class_slot.start_idle(self._class_names() or ["—"])

    # ── Rulesets ─────────────────────────────────────────────────────

    def _pick_initial_ruleset(self):
        saved = self.settings.get("ruleset")
        if saved in self.rulesets:
            return saved
        return self.rulesets[0] if self.rulesets else None

    def _switch_ruleset(self, name):
        """Loads a ruleset and resets everything tied to the previous
        one -- a class lock or last result from a different ruleset's
        class list isn't meaningful here."""
        self.current_ruleset = name
        self.classes = load_ruleset(self.rulesets_dir, name) if name else []
        self.last_result = None
        self.class_slot.set_locked(False)
        self.warning_lbl.setText("")
        self._start_idle()
        self._persist_settings()

    def _on_ruleset_changed(self, name: str):
        if not self.rulesets or name == self.current_ruleset:
            return
        self._switch_ruleset(name)

    def _refresh_rulesets(self):
        """Re-scans config/rulesets/ so a ruleset file dropped in (or
        hand-edited) while the app is running shows up without a
        restart. If the current ruleset's file is gone, falls back to
        the first one left."""
        self.rulesets = discover_rulesets(self.rulesets_dir)
        if self.current_ruleset in self.rulesets:
            self._populate_ruleset_combo()
            self.classes = load_ruleset(self.rulesets_dir, self.current_ruleset)
            if self.class_slot._mode == "idle":
                self._start_idle()
        else:
            fallback = self.rulesets[0] if self.rulesets else None
            self.current_ruleset = fallback
            self._populate_ruleset_combo()
            self._switch_ruleset(fallback)

    # ── Actions ──────────────────────────────────────────────────────

    def _restore_last_roll(self):
        if not self.settings.get("remember_last_roll", True):
            return
        saved = load_last_roll(self.config_dir / "last_roll.yaml")
        # A saved roll from a different ruleset than the one now showing
        # would put a class on screen that isn't in the active class list.
        if not saved or not saved.get("class") or saved.get("ruleset") != self.current_ruleset:
            return
        self.last_result = saved
        self._show_static(saved)

    def _save_last_roll(self):
        if not self.settings.get("remember_last_roll", True):
            return
        save_last_roll(self.config_dir / "last_roll.yaml", self.last_result)

    def _record_roll_history(self, result: dict):
        if not result or "error" in result:
            return
        append_roll_history(self.config_dir / "roll_history.yaml", result)

    def _view_history(self):
        history = load_roll_history(self.config_dir / "roll_history.yaml")

        def format_entry(entry: dict) -> str:
            skill = entry.get("skill") or "(no skill)"
            ruleset = entry.get("ruleset")
            suffix = f"  [{ruleset}]" if ruleset else ""
            return f"{entry.get('class', '?')} — {skill}{suffix}"

        def restore_entry(entry: dict):
            target = entry.get("ruleset")
            missing = bool(target) and target not in self.rulesets
            if target in self.rulesets and target != self.current_ruleset:
                self.ruleset_combo.blockSignals(True)
                self.ruleset_combo.setCurrentText(target)
                self.ruleset_combo.blockSignals(False)
                self._switch_ruleset(target)
            self.class_slot.set_locked(False)
            self.last_result = entry
            self._show_static(entry)
            if missing:
                self.warning_lbl.setText(f'Ruleset "{target}" no longer exists, showing the saved result anyway.')
            self._save_last_roll()

        open_roll_history_dialog(self, "Roll History", history, format_entry, on_restore=restore_entry)

    # ── Skill group visibility ───────────────────────────────────────

    def _stop_skill_fade(self):
        """Stops any fade-in still running BEFORE its effect is removed --
        an animation left ticking against an effect object Qt is about to
        delete is the same 'Internal C++ object already deleted' crash
        SlotMachine.fade_in's own docstring describes."""
        if self._skill_fade is not None:
            self._skill_fade.stop()
            self._skill_fade.deleteLater()
            self._skill_fade = None
        if self.skill_group.graphicsEffect() is not None:
            self.skill_group.setGraphicsEffect(None)

    def _hide_skill_group(self):
        self._stop_skill_fade()
        # set_static also stops any spin still ticking, so a hidden reel
        # can't keep animating (and later land) where nobody can see it.
        self.skill_slot.set_static("—")
        self.skill_group.setVisible(False)

    def _show_skill_group_now(self):
        """Instant, no animation -- for restores, where nothing is being
        decided so nothing should read as a reveal."""
        self._stop_skill_fade()
        self.skill_group.setVisible(True)

    def _fade_in_skill_group(self):
        """Fades the caption AND its reel in together. SlotMachine.fade_in
        can only fade the slot itself, which would leave the caption
        popping in at full strength beside it, so the container is faded
        instead. Same safe pattern as SlotMachine.fade_in: a fresh effect
        and animation on every call, never cached; the effect is removed
        entirely once the fade finishes."""
        self._stop_skill_fade()
        effect = QGraphicsOpacityEffect(self.skill_group)
        effect.setOpacity(0.0)
        self.skill_group.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setDuration(SKILL_FADE_MS)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(self._stop_skill_fade)
        self._skill_fade = anim
        self.skill_group.setVisible(True)
        anim.start()

    def _reveal_skill(self, result: dict):
        if self.skill_group.isHidden():
            self._fade_in_skill_group()
        self._spin_skill(result)

    def _spin_skill(self, result: dict):
        if result.get("skill") is None:
            self.skill_slot.set_static("(none available)")
            return
        pool = self._skill_names_for(result["class"]) or ["—"]
        self.skill_slot.spin(
            pool, result["skill"],
            duration_ms=SKILL_DURATION_MS,
            fizzle_ticks=SKILL_FIZZLE_TICKS, fizzle_max_interval=SKILL_FIZZLE_MAX_INTERVAL_MS,
            base_interval=SKILL_BASE_INTERVAL_MS,
        )

    def _on_class_landed(self, _class_name: str):
        if self.last_result and "error" not in self.last_result:
            self._reveal_skill(self.last_result)

    def _do_roll(self):
        was_class_locked = bool(
            self.class_slot.is_locked() and self.last_result and self.last_result.get("class")
        )
        locked_class = self.last_result["class"] if was_class_locked else None

        result = roll(self.classes, locked_class=locked_class)

        if "error" in result:
            message = result["error"]
            if self.current_ruleset is None:
                message = "No rulesets found. Add a .yaml file to config/rulesets/ (Manage Config > Open Config Folder)."
            self.last_result = None
            self.class_slot.set_static("—")
            self._hide_skill_group()
            self.warning_lbl.setText(message)
            self._save_last_roll()  # last_result is None, so this clears the saved file
            return

        result["ruleset"] = self.current_ruleset
        self.last_result = result
        self.warning_lbl.setText(result.get("warning") or "")

        class_honored = was_class_locked and result["class"] == locked_class
        if was_class_locked and not class_honored:
            # The roller already said so in the warning; don't leave a
            # lock checked on a class that just got replaced.
            self.class_slot.set_locked(False)

        if class_honored:
            # The class is already revealed, so the skill group comes in
            # (or just re-spins, if it's already showing) right away.
            self.class_slot.set_static(result["class"])
            self._reveal_skill(result)
        else:
            self.class_slot.spin(self._class_names() or ["—"], result["class"], duration_ms=CLASS_DURATION_MS)
            # The class gets the stage to itself: the skill group (caption
            # and reel) disappears now and only comes back, fading in, from
            # _on_class_landed once the class has actually landed.
            self._hide_skill_group()

        self._save_last_roll()
        self._record_roll_history(result)

    def _show_static(self, result: dict):
        """Used for restore -- already resolved, nothing to animate."""
        self.class_slot.set_static(result["class"])
        self.skill_slot.set_static(result.get("skill") or "(none available)")
        self._show_skill_group_now()
        self.warning_lbl.setText(result.get("warning") or "")

    def _clear(self):
        self.last_result = None
        self.class_slot.set_locked(False)
        self.warning_lbl.setText("")
        self._start_idle()
        save_last_roll(self.config_dir / "last_roll.yaml", None)

    def _persist_settings(self):
        self.settings = {
            "ruleset": self.current_ruleset,
            "remember_last_roll": self.settings.get("remember_last_roll", True),
        }
        save_settings(self.config_dir / "settings.yaml", self.settings)

    def _manage_classes(self):
        if self.current_ruleset is None:
            self.warning_lbl.setText("No ruleset selected. Add a .yaml file to config/rulesets/ first.")
            return
        result = open_classes_editor(self, self.classes, self.current_ruleset)
        if result is not None:
            self.classes = result
            save_ruleset(self.rulesets_dir, self.current_ruleset, self.classes)
            if self.class_slot._mode == "idle":
                self._start_idle()

    def _open_config_folder(self):
        open_config_folder(self.config_dir)

    def _open_manage_config(self):
        """One entry point instead of a row of separate buttons, same as
        every other module's tool row."""
        open_manage_menu(self, "Manage Config", [
            ("Classes...", self._manage_classes),
            ("Refresh Rulesets", self._refresh_rulesets),
            ("Open Config Folder", self._open_config_folder),
        ])