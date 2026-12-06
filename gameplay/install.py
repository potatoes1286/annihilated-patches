"""Install or restore the gameplay patches with Annihilated closed."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory

from .build import (
    AA_PATH, BACKUP_DIR, CATALOG, CATALOG_HASHES, INPUT_HASHES, STARTUP, STORY,
    STORY_HASHES, checksum, current_hash, game_file, output_hashes, verified_backup,
    verify_file,
)


def staged_hashes(stage):
    catalog_hash = checksum(stage / CATALOG)
    for (story_name, sword), expected in CATALOG_HASHES.items():
        if catalog_hash == expected:
            return output_hashes(story_name, sword)
    raise ValueError(f"Unknown gameplay build: {stage / CATALOG}")


def publish(source, target, expected):
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        shutil.copy2(source, temporary)
        verify_file(temporary, expected)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def apply(game, stage):
    aa = game / AA_PATH
    backup = aa / BACKUP_DIR
    backup.mkdir(exist_ok=True)
    with (backup / "install.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        apply_locked(aa, backup, stage)


def apply_locked(aa, backup, stage):
    files = {name: game_file(aa, name) for name in (STARTUP, CATALOG)}
    verify_file(game_file(aa, STORY), INPUT_HASHES[STORY])
    current = {name: current_hash(path, name) for name, path in files.items()}
    sidecars = {
        name: path
        for name in STORY_HASHES
        if (path := game_file(aa, name)).exists()
    }
    for name, path in sidecars.items():
        verify_file(path, STORY_HASHES[name])

    if stage is not None:
        source, desired = stage, staged_hashes(stage)
        for name, expected in desired.items():
            verify_file(stage / name, expected)
        for name, path in files.items():
            saved = backup / name
            if not saved.exists() and current[name] == INPUT_HASHES[name]:
                publish(path, saved, INPUT_HASHES[name])
            verified_backup(aa, name)
    else:
        source, desired = backup, {name: INPUT_HASHES[name] for name in files}
        for name in files:
            if current[name] != desired[name]:
                verified_backup(aa, name)

    # Keep previous files until the catalog switches. An interrupted install is retryable.
    with TemporaryDirectory(dir=aa) as transaction:
        changed = []
        added = None
        try:
            for name in desired.keys() - files.keys() - sidecars.keys():
                path = game_file(aa, name)
                publish(source / name, path, desired[name])
                added = path
            for name, target in files.items():
                if current[name] == desired[name]:
                    continue
                if checksum(target) != current[name]:
                    raise ValueError(f"Game file changed during copy: {target}")
                shutil.copy2(target, Path(transaction) / name)
                publish(source / name, target, desired[name])
                changed.append(name)
        except BaseException:
            for name in reversed(changed):
                publish(Path(transaction) / name, files[name], current[name])
            if added is not None:
                added.unlink()
            raise
    for name in sidecars.keys() - desired.keys():
        verify_file(sidecars[name], STORY_HASHES[name])
        sidecars[name].unlink()
    print("Installed." if stage is not None else "Restored stock files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Annihilated installation directory")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--from", dest="stage", type=Path, help="verified build output")
    action.add_argument("--restore", action="store_true", help="restore the saved stock files")
    args = parser.parse_args()
    try:
        apply(args.game, args.stage)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
