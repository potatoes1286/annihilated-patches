# Annihilated English translation patch

English re-localization for Steam build **26845264** with 11,624 edited story lines and 809 edited UI, item, and tooltip terms.

## Install

Close the game. From the repository root, point `GAME` at your Steam install and use the Python 3.12 environment from the [repo setup](../README.md#build-and-install).

```sh
GAME="/path/to/steamapps/common/Annihilated"
.venv/bin/python translation/scripts/apply_patch.py --game-data "$GAME/Annihilated_Data" --apply
```

Add `--inline-notes` to show translator notes in dialogue. The patcher backs up `resources.assets` as `resources.assets.bak.orig` and verifies the replacement before installing it. The gameplay patches use separate files.

To restore the original translation, close the game and run the following command.

```sh
.venv/bin/python translation/scripts/restore_backup.py --game-data "$GAME/Annihilated_Data"
```

## Extract the original text

Run this from the repo root to extract the original English and Japanese from your local Steam installation.

```sh
.venv/bin/python translation/scripts/extract.py --game-data "$GAME/Annihilated_Data"
```

The extractor reads verified Steam build **26845264** files and uses the patcher's original backup if present. It writes JSON to the Git-ignored `translation/data/extracted/` folder. Pass `--output` to choose another folder.

The patcher reads edited dialogue from `data/localized/script_chunks/` and edited UI text from `data/localized/i2languages.json`. After extracting to the default folder, generate review materials locally with these commands.

```sh
.venv/bin/python translation/scripts/prepare_chunks.py
.venv/bin/python translation/scripts/validate.py --type all
.venv/bin/python translation/scripts/export_docs.py
```

Use `--build-test <output-file>` in place of `--apply` to build and verify a patch outside the game install.
