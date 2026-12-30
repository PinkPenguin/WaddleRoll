# WaddleRoll — Visual Identity

Purely visual facts, one section per module: hex palette, font, panel/
border shape, what makes it deliberately distinct from every other
module. Nothing about roll logic or UI mechanics — see CODE_REFERENCE.md
for that. This document plus CONVENTIONS.md's "every module owns its
full visual identity independently, no shared visual components" rule
should be enough to redesign or restyle any single module with zero
other code in context.

Hex values and font names mirror the constants at the top of each
module's `ui.py`; if the two disagree, the code wins.

---

## World of Warcraft

- **Palette**: `BG #141110` / `BG_PANEL #1c1815` (warm near-black) —
  `GOLD #c9a84c` / `GOLD_DIM #7a6530` — `TEXT #e8ddc7` (warm parchment)
  — `WARN #d97b3d`. Plus two faction colors used only for race text:
  `ALLIANCE_BLUE #4d7fc4`, `HORDE_RED #b5453e`.
- **Font**: Palatino Linotype.
- **Panel**: `CrestPanel` — a custom-painted `QWidget`, not a styled
  `QFrame`. Solid bordered rectangle with small diagonal gold accents
  drawn at each corner.
- **Distinct from**: PoE2 also uses gold as its accent, but WoW's is
  warmer/more desaturated, paired with parchment-tone text and a serif
  book font rather than PoE2's crimson+black scheme and Cambria. The
  custom corner-accented panel is unique to WoW.

## PoE1 (Path of Exile)

- **Palette**: `BG #0b0b0c` / `BG_PANEL #18181b` (near-black, no warmth)
  — `ACCENT #9a9d9f` (muted steel-silver) / `ACCENT_DIM #55575a` —
  `TEXT #dedcd4` (warm bone-white) — `WARN #d9954e`. Skill-type tag
  colors shared with PoE2: `ITEM_SKILL_COLOR #7fb8d9`, `VAAL_SKILL_
  COLOR #e0483c`, `ASCENDANCY_SKILL_COLOR #e8c34a`.
- **Font**: Trebuchet MS.
- **Panel**: plain `QFrame`, 6px border-radius, 1px `ACCENT_DIM`
  border.
- **Distinct from**: PoE2 (same engine, same skill-tag color values,
  deliberately different module-level palette) — PoE1 is monochrome
  steel/silver where PoE2 is crimson+gold, Trebuchet MS vs Cambria.

## PoE2 (Path of Exile 2)

- **Palette**: `BG #170d0a` / `BG_PANEL #1a0f0c` (warm near-black) —
  `CRIMSON #8a1f1f` — `GOLD #c9a227` / `GOLD_DIM #6e5818` — `TEXT
  #e8ddc7` — `WARN #d99a4e`. Same skill-tag colors as PoE1.
- **Font**: Cambria.
- **Panel**: plain `QFrame`, 1px `CRIMSON` border (not gold — the
  panel border and the accent color are deliberately different hues
  here, unlike most other modules where they match).
- **Distinct from**: PoE1, see above. Also the only module whose panel
  border color isn't the same as its primary accent color.

## Hero Siege

- **Palette**: `INK #100b0a` (warm near-black, "ink/stage-shadow") /
  `BG_PANEL #1c1310` — `BLOOD #8f1616` (dried-blood red, not neon) —
  `MUSTARD #c99a2e` (sickly torch-gold) — `BONE #d8cdb8` — `ROT #7a9c4e`
  (small, sparing use — wildcard/relic moments only).
- **Font**: two-font split — `DISPLAY_FONT "Impact"` for the title
  only, `BODY_FONT "Franklin Gothic Medium"` for everything else.
- **Panel**: `TornPanel` — custom-painted, a deliberately non-rectangular
  torn/jagged-edge shape, not a rounded `QFrame`.
- **Distinct from**: everything else — the only module with a genuinely
  irregular (non-rectangular) panel silhouette, the only one splitting
  display vs. body fonts, and `ROT`'s sparing sickly-green use as a
  fourth accent (most modules stick to a 2-accent scheme) is unique to
  this module's wildcard/relic reveal moments.

## Grim Dawn

- **Palette**: `IRON #0e1210` (cold, blue-tinged near-black) /
  `BG_PANEL #181d19` — `RUST #7a3420` (deep oxidized red) / `RUST_TEXT
  #d1653d` (brightened variant reserved for text — see CONVENTIONS.md's
  contrast rule, plain `RUST` measured 2.1:1 as text and was fixed) —
  `PLAGUE #8a9c3a` (sickly yellow-green, "the tension color") — `BONE
  #c9c0a8` — `WARN #c98a3a`.
- **Font**: two-font split — `DISPLAY_FONT "Rockwell"` for the title,
  `BODY_FONT "Bahnschrift"` for everything else.
