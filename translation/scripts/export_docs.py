#!/usr/bin/env python3
"""
Compile localized outputs into:
  1. data/localized/scripts/<script>.json   (merged per-script localized JSON)
  2. docs/TRANSLATOR_NOTES.md               (all consolidated translator & localization notes)
  3. docs/scripts/<script>.md               (human-readable side-by-side review documents)
  4. docs/scripts/i2languages.md            (human-readable UI/item/summary review document)
  5. data/localized/stats.json              (summary metrics for EDITORIAL_REVIEW.md)
"""

import json
from collections import defaultdict
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
EXTRACTED = WORKSPACE / "data/extracted"
WORK_DIR = WORKSPACE / "data/work"
LOC_DIR = WORKSPACE / "data/localized"
DOCS_DIR = WORKSPACE / "docs"
READABLE_SCRIPTS_DIR = DOCS_DIR / "scripts"


def merge_and_export():
    (LOC_DIR / "scripts").mkdir(parents=True, exist_ok=True)
    READABLE_SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load I2Languages extracted & localized
    i2_src = json.loads((EXTRACTED / "i2languages.json").read_text(encoding="utf-8"))
    i2_loc_data = json.loads((LOC_DIR / "i2languages.json").read_text(encoding="utf-8"))
    i2_loc_by_idx = {x["index"]: x for x in i2_loc_data["items"]}

    i2_notes = []
    i2_changed = 0
    i2_md_lines = [
        "# *Annihilated* — `I2Languages` UI, Items, Enemies & Character Summaries",
        "",
        "Side-by-side editorial log of edited and annotated UI/system entries.",
        "",
    ]

    by_cat = defaultdict(list)
    for t in i2_src["terms"]:
        if t["index"] in i2_loc_by_idx:
            by_cat[t["category"]].append((t, i2_loc_by_idx[t["index"]]))

    for cat in sorted(by_cat.keys()):
        i2_md_lines.append(f"## {cat} ({len(by_cat[cat])})")
        i2_md_lines.append("")
        for src_t, loc_t in by_cat[cat]:
            old_en = src_t["en"]
            new_en = loc_t.get("en", old_en)
            note = (loc_t.get("note") or "").strip()
            if old_en != new_en:
                i2_changed += 1
            if note:
                i2_notes.append({
                    "source": f"I2Languages ({cat})",
                    "key": src_t["term"],
                    "jp": src_t["jp"],
                    "en": new_en,
                    "note": note,
                })
            # Format compactly
            if old_en != new_en or note:
                i2_md_lines.append(f"- **`{src_t['term']}`**")
                i2_md_lines.append(f"  - JP: {src_t['jp']}")
                i2_md_lines.append(f"  - Old EN: {old_en}")
                i2_md_lines.append(f"  - New EN: {new_en}")
                if note:
                    i2_md_lines.append(f"  - *Note:* {note}")
        i2_md_lines.append("")

    (READABLE_SCRIPTS_DIR / "i2languages.md").write_text("\n".join(i2_md_lines), encoding="utf-8")

    # 2. Load all localized script chunks & merge per script
    cm = json.loads((WORK_DIR / "chunk_manifest.json").read_text(encoding="utf-8"))
    loc_by_script = defaultdict(dict)
    for c in cm:
        loc_p = LOC_DIR / "script_chunks" / f"{c['chunk_name']}.json"
        if not loc_p.exists():
            raise FileNotFoundError(f"Missing localized chunk: {loc_p}")
        d = json.loads(loc_p.read_text(encoding="utf-8"))
        for e in d["entries"]:
            sname = e.get("script_name") or c["script_name"]
            loc_by_script[sname][e["id"]] = e

    manifest = json.loads((EXTRACTED / "manifest.json").read_text(encoding="utf-8"))
    script_notes = defaultdict(list)
    total_editable = 0
    total_changed = 0
    total_old_words = 0
    total_new_words = 0
    script_stats = []

    for s in manifest["scripts"]:
        sname = s["script_name"]
        if s["editable_entries"] == 0:
            continue
        src_data = json.loads((EXTRACTED / "scripts" / f"{sname}.json").read_text(encoding="utf-8"))
        sloc = loc_by_script.get(sname, {})

        merged_entries = []
        md_lines = [
            f"# Script: `{sname}`",
            "",
            f"- Editable lines: {s['editable_entries']}",
            "",
        ]
        cur_scene = None
        sc_changed = 0
        sc_notes = 0
        sc_old_words = 0
        sc_new_words = 0

        for e in src_data["entries"]:
            if not e["editable"]:
                continue
            eid = e["id"]
            le = sloc.get(eid, {})

            total_editable += 1
            note = (le.get("note") or "").strip()

            if e["kind"] == "generic":
                old_en = e["segments"]
                new_en = [
                    old if new is None else new
                    for old, new in zip(old_en, le.get("segments", old_en), strict=True)
                ]
                old_txt = " | ".join(old_en)
                new_txt = " | ".join(new_en)
                old_w = len(" ".join(old_en).split())
                new_w = len(" ".join(new_en).split())
            else:
                old_en = old_txt = e["en_text"]
                new_en = new_txt = le.get("en_text", old_en)
                old_w = len(old_txt.split())
                new_w = len(new_txt.split())

            sc_old_words += old_w
            sc_new_words += new_w
            total_old_words += old_w
            total_new_words += new_w
            if old_en != new_en:
                sc_changed += 1
                total_changed += 1
            if note:
                sc_notes += 1
                script_notes[sname].append({
                    "id": eid,
                    "scene": e.get("scene_label", ""),
                    "author": e.get("author", ""),
                    "jp": e["jp_line"],
                    "en": new_txt,
                    "note": note,
                })

            merged_entries.append({
                "id": eid,
                "kind": e["kind"],
                "scene": e.get("scene_label", ""),
                "author": e.get("author", ""),
                "jp": e["jp_line"],
                "old_en": old_en,
                "new_en": new_en,
                "note": note,
            })

            scene = e.get("scene_label", "") or "(No Scene Label)"
            if scene != cur_scene:
                cur_scene = scene
                md_lines.append(f"## Scene: `{cur_scene}`")
                md_lines.append("")

            spk = f"**{e['author']}**" if e.get("author") else "*Narration*"
            if e["kind"].startswith("cmd:AddChoice"):
                spk = "**[Choice]**"
            elif e["kind"] == "cmd:InputCustomVariable":
                spk = "**[Input]**"

            md_lines.append(f"### `{eid}` — {spk}")
            md_lines.append(f"- **JP:** {e['jp_line']}")
            md_lines.append(f"- **Old EN:** {old_txt}")
            md_lines.append(f"- **New EN:** {new_txt}")
            if note:
                md_lines.append(f"- **Translator Note:** {note}")
            md_lines.append("")

        (LOC_DIR / "scripts" / f"{sname}.json").write_text(
            json.dumps({"script_name": sname, "entries": merged_entries}, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        (READABLE_SCRIPTS_DIR / f"{sname}.md").write_text("\n".join(md_lines), encoding="utf-8")
        script_stats.append({
            "script_name": sname,
            "editable_entries": s["editable_entries"],
            "changed_entries": sc_changed,
            "notes": sc_notes,
            "old_words": sc_old_words,
            "new_words": sc_new_words,
        })

    # 3. Compile docs/TRANSLATOR_NOTES.md
    tn_lines = [
        "# *Annihilated* — Translator & Localization Notes",
        "",
        "This document collects concepts, wordplay, double-meaning `<ruby>` glosses (*ateji*), character speech registers, and cultural references from the original Japanese script that do not map cleanly 1:1 into English, explaining how they were handled in this localization.",
        "",
    ]

    total_notes = len(i2_notes) + sum(len(v) for v in script_notes.values())
    tn_lines.append(f"Total annotated entries: **{total_notes}** ({len(i2_notes)} in `I2Languages`, {total_notes - len(i2_notes)} across Naninovel scripts).")
    tn_lines.append("")

    if i2_notes:
        tn_lines.append(f"## `I2Languages` Notes ({len(i2_notes)})")
        tn_lines.append("")
        for n in i2_notes:
            tn_lines.append(f"- **`{n['key']}`** ({n['source']})")
            tn_lines.append(f"  - JP: `{n['jp']}` → EN: `{n['en']}`")
            tn_lines.append(f"  - {n['note']}")
        tn_lines.append("")

    for sname in sorted(script_notes.keys()):
        notes = script_notes[sname]
        tn_lines.append(f"## Script: `{sname}` ({len(notes)} notes)")
        tn_lines.append("")
        for n in notes:
            loc_tag = f"`{n['id']}`" + (f" ({n['scene']})" if n["scene"] else "")
            tn_lines.append(f"- **{loc_tag}**")
            tn_lines.append(f"  - JP: {n['jp']}")
            tn_lines.append(f"  - EN: {n['en']}")
            tn_lines.append(f"  - {n['note']}")
        tn_lines.append("")

    (DOCS_DIR / "TRANSLATOR_NOTES.md").write_text("\n".join(tn_lines), encoding="utf-8")

    stats = {
        "i2_localized_terms": len(i2_loc_by_idx),
        "i2_changed_terms": i2_changed,
        "i2_notes": len(i2_notes),
        "script_editable_entries": total_editable,
        "script_changed_entries": total_changed,
        "script_notes": sum(len(v) for v in script_notes.values()),
        "script_old_words": total_old_words,
        "script_new_words": total_new_words,
        "scripts": script_stats,
    }
    (LOC_DIR / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Export complete! {total_editable} script lines ({total_changed} edited), {len(i2_loc_by_idx)} I2 terms ({i2_changed} edited), {total_notes} translator notes.")


if __name__ == "__main__":
    merge_and_export()
