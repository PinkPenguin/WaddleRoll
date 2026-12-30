# WaddleRoll — Architecture

Structural facts: what exists, how it connects. Not a decision log, not
a "how do I build X" guide — see CONVENTIONS.md for the rules that
govern new work, CODE_REFERENCE.md for per-file signatures. This
document should rarely need touching; it changes only when the shell
itself changes, or a genuinely new shared `ui/` piece is added.

## Overview

A plugin architecture: one shell, N independent game modules. The
shell has zero game-specific knowledge. It discovers modules at
startup, shows a picker, and mounts whatever widget a chosen module
returns. Thirteen modules exist as of this writing: WoW, PoE1, PoE2, Hero
Siege, Grim Dawn, Last Epoch, Fallout 4, Torchlight Infinite, Dota 2,
Pokémon, RimWorld, Diablo II, Factorio.

## The module pattern

Every game is a self-contained package under `modules/<game>/` with, at
minimum:

- **`module.py`** — a class named exactly `Module`, subclassing
  `core.plugin_base.GameModule`. The only thing discovery looks for. It
  declares identity (id, display name, description), entire visual
  identity (background color, accent color, icon, window size), and
  implements one method: `get_widget(self, parent=None) -> QWidget`.
- **`ui.py`** — the actual screen, a `QWidget` subclass. Whatever
  `get_widget()` returns is what the shell mounts. The shell never
  reaches inside this widget or knows anything about its layout.

By convention (not contract), almost every module also has:

- **`roller.py`** — pure roll logic + YAML load/save. Zero UI imports.
  Safe to unit-test headlessly; the file most worth reading first to
  understand a game's rules.
- **`editor.py`** — wires shared dialogs (`EditableTableDialog` or
  `ToggleGridDialog`) to that module's specific data shape.
- **`config/*.yaml`** — the actual game data, hand-editable or
  editable in-app.

## The `GameModule` contract (`core/plugin_base.py`)

```python
class GameModule(ABC):
    id: str = "unset"
    display_name: str = "Unset Game"
    description: str = ""
    background_color: str = "#111118"
    accent_color: str = "#7c5cff"
    icon: str = "🎮"
    default_size: tuple[int, int] = (900, 650)
    min_size: tuple[int, int] = (700, 500)

    @abstractmethod
    def get_widget(self, parent=None) -> QWidget: ...
```

All fields have base defaults but every real module overrides all of
them. No other methods on the contract — discovery only needs a class
named `Module` to exist and be instantiable with no args.

`default_size`/`min_size` are measured, not guessed: build the widget
headlessly, call `widget.adjustSize()`, read `widget.sizeHint()`, set
window size from that with headroom. These are static values set once
in `module.py` — the window does not dynamically resize as a module's
own internal state changes later (e.g. hiding a section via an Options
toggle does not shrink the window; this is a known, not-yet-solved gap
for WoW specifically, see TODO.md).

## The shell (`ui/main_window.py`, `ui/game_picker.py`)

- **`GamePicker`** — the "choose a game" screen. Renders one `GameCard`
  per visible module (card art if `assets/card.*` exists — crop-to-
  fill, rounded-corner clipped, double pink/white stroke — otherwise
  icon/title/description with an accent-colored left stripe). Fixed
  card size (`CARD_WIDTH`/`CARD_HEIGHT`, matches the real card art's
  3:1 ratio), tiered column count via `columns_for_count()`, window
  resizes via `compute_picker_size()` as module count changes rather
  than jumping between fixed sizes. Also handles the launcher's own
  optional background/logo art, and a "Manage Visible Games" link
  (`manage_visibility_requested` signal — `MainWindow` owns the actual
  dialog and rebuild, this file only emits the request).
- **`MainWindow`** — owns a `QStackedWidget`. Index 0 is always the
  picker. Opening a module lazily builds its widget (once, cached
  thereafter in `_module_pages: dict[str, QWidget]`), wraps it with a
  thin "← Back to games" bar, applies that module's `background_color`,
  resizes the window to that module's `default_size`/`min_size` (a
  plain, static `self.resize(...)` call — not sizeHint-driven), and
  switches the stack to it. Also owns `hidden_module_ids` (which
  modules the picker excludes) and rebuilds the picker in place when
  that set changes via `ui/module_visibility.py`'s dialog.

No event bus, no global app state, no pub/sub. State lives locally on
each module's widget; persistence is YAML files on disk via each
module's own `roller.py`, plus `ui/last_roll.py` for the shared
"remember what was last rolled" behavior.

### `core/`

- **`core/plugin_base.py`** — `GameModule`, exactly as documented
  above.
