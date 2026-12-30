# WaddleRoll — Code Reference

File → function signature → one-line purpose. No implementation,
except where an algorithm is genuinely non-obvious and worth spelling
out in prose (the slot machine's tick-count-from-duration math, its
ring-building duplicate-avoidance, a couple of others). Precise enough
that a new session can reason about call sites without ever seeing the
body. Skips boilerplate (styling helpers, QSS strings, layout
construction).

---

## `main.py` — entry point

```python
def main():
    ensure_resources_extracted()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
```

Nothing else lives here — `ensure_resources_extracted()` (see
`core/paths.py`) must run before `MainWindow.__init__()` calls
`discover_modules()`, since a module's config needs to already exist at
its persistent location before anything tries to load it.

---

## Core

### `core/plugin_base.py` — `GameModule`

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
    def get_widget(self, parent=None): ...
```

Abstract base every module's `Module` class subclasses. No other
methods — discovery only needs a class named `Module` to exist.

### `core/discovery.py`

```python
def discover_modules() -> list[GameModule]
```

Frozen-aware enumeration (see `core/paths.py` below): not frozen,
`pkgutil.iter_modules()` over `modules/`'s real subpackages; frozen,
checks which module folders have a real `config/` folder under the
bundled resource root instead (`pkgutil` can't see into PyInstaller's
packed archive). For each candidate: imports `modules.<name>.module`,
looks for a class literally named `Module`, checks it's a real
`GameModule` subclass, instantiates it. Import failure, missing class,
or instantiation failure is caught and logged per-module — never
crashes the whole scan.

### `core/paths.py`

```python
def get_app_root() -> Path
def get_bundled_resource_root() -> Path
def ensure_resources_extracted() -> None
RESOURCE_SUBFOLDERS = ["config", "assets"]
```

`get_app_root()`: frozen → the real `.exe`'s folder (`sys.executable`,
stable); not frozen → project root. Never `__file__` when frozen — that
points inside the bundle (`_internal/`) in a frozen build. `get_bundled_resource_root()`: frozen → `sys._MEIPASS`; not
frozen → same as `get_app_root()` (same tree when running from
source). `ensure_resources_extracted()`: copies each module's bundled
`config`/`assets` plus the top-level launcher `assets/` to the
persistent location, skipping anything that already exists there —
must run before any module loads its config; the actual mechanism
behind "updating the app is safe, never overwrites your data."

### `core/launcher_settings.py`

```python
def load_hidden_module_ids() -> set[str]
def save_hidden_module_ids(hidden_ids: set) -> None
def load_launcher_visual_settings() -> dict   # {"ignore_background": bool, "ignore_logo": bool}
def load_module_visual_settings(module_id: str) -> dict   # {"ignore_background": bool, "ignore_card": bool}
def save_module_background_ignored(module_id: str, ignored: bool) -> None
```

One file, `launcher_settings.yaml` at `get_app_root()`, three
independent sections (`hidden_modules`, `launcher_visuals`,
`module_visuals`) — every save function reads the whole file and only
overwrites its own key. All three default permissive/visible when
absent. A module's `ignore_background` has an in-app switch, the rest of
`launcher_visuals`/`module_visuals` is hand-edit-only by design.

---

## Shell (`ui/`)

### `ui/main_window.py` — `MainWindow(QMainWindow)`

```python
def __init__(self): ...
def _visible_modules(self) -> list[GameModule]           # self.modules minus hidden_module_ids
def _build_picker(self) -> GamePicker
def _manage_visibility(self): ...                          # opens module_visibility dialog, saves + rebuilds picker in place on change
def _open_module(self, module_id: str): ...                # lazy-builds+caches page, resizes window (static, not sizeHint-driven), switches stack
def _show_picker(self): ...
def _picker_size(self) -> tuple[int, int]                  # compute_picker_size(len(self._visible_modules()))
def _wrap_with_back_button(self, module_id, module_widget, background_color) -> QWidget
def _background_buttons(self, module_id, module_widget, style) -> list[QPushButton]  # Load background... + On/Off, empty if the module draws none
```

`self.modules: dict[str, GameModule]` (every discovered module,
including hidden ones), `self._module_pages: dict[str, QWidget]` (lazy
cache), `self.hidden_module_ids: set[str]`.

### `ui/game_picker.py` — `GameCard`, `GamePicker`

```python
def columns_for_count(n: int) -> int
def compute_picker_size(module_count: int) -> tuple[int, int]

