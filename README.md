# Annihilated

Local gameplay patches, an offline story tracker, and save-edit tools for Steam build **26845264**.

- The unbreakable starter sword deals 1,000,000 damage to all enemies.
- **Skip to end of map** jumps to the last tile and plays its encounter. The tutorial and the fork with two story exits keep their usual controls.
- The camera patch levels the camera when a map or fight hands control to a story scene. It also corrects the Mage flashback when continuing an older save.
- The [story tracker](tracker/README.md) follows route choices and endings from your local saves.

## Build and install

Close the game. From the repository root, point `GAME` at an unmodified installation of the supported build. The builder checks the input and output hashes. These commands use Python 3.12.

```sh
GAME="/path/to/steamapps/common/Annihilated"
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python gameplay/build.py "$GAME" --output build
.venv/bin/python gameplay/install.py "$GAME" --from build
```

The installer keeps the stock catalog and startup bundle in the game’s Addressables folder. To restore an installation made with this tool, close the game and run the following command.

```sh
.venv/bin/python gameplay/install.py "$GAME" --restore
```

## Edit a save

These commands write a new file and require only Python. Pick a free output path.

```sh
python3 gameplay/save_edit.py kill-outcast GameSave111.nson warrior-kill-outcast.nson
python3 gameplay/save_edit.py level-camera GameSave075.nson level-camera.nson
```

`kill-outcast` changes the Warrior’s recorded Outcast judgment after that choice has been made. `level-camera` corrects a frame already saved with unwanted camera tilt. To use the result, place it in the game’s Saves folder with the name of a free slot, such as `GameSave077.nson`.
