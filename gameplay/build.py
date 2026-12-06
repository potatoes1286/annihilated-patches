"""Rebuild the gameplay patches from Annihilated Steam build 26845264."""
import argparse
import gc
import hashlib
import struct
import zlib
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

STARTUP = "startupdata_assets_all_d59a5836025d45682756ed72f9952c7f.bundle"
STORY = "naninovel_assets_naninovel_61443b875941b7300db528a283993b03.bundle"
SKIP_STORY = STORY.replace("naninovel_", "skiptoend_", 1)
CAMERA_STORY = STORY.replace("naninovel_", "levelview_", 1)
SKIP_CAMERA_STORY = STORY.replace("naninovel_", "levelskip_", 1)
CATALOG = "catalog.bin"
AA_PATH = "Annihilated_Data/StreamingAssets/aa"
BUNDLES_DIR = "StandaloneWindows64"
BACKUP_DIR = ".gameplay-patches-26845264"
INPUT_HASHES = {
    CATALOG: "a69b1c3977d3d07e0669f9797529e205f86c02d6595b55ae76fc953cb4c8c32c",
    STARTUP: "bd74c8291810bf51d35b1f31009496b0bdafdcd08cf519be064087874a0fb6b7",
    STORY: "fcb6d55aeed79dac5e7f87d0b3d5ad0c8daadf3763e9fdad86cd2d46f626e257",
}
STORY_NAMES = {
    (False, False): None,
    (True, False): SKIP_STORY,
    (False, True): CAMERA_STORY,
    (True, True): SKIP_CAMERA_STORY,
}
STORY_HASHES = {
    SKIP_STORY: "3ff9c65f68d5b1cb9c0d4bb5cbb8cc598bc71ed8ecefbba7316b1aa947185f8e",
    CAMERA_STORY: "9f8bc1d73a976ec4fc0aacb0dd74528d813dadb3835f1902549bc45d30d031e5",
    SKIP_CAMERA_STORY: "28a0385cbdefe69d6f33be58d5686df92b1f369cc8beacd8ffd99cba6d984255",
}
CATALOG_HASHES = {
    (None, True): "6940c3160f063a5f3c2bbeea2eedba3b94d453031ee35bd6659232dc1c1d98cd",
    (SKIP_STORY, False): "ea2a58b5e2281fac6afbb3f09dbe73d76cdb3c9794ae18d7a2c908a34fe9ff18",
    (SKIP_STORY, True): "99abcd9ec7da1e0a5a72c3d8edeb02aa5a1af710f6dfa528299f6d980710f027",
    (CAMERA_STORY, False): "05df513ea729dfd506054bb32c63e77ba6aa69f5eaa7833e723995f6d2897276",
    (CAMERA_STORY, True): "993453e449a60f9aa96cae99760bcc52597e06b1d9d71c34ad3158589a363125",
    (SKIP_CAMERA_STORY, False): "41627a4bef28d99ec2aad0e72e91d7b3b94a2342358e83ec0c847939fe8f871f",
    (SKIP_CAMERA_STORY, True): "7e3044a1584f683596033b3e8398f7be94ff31376508fb5b7f3e3811d2a7002e",
}
SWORD_HASH = "224b6468e0728e8aa4f62890e21bff4fb54b0d61285eddf0b99dafa8cbecf101"


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_file(path, expected):
    actual = checksum(path)
    if actual != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}\nExpected {expected}\nFound    {actual}")


def output_hashes(story_name, sword):
    desired = {STARTUP: SWORD_HASH if sword else INPUT_HASHES[STARTUP]}
    if story_name is not None:
        desired[story_name] = STORY_HASHES[story_name]
    desired[CATALOG] = CATALOG_HASHES[story_name, sword]
    return desired


def game_file(aa, name):
    return (aa if name == CATALOG else aa / BUNDLES_DIR) / name


def current_hash(path, name):
    actual = checksum(path)
    known = {INPUT_HASHES[name]}
    if name == CATALOG:
        known.update(CATALOG_HASHES.values())
    elif name == STARTUP:
        known.add(SWORD_HASH)
    if actual not in known:
        raise ValueError(f"Unknown game file: {path}. Restore the original Steam build 26845264 files.")
    return actual


def stock_file(aa, name):
    path = game_file(aa, name)
    if current_hash(path, name) == INPUT_HASHES[name]:
        return path
    return verified_backup(aa, name)


def verified_backup(aa, name):
    backup = aa / BACKUP_DIR / name
    if not backup.is_file():
        raise ValueError(f"Stock backup missing: {backup}. Restore the original Steam build 26845264 files.")
    verify_file(backup, INPUT_HASHES[name])
    return backup


