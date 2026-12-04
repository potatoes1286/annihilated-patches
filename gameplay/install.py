"""Install or restore the gameplay patches with Annihilated closed."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory

from build import CATALOG, INPUT_HASHES, OUTPUT_HASHES, PATCHED_STORY, STARTUP, STORY, verify_file


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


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
    aa = game / "Annihilated_Data" / "StreamingAssets" / "aa"
    backup = aa / ".gameplay-patches-26845264"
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
    bundles = aa / "StandaloneWindows64"
    files = {STARTUP: bundles / STARTUP, CATALOG: aa / CATALOG}
    sidecar = bundles / PATCHED_STORY
    verify_file(bundles / STORY, INPUT_HASHES[STORY])
    current = {name: checksum(path) for name, path in files.items()}
    for name, digest in current.items():
        if digest not in (INPUT_HASHES[name], OUTPUT_HASHES[name]):
            raise ValueError(f"Unknown game file: {files[name]}")
    if sidecar.exists():
        verify_file(sidecar, OUTPUT_HASHES[PATCHED_STORY])

    if stage is not None:
        for name, expected in OUTPUT_HASHES.items():
            verify_file(stage / name, expected)
        if all(current[n] == OUTPUT_HASHES[n] for n in files) and sidecar.is_file():
            print("Already installed.")
            return
        for name, path in files.items():
            saved = backup / name
            if not saved.exists() and current[name] == INPUT_HASHES[name]:
                publish(path, saved, INPUT_HASHES[name])
            verify_file(saved, INPUT_HASHES[name])
        if not sidecar.exists():
            publish(stage / PATCHED_STORY, sidecar, OUTPUT_HASHES[PATCHED_STORY])
        source, desired = stage, OUTPUT_HASHES
    else:
        source, desired = backup, INPUT_HASHES
        for name in files:
            if current[name] != desired[name]:
                verify_file(backup / name, desired[name])

    # Only these two small stock files are replaced. Keep their current versions
    # until the entire switch has succeeded; a hard interruption is retryable.
    with TemporaryDirectory(dir=aa) as transaction:
        changed = []
        try:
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
            raise
    if stage is None and sidecar.exists():
        verify_file(sidecar, OUTPUT_HASHES[PATCHED_STORY])
        sidecar.unlink()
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
