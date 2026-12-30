# WaddleRoll

A desktop launcher hosting build randomizers for a set of games. Pick a
game, hit Roll, and get a random build seed to theorycraft around or run
as a challenge, without juggling a separate tool per game.

## Games

| Game | What gets rolled |
|---|---|
| World of Warcraft | Class, race, spec, professions, per ruleset |
| Diablo II | Class and skill, per ruleset |
| Path of Exile | Skill, optional ascendancy |
| Path of Exile 2 | Skill, optional ascendancy |
| Last Epoch | Class, skill, optional notable |
| Grim Dawn | Two masteries and a skill |
| Hero Siege | Class, then a skill or a relic wildcard |
| Torchlight Infinite | Skill, optional hero and trait |
| Fallout 4 | SPECIAL stats, weapon, perks |
| Dota 2 | Hero, with saved build notes |
| Pokémon | A team of 1 to 6 |
| RimWorld | Ideology structure, memes and precepts |

## Running it

From source:

```
pip install -r requirements.txt
python main.py
```

Building the Windows app (needs PyInstaller):

```
pyinstaller WaddleRoll.spec
```

The result is `dist/WaddleRoll/`. Run `WaddleRoll.exe` from there.
Updating by unzipping a newer version over the old one keeps your edited
data.

## Editing game data

Each module's data is in `modules/<game>/config/*.yaml`.

- **In-app:** the module's "Manage Config" or "Manage ..." buttons open
  searchable, editable tables.
- **By hand:** plain YAML. Wrap any name containing a colon in double
  quotes, or the whole file fails to parse.

Set `excluded` on an entry to take it out of the roll without deleting
it.

## Adding a game

Each game is a folder under `modules/`, discovered automatically. See
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the module contract and
checklist.

## Data disclaimer

The config files contain class, skill and item names compiled from their
respective games for personal, non-commercial use. All game names,
trademarks and original content belong to their respective developers
and publishers. This is an unofficial fan tool, not affiliated with or
endorsed by any of them.