class GameCard(QWidget):
    clicked = Signal()
    def __init__(self, module, parent=None): ...

class GamePicker(QWidget):
    game_selected = Signal(str)
    manage_visibility_requested = Signal()
    def __init__(self, modules, parent=None): ...
```

`GameCard`: fixed size (`CARD_WIDTH=270`, `CARD_HEIGHT=90` — exactly
the real card art's 3:1 ratio), card art if `find_module_card()`
returns one (crop-to-fill via `KeepAspectRatioByExpanding`, clipped to
the same rounded-corner shape every card uses, double pink/white
stroke drawn on top of every card regardless of art) else icon/title/
description with an accent-colored left stripe. `GamePicker`: tiered
column count via `columns_for_count`, window sized via
`compute_picker_size`; also renders the launcher's own optional
background/logo art and a "Manage Visible Games" link (emits
`manage_visibility_requested`, doesn't own the dialog itself —
`MainWindow` does).

---

## Shared reusable widgets (`ui/`)

### `ui/editable_table.py` — `EditableTableDialog(QDialog)`

```python
def __init__(self, title, columns, rows, extra_action=None,
             extra_row_defaults=None, parent=None): ...
def get_result(self) -> list[dict] | None   # after .exec(); None if cancelled
```

`columns: list[tuple[field_key, header_label, field_type]]`.
`field_type ∈ {"text", "bool", "tags", "stats"}` — `"tags"` is
`list[str]` edited comma-separated; `"stats"` is `dict[str,
int|float]` edited as `"K:V, K:V"` (malformed chunks silently dropped,
not crashed on). `extra_action: tuple[label, callback(row_dict)]` —
the callback receives the actual dict from `self.rows`, not a copy;
mutating it in place is the entire nesting mechanism, arbitrarily deep.
`extra_row_defaults: dict[field_key, zero_arg_callable]` seeds
non-column fields on a freshly-added row. Search filters case-
insensitively across text/tags columns; an optional `"excluded"`
column gets a "Show Excluded Only" filter automatically.

### `ui/toggle_grid.py` — `ToggleGridDialog(QDialog)`

```python
def __init__(self, title, rows: list[dict], columns: int = 5,
             on_name_click=None, sort_options: dict | None = None, parent=None): ...
def get_result(self) -> list[dict] | None
```

Same contract as `EditableTableDialog` (rows need `"name"`,
`"excluded"` read/written) but a fixed-column grid instead of a
row-per-item table, for rosters too large to browse comfortably as
rows (Dota's ~120 heroes, Pokémon's full species list). Each cell:
clickable name (if `on_name_click` given) + bare checkbox + "Excluded"
caption, stacked vertically — an inline checkbox label made every
column too wide at any real column count. `sort_options: dict[label,
callable(row_dict) -> sort_key]` adds a sort combo box, composing with
the search filter rather than replacing it.

### `ui/slot_machine.py` — `SlotMachine(QWidget)`, `LockToggle(QAbstractButton)`

```python
class SlotMachine(QWidget):
    finished = Signal(str)
    clicked = Signal(str)
    lock_toggled = Signal(bool)
    def __init__(self, text_color="#ffffff", dim_color="#888888",
                 font_family="Arial", parent=None, compact=False,
                 show_glow=True, current_font_size=34, min_height=None,
                 bordered_rows=False, show_lock=False): ...
    def start_idle(self, pool: list[str]): ...
    def spin(self, pool, result, duration_ms=5000, fizzle_ticks=3,
             fizzle_max_interval=420, base_interval=None): ...
    def set_static(self, text: str, color=None): ...
    def fade_in(self, duration_ms: int = 400): ...       # opacity 0->1 reveal of the WHOLE widget, for something shown/hidden as a sequenced step
    def is_locked(self) -> bool                            # only meaningful if show_lock=True
    def set_locked(self, locked: bool): ...
