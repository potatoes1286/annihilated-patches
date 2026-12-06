#!/usr/bin/env python3
"""
Split extracted Naninovel scripts into scene-aligned work chunks
with surrounding context so parallel localization agents maintain full narrative continuity.
"""

import json
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
EXTRACTED = WORKSPACE / "data/extracted"
WORK_DIR = WORKSPACE / "data/work"
SCRIPT_CHUNK_DIR = WORK_DIR / "script_chunks"


def chunk_script_entries(entries, target_size=155, max_size=195):
    """Split editable entries into scene-aligned chunks of ~target_size entries."""
    editable = [e for e in entries if e["editable"]]
    if not editable:
        return []
    if len(editable) <= max_size:
        return [editable]

    chunks = []
    cur = []
    for e in editable:
        # Prefer breaking on scene_label change once we're near target_size
        if len(cur) >= target_size - 25 and cur[-1]["scene_label"] != e["scene_label"]:
            chunks.append(cur)
            cur = [e]
        elif len(cur) >= max_size:
            chunks.append(cur)
            cur = [e]
        else:
            cur.append(e)
    if cur:
        # Merge tiny trailing chunk (< 45 entries) into previous if reasonable
        if len(chunks) > 0 and len(cur) < 45 and len(chunks[-1]) + len(cur) <= 220:
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
    return chunks


def compact_entry(e):
    obj = {
        "id": e["id"],
        "kind": e["kind"],
        "scene": e["scene_label"],
        "author": e.get("author", ""),
        "jp": e["jp_line"],
        "en_line": e["en_line"],
    }
    if e["kind"] == "generic":
        obj["segments"] = e["segments"]
        if e["non_print_cmds"]:
            obj["inline_tags"] = [
                ("[i]" if c["class"] == "WaitForInput" or (c["class"] == "Wait" and c.get("wait_mode") == "i")
                 else f"[wait {c['wait_mode']}]" if c["class"] == "Wait"
                 else f"[{c['class']}]")
                for c in e["non_print_cmds"]
            ]
    else:
        obj["en_text"] = e["en_text"]
    return obj


def build_script_chunks():
    SCRIPT_CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((EXTRACTED / "manifest.json").read_text(encoding="utf-8"))

    # Group tiny utility scripts (< 50 editable entries, excluding opening/opening2/scenario) into one bundle
    TINY_UTILS = {
        "action", "breakitem", "choiceme1", "choiceme2", "func",
        "gameover", "reinforce", "sortweapon", "statusfunc",
        "trialend", "trialhikitsugi", "tutorial"
    }

    chunk_manifest = []

    # 1. Tiny utility scripts combined into 1 chunk (each entry carries script_name)
    util_items = []
    for s in manifest["scripts"]:
        sname = s["script_name"]
        if sname in TINY_UTILS and s["editable_entries"] > 0:
            sdata = json.loads((EXTRACTED / "scripts" / f"{sname}.json").read_text(encoding="utf-8"))
            for e in sdata["entries"]:
                if e["editable"]:
                    ce = compact_entry(e)
                    ce["script_name"] = sname
                    util_items.append(ce)
    if util_items:
        cname = "utility_scripts_01"
        out_path = SCRIPT_CHUNK_DIR / f"{cname}.json"
        out_path.write_text(json.dumps({
            "chunk_name": cname,
            "multi_script": True,
            "count": len(util_items),
            "context_before": [],
            "entries": util_items,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        chunk_manifest.append({
            "chunk_name": cname,
            "group": "utility",
            "script_name": "__multi__",
            "count": len(util_items),
            "path": out_path.relative_to(WORKSPACE).as_posix(),
        })

    # 2. All other non-empty scripts
    for s in manifest["scripts"]:
        sname = s["script_name"]
        if sname in TINY_UTILS or s["editable_entries"] == 0:
            continue
        sdata = json.loads((EXTRACTED / "scripts" / f"{sname}.json").read_text(encoding="utf-8"))
        chunks = chunk_script_entries(sdata["entries"])

        # Determine wave/group
        if sname.startswith("opening") or sname == "scenario":
            group = "opening_shared"
        elif sname.startswith("scenario_hero"):
            group = "hero"
        elif sname.startswith("scenario_mage"):
            group = "mage"
        elif sname.startswith("scenario_priest"):
            group = "priest"
        elif sname.startswith("scenario_warrior"):
            group = "warrior"
        else:
            group = "gameplay"

        prev_tail = []
        for idx, ch in enumerate(chunks, 1):
            cname = f"{sname}_{idx:02d}" if len(chunks) > 1 else f"{sname}_01"
            out_path = SCRIPT_CHUNK_DIR / f"{cname}.json"
            compacted = [compact_entry(e) for e in ch]
            out_path.write_text(json.dumps({
                "chunk_name": cname,
                "multi_script": False,
                "script_name": sname,
                "chunk_index": idx,
                "total_chunks": len(chunks),
                "count": len(compacted),
                "context_before": prev_tail,
                "entries": compacted,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            chunk_manifest.append({
                "chunk_name": cname,
                "group": group,
                "script_name": sname,
                "chunk_index": idx,
                "total_chunks": len(chunks),
                "count": len(compacted),
                "path": out_path.relative_to(WORKSPACE).as_posix(),
            })
            # Save last 6 entries as read-only context for next chunk
            prev_tail = [{"author": e.get("author", ""), "jp": e["jp_line"], "en": e["en_text"]} for e in ch[-6:]]

    (WORK_DIR / "chunk_manifest.json").write_text(
        json.dumps(chunk_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    by_group = {}
    for c in chunk_manifest:
        by_group.setdefault(c["group"], []).append(c)
    print(f"\nTotal script chunks: {len(chunk_manifest)}")
    for g, items in sorted(by_group.items()):
        total_e = sum(i["count"] for i in items)
        print(f"  Group {g:16s}: {len(items):2d} chunks, {total_e:5d} entries")


if __name__ == "__main__":
    build_script_chunks()
