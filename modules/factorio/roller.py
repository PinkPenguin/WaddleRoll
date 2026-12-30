"""
modules/factorio/roller.py

Reads a Factorio map exchange string, rolls some of its settings, and
writes it back. Everything not rolled passes through byte for byte.

The string is ">>>" + base64(zlib(body + crc32(body))) + "<<<", and body
starts with the game version. The layout below was worked out from real
2.1.25 exports by changing values and reading them back in game, so only
2.1 strings are accepted. Offsets are found relative to the control list
and the pollution block rather than fixed, and every read is validated:
an unfamiliar layout is refused instead of being written to blindly.
"""

import base64
import binascii
import math
import random
import struct
import zlib
from pathlib import Path

import yaml

SUPPORTED_VERSIONS = [(2, 1)]

CONTROL_FIELDS = ["frequency", "size", "richness"]

# The notches on the game's map sliders (named controls and starting area),
# shown in game as 17%, 25%, 33% ... 600%. Rolls only ever land on these.
SLIDER_STEPS = [1 / 6, 1 / 4, 1 / 3, 1 / 2, 3 / 4, 1, 4 / 3, 3 / 2, 2, 3, 4, 6]
CONTROL_MIN, CONTROL_MAX = SLIDER_STEPS[0], SLIDER_STEPS[-1]

# Settings that aren't named controls.
# key: (struct format, display scale, display decimals, unit)
# display value = stored value * scale
SCALARS = {
    "starting_area": ("<f", 100, 0, "%"),
    "pollution_diffusion": ("<d", 100, 0, "%"),
    "pollution_absorption": ("<d", 100, 0, "%"),
    "pollution_attack_cost": ("<d", 100, 0, "%"),
    "evolution_time": ("<d", 1e7, 0, ""),
    "evolution_destroy": ("<d", 1e5, 0, ""),
    "evolution_pollution": ("<d", 1e7, 0, ""),
    "expansion_min_distance": ("<I", 1, 0, ""),
    "expansion_max_distance": ("<I", 1, 0, ""),
    "pollution_tree_damage_min": ("<d", 1, 0, ""),
    "pollution_tree_absorbed": ("<d", 1, 0, ""),
    "expansion_group_factor": ("<d", 1, 1, ""),
    "expansion_min_cooldown": ("<I", 1 / 3600, 0, " min"),
    "expansion_max_cooldown": ("<I", 1 / 3600, 0, " min"),
    "tech_price": ("<d", 1, 1, "x"),
    "spoil_rate": ("<d", 100, 0, "%"),       # stored inverted, see Exchange
    "asteroid_rate": ("<d", 100, 0, "%"),
}

# Stored as a time multiplier: 1.5 in the string shows as 67% in game.
INVERTED = {"spoil_rate"}


class ExchangeError(ValueError):
    pass