```

The one piece worth explaining the actual algorithm for.

**Idle mode** (`start_idle`): builds a shuffled, duplicate-adjacency-
avoiding ring (`_build_varied_ring`, even/odd interleave — a naive
`random.shuffle` of a padded-by-repetition pool could and did put the
same name in back-to-back positions with a small pool, reading as a
visual stall), constant `IDLE_INTERVAL_MS = 35` tick.

**Spinning mode** (`spin`): `_build_schedule(duration_ms, max_interval,
fizzle_ticks, fizzle_max_interval, base_interval)` computes tick
*count* first, from target duration directly (via the analytic mean of
a quadratic ease-out curve: `avg = base + (max_interval-base)/3`,
`steps = round(duration_ms/avg)`) — not from ring length, which was an
earlier bug (a small pool's short ring produced too few ticks to reach
the target duration). `base_interval` (defaults to `IDLE_INTERVAL_MS`
if not given) overrides the curve's own starting/floor speed — worth
raising for a spin that starts right as another one lands (a cascaded
reveal), since the quadratic curve bunches most ticks toward the fast
end by construction, and at the default 35ms floor several early ticks
can be individually too fast to read as movement, which (with nothing
else animating nearby) looks like the reel freezing before a sudden
catch-up at the end. `fizzle_ticks`/`fizzle_max_interval` add a few
extra ticks continuing to slow past `max_interval` before landing —
additive on top of `duration_ms`, not included in it, so a real spin
runs noticeably longer than `duration_ms` alone suggests. Ring is
padded to fit the computed tick count exactly, `result` inserted at
the landing index — guaranteed, not probabilistic.

`fade_in()`: makes a hidden widget visible via an opacity fade rather
than an instant pop-in, for a widget deliberately hidden and now being
revealed as a sequenced UI step. Creates a fresh
`QGraphicsOpacityEffect`/`QPropertyAnimation` pair on every call rather
than caching (see ARCHITECTURE.md's Qt gotchas — caching one crashed);
removes the effect entirely once the fade completes rather than
leaving it permanently attached.

`LockToggle(color, size=14, unlocked_opacity=0.35, parent=None)`: the
actual lock control, a custom-painted padlock (shackle arc + body via
`QPainter`, not a styled `QCheckBox` — QSS can't draw a real lock
shape). `unlocked_opacity` controls how visible it is before checked.
Built into `SlotMachine` via `show_lock=True` (floating overlay,
positioned in `resizeEvent`, not a layout sibling — keeps the reel
text centered on the row's true center regardless of lock presence).

### `ui/fade_label.py` — `FadeLabel(QWidget)`

```python
def __init__(self, parent=None, show_lock=False, fade_duration_ms=500,
             fade_delay_ms=0, lock_color="#ffffff"): ...
def fade_in_with_text(self, text: str): ...
def set_static(self, text: str): ...
def is_locked(self) -> bool
def set_locked(self, locked: bool): ...
lock_toggled = Signal(bool)
fade_finished = Signal()   # fires when an actual fade_in_with_text() animation completes, never for set_static()
```

A quiet fade-in reveal for a secondary/refinement result next to a
`SlotMachine` result — a spin/land animation would be the wrong
register for something meant to read as a refinement, not a competing
roll (WoW's spec, PoE1/PoE2's ascendancy). `fade_delay_ms`: wait before
the fade starts, separate from how long it takes — via a real
cancellable `QTimer`, not `QTimer.singleShot`, so a `set_static()` or a
fresh `fade_in_with_text()` call can cancel a still-pending delayed
start. Same `LockToggle`-based `show_lock` overlay as `SlotMachine`.

### `ui/manage_menu.py`

```python
def open_manage_menu(parent, title: str, actions: list[tuple[str, callable]]) -> None
```

One "Manage Config" button opens this instead of a module's own row of
separate "Manage X" buttons. Presentation only — each module's own
`_manage_*`/`_open_config_folder` methods are unchanged, just no
longer each getting their own dedicated button.

### `ui/options_dialog.py`

```python
def open_options_dialog(parent, title: str, options: list[tuple[str, str]],
                         current_values: dict, hint: str = None) -> dict | None