- **`core/discovery.py`** — `discover_modules() -> list[GameModule]`.
  Frozen-aware: `pkgutil.iter_modules()` (the natural way to enumerate
  `modules/` subpackages) scans real filesystem directories, which
  doesn't work once PyInstaller has packed the `.py` files into a
  compiled archive rather than leaving them individually listable —
  even though the code is genuinely there and importable (`WaddleRoll.
  spec` adds each `module.py` as a hidden import for this reason). When frozen, enumeration instead checks which module
  folders have a real, listable `config/` folder under the bundled
  resource root (see `paths.py` below) as a stand-in for "this module
  exists" — every module ships one, so its presence is reliable
  without ever hardcoding a module list. A module import failure,
  missing `Module` class, or instantiation failure is caught and
  logged per-module, never crashes the whole scan.
- **`core/paths.py`** — the packaging/portability layer:
  - `get_app_root() -> Path` — where config data actually lives.
    Frozen: the folder containing the real `.exe` (via
    `sys.executable`, stable across launches) — never `__file__`,
    which points inside the bundle (`_internal/`) in a frozen
    build. Not frozen: the project
    root, same as every module already computed via `Path(__file__).
    parent` before this existed.
  - `get_bundled_resource_root() -> Path` — where PyInstaller actually
    put the bundled default config/assets (`sys._MEIPASS` when
    frozen), as distinct from `get_app_root()`'s persistent, mutable
    location. Also reused by `discovery.py` for frozen-aware
    enumeration (see above).
  - `ensure_resources_extracted() -> None` — copies bundled default
    resources (`RESOURCE_SUBFOLDERS = ["config", "assets"]` per
    module, plus the top-level launcher `assets/`) to the persistent
    location, but *only* files that don't already exist there. This is
    the actual mechanism behind the release notes' "updating to a
    newer version is safe, replacing the app doesn't touch your saved
    data, only adds anything new a later version introduces" — a
    returning user's edited config is never overwritten, a fresh
    install or a newer version's new default files get created. Must
    run before any module loads its config.
