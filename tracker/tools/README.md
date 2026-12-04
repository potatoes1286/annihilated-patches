# Rebuild the tracker catalogues

From the repository root, use the patch builder’s Python environment with UnityPy 1.25.4. Point the command at the Steam folder containing `Annihilated_Data`.

```sh
python tracker/tools/rebuild.py "/path/to/Annihilated" --check
```

`--check` compares `scenes.json`, `shared.json`, `paths.json` and `flow-links.json` byte-for-byte. Omit it to regenerate them. The generator reads build 26845264’s stock story bundle and English choice text. With an installed translation patch, pass `--english-resources "/path/to/original/resources.assets"` to reproduce the checked-in wording.

Route hints, checkpoint descriptions and graph connections are maintained in these tools. The curated ending catalogue and ending-to-scene evidence live in `../endings.json` and `../scene-evidence.json`. The generator checks their flags and derives command indexes and available choice targets from the game. Two prompts in Mage 4 and Priest 5 have choice targets outside the tracker catalogue and are reported during generation.
