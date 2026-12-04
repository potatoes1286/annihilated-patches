"""Rebuild the gameplay patches from Annihilated Steam build 26845264."""
import argparse
import gc
import hashlib
import struct
import zlib
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

STARTUP = "startupdata_assets_all_d59a5836025d45682756ed72f9952c7f.bundle"
STORY = "naninovel_assets_naninovel_61443b875941b7300db528a283993b03.bundle"
PATCHED_STORY = "camerarev_assets_naninovel_61443b875941b7300db528a283993b03.bundle"
CATALOG = "catalog.bin"
INPUT_HASHES = {
    CATALOG: "a69b1c3977d3d07e0669f9797529e205f86c02d6595b55ae76fc953cb4c8c32c",
    STARTUP: "bd74c8291810bf51d35b1f31009496b0bdafdcd08cf519be064087874a0fb6b7",
    STORY: "fcb6d55aeed79dac5e7f87d0b3d5ad0c8daadf3763e9fdad86cd2d46f626e257",
}
OUTPUT_HASHES = {
    CATALOG: "0136dc434c03ce7a52553d48291c737cebabb782a5b0d77ba4579ede0e4e9fc0",
    STARTUP: "fbcde6940c7088089bfbf8223dacc703ccd65cac428d1ff245bbc1aaeb1c5b95",
    PATCHED_STORY: "28a0385cbdefe69d6f33be58d5686df92b1f369cc8beacd8ffd99cba6d984255",
}


def verify_file(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}\nExpected {expected}\nFound    {actual}")


def describe_bundle(path):
    import UnityPy

    env = UnityPy.load(str(path))
    bundle, = env.files.values()
    assets, *resources = bundle.files.values()
    checksum = zlib.crc32(assets.reader.bytes)
    for resource in resources:
        checksum = zlib.crc32(resource.bytes, checksum)
    entry = struct.pack("<II", checksum, path.stat().st_size)
    payloads = {i: hashlib.sha256(obj.get_raw_data()).digest() for i, obj in assets.objects.items()}
    streams = [hashlib.sha256(resource.bytes).digest() for resource in resources]
    return env, bundle, entry, payloads, streams


def repack(source, target, changes):
    from serialization import patch_object

    env, bundle, old_entry, objects, streams = describe_bundle(source)
    names = list(bundle.files)
    for asset_path, change in changes.items():
        obj = env.container[asset_path].deref()
        raw = patch_object(obj, change, battle=asset_path == "Assets/Novel/Battle.nani")
        objects[obj.path_id] = hashlib.sha256(raw).digest()
        del raw, obj
    target.write_bytes(bundle.save(packer="original"))
    del bundle, env
    gc.collect()
    _, bundle, new_entry, new_objects, new_streams = describe_bundle(target)
    if list(bundle.files) != names or objects != new_objects or streams != new_streams:
        raise ValueError(f"Repacked {target.name} differs from the expected assets.")
    return old_entry, new_entry


def replace_once(data, old, new):
    if len(old) != len(new) or data.count(old) != 1:
        raise ValueError("Unexpected Addressables catalog layout.")
    return data.replace(old, new, 1)


def build(game, output):
    from patches import patch_battle, patch_dungeon, patch_mage, patch_sword

    game = game.resolve()
    output = output.resolve()
    if output.is_relative_to(game):
        raise ValueError("Choose a build directory outside the game installation.")
    aa = game / "Annihilated_Data/StreamingAssets/aa"
    bundles = aa / "StandaloneWindows64"
    for name, digest in INPUT_HASHES.items():
        verify_file((aa if name == CATALOG else bundles) / name, digest)
    catalog = (aa / CATALOG).read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        startup_changes = {
            f"Assets/Scripts/Data/{table}DataBase.asset": partial(patch_sword, table)
            for table in ("Item", "ActionSet")
        }
        story_changes = {
            "Assets/Novel/Dungeon.nani": patch_dungeon,
            "Assets/Novel/Battle.nani": patch_battle,
            "Assets/Novel/Scenario_Mage1.nani": patch_mage,
        }
        catalog = replace_once(catalog, *repack(bundles / STARTUP, stage / STARTUP, startup_changes))
        catalog = replace_once(catalog, *repack(bundles / STORY, stage / PATCHED_STORY, story_changes))
        # Redirect only the story bundle's physical path; retain its logical key.
        prefix = b"\\StandaloneWindows64\\"
        catalog = replace_once(catalog, prefix + STORY.encode(), prefix + PATCHED_STORY.encode())
        (stage / CATALOG).write_bytes(catalog)
        for name, digest in OUTPUT_HASHES.items():
            verify_file(stage / name, digest)
        for name in (STARTUP, PATCHED_STORY, CATALOG):
            (stage / name).replace(output / name)
    print(f"Verified build in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="path to the unmodified Annihilated installation")
    parser.add_argument("--output", required=True, type=Path, help="staging directory outside the game")
    args = parser.parse_args()
    try:
        build(args.game, args.output)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