class Exchange:
    """A decoded exchange string. get()/set() use game-facing values
    (before display scaling), so inversion is handled in here."""

    def __init__(self, text: str):
        compact = "".join((text or "").split())
        if not (compact.startswith(">>>") and compact.endswith("<<<")):
            raise ExchangeError("That isn't a map exchange string (it should start with >>> and end with <<<).")
        try:
            data = zlib.decompress(base64.b64decode(compact[3:-3], validate=True))
        except (binascii.Error, zlib.error, ValueError):
            raise ExchangeError("The string is damaged or incomplete. Copy it from the game again.")
        if len(data) < 16 or zlib.crc32(data[:-4]) != struct.unpack("<I", data[-4:])[0]:
            raise ExchangeError("The string's checksum doesn't match. Copy it from the game again.")

        self.body = bytearray(data[:-4])
        self.version = struct.unpack_from("<4H", self.body, 0)
        if self.version[:2] not in SUPPORTED_VERSIONS:
            supported = ", ".join(f"{a}.{b}" for a, b in SUPPORTED_VERSIONS)
            raise ExchangeError(f"Version {self.version_text} isn't supported yet (only {supported}).")

        try:
            self._locate()
        except (IndexError, struct.error, UnicodeDecodeError):
            raise ExchangeError("This string's layout isn't recognised.")

    @property
    def version_text(self) -> str:
        return ".".join(str(n) for n in self.version[:3])

    # ── Layout ───────────────────────────────────────────────────────

    def _require(self, condition):
        if not condition:
            raise ExchangeError("This string's layout isn't recognised.")

    def _locate(self):
        b = self.body
        self.controls = {}
        pos = 9                                   # version + 1 flag byte
        count, pos = b[pos], pos + 1
        for _ in range(count):
            length = b[pos]
            name = bytes(b[pos + 1:pos + 1 + length]).decode("utf-8")
            pos += 1 + length
            self.controls[name] = pos
            pos += 12
        controls_end = pos

        self.offsets = {}
        area = controls_end + 38
        self._require(CONTROL_MIN - 0.01 <= struct.unpack_from("<f", b, area)[0] <= CONTROL_MAX + 0.01)
        self.offsets["starting_area"] = area

        # Pollution: ten optional doubles in a row, each with a 1 byte
        # "present" flag, between the pollution and evolution on/off values
        # (flag + bool). That shape is the anchor; another block further on
        # also has long runs of flags, so the neighbours matter.
        matches = [p for p in range(controls_end, len(b) - 93)
                   if all(b[p + 9 * i] == 1 for i in range(10))
                   and b[p - 2] == 1 and b[p - 1] in (0, 1)
                   and b[p + 90] == 1 and b[p + 91] in (0, 1) and b[p + 92] == 1]
        self._require(len(matches) == 1)
        pos = matches[0]

        def optional(fmt):
            nonlocal pos
            self._require(b[pos] == 1)
            at = pos + 1
            pos = at + struct.calcsize(fmt)
            return at

        pollution = [optional("<d") for _ in range(10)]
        self.offsets["pollution_diffusion"] = pollution[0]
        self.offsets["pollution_absorption"] = pollution[2]
        self.offsets["pollution_attack_cost"] = pollution[9]
        self.offsets["pollution_tree_damage_min"] = pollution[5]
        self.offsets["pollution_tree_absorbed"] = pollution[8]

        optional("<B")                            # evolution enabled
        for key in ("evolution_time", "evolution_destroy", "evolution_pollution"):
            self.offsets[key] = optional("<d")

        optional("<B")                            # expansion enabled
        self.offsets["expansion_max_distance"] = optional("<I")
        self.offsets["expansion_min_distance"] = optional("<I")
        for _ in range(2):
            optional("<I")
        for _ in range(5):
            optional("<d")
        for _ in range(2):
            optional("<I")
        self.offsets["expansion_group_factor"] = optional("<d")
        self.offsets["expansion_min_cooldown"] = optional("<I")
        self.offsets["expansion_max_cooldown"] = optional("<I")

        # Difficulty settings sit at the end, so they're counted back from it.
        end = len(b)
        self._require(b[end - 14] == 1 and b[end - 5] == 1)
        for key, back in (("tech_price", 30), ("spoil_rate", 22), ("asteroid_rate", 13)):
            self._require(0 < struct.unpack_from("<d", b, end - back)[0] <= 1000)
            self.offsets[key] = end - back

    # ── Values ───────────────────────────────────────────────────────

    def get(self, key: str, field: str = None) -> float:
        if field is not None:
            return struct.unpack_from("<f", self.body, self.controls[key] + 4 * CONTROL_FIELDS.index(field))[0]
        value = struct.unpack_from(SCALARS[key][0], self.body, self.offsets[key])[0]
        return 1 / value if key in INVERTED and value else value

    def set(self, key: str, value: float, field: str = None):
        if field is not None:
            struct.pack_into("<f", self.body, self.controls[key] + 4 * CONTROL_FIELDS.index(field), value)
            return
        fmt = SCALARS[key][0]
        if key in INVERTED:
            value = 1 / value
        struct.pack_into(fmt, self.body, self.offsets[key], round(value) if fmt == "<I" else value)

    def encode(self) -> str:
        data = bytes(self.body) + struct.pack("<I", zlib.crc32(bytes(self.body)))
        return ">>>" + base64.b64encode(zlib.compress(data, 9)).decode("ascii") + "<<<"


# ── Config ───────────────────────────────────────────────────────────

