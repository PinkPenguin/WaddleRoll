"""
ui/fade_label.py

A label that fades in from fully transparent to fully opaque over a
short duration, rather than just appearing -- for a result meant to
read as a quiet, secondary reveal (WoW's spec, PoE1's ascendancy)
rather than a competing "extra roll" fighting for the same attention
as the primary result sitting next to it. A spin/land animation
(SlotMachine) would be the wrong register for that -- it reads as an
active randomization, not a settling-in.

Originally built inside modules/wow/ui.py specifically for the spec
reveal; extracted here once PoE1 needed the identical pattern for its
own ascendancy reveal, same "generic machinery once a second caller
needs it" rule the rest of this project's shared ui/ components
already follow (ui/manage_menu.py, ui/options_dialog.py).

Optional lock checkbox (show_lock=True) -- a module using FadeLabel
for an independently-lockable result gets the same lock mechanism
SlotMachine's own results use, LockToggle. lock_color is a parameter
(not hardcoded) specifically because this is shared across modules
with their own distinct palettes -- WoW passes its own gold, PoE1
would pass its own accent, etc.

Floating overlay, not a layout sibling: the inner label always fills
this widget's FULL width regardless of show_lock, so its text is
always centered on the true center of the row. A [label][lock] side-
by-side layout can't achieve that -- the lock only eats space from the
right, so the label's own centered point drifts left of the row's true
center by half the lock's footprint. The checkbox is positioned
manually in resizeEvent instead, same approach SlotMachine's own lock
checkbox uses.

A QWidget wrapping an inner QLabel, not a QLabel directly -- the
checkbox needs a widget to overlay ON TOP of. setAlignment/
setStyleSheet forward to that inner label, so a call site styling the
visible text works exactly like it would against a plain QLabel.

fade_duration_ms: how long the fade-in itself takes, defaults to 500ms.

fade_delay_ms: how long to wait BEFORE the fade-in starts, separate
from how long the fade itself takes -- defaults to 0 (no delay).
Implemented via a real QTimer instance (not the static QTimer.
singleShot helper) specifically so a pending delayed start can be
CANCELLED if set_static() or a fresh fade_in_with_text() call comes in
before it fires -- otherwise a stale delayed fade could still go off
later and visually stomp on whatever's been shown in the meantime.
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QGraphicsOpacityEffect
from PySide6.QtCore import QPropertyAnimation, QTimer, Signal

from ui.slot_machine import LockToggle


class FadeLabel(QWidget):
    lock_toggled = Signal(bool)
    fade_finished = Signal()  # fires when an actual fade_in_with_text() animation completes -- never for set_static()

    def __init__(self, parent=None, show_lock: bool = False, fade_duration_ms: int = 500,
                 fade_delay_ms: int = 0, lock_color: str = "#ffffff"):
        super().__init__(parent)
        super().setStyleSheet("background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._label = QLabel("")
        layout.addWidget(self._label)

        self._effect = QGraphicsOpacityEffect(self._label)
        self._effect.setOpacity(1.0)
        self._label.setGraphicsEffect(self._effect)
        self._animation = QPropertyAnimation(self._effect, b"opacity", self)
        self._animation.setDuration(fade_duration_ms)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)

        self._fade_delay_ms = fade_delay_ms
        self._delay_timer = QTimer(self)
        self._delay_timer.setSingleShot(True)
        self._delay_timer.timeout.connect(self._animation.start)
        self._animation.finished.connect(self.fade_finished.emit)

        self.lock_checkbox = None
        if show_lock:
            # LockToggle's own unlocked_opacity already handles being
            # quiet before it's checked, so this doesn't need a
            # separately dimmer color the way plain text would --
            # lock_color is the caller's own "prominent" accent color.
            self.lock_checkbox = LockToggle(color=lock_color, size=14, parent=self)
            self.lock_checkbox.setToolTip("Lock this result so it stays the same on the next roll")
            self.lock_checkbox.toggled.connect(self.lock_toggled.emit)
            self._position_lock_checkbox()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_lock_checkbox()

    def _position_lock_checkbox(self):
        if self.lock_checkbox is None:
            return
        margin = 2
        x = self.width() - self.lock_checkbox.width() - margin
        y = (self.height() - self.lock_checkbox.height()) // 2
        self.lock_checkbox.move(max(0, x), max(0, y))

    def setAlignment(self, alignment):
        self._label.setAlignment(alignment)

    def setStyleSheet(self, style: str):
        self._label.setStyleSheet(style)

    def is_locked(self) -> bool:
        return bool(self.lock_checkbox and self.lock_checkbox.isChecked())

    def set_locked(self, locked: bool):
        if self.lock_checkbox:
            self.lock_checkbox.setChecked(locked)

    def fade_in_with_text(self, text: str):
        self._label.setText(text)
        self._delay_timer.stop()  # cancel any earlier pending delayed start
        self._animation.stop()
        self._effect.setOpacity(0.0)
        if self._fade_delay_ms > 0:
            self._delay_timer.start(self._fade_delay_ms)
        else:
            self._animation.start()

    def set_static(self, text: str):
        """Sets text with no animation -- used for locked/restored
        results, where there's no "just landed" moment to fade in
        from."""
        self._delay_timer.stop()  # cancel any pending delayed fade-in too
        self._animation.stop()
        self._label.setText(text)
        self._effect.setOpacity(1.0)