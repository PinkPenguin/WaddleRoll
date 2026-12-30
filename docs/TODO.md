# WaddleRoll — TODO

Open items only. Remove an item once it's done, git has the history.

## Bugs

- [ ] **Last Epoch: notable lock is silently dropped** if skill isn't
      also locked. `roll()` only keeps the locked notable if the newly
      rolled skill happens to have it, with no warning. Same shape as
      the WoW race-lock bug that was fixed (see CONVENTIONS.md, Locking).
- [ ] **Fallout 4: "Manage Weapon Groups" doesn't live-refresh** the
      sidebar's group checkboxes, the module has to be reopened.
- [ ] **WoW: window doesn't resize when Options hides a section**,
      leaving a gap. Needs measuring in a real window.
- [ ] **PoE1: `roller.py` docstring is stale**, it says there's no
      ascendancy roll, but `roll_ascendancy()` exists. Cosmetic.

## Consistency

- [ ] **Hero Siege and RimWorld**: move to the single "Manage Config"
      button. Hero Siege also still has a plain lock checkbox instead of
      the in-reel lock.
- [ ] **Grim Dawn**: move to the single "Manage Config" button. Its lock
      row stays as is, by request.
- [ ] **Window sizes**: verify every module against `sizeHint()` in a
      real window. Dota 2, PoE1, Pokémon and Torchlight Infinite still
      say "Unmeasured placeholder", and Diablo II was measured with a
      fallback font (Constantia).

## Data

- [ ] **Hero Siege class tags need an audit.** The relic wildcard matches
      on them, so they should reflect what each class can actually boost.
- [ ] **RimWorld precepts file has remaining data issues.**
- [ ] **Diablo II: only Project Diablo 2 has a ruleset.** D2/LoD, D2R
      (including Warlock) and Path of Diablo are still missing.

## Features and ideas

- [ ] Expose roll weighting as a setting in each module that uses it.
      Factorio (`SLIDER_SPREAD`, `KEEP_UNCHANGED_CHANCE`), Fallout 4
      (`SPECIAL_WEIGHT`, `WEIGHT_PENALTY`, `WEIGHT_BONUS`,
      `SPECIAL_ROLL_CHANCE`) and RimWorld (`ASSOCIATED_WEIGHT_MULTIPLIER`,
      `OPTIONAL_ISSUE_INCLUSION_CHANCE`) hardcode it. Hero Siege's
      wildcard chance is already exposed.

- [ ] Factorio: checkboxes (no enemies, peaceful, pollution, evolution,
      expansion on/off) and map size are not rolled

- [ ] Auto-update via the GitHub Releases API (no self-hosted service)
- [ ] Dota 2: card-style build list showing notes, instead of a table of
      names
- [ ] Dota 2: per-hero viable roles (1-5, maybe jungle)
- [ ] Torchlight Infinite: match hero traits to skills by tag (both
      already stored, unused)
- [ ] RimWorld: deity, role and combat-style rolls, weighted like
      precepts
- [ ] Pokémon: sprites, per-generation config split, type effectiveness
- [ ] Diablo II: background art
- [ ] Diablo II: per-ruleset version badge, only if wanted (the games
      patch independently)
- [ ] `title.png` per module, undecided whether it happens at all
- [ ] Code de-duplication audit, one extraction done, rest not revisited