@contextmanager
def describe_bundle(path):
    import UnityPy

    with path.open("rb") as stream:
        env = UnityPy.load(stream)
        bundle, = env.files.values()
        assets, *resources = bundle.files.values()
        checksum = zlib.crc32(assets.reader.bytes)
        for resource in resources:
            checksum = zlib.crc32(resource.bytes, checksum)
        entry = struct.pack("<II", checksum, path.stat().st_size)
        payloads = {i: hashlib.sha256(obj.get_raw_data()).digest() for i, obj in assets.objects.items()}
        streams = [hashlib.sha256(resource.bytes).digest() for resource in resources]
        yield env, bundle, entry, payloads, streams


def repack(source, target, changes):
    from .serialization import patch_object

    with describe_bundle(source) as (env, bundle, old_entry, objects, streams):
        names = list(bundle.files)
        for asset_path, change in changes.items():
            obj = env.container[asset_path].deref()
            raw = patch_object(obj, change, battle=asset_path == "Assets/Novel/Battle.nani")
            objects[obj.path_id] = hashlib.sha256(raw).digest()
            del raw, obj
        target.write_bytes(bundle.save(packer="original"))
    del bundle, env
    gc.collect()
    with describe_bundle(target) as (_, bundle, new_entry, new_objects, new_streams):
        if list(bundle.files) != names or objects != new_objects or streams != new_streams:
            raise ValueError(f"Repacked {target.name} differs from the expected assets.")
    return old_entry, new_entry


def replace_once(data, old, new):
    if len(old) != len(new) or data.count(old) != 1:
        raise ValueError("Unexpected Addressables catalog layout.")
    return data.replace(old, new, 1)


def startup_changes():
    from .patches import patch_sword

    return {
        f"Assets/Scripts/Data/{table}DataBase.asset": partial(patch_sword, table)
        for table in ("Item", "ActionSet")
    }


def story_changes(skip_to_end, camera):
    from .patches import patch_battle, patch_dungeon_camera, patch_mage, patch_skip_to_end

    def patch_dungeon(tree):
        if skip_to_end:
            patch_skip_to_end(tree)
        if camera:
            patch_dungeon_camera(tree)

    changes = {"Assets/Novel/Dungeon.nani": patch_dungeon}
    if camera:
        changes.update({
            "Assets/Novel/Battle.nani": patch_battle,
            "Assets/Novel/Scenario_Mage1.nani": patch_mage,
        })
    return changes


def redirect_story(catalog, old_entry, new_entry, target):
    catalog = replace_once(catalog, old_entry, new_entry)
    # Change the physical path and retain the original Addressables key.
    prefix = b"\\StandaloneWindows64\\"
    return replace_once(catalog, prefix + STORY.encode(), prefix + target.encode())


def build(game, output, *, skip_to_end=False, sword=False, camera=False):
    if not (skip_to_end or sword or camera):
        raise ValueError("Select at least one gameplay patch.")

    game = game.resolve()
    output = output.resolve()
    if output.is_relative_to(game):
        raise ValueError("Choose a build directory outside the game installation.")
    aa = game / AA_PATH
    catalog = stock_file(aa, CATALOG).read_bytes()
    startup = stock_file(aa, STARTUP)
    story = stock_file(aa, STORY)
    target = STORY_NAMES[skip_to_end, camera]
    expected = output_hashes(target, sword)
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        if sword:
            catalog = replace_once(catalog, *repack(startup, stage / STARTUP, startup_changes()))
        else:
            copy2(startup, stage / STARTUP)
        if target is not None:
            entries = repack(story, stage / target, story_changes(skip_to_end, camera))
            catalog = redirect_story(catalog, *entries, target)
        (stage / CATALOG).write_bytes(catalog)
        for name, digest in expected.items():
            verify_file(stage / name, digest)
        for name in expected:
            (stage / name).replace(output / name)
    print(f"Verified build in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="path to the Annihilated installation")
    parser.add_argument("--output", required=True, type=Path, help="staging directory outside the game")
    parser.add_argument("--skip-to-end", action="store_true", help="add the skip-to-end map button")
    parser.add_argument("--sword", action="store_true", help="make the starter sword deal 10,000 damage")
    parser.add_argument("--camera", action="store_true", help="level the camera on story transitions")
    args = parser.parse_args()
    try:
        build(args.game, args.output, skip_to_end=args.skip_to_end, sword=args.sword, camera=args.camera)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