```

`options`: `(key, label)` pairs, one checkbox each. Returns `{key:
bool}` on Save, `None` on Cancel. Generic — knows nothing about what
any given toggle actually controls, same relationship
`EditableTableDialog` has with `extra_action`.

### `ui/roll_history.py`

```python
def load_roll_history(path) -> list[dict]
def append_roll_history(path, entry, max_entries=20) -> None   # prepends, timestamps, caps
def open_roll_history_dialog(parent, title, history, format_entry, on_restore=None) -> None
```

Every module keeps a capped history of past rolls; double-click an
entry to restore it via `on_restore(entry)`.

### `ui/last_roll.py`

```python
def load_last_roll(path: Path) -> dict | None
def save_last_roll(path: Path, data: dict | None) -> None   # None deletes the file rather than writing an empty one
```

Generic "remember what was last rolled" — content shape is entirely
module-specific, this file only touches the byte on disk.

### `ui/version_badge.py`

```python
def load_game_version(config_dir: Path) -> str
def save_game_version(config_dir: Path, version: str) -> None
class VersionBadge(QWidget):
    def __init__(self, config_dir, text_color, accent_color, bg_color, font_family, parent=None): ...
```

### `ui/background_widget.py`, `ui/assets.py`, `ui/colors.py`, `ui/config_folder.py`

```python
class BackgroundWidget(QWidget):
    def __init__(self, image_path: Path | None, parent=None): ...   # no-op paint if image_path is None
    def set_image(self, image_path: Path | None) -> None             # swaps art on a live widget
def find_asset(assets_dir: Path, base_name: str) -> Path | None      # PNG checked first, then JPG/JPEG
def find_module_background(assets_dir: Path | None) -> Path | None  # also checks that module's ignore_background setting
def find_background_art(assets_dir: Path) -> Path | None           # custom_background.* first, then background.*
def set_custom_background(assets_dir: Path, source: Path) -> Path  # copies source in as custom_background.*
def find_module_card(assets_dir: Path | None) -> Path | None        # also checks that module's ignore_card setting
def hex_to_rgba(hex_color: str, alpha: int) -> str
def open_config_folder(path) -> None                                 # cross-platform folder opener
```

### `ui/module_visibility.py`

```python
def open_module_visibility_dialog(parent, modules: list, hidden_ids: set) -> set | None
```

`modules`: every discovered module, not just currently-visible ones —
this dialog is how a hidden one gets shown again. Plain checkbox per
module (not `EditableTableDialog` — nothing to add/remove, just toggle
a fixed known set). Returns the new hidden-id set on Save, `None` on
Cancel.

### `ui/legibility.py`

```python
def add_legibility_shadow(widget: QWidget, color: str = "#000000", blur_radius: int = 5) -> None
```

A soft, zero-offset dark drop shadow directly behind a text widget —
same `QGraphicsDropShadowEffect` mechanism as `SlotMachine`'s own
landing glow, tuned for legibility over busy/uncontrolled background
art instead of a colored flourish. Applied one widget at a time,
deliberately not a blanket rule — nothing here should decide on behalf
of a widget that might want different treatment later.

---

## Per-module `roller.py`

All pure functions: no UI imports, no side effects beyond explicit
`save_*()` calls. Every module also has a matching `load_*`/`save_*`
pair per YAML file and a `load_settings`/`save_settings` pair (not
re-listed where the shape is just flat preference flags).

### World of Warcraft

```python
def discover_rulesets(rulesets_dir: Path) -> list[str]
def load_ruleset(rulesets_dir, ruleset_name) -> dict        # {"classes": [...], "professions": [...]}
def save_ruleset(rulesets_dir, ruleset_name, classes, professions) -> None
def load_roll_options(config_dir: Path) -> dict             # {"roll_spec", "roll_race", "roll_profession"} -- module-level, not per-ruleset
def save_roll_options(config_dir, roll_spec, roll_race, roll_profession) -> None
def race_factions(race: dict) -> list[str]                  # always a list -- supports dual-faction races
def roll(classes, faction_filter="any", locked_class=None, locked_race=None,
         roll_spec=True, roll_race=True) -> dict
