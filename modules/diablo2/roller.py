"""
modules/diablo2/roller.py

Pure roll logic for the Diablo II family (D2/LoD, D2R, Project Diablo 2,
Path of Diablo, ...). No UI code here.

Roll shape: 1 class, then 1 skill from THAT class's own skill list --
both drawn from whichever ruleset is active. A "ruleset" is one YAML
file under config/rulesets/ (the filename stem is its display name),
because the games in this family differ in which classes exist at all
(D2R's Warlock) and in what each class's skill list actually contains
(modded skills), so there's no single shared class/skill pool to roll
from. Same idea as WoW's rulesets, simplified: a ruleset here is just a
list of classes, each with a nested list of skills.

    classes:
      - name: "Sorceress"
        excluded: false
        skills:
          - name: "Fire Ball"
            excluded: false

Only the class is lockable. A skill belongs to exactly one class, so
"lock the skill" would also pin the class, which with only two results
rolled leaves nothing to reroll -- a lock with no effect. Locking the
class and rerolling the skill within it is the one useful combination.
"""

import random
from pathlib import Path

import yaml


# ── Rulesets ─────────────────────────────────────────────────────────────

def discover_rulesets(rulesets_dir: Path) -> list[str]:
    """Ruleset names = filename stems of every *.yaml in rulesets_dir,
    sorted case-insensitively. Empty list if the folder doesn't exist."""
    rulesets_dir = Path(rulesets_dir)
    if not rulesets_dir.exists():
        return []
    return sorted((p.stem for p in rulesets_dir.glob("*.yaml")), key=str.lower)


def load_ruleset(rulesets_dir: Path, ruleset_name: str) -> list[dict]:
    """Returns that ruleset's class list, or [] if the file's missing or
    empty -- an unpopulated skeleton is a normal state, not an error."""
    path = Path(rulesets_dir) / f"{ruleset_name}.yaml"
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("classes", []) or []


def save_ruleset(rulesets_dir: Path, ruleset_name: str, classes: list[dict]) -> None:
    """Reads the existing file first and only replaces its `classes` key,
    so any other top-level key someone hand-added to a ruleset file
    survives an in-app save instead of being silently dropped."""
    rulesets_dir = Path(rulesets_dir)
    rulesets_dir.mkdir(parents=True, exist_ok=True)
    path = rulesets_dir / f"{ruleset_name}.yaml"
    data = {}
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    data["classes"] = classes
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)


# ── Settings ─────────────────────────────────────────────────────────────

def load_settings(path: Path) -> dict:
    """`ruleset` is None until one's been picked (the UI falls back to
    the first discovered ruleset); remember_last_roll defaults on."""
    if Path(path).exists():
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    else:
        data = {}
    return {
        "ruleset": data.get("ruleset"),
        "remember_last_roll": data.get("remember_last_roll", True),
    }


def save_settings(path: Path, settings: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(settings, f, sort_keys=False)


# ── Roll logic ───────────────────────────────────────────────────────────

def _enabled_skills(cls: dict) -> list[str]:
    return [s["name"] for s in cls.get("skills", []) if not s.get("excluded", False)]


def roll(classes: list[dict], locked_class: str | None = None) -> dict:
    """
    Returns {"class": str, "skill": str|None, "warning": str|None}
    or {"error": str} if no class is enabled at all.

    With no lock, the class is drawn only from classes that still have
    at least one non-excluded skill, so a class that's mid-data-entry
    (no skills yet) can't land a roll with nothing to show. If NO class
    has a skill, falls back to any enabled class and reports it.

    A locked class that isn't available anymore (excluded since the last
    roll, or the ruleset changed) is NOT silently dropped: a fresh class
    is rolled and the warning says so -- a lock that quietly vanishes is
    a bug, not a limitation (see CONVENTIONS.md's locking rules).
    """
    enabled = [c for c in classes if not c.get("excluded", False)]
    if not enabled:
        return {"error": "No classes enabled in this ruleset. Check Manage Config > Classes."}

    warnings = []
    by_name = {c["name"]: c for c in enabled}

    chosen = None
    if locked_class:
        chosen = by_name.get(locked_class)
        if chosen is None:
            warnings.append(f'Locked class "{locked_class}" isn\'t available in this ruleset, rolled a new one.')

    if chosen is None:
        with_skills = [c for c in enabled if _enabled_skills(c)]
        chosen = random.choice(with_skills or enabled)

    skills = _enabled_skills(chosen)
    if skills:
        skill = random.choice(skills)
    else:
        skill = None
        warnings.append(f"No non-excluded skills available for {chosen['name']}.")

    return {
        "class": chosen["name"],
        "skill": skill,
        "warning": " ".join(warnings) or None,
    }