- **Panel**: `RivetedPanel` — custom-painted, a bordered rectangle with
  small drawn rivets at each corner (visually related to WoW's
  corner-accented `CrestPanel`, but rivets rather than diagonal
  accents, and iron/rust/plague rather than gold/parchment).
- **Distinct from**: RimWorld also uses an orange/rust-family accent,
  but Grim Dawn's is deliberately desaturated/muted ("not RimWorld's
  warmer orange-rust," per its own color comment) and paired with a
  cold blue-tinged near-black rather than RimWorld's neutral dark gray.

## Last Epoch

- **Palette**: `BG #160b1a` / `BG_PANEL #241030` (dark purple) — `PINK
  #e0679a` / `PINK_DIM #7a3a58` — `BRONZE #c08a4e` / `BRONZE_DARK
  #7a5230` — `TEXT #e8d9e8` — `WARN #d99a4e`.
- **Font**: Georgia.
- **Panel**: plain `QFrame`, 10px border-radius, 1px `BRONZE_DARK`
  border — one of the larger radius values in the project, giving it a
  noticeably softer/rounder silhouette than most.
- **Distinct from**: the purple/pink + bronze combination and Georgia
  serif don't overlap with any other module. Its 10px radius is among
  the roundest of the plain-`QFrame` panels (only Pokémon's 14px and
  Dota 2's 12px are bigger).

## Fallout 4

- **Palette**: `BG #0a0f0a` (near-black, green-tinged) — `GREEN
  #4aff91` / `GREEN_DIM #2a8a4a` / `GREEN_DARK #163320` — `AMBER
  #ffb347` — `WHITE #d4f0d4` (green-tinged, not pure white) — `BORDER
  #1e3a1e`.
- **Font**: Courier New — the only monospace font in the project.
- **Panel**: no rounded/bordered `QFrame` container at all — sections
  sit directly in the layout with simple 1px borders, no radius. This
  is deliberate: the Pip-Boy/terminal aesthetic calls for sharp, flat
  edges, not a soft rounded panel. In-content checkboxes are custom
  `[X] Label` text toggles rather than real `QCheckBox`es, for the same
  terminal-text reason.
- **Distinct from**: every other module — the only monochrome-green
  terminal aesthetic, the only monospace font, the only one without any
  rounded panel shape at all. Explicitly excluded from the shared
  contrast/legibility visual pass other modules got, and from the
  lock-into-slot-machine redesign — kept exactly as-is by request both
  times.

## Torchlight Infinite

- **Palette**: `BG #0a0e18` / `BG_PANEL #121a2a` (cold dark blue) —
  `ACCENT #2ee6d6` (bright teal/cyan) / `ACCENT_DIM #1a6b68` — `TEXT
  #dceef0` — `WARN #e8a34e`.
- **Font**: Verdana.
- **Panel**: plain `QFrame`, 2px border-radius (nearly flat — one of
  the smallest radius values in the project), 1px `ACCENT` border.
- **Distinct from**: the only module using a bright cyan/teal accent —
  no other module's primary accent color is in that hue family at all.

## Dota 2

- **Palette**: `BG #0a0c14` / `BG_PANEL #121525` (cold dark blue-black)
  — `ACCENT #4d7dff` (bright blue) / `ACCENT_DIM #2a3d73` — `TEXT
  #dde3f5` — `WARN #e8a34e`.
- **Font**: Calibri.
- **Panel**: plain `QFrame`, 12px border-radius, 1px `ACCENT_DIM`
  border — one of the rounder panels in the project.
- **Distinct from**: Torchlight Infinite is also a cold dark-blue
  palette, but Dota's accent is a saturated blue rather than
  Torchlight's cyan/teal, and its panel is considerably rounder (12px
  vs. Torchlight's near-flat 2px).

## Pokémon

- **Palette**: the only light-background module. `BG #f2ede3` (warm
  ivory, not stark white) / `BG_PANEL #fffdf8` — `ACCENT #e3350d`
  (Poké Ball red) / `ACCENT_DIM #8f2308` — `TEXT #241f1b` (near-black,
  warm-toned) — `HOVER_TEXT #fdf8f0` (light text, for use on a filled
  `ACCENT_DIM` background) — `WARN #a9540c` (deliberately more
  saturated than other modules' warn colors — "needs to hold up
  against a light background," per its own color comment) —
  `BORDER_SOFT #c4b8a4` (muted tan, used for stepper fill/hover and the
  lock checkbox indicator specifically, so the panel and Roll button
  remain the only elements with a real border/fill).
- **Font**: Tahoma.
- **Panel**: plain `QFrame`, 14px border-radius — the roundest panel in
  the project — no visible border, just a filled rounded rectangle.
- **Distinct from**: every other module — the only light-mode palette
  in the entire project. `HOVER_TEXT` existing at all is unique to
  Pokémon, a direct consequence of being the one module where a filled
  dark accent needs a *light* (not dark) text color on top of it.

## RimWorld

- **Palette**: `BG #1a1a1c` / `BG_PANEL #242426` (neutral dark gray,
  no color cast) — `ACCENT #c97b3d` (orange-rust) / `ACCENT_DIM
  #7a4a22` — `TEXT #e0ddd6` — `WARN #d94f4f`.
- **Font**: Century Gothic.
- **Panel**: two different frame treatments in the same module —
  `slot_frame` (per-roll result container) at 8px border-radius with a
  border, `ideology_panel` (holds the resolved precepts list) with no
  border or radius at all, just a translucent filled background.
- **Distinct from**: Grim Dawn also uses an orange/rust accent, but
  RimWorld's is warmer and paired with a neutral (not blue-tinged)
  dark gray background, versus Grim Dawn's deliberately desaturated
  rust on a cold iron-blue near-black.

## Diablo II

- **Palette**: `BG #1a0c12` / `BG_PANEL #241118` (oxblood-black) —
  `RUBY #e0284f` (Diablo's health-orb red; border/fill only, never small
  text) / `RUBY_TEXT #f2587a` (brightened for text, 5.5:1 on the panel) /
  `RUBY_DEEP #b01e3c` (ROLL button fill, 5.7:1 under its label) /
  `RUBY_DIM #6b1426` (panel outer frame) — `ASH #9aa3b2` (cold slate,
  secondary text, 7:1) / `ASH_DIM #4b5261` (inner frame line, idle reel
  labels) — `TEXT #e4dfd6` — `BTN_TEXT #f0ebe0` — `WARN #e5a63a`.
- **Font**: Constantia (single font throughout).
- **Panel**: `StonePlate` — a custom-painted `QWidget`: a double frame
  with chamfered (cut) corners, an octagonal silhouette. Outer 2px
  `RUBY_DIM` line plus a thinner inset `ASH_DIM` line; fill made
  translucent via `QColor.setAlpha`.
- **Distinct from**: picked by measurement (CIE76 delta-E against every
  existing accent), not by eye. The first-instinct molten "ember" orange
  measured 13.9 from Pokémon's accent and 19.5 from Grim Dawn's
  `RUST_TEXT`, so it was dropped; ruby sits 29+ from all of them
  (nearest: Hero Siege's `BLOOD`, a much darker red). Two colors in
  tension, hot ruby against cold ash, with no gold at all since WoW,
  PoE2 and Hero Siege already hold that hue. The near-black background
  is closest to PoE2's (delta-E ~5) — near-blacks are all close to each
  other, so the identity comes from accent, panel and font. The
  chamfered double frame is structurally different from WoW's corner
  accents, Hero Siege's torn edge and Grim Dawn's rivets.

---

## Factorio

- **Palette**: `BG #12140f` / `BG_PANEL #1b1e16` (olive charcoal),
  `BG_FIELD #0c0e09`, `LIME #a8e03a` / `LIME_DIM #4d661c`, `TEXT
  #e3e6da` / `TEXT_DIM #9ba290`, `WARN #e8a640`.
- **Font**: Corbel (Consolas for the exchange strings).
- **Panel**: `HazardPlate`, custom-painted, square edges with a diagonal
  hazard-stripe band along the top.
- **Distinct from**: lime is 41+ CIE76 delta-E from every other accent.
  Factorio's own orange was avoided, RimWorld and Pokémon sit too near.

---

## Cross-module notes

- **Light vs. dark**: Pokémon is the only light-background module.
  Every other module is a dark near-black background with a bright
  accent — Pokémon's whole palette had to be built the other direction
  (dark text on light, a light hover-text color for filled accents)
  specifically because of this.
- **Custom-painted (non-rectangular or non-`QFrame`) panels**: WoW
  (`CrestPanel`), Hero Siege (`TornPanel`), Grim Dawn (`RivetedPanel`),
  Diablo II (`StonePlate`).
  Every other module uses a plain `QFrame` with CSS border-radius —
  the radius value itself varies quite a bit (Torchlight's near-flat
  2px up to Pokémon's 14px), but the underlying shape is always a
  plain rounded rectangle.
- **Split display/body fonts**: only Hero Siege and Grim Dawn do this
  (one font for the title, another for everything else). Every other
  module uses a single font throughout.
- **Monospace**: only Fallout 4 (Courier New). Every other module uses
  a proportional font.
- **Fully flat, no rounded panel at all**: only Fallout 4 — a
  deliberate match to its Pip-Boy terminal aesthetic, not an oversight.