def roll_professions(professions, locked_profession_a=None, locked_profession_b=None) -> dict
```

`roll()` returns `{"class", "race", "spec", "warning"}` or `{"error"}`.
Locking is symmetric: a race lock restricts the *class* pool to only
classes that actually have that race, rather than picking class first
and hoping the locked race happens to fit (an earlier, buggy shape —
see CONVENTIONS.md's Locking section). `roll_spec`/`roll_race=False`
skip that field entirely (`None`, no warning — an intentional
omission, not a data gap). `roll_professions()` returns exactly two
primary professions, or `{"error"}`.

### Fallout 4

```python
def generate_special(skew: bool = False) -> dict[str, int]
def roll_weapon(special, named_weapons, weapon_groups, allow_special=True, active_group_names=None) -> dict
def roll_utility_perks(special, weapon_type, perks, weapon_tags, num_perks=1) -> list[str]
```

`generate_special`: 21 points across 7 SPECIAL stats, one at a time;
`skew=True` weights each pick by `current_value ** SPECIAL_WEIGHT`.
`roll_weapon`: `SPECIAL_ROLL_CHANCE` (10%) chance of a "special" roll
(Named/Pipe/Ultra Heavy by fixed category weights) before falling back
to a normal group→weapon roll, weapon choice weighted by
`WEIGHT_PENALTY ** shortfall` per unmet stat requirement.
`roll_utility_perks`: filters by `requires` tags (via `weapon_tags`
lookup for the rolled weapon's type), weights by `max(0.05, 1 +
WEIGHT_BONUS * (special_stat - perk_min))`.

### Hero Siege

```python
def roll(classes, relics, wildcard_enabled: bool, wildcard_chance: float,
          ignore_exclusions: bool = False) -> dict
```

Returns `{"class", "mode": "skill"|"relic", "result", "warning",
"skipped_classes"}` or `{"error"}`. `wildcard_chance` decides skill-vs-
relic *mode* first — skill mode picks one class normally and rolls its
skill. Relic mode has **no privileged "first" class**: every
enabled class is shuffled once and tried *in that shuffled order* for
a tag-matching relic, with no separate initial pick at all. Only once
every enabled class has been tried and none matched does it fall back
to a normal skill roll — `skipped_classes` lists every class that was
tried and failed, so a tagging mistake is diagnosable at a glance.
`"universal"`-tagged relics bypass normal tag intersection, matching
any class. `ignore_exclusions=True` bypasses every `excluded: true`
check uniformly (classes, skills, relics alike) for an occasional
"roll from everything" pass — a real, distinct settings.yaml toggle
(`ignore_exclusions`), not something any other module currently has.
Still uses separate tool buttons and a lock checkbox (see TODO.md).

### Grim Dawn

```python
def roll(masteries, locked_mastery_a=None, locked_skill=None, locked_mastery_b=None) -> dict
```

Mastery A → 1 skill from A → Mastery B from the *remaining* enabled
masteries (can't repeat A). All three locks resolved independently in
one call. Errors if fewer than 2 masteries are enabled, or locking A
leaves nothing eligible for B.

### Last Epoch

```python
def load_classes(path) -> list[dict]
def save_classes(path, classes) -> None
def roll(classes, include_notable=True, locked_class=None, locked_skill=None, locked_notable=None) -> dict
```

Class → skill → optional Notable (a node tagged `notable: true` on the
skill's own node list). **Confirmed bug, not fixed:** locking notable
alone (skill unlocked) can silently produce a different notable if
skill rolls to something without that exact node name — same
underlying shape as WoW's race-lock bug, just not acted on here (see
CONVENTIONS.md).

### PoE1

```python
def load_skills(path) -> list[dict]
def save_skills(path, skills) -> None
def load_classes(path) -> list[dict]
def save_classes(path, classes) -> None
def eligible_skill_pool(skills, allow_vaal_skills=True, allow_item_skills=True, allow_ascendancy_skills=True) -> list[dict]
def roll_skill(skills, allow_vaal_skills=True, allow_item_skills=True,
               allow_ascendancy_skills=True, locked_skill=None) -> dict
