"""Rebuild the scene, timeline and flow catalogues from Annihilated build 26845264."""
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import build_flow_connections
import build_timeline_paths
import tracker_scenes
import tracker_shared
from game_source import read_game

TRACKER = Path(__file__).resolve().parent.parent


def catalogue(scripts, english):
    endings = json.loads((TRACKER / "endings.json").read_text(encoding="utf-8"))["endings"]
    evidence = json.loads((TRACKER / "scene-evidence.json").read_text(encoding="utf-8"))
    flags = {flag for row in endings for flag in row["flags"]}
    recorded = set(re.findall(r"@set (G_xSwitchEndingSeen_\w+)=1", "\n".join(
        line["text"] for line in scripts["Ending"]
    )))
    if flags != recorded:
        raise ValueError("The curated ending flags no longer match Ending.nani.")

    scenes = tracker_scenes.build(scripts, english)
    shared = tracker_shared.build_catalogue(scripts)
    by_id = {scene["id"]: scene for scene in scenes}
    if not evidence.keys() <= by_id.keys() or any(set(row) - flags for row in evidence.values()):
        raise ValueError("Ending evidence refers to an unknown scene or ending flag.")
    paths = {
        "forks": list(build_timeline_paths.build_shared_forks(scripts, shared))
        + build_timeline_paths.build_forks(scripts, by_id),
        "endings": build_timeline_paths.build_endings(by_id, endings, evidence),
    }
    flow = build_flow_connections.build(scripts, scenes, shared, paths)
    return {"scenes.json": scenes, "shared.json": shared, "paths.json": paths, "flow-links.json": flow}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Steam installation containing Annihilated_Data")
    parser.add_argument("--english-resources", type=Path, help="Select an English resources.assets file explicitly")
    parser.add_argument("--check", action="store_true", help="Compare with the tracked files without writing")
    args = parser.parse_args()
    catalogues = catalogue(*read_game(args.game, args.english_resources))
    outputs = {name: (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
               for name, value in catalogues.items()}
    if args.check:
        mismatches = [name for name, data in outputs.items() if (TRACKER / name).read_bytes() != data]
        if mismatches:
            parser.exit(1, "Rebuild differs: " + ", ".join(mismatches) + "\n")
        print("Verified all four tracker catalogues byte-for-byte.")
        return
    with TemporaryDirectory(dir=TRACKER) as temporary:
        temp = Path(temporary)
        for name, data in outputs.items():
            (temp / name).write_bytes(data)
        for name in outputs:
            (temp / name).replace(TRACKER / name)
    print("Rebuilt " + ", ".join(outputs))


if __name__ == "__main__":
    main()
