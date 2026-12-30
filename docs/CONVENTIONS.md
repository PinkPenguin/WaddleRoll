# WaddleRoll — Conventions

Decision rules, not facts about what exists (that's ARCHITECTURE.md) and
not rules about how work gets done (that's COLLABORATION.md). This is
the checklist that prevents re-litigating the same design argument in a
future session. Add to it whenever a real back-and-forth
settles something that isn't written anywhere yet — that's the actual
trigger for a new entry here, not "this seems like a good rule."

## Data

- `excluded: true` over deletion, everywhere, always. Never remove an
  item from a config file to take it out of rotation.
- Never fabricate real game data. Where accurate data isn't confirmed,
  ship an empty/placeholder skeleton with a comment explaining the
  expected shape — a plausible-looking guess is worse than an admitted
  gap.
- Tag matching (anything compared against a `tags`/`requires` list) is
  always case-insensitive and whitespace-trimmed. A real bug shipped
  once from `"Fire"` vs `"fire"` silently producing zero matches, no
  error.
- YAML: any `name:` value containing a colon must be double-quoted, or
  the *whole file* fails to parse, not just that entry. Tell any
  data-generating tool (an LLM, a script) to double-quote every name
  value as a blanket rule rather than case-by-case.
- `settings.yaml` is for preferences: rarely changes, user-set,
  independent of any specific roll (wildcard chance, filter defaults,
  `remember_last_roll`, a module-level `roll_options.yaml` for "what
  gets rolled at all" toggles). Roll/output data (the last roll, roll
  history) is always its own file — never mixed into settings, even
  though both are "small YAML the module reads on launch."

## Locking

- Locking is symmetric wherever the data model allows it: locking
  result A should restrict result B to options compatible with A, not
  "roll A freely and hope whatever B happens to need still lines up."
  A lock that gets silently discarded because the *other* half of a
  pair wasn't also locked is a bug, not an acceptable limitation — this
  was found and fixed once (WoW's race/class) and found-but-not-yet-
  fixed at least once more (Last Epoch's notable/skill) elsewhere.
- Before giving something a lock at all, check what the roller
  function's own signature actually supports locking. Not every result
  is independently lockable — some are one atomic unit with no
  parameter to separate them (Torchlight's hero+trait pair), some are
  entirely derived from another result with no lock of their own at
  all (WoW's spec, PoE1/PoE2's ascendancy *skill flag* as distinct from
  the ascendancy *class* roll). Don't assume symmetry; verify against
  the actual function signature first.
- A locked or restored result is always shown *statically*, never
  animated. A fade or spin implies something is actively being
  decided, which isn't true for a value that's just being redisplayed.
- If a set of related results (e.g. all the locks in one module) can't
  *all* consistently receive the same lock treatment, don't partially
  migrate — leave the whole group in its previous, consistent form
  instead of splitting some into a new style and leaving others behind.
  Tried the other way once (PoE1's skill lock moved, ascendancy's
  left behind) and explicitly reverted after feedback.
- Deliberate exceptions, by request, not oversights: PoE1 and PoE2 keep
  lock checkboxes (ascendancy is a fade-in with no slot to hold a
  matching lock), and Fallout 4 and Grim Dawn keep their own lock rows.

## Shared code vs. per-module code

- Shared `ui/` code only for something that could never reasonably
  diverge per module. Cross-platform folder-opening: yes, one
  implementation for everyone. Button/checkbox/panel styling: no —
  that's part of a module's own visual identity, not a candidate for
  sharing even if two modules currently look similar.
- Extract a module-specific component to shared `ui/` the moment a
  *second* module needs the identical pattern — not preemptively, not
  "this might be useful later." `FadeLabel` (WoW → PoE1),
  and `ui/manage_menu.py` (WoW → most modules) followed this rule.
- Shared dialogs (`EditableTableDialog`, `ToggleGridDialog`,
  `open_manage_menu`, `open_options_dialog`) use one fixed, neutral
  palette regardless of which module opened them. They are explicitly
  *not* part of any module's visual identity — a shared editing dialog
  looking different depending on the caller would undermine the whole
  point of it being shared.

## Visual identity

- Every module owns its full visual identity independently: palette,
  font, panel/border shape, window size. This is a repeated, explicit
  instruction, not an accident of how the first couple of modules
  turned out.
- Adding or restyling a module: check every *existing* module's
  palette/font first, deliberately pick something that doesn't match
  any of them.
- A muted/desaturated palette is a legitimate stylistic choice, but
  text specifically still needs to actually be readable — check real
  contrast (WCAG's ~4.5:1 for body text, ~3:1 for large text) rather
  than eyeballing it. Grim Dawn's own accent color measured 2.1:1 as
  text before this was caught; a muted *fill or border* color has no
  such requirement and can stay as low-contrast as the palette wants.
- A spin/land reveal (`SlotMachine`) implies an active roll happening
  right now. A quiet fade-in (`FadeLabel`) is for a result meant to
  read as a secondary refinement of something else already on screen,
  not a competing roll fighting for the same attention — use whichever
  actually matches what the result conceptually is, not whichever
  looks more impressive.
- Window sizes are measured (`sizeHint()` on the actually-constructed
  widget), never guessed. Every module has had its size corrected at
  least once after being eyeballed instead.
