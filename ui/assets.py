"""
ui/assets.py

Generic named-asset lookup, used both for per-module assets
(modules/<name>/assets/) and launcher-wide ones (the top-level assets/
folder -- background/logo for the picker screen itself, not tied to
any specific game).

Convention: fixed, predictable base names -- same "generic name for a
fixed slot" pattern already used for config files (settings.yaml,
last_roll.yaml, etc.) -- so no lookup table is ever needed, and adding
art later is just dropping a correctly-named file in place, not
touching any code.

Per-module (modules/<name>/assets/):
  card_old.png / card.jpg              -- picker screen thumbnail
  background.png / background.jpg  -- module UI's full background
  custom_background.*              -- picked with "Load background", wins over
                                      background.*, delete it to go back
  title.png / title.jpg            -- reserved, not decided whether this happens at all

Launcher-wide (top-level assets/, not under any module):
  background.png / background.jpg  -- picker screen's own background
  logo.png / logo.jpg              -- replaces the "WADDLEROLL" text title when present

Either extension works: PNG checked first (better for line art or
anything needing transparency), falling back to JPG/JPEG. Returns None
if neither exists -- these are being added one at a time, so callers
must fall back to their existing plain rendering in that case, not
crash or show a broken image.

find_module_background()/find_module_card() additionally respect the
per-module ignore_background/ignore_card settings in
core/launcher_settings.py -- these derive the module id directly from
assets_dir's own path shape (modules/<id>/assets), so a module's ui.py
doesn't need to pass its id separately just for this.
"""

from pathlib import Path

from core.launcher_settings import load_module_visual_settings


def find_asset(assets_dir: Path, base_name: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg"):
        candidate = assets_dir / f"{base_name}{ext}"
        if candidate.exists():
            return candidate
    return None


def find_background_art(assets_dir: Path) -> Path | None:
    """A module's background file, whether or not it's switched off."""
    return find_asset(assets_dir, "custom_background") or find_asset(assets_dir, "background")


def set_custom_background(assets_dir: Path, source: Path) -> Path:
    """Copies source in as this module's custom background, replacing an
    earlier custom one. The module's own background.* is never touched."""
    source = Path(source)
    target = assets_dir / f"custom_background{source.suffix.lower()}"
    data = source.read_bytes()          # before removing anything, source may be the old one
    assets_dir.mkdir(parents=True, exist_ok=True)
    for ext in (".png", ".jpg", ".jpeg"):
        (assets_dir / f"custom_background{ext}").unlink(missing_ok=True)
    target.write_bytes(data)
    return target


def find_module_background(assets_dir: Path | None) -> Path | None:
    if not assets_dir:
        return None
    module_id = assets_dir.parent.name
    if load_module_visual_settings(module_id)["ignore_background"]:
        return None
    return find_background_art(assets_dir)


def find_module_card(assets_dir: Path | None) -> Path | None:
    if not assets_dir:
        return None
    module_id = assets_dir.parent.name
    if load_module_visual_settings(module_id)["ignore_card"]:
        return None
    return find_asset(assets_dir, "card")