def load_rolls(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("rolls", [])


def save_rolls(path: Path, rolls: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump({"rolls": rolls}, f, sort_keys=False, allow_unicode=True)


def load_settings(path: Path) -> dict:
    if not Path(path).exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_settings(path: Path, settings: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(settings, f, sort_keys=False)


# ── Rolling ──────────────────────────────────────────────────────────

# How often Keep Achievements leaves an achievement setting alone.
KEEP_UNCHANGED_CHANCE = 0.65


# Spread of the bell curve (in log space) that weights the notched sliders.
# Their range is the whole slider, so this is what keeps most rolls close
# to your value: about 1 in 3 lands beyond 75%..150%, under 1 in 40 at 400%
# or further.
SLIDER_SPREAD = 0.6


def _bell(low: float, high: float, rng) -> float:
    """A normal draw around 0, redrawn until it fits inside low..high."""
    while True:
        value = rng.gauss(0.0, SLIDER_SPREAD)
        if low <= value <= high:
            return value


def _factor(entry: dict, weighted: bool, keep: bool, rng, notched: bool) -> float:
    """Multiplier applied to the value in the user's own string. Worked in
    log space so that x0.5 and x2 count as equally big steps."""
    low, high = math.log(entry.get("low", 1.0)), math.log(entry.get("high", 1.0))
    if keep and entry.get("achievement"):
        harder = entry.get("harder")
        if harder not in ("higher", "lower") or rng.random() < KEEP_UNCHANGED_CHANCE:
            return 1.0
        if notched:
            step = abs(_bell(-high if harder == "higher" else low,
                             high if harder == "higher" else -low, rng))
            return math.exp(step if harder == "higher" else -step)
        # Squaring makes small steps much more common than big ones.
        return math.exp((high if harder == "higher" else low) * rng.random() ** 2)
    if weighted and notched:
        return math.exp(_bell(low, high, rng))
    if weighted:
        return math.exp(rng.triangular(low, high, 0.0))
    return math.exp(rng.uniform(low, high))


def _roll_value(stored: float, entry: dict, key: str, field, weighted, keep, rng):
    """Returns (new_value, old_text, new_text), or None if unchanged."""
    if field is None:
        _, scale, decimals, unit = SCALARS[key]
    else:
        scale, decimals, unit = 100, 0, "%"

    notched = field is not None or key == "starting_area"
    factor = _factor(entry, weighted, keep, rng, notched)
    if factor == 1.0 or stored <= 0:
        return None
    if field is not None or key == "starting_area":
        return _snap(stored, factor, entry, keep)
    shown = round(stored * factor * scale, decimals)

    # Rounding must never carry a Keep Achievements value to the easy side.
    old_shown = stored * scale
    if keep and entry.get("achievement"):
        shown = max(shown, old_shown) if entry["harder"] == "higher" else min(shown, old_shown)

    step = 10 ** -decimals
    if abs(shown - old_shown) < step / 2:
        return None
    return shown / scale, f"{old_shown:.{decimals}f}{unit}", f"{shown:.{decimals}f}{unit}"


def _snap(stored: float, factor: float, entry: dict, keep: bool):
    """Nearest slider notch to the rolled value, measured in log space.
    Under Keep Achievements only notches on the harder side count."""
    notches = SLIDER_STEPS
    if keep and entry.get("achievement"):
        if entry["harder"] == "higher":
            notches = [s for s in notches if s >= stored - 1e-4]
        else:
            notches = [s for s in notches if s <= stored + 1e-4]
    if not notches:
        return None
    target = math.log(stored * factor)
    value = min(notches + [stored], key=lambda s: abs(math.log(s) - target))
    if abs(value - stored) < 1e-4:
        return None
    return value, f"{stored * 100:.0f}%", f"{value * 100:.0f}%"


def roll(base_string: str, rolls: list[dict], weighted: bool = True,
         keep_achievements: bool = True, rng=random) -> dict:
    try:
        exchange = Exchange(base_string)
    except ExchangeError as e:
        return {"error": str(e)}

    changes = []
    for entry in rolls:
        if entry.get("excluded", False):
            continue
        key = entry.get("key")
        if key in exchange.controls:
            fields = entry.get("fields", CONTROL_FIELDS)
        elif key in exchange.offsets:
            fields = [None]
        else:
            continue                              # not in this string
        for field in fields:
            # Scale/Coverage rows: the game shows Scale as 1/frequency, so
            # roll the number the player sees and store its inverse.
            scaled = entry.get("scale_coverage", False)
            inverse = scaled and field == "frequency"
            stored = exchange.get(key, field)
            if inverse and stored > 0:
                stored = 1 / stored
            result = _roll_value(stored, entry, key, field, weighted, keep_achievements, rng)
            if result is None:
                continue
            value, old_text, new_text = result
            exchange.set(key, 1 / value if inverse else value, field)
            label = field
            if scaled:
                label = {"frequency": "scale", "size": "coverage"}.get(field, field)
            elif entry.get("continuity") and field == "size":
                label = "continuity"
            changes.append({
                "group": entry.get("group", "Other"), "name": entry.get("name", key),
                "field": label or "", "old": old_text, "new": new_text,
            })

    # A minimum above its maximum would be nonsense.
    for low_key, high_key in (("expansion_min_cooldown", "expansion_max_cooldown"),
                              ("expansion_min_distance", "expansion_max_distance")):
        if exchange.get(low_key) > exchange.get(high_key):
            exchange.set(low_key, exchange.get(high_key))

    return {
        "string": exchange.encode(),
        "version": exchange.version_text,
        "weighted": weighted,
        "keep_achievements": keep_achievements,
        "changes": changes,
    }