def roll_ascendancy(classes, locked_class=None, locked_ascendancy=None) -> dict
```

Skill roll (flat, three independent inclusion flags) and ascendancy
roll (class → 1 ascendancy) are entirely independent of each other —
no skill tied to the ascendancy roll. Same shape as PoE2, same engine.
**Note:** this file's own docstring claims "unlike PoE2, no
independent ascendancy roll here" — that's stale, the code clearly has
one. Cosmetic, not fixed (see CONVENTIONS.md).

### PoE2

Identical shape to PoE1 (see above) — same function names, same
signatures, same independence between skill and ascendancy rolls. Data
shape mirrors the owner's old standalone Java slot-machine tool.

### Torchlight Infinite

```python
def eligible_skill_pool(skills) -> list[dict]
def roll_skill(skills, locked_skill=None) -> dict
def roll_hero_trait(heroes, locked_hero=None, locked_trait=None) -> dict
```

Flat skill roll, plus an optional independent hero-trait roll — same
"two flat, independent rolls" shape as PoE1/PoE2's skill+ascendancy.
`roll_hero_trait` flattens every non-excluded trait across every
non-excluded hero into ONE `(hero_name, trait_name)` pool and picks
directly from it — not a two-step "pick hero, then pick trait within
it." This is why hero+trait share a single lock in the UI rather than
two independent ones (see CONVENTIONS.md's Locking section) — there's
no parameter to lock one half without the other.

### Dota 2

```python
def load_heroes(path) -> list[dict]
def save_heroes(path, heroes) -> None
def load_notes(path) -> list[dict]
def save_notes(path, notes) -> None
def get_builds_for_hero(notes, hero_name) -> list[dict]
def save_builds_for_hero(notes, hero_name, builds) -> list[dict]
def roll_hero(heroes, locked_hero: str | None = None) -> dict
```

Single flat hero roll — no secondary role roll (a per-hero 1-5 viable-
roles list is a real future idea, not built). Notes are a separate,
persistent concept from the roll: a hero can have several *named*
builds, each with its own general + item notes — lazily populated at
both levels (a hero only appears in `notes.yaml` once it has a saved
build).

### Pokémon

```python
def max_generation(pokemon: list[dict]) -> int   # the generation stepper's upper bound, computed from real loaded data
def eligible_pool(pokemon, generation) -> list[dict]
def roll_team(pokemon, num_to_roll, generation, exclude_names: list[str] | None = None) -> dict
```

Variable-size team (1-6, stepper-controlled), sampled without
replacement from a flat, generation-bounded, fully-evolved-only pool.
"Fully evolved" is derived (`next_evolution` unset), not a separate
flag. `exclude_names` keeps a reroll of unlocked slots from picking
something already locked into a different slot on the same team.
`roll_team` only rolls the NEW members for unlocked slots — position
assignment is the UI's job.

### Diablo II

```python
def discover_rulesets(rulesets_dir: Path) -> list[str]
def load_ruleset(rulesets_dir, ruleset_name) -> list[dict]      # that ruleset's class list; [] if missing/empty
def save_ruleset(rulesets_dir, ruleset_name, classes) -> None
def load_settings(path) -> dict                                  # {"ruleset": str|None, "remember_last_roll": bool}
def save_settings(path, settings) -> None
def roll(classes, locked_class: str | None = None) -> dict
```

A ruleset is one `*.yaml` under `config/rulesets/` (filename stem = the
dropdown name) holding `classes:`, each with a nested `skills:` list.
Same idea as WoW's rulesets, simplified — note `load_ruleset` returns
the class list directly, where WoW's returns a dict. `roll()` returns
`{"class", "skill", "warning"}` or `{"error"}`. Unlocked, the class is
drawn only from classes that still have at least one non-excluded skill
(falling back to any enabled class, with a warning, if none do). A
`locked_class` that's no longer available (excluded since the last
roll, or the ruleset changed) is not silently dropped: a fresh class is
rolled and the warning says so. **Only the class is lockable** — a skill
belongs to exactly one class, so locking it would pin the class too and
leave nothing to reroll. `save_ruleset` read-modify-writes: only
`classes` is replaced, any other top-level key in the file survives.

The screen reveals in two acts: the class gets the stage alone (the skill
group, caption and reel, stays hidden but keeps its space), then once the
class lands the skill group fades in and spins for longer (~3.4s against
the class's ~2.25s). A locked class is already revealed, so the skill
group appears and spins right away; restores show both statically at
once. Captions sit above their reels.

Saved roll and history entries carry a `ruleset` key (added by the UI,
not the roller). Last-roll restore on launch only applies when it
matches the active ruleset, and restoring a history entry from a
different ruleset switches the dropdown to it.

### RimWorld

Structure (flat roll) → 3
ordered Memes → every applicable Precept, all derived from those 3
memes — generates the *destination* ideology directly, not a
simulation of evolving toward it.

```python
def roll_structure(structures, locked_structure: str | None = None) -> dict
def roll_memes(memes: list[dict], count: int = 3) -> dict
def roll_precepts(precepts: list[dict], active_memes: list[str]) -> dict
```

`roll_memes` is axis-fair, not flat-with-exclusion: mutually exclusive
memes share an `axis` field, and the roll picks a *group* uniformly
first (so an exclusive pair like Individualist/Collectivist doesn't
get double a standalone meme's odds just because two options share one
slot), only then picking the specific side within that group. Slot 1
(the starting meme) additionally excludes `impact: high` entries —
those can't be a starting pick in the real game, only reached later
through evolution.

`roll_precepts` groups by `issue`, gates each issue's entries by
`requirement` (a hard AND, including negated `"Not X"` entries) against
the 3 active memes, then weighted-picks among survivors — entries
whose `associated` list overlaps the active memes get
`ASSOCIATED_WEIGHT_MULTIPLIER`. Two mechanics layer on top to avoid
"every colony feels the same": a non-`required` issue first rolls a
coin-flip (`OPTIONAL_ISSUE_INCLUSION_CHANCE`) on whether it's addressed
at all; `extreme`-flagged options share a running whole-ideology tally
that makes each additional extreme pick progressively less likely on
every other issue — issues are processed in *randomized* order
specifically so whichever issue happens to iterate first doesn't
systematically bear a lower penalty than whichever iterates last.

---

### Factorio

Takes the user's own map exchange string, rolls some values and writes
it back, everything else passes through unchanged. Only 2.1 strings are
accepted.

```python
class Exchange(text)          # get(key, field), set(...), encode()
def roll(base_string, rolls, weighted=True, keep_achievements=True, rng=random) -> dict
```

Named map controls are found by name. Other settings are located
relative to the control list, the pollution block and the end of the
data, an unfamiliar layout raises `ExchangeError`. Spoiling rate is
stored inverted, and so is Scale on the Terrain tab's Scale/Coverage
rows (stored as frequency). `config/rolls.yaml` holds each setting's range (as
multipliers of the user's value), harder direction and achievement flag.
Notched sliders have the full 17% to 600% range, only landing on notches,
held in by a bell curve (`SLIDER_SPREAD`). Keep Achievements leaves a
protected setting alone at `KEEP_UNCHANGED_CHANCE`, otherwise moves it
only the harder way.
The pasted string is kept in `last_roll.yaml` so it never ships.

## Per-module `editor.py` — brief

Thin wiring layers, not independent logic: one function per top-level
data file, building the right `columns` list for `EditableTableDialog`
(or `ToggleGridDialog` for Dota/Pokémon's large rosters), plus a
closure for nested data via `extra_action`. Nothing here is worth a
signature list beyond what's already implied by `EditableTableDialog`/
`ToggleGridDialog`'s own contracts above — read the specific module's
`editor.py` directly if modifying one, they're all short.

## Per-module `ui.py` — brief

Usual shape: title → `VersionBadge` → tool row → filter/settings row →
result panel (`SlotMachine` per independently-revealed result,
`FadeLabel` for a secondary fade-in reveal) → Clear/Roll footer.
`_do_roll()` reads UI state, computes `locked_*` args from the last
result, calls the matching `roller.py` function, updates display
widgets. The interesting logic is entirely in `roller.py`, by design.

Where modules differ today:

| | Modules |
|---|---|
| Single "Manage Config" button (`open_manage_menu`) | WoW, PoE1, PoE2, Last Epoch, Fallout 4, Torchlight, Dota 2, Pokémon, Diablo II, Factorio |
| Separate tool buttons | Grim Dawn, Hero Siege, RimWorld |
| Lock overlay in the result (`show_lock=True`) | WoW, Last Epoch, Torchlight, Dota 2, Pokémon, Diablo II |
| Lock checkboxes | PoE1, PoE2, Grim Dawn, Hero Siege |
| "Options" dialog (`open_options_dialog`) | WoW |

## Per-module `module.py`

Same shape everywhere: a `Module(GameModule)` class with every base
field set explicitly, `CONFIG_DIR`/`ASSETS_DIR` constants built via
`get_app_root() / "modules" / "<id>" / "config"` (not
`Path(__file__).parent`, see `core/paths.py`), and `get_widget()`
returning `SomeWidget(config_dir=CONFIG_DIR, assets_dir=ASSETS_DIR,
parent=parent)`. Nothing else on these classes.

Window sizes are meant to be measured via `sizeHint()`. Dota 2, PoE1,
Pokémon and Torchlight Infinite still carry an `# Unmeasured
placeholder` comment, and Diablo II's was measured with a fallback font
(see TODO.md).
