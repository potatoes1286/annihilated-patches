"""Make a distributable Annihilated patch ZIP from this checkout."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
ARCHIVE_NAME = "Annihilated-patches"
CHUNK_MANIFEST = "translation/data/work/chunk_manifest.json"
RELEASE_FILES = (
    "README.md",
    "Run patcher.cmd",
    "patch.py",
    "requirements.txt",
    "gameplay/build.py",
    "gameplay/install.py",
    "gameplay/patches.py",
    "gameplay/serialization.py",
    "tracker/endings.json",
    "tracker/flow-layout.js",
    "tracker/flow-links.json",
    "tracker/flowchart.css",
    "tracker/flowchart.js",
    "tracker/index.html",
    "tracker/paths.json",
    "tracker/scene-evidence.json",
    "tracker/scenes.json",
    "tracker/shared.json",
    "tracker/timeline.css",
    "tracker/timeline.js",
    "tracker/tracker.py",
    "translation/scripts/apply_patch.py",
    "translation/scripts/extract.py",
    "translation/scripts/restore_backup.py",
    "translation/data/localized/i2languages.json",
    CHUNK_MANIFEST,
)


def package(output: Path):
    chunks = json.loads((ROOT / CHUNK_MANIFEST).read_text(encoding="utf-8"))
    script_chunks = [
        f"translation/data/localized/script_chunks/{chunk['chunk_name']}.json"
        for chunk in chunks
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory) / output.name
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            for filename in sorted([*RELEASE_FILES, *script_chunks]):
                archive.write(ROOT / filename, f"{ARCHIVE_NAME}/{filename}")
        temporary.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "build" / f"{ARCHIVE_NAME}.zip",
        help=f"output ZIP path (default: build/{ARCHIVE_NAME}.zip)",
    )
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    try:
        package(output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(output)
