# Story tracker

The checklist, timeline and route flowchart track scenes and endings across runs using Annihilated’s local `GlobalSave.nson`. The tracker is read-only and runs on localhost. Python 3.10 or newer is enough.

From the repository root, pass the Steam game folder to find your Windows or Proton save automatically.

```sh
python3 tracker/tracker.py "/path/to/steamapps/common/Annihilated" --open
```

For a copied save or a custom Proton prefix, pass the folder containing `GlobalSave.nson` directly.

```sh
python3 tracker/tracker.py --save-dir "/path/to/NaninovelData/Saves" --open
```

The page refreshes progress while you play. Unseen names and choice details can be revealed individually. The catalog covers 381 scene entries across the four routes and shared scenes in Steam build 26845264. It lists 21 endings with verified routes and one additional recorded ending whose route is unconfirmed. Scene status comes from recorded playback markers and global flags, so a scene can show as partly seen.

The catalogs are included. To reproduce them from game data, see [Catalog tools](tools/README.md).
