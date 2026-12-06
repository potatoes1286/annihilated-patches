# Annihilated patches

For Steam build **26845264**.

My personal patches. Hard patches & WebUI made with GPT 6.2 Sol. Translation by Gemini 4 Neon.

## Patches

- English re-translation
- English re-translation with in-game TL notes
- Skip-to-end-of-map button (for moving about scenes quickly - does not give xp!)
- 10,000-damage starter sword (for ending fights quickly)
- Local scene-viewed tracker + requirements

To review the original English and Japanese, [extract the text from your local installation](https://github.com/potatoes1286/annihilated-patches/tree/main/translation#extract-the-original-text).

## Build and install

Download `Annihilated-patches.zip` from [Releases](https://github.com/potatoes1286/annihilated-patches/releases/latest).

On Windows, install [Python 3.12](https://www.python.org/downloads/release/python-31210/) with the default options. Extract the ZIP and double-click **Run patcher.cmd**. The first run downloads the patch dependencies.

Close the game before patching. When prompted, paste the folder opened by Steam’s **Browse local files**. Start with stock game files if you installed other mods. The menu also has restore options.

For the scene tracker, open the address printed by the launcher. Press Ctrl+C to stop it.

On Linux or Steam Deck, run these from the extracted folder.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python patch.py
```

## Contributing

Go open an issue and i'll tell my AIs to do it

I dont want to waste your time. Don't waste your precious time manually writing some code or something.