- **`core/launcher_settings.py`** — one file, `launcher_settings.yaml`
  at the app root (via `get_app_root()`), holding three independent,
  hand-editable-or-programmatic sections:
  ```yaml
  hidden_modules: [...]           # list of module ids, toggled via the in-app "Manage Visible Games" dialog
  launcher_visuals:
    ignore_background: false      # the picker screen's own art
    ignore_logo: false
  module_visuals:
    <module_id>:
      ignore_background: false    # per-module opt-out even if real art exists on disk
      ignore_card: false
  ```
  Every save function reads the whole file and only updates its own
  key, so one section's save never clobbers another's hand-edited
  values. A module's `ignore_background` has an in-app switch in the
  back-button bar (shown only when the module has background art), next
  to "Load background...", which copies an image in as
  `assets/custom_background.*` (takes precedence, ships in builds). The
  rest of `launcher_visuals`/`module_visuals` is hand-edit-only — no in-app UI for them, by explicit request ("doesn't
  have to be easily accessible, just don't want to juggle files to
  turn it off") — same status as `remember_last_roll` elsewhere: a
  real setting, just not one that needs a checkbox. All three sections
  default to the permissive/visible side when absent — see
  CONVENTIONS.md's "missing = safe default" rule.

## Shared `ui/` pieces

Reusable, game-agnostic. Any module can use these; none are required
to. Each owns one generic mechanism and knows nothing about what a
specific module's data means.

| File | Provides | One-liner |
|---|---|---|
| `ui/editable_table.py` | `EditableTableDialog` | Generic add/remove/edit table for a `list[dict]`, text/bool/tags/stats column model, search + "show excluded only" filter. The single most load-bearing shared piece — every module's editors nest through this via `extra_action`. |
| `ui/toggle_grid.py` | `ToggleGridDialog` | Same idea as `EditableTableDialog` but for large flat lists where a row-per-item table would be too tall (Dota's ~120 heroes, Pokémon's full species list) — a fixed-column grid, each cell a name + excluded checkbox, optional sort. |
| `ui/slot_machine.py` | `SlotMachine`, `LockToggle` | The spin/land reveal widget every module's results use. Idle mode spins continuously; `spin()` decelerates and lands on a predetermined result regardless of pool size. `LockToggle` is the small custom-painted padlock, built in via `show_lock=True`. |
| `ui/fade_label.py` | `FadeLabel` | A quiet fade-in reveal (opacity 0→1) for a secondary/refinement result that shouldn't compete visually with a primary `SlotMachine` result next to it (WoW's spec, PoE1/PoE2's ascendancy). Supports the same `show_lock` overlay as `SlotMachine`. |
| `ui/manage_menu.py` | `open_manage_menu` | One "Manage Config" button opening a small menu of (label, callback) pairs, replacing a module's own row of separate "Manage X" buttons. Presentation only — doesn't touch the underlying editor methods. |
| `ui/options_dialog.py` | `open_options_dialog` | Generic on/off checkbox dialog — a list of (key, label) pairs plus current values in, a `{key: bool}` dict out. Used for "what should this module actually roll" toggles. |
| `ui/roll_history.py` | history load/save/dialog | Every module keeps a capped history of past rolls (not just the most recent), double-click to restore. |
| `ui/last_roll.py` | `load_last_roll`, `save_last_roll` | Generic "remember what was last rolled" persistence — a plain YAML dict in, dict or `None` out. Content shape is entirely module-specific; this file only touches the byte on disk. |
| `ui/version_badge.py` | `VersionBadge` | Small label + text field per module, a hand-typed "game version I last checked my data against." Manual only, no automatic patch-checking. |
| `ui/background_widget.py` | `BackgroundWidget` | Shared crop-to-fill `QPainter` widget for module background art (QSS has no `background-size: cover` equivalent). No-op if constructed with no image path, so a module can use it unconditionally before real art exists. `set_image()` swaps the art live. |
| `ui/assets.py` | `find_asset`, `find_background_art`, `set_custom_background`, `find_module_background`, `find_module_card` | Generic named-asset lookup under a module's `assets/` folder — PNG then JPG/JPEG, `None` if neither exists. `find_module_background`/`find_module_card` additionally check that module's own `ignore_background`/`ignore_card` setting (via `core.launcher_settings.load_module_visual_settings`) before returning a path, so a module can opt out of using its own art even if present. A `custom_background.*` takes precedence over `background.*`. |
| `ui/colors.py` | `hex_to_rgba` | Hex + alpha → rgba string, for translucent chip backgrounds over background art. |
| `ui/config_folder.py` | `open_config_folder` | Cross-platform "open this module's config folder in the OS file browser." |
| `ui/module_visibility.py` | `open_module_visibility_dialog` | Plain checkbox-per-module dialog (not `EditableTableDialog` — nothing to add/remove, just toggle a fixed known set) for which discovered modules show up on the picker. Returns the new hidden-id set on Save. |
| `ui/legibility.py` | `add_legibility_shadow` | A soft, zero-offset dark drop shadow directly behind a text widget, acting like a halo against busy/uncontrolled background art — without needing an opaque box behind the text. Applied one widget at a time, deliberately not a blanket rule. |

## Packaging

Ships as a PyInstaller **folder build**: `pyinstaller WaddleRoll.spec`
produces `dist/WaddleRoll/` with `WaddleRoll.exe` and `_internal/`.
Run that exe, never the intermediate one under `build/`.

`main.py` is the entry point: `ensure_resources_extracted()` runs
first, then `QApplication` + `MainWindow`. Config, settings and roll
data live next to the real `.exe` (via `sys.executable`), never inside
`_internal/`. `ensure_resources_extracted()` copies bundled default
config/assets out on every launch, but only files that don't already
exist. That is what makes "unzip a newer version over the old one"
safe, and also why testing a changed bundled config needs the old copy
deleted or a fresh folder.

The spec needs no editing for a new module: it enumerates `modules/`
itself for hidden imports, and globs `assets`, `modules/*/config` and
`modules/*/assets` into `datas`, file by file, leaving out
`last_roll.yaml` and `roll_history.yaml` so the developer's own rolls
never ship.

## Config system

Every module's data lives in `modules/<game>/config/*.yaml`. Two ways
to edit: in-app (Manage Config → the relevant editor), or by hand. See
CONVENTIONS.md for the rules governing this data (`excluded: true`,
never fabricating real data, etc.) — this section is only the
mechanical shape.

- Nesting mirrors the game's real hierarchy (class → skill → node,
  mastery → weapon-group → weapon), each level its own list of dicts,
  editable via chained `EditableTableDialog`s (`extra_action`).
- `settings.yaml` holds per-module UI toggles (wildcard chance, filter
  defaults, `remember_last_roll`, roll on/off toggles) — separate from
  content data, separate load/save functions.
- `version.yaml` is created lazily by `VersionBadge` on first edit, not
  pre-seeded.
