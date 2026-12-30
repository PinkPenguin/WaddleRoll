# WaddleRoll

Python + PySide6 desktop launcher that hosts build randomizers for games (WoW, Diablo II, PoE1/2, Dota 2, Fallout 4, and others; see ARCHITECTURE.md for the full list). Sole developer: Alen (gamertag PinkPenguin / PNGN). Target platform is Windows, shipped as a PyInstaller build (Python 3.14 at last check).

## Reference docs

Six docs in `docs/` hold the project knowledge. They are long, so read them on demand instead of up front.

- `docs/ARCHITECTURE.md`: structure, packaging, config system, new-module checklist, Qt gotchas. **Read before adding a module or touching `core/` or `ui/`.**
- `docs/CONVENTIONS.md`: decision rules for data, locks, config. **Read before changing roller or config behavior.**
- `docs/CODE_REFERENCE.md`: file, signature and one-line purpose per file. Use it to find things instead of grepping blindly.
- `docs/VISUAL_IDENTITY.md`: per-module palettes and fonts. Read before any styling work.
- `docs/TODO.md`: open items, source of truth for what is pending.
- `docs/COLLABORATION.md`: how to work with Alen (summarized below).

## Run, build, test

- Run from the repo root: `python main.py`
- Build: `pyinstaller WaddleRoll.spec` (add `--clean` if the cache is stale). The spec picks up new modules by itself.
- The build is a folder build. **Run `dist\WaddleRoll\WaddleRoll.exe`, never anything under `build\`.** The exe in `build\` is an intermediate and fails with "Failed to load Python DLL".
- `ensure_resources_extracted()` never overwrites existing files next to the exe. To test a changed bundled config, delete the old copy beside the exe or run from a fresh folder.
- Headless Qt checks work with `QT_QPA_PLATFORM=offscreen`. Anything that depends on real fonts or window geometry needs a real window. You run on the real machine, so measure there, e.g. `sizeHint()` for window sizes.

## How modules work

- A module is `modules/<id>/{__init__,roller,editor,ui,module}.py` plus `config/*.yaml`. `core/discovery.py` finds `module.py` and instantiates the class literally named `Module(GameModule)`.
- A new module never needs changes to `core/` or `ui/main_window.py`. The checklist is in ARCHITECTURE.md.
- `roller.py` is pure logic: no UI imports, `load_*`/`save_*` per YAML file, and a `roll()` that returns a plain dict.
- Config and user data live next to the exe, resolved with `get_app_root()`. Never use `__file__` for this.
- Reuse the shared components (`SlotMachine`, `LockToggle`, `FadeLabel`, `open_manage_menu`, `open_options_dialog`, `EditableTableDialog`, `ToggleGridDialog`) before writing new UI.

## Rules that must hold

- Use `excluded: true` in config instead of deleting entries.
- **Never fabricate game data.** If real data isn't confirmed, ship an empty skeleton with a comment.
- A missing setting means the permissive default.
- Never silently drop a stale lock. Warn and reroll.
- Never migrate a lock treatment partway within a module. Keep every lock in a module in one style.
- Each module owns its visual identity: a palette and font distinct from every other module. Check contrast (WCAG) and distance from other accents with a measurement, not by eye.
- YAML names containing colons must be double-quoted.
- Qt: scope every stylesheet to a selector (`QWidget#name`), because an unscoped rule cascades into children. Never cache a `QGraphicsEffect` or its animation across calls (C++ ownership crash). The rest of the gotchas are in ARCHITECTURE.md.

## Working with Alen

- **Do all work inside the project folder**, including temporary files, backups and previews. Anything that has to go elsewhere, such as the Start menu, is Alen's to move.
- **Git commit messages are a single line, with no body and no trailers, with no exceptions.** Don't offer to split a large diff into several commits.
- If a file needed to verify something is missing, ask for it. Don't build a mock-up to test against.
- Verify, don't assert. Say plainly what is confirmed, what is inferred, and what is a guess. Don't fill a gap with a plausible answer.
- If you find a problem outside the requested scope, flag it and leave it unfixed, unless Alen asks.
- If Alen corrects you, revert completely, not partially.
- Ask a question only when the answer changes what gets built and a wrong guess is expensive. For cheap choices such as a font, duration or color, pick a sane default and say so.
- Match house style from the real reference material, e.g. release notes: use commas, no em-dashes inside bullets.
- Update the affected reference docs when you change structure or behavior, but don't rewrite unrelated sections.