- A module-level (not per-ruleset) `roll_options.yaml` exists where a
  module has independently toggleable optional rolls (WoW's spec/race/
  profession) — loaded via `load_roll_options`/`save_roll_options` in
  that module's own `roller.py`, applied via `_apply_roll_options_
  visibility()` hiding the relevant section (caption + result) entirely
  rather than showing an idle/empty placeholder.
- A module covering several variants of one game keeps one YAML per
  variant under `config/rulesets/` (Diablo II: D2/LoD, D2R, Project
  Diablo 2, Path of Diablo, ...; the filename stem is the name shown in
  the module's ruleset dropdown), selected via a `ruleset` key in
  `settings.yaml`. Each file is that variant's whole class/skill pool,
  since the variants differ in which classes exist at all, not just in
  the numbers (WoW has the same idea). Dropping a new file in is enough;
  "Refresh Rulesets" in Manage Config picks it up without a restart.

## Extensibility checklist

1. `mkdir modules/<game>/config` and `touch modules/<game>/__init__.py`.
2. Write `roller.py` first: pure functions, `load_*`/`save_*` per YAML
   file, a `roll(...)` function taking loaded data as plain params,
   returning a plain dict result. No UI imports.
3. Write `editor.py`: wire `EditableTableDialog` (or `ToggleGridDialog`
   for a large flat list) to the data shape.
4. Write `ui.py`. Standard shape: title → `VersionBadge` → tool row
   (single "Manage Config" button via `open_manage_menu`, + an
   "Options" button via `open_options_dialog` if there are independent
   roll toggles) → filter/settings row → result panel (`SlotMachine`
   per independently-revealed result, `FadeLabel` for a secondary
   fade-in reveal, `show_lock=True` on whichever owns each lock) →
   Clear/Roll footer. Pick a palette/font distinct from every existing
   module — see VISUAL_IDENTITY.md.
5. Write `module.py`. Set every field explicitly. Measure
   `default_size`/`min_size` via `sizeHint()`, don't guess.
6. Create `config/*.yaml` skeletons — empty/placeholder with a comment
   if real data isn't confirmed yet (see CONVENTIONS.md).
7. Restart the app — the module appears on the picker automatically.
   `core/` and `ui/main_window.py`/`game_picker.py` never need to
   change, and neither does `WaddleRoll.spec`. A frozen build finds
   modules by their bundled `config/` folder, so every module needs
   one (see `core/discovery.py`).

## Qt gotchas

Worth reading before touching Qt styling or lifetime-sensitive code —
these cost real debugging time already:

- **A panel's `setStyleSheet()` with no selector cascades its border/
  radius/background into every child widget**, not just the panel
  itself — very visible when a `SlotMachine` stretches to the panel's
  full width (looks like each result has its own boxed border). Scope
  every stylesheet rule to a specific selector (`QWidget#panelName`),
  never a bare unscoped rule on a widget with children.
- **The shell itself sets an unscoped `background-color` on every module's
  wrapper** (`MainWindow._wrap_with_back_button`), so any new plain
  `QWidget` container added inside a module inherits it and paints an
  opaque rectangle over whatever is behind it (custom-painted panels
  escape this, plain `QWidget`s don't). Give such a container its own
  scoped transparent rule (`QWidget#name { background: transparent; }`).
  Found in Diablo II when captions moved above their reels and each
  caption+reel pair became a container: invisible to logic tests, caught
  only by a screenshot.
- **`setVisible(False)` before a widget's top-level window has ever
  been shown doesn't reliably survive a later `show()` call.** Use
  `setEnabled()` instead for anything that needs to be hidden/shown
  before first paint.
- **Overriding a `QDoubleSpinBox`'s stylesheet at all switches Qt from
  native to stylesheet-painter rendering for the whole widget**,
  including the up/down arrows, which then render as nothing. Don't
  style `QDoubleSpinBox` at all — build a `−`/value/`+` trio from three
  plain `QPushButton`s instead.
- **`QCheckBox`'s default indicator can render with very low contrast
  against a dark theme**, especially once anything about its styling
  is touched. Give the checked state an opaque colored fill via
  explicit QSS rather than relying on the native checkmark glyph.
- **`resize()` is a no-op — fires no event — if the target size
  already matches the current size.** Background geometry that's only
  corrected in `resizeEvent` will be wrong the first time a widget
  becomes visible at a size it was already constructed at. Add
  `showEvent` alongside `resizeEvent` for anything that needs to be
  correct on first paint, since `showEvent` is guaranteed to fire
  whenever a widget actually becomes visible.
- **`setGraphicsEffect()` transfers C++ ownership of the effect to the
  widget.** Detaching it later (`setGraphicsEffect(None)`, or replacing
  it with a different effect) *deletes* the underlying C++ object, not
  just detaches it. Never cache and reuse a `QGraphicsEffect`/
  `QPropertyAnimation` pair across separate calls — create fresh
  objects every time, or a later call crashes with "Internal C++
  object already deleted."
- **A custom `QWidget` subclass's own stylesheet background/border is
  silently ignored** unless `setAttribute(Qt.WidgetAttribute.
  WA_StyledBackground, True)` is set — Qt only paints stylesheet
  backgrounds for widgets with this attribute or built-in widget types.
