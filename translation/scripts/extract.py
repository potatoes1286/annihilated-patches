#!/usr/bin/env python3
"""
Extract all Japanese source scripts, English localized scripts, and I2Languages UI/item tables
from Annihilated (Steam AppID 2638080) into structured JSON files for localization.
Does NOT modify any game files (read-only).
"""

import argparse
import json
import re
import struct
from pathlib import Path
import UnityPy

from apply_patch import BUNDLE_PATH, stock_resources

DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "data/extracted"


def get_param_str(param_dict):
    """Extract string value from a Naninovel NullableString / StringParameter."""
    if not param_dict or not param_dict.get("hasValue"):
        return ""
    dv = param_dict.get("dynamicValue") or {}
    if dv.get("ValueText") or dv.get("Expressions"):
        return dv.get("ValueText", "")
    return param_dict.get("value", "")


def extract_i2languages(env_res):
    """Parse the I2Languages MonoBehaviour (path_id=3418) from resources.assets."""
    target = None
    for obj in env_res.objects:
        if obj.type.name == "MonoBehaviour" and obj.peek_name() == "I2Languages":
            target = obj
            break
    if target is None:
        raise RuntimeError("Could not find I2Languages in resources.assets")

    raw = bytes(target.get_raw_data())
    pos = 28
    nlen = struct.unpack_from("<I", raw, pos)[0]
    pos += 4
    name = raw[pos:pos + nlen].decode("utf-8")
    pos += (nlen + 3) & ~3

    # Header before mTerms array: 3 uint32s + mTerms count
    header_ints = list(struct.unpack_from("<3I", raw, pos))
    pos += 12
    nterms = struct.unpack_from("<I", raw, pos)[0]
    pos += 4

    def read_str(b, p):
        l = struct.unpack_from("<I", b, p)[0]
        p += 4
        s = b[p:p + l].decode("utf-8")
        p += (l + 3) & ~3
        return s, p

    terms = []
    for i in range(nterms):
        term, pos = read_str(raw, pos)
        term_type = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        lang_cnt = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        langs = []
        for _ in range(lang_cnt):
            s, pos = read_str(raw, pos)
            langs.append(s)
        flag_cnt = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        flags = list(raw[pos:pos + flag_cnt])
        pos += (flag_cnt + 3) & ~3
        touch_cnt = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        touches = []
        for _ in range(touch_cnt):
            s, pos = read_str(raw, pos)
            touches.append(s)

        terms.append({
            "index": i,
            "term": term,
            "category": term.split("/")[0] if "/" in term else "(root)",
            "term_type": term_type,
            "jp": langs[0] if len(langs) > 0 else "",
            "en": langs[1] if len(langs) > 1 else "",
            "other_langs": langs[2:] if len(langs) > 2 else [],
            "lang_count": lang_cnt,
            "flags": flags,
            "touches": touches,
        })

    trailer_hex = raw[pos:].hex()
    return {
        "path_id": target.path_id,
        "name": name,
        "header_ints": header_ints,
        "total_terms": nterms,
        "trailer_hex": trailer_hex,
        "terms": terms,
    }


def parse_jp_script(tree):
    """Map lineHash -> list of JP context dicts from source .nani script."""
    refs = {r["rid"]: r for r in tree["references"]["RefIds"]}
    by_hash = {}
    current_scene = ""
    ordered_lines = []
    for lr in tree["lines"]:
        r = refs[lr["rid"]]
        cls = r["type"]["class"]
        d = r["data"]
        lt = d.get("lineText", "")
        ordered_lines.append((cls, d))
        if cls == "LabelScriptLine":
            current_scene = d.get("labelText", "")
        h = d.get("lineHash", "")
        if h:
            info = {
                "line_index": d.get("lineIndex", -1),
                "line_class": cls,
                "scene_label": current_scene,
                "jp_line": lt,
            }
            by_hash.setdefault(h, []).append(info)
    return by_hash


def extract_inline_segments(line_text, inlined_cmds):
    """
    For a GenericTextScriptLine, extract the exact PrintText segments and their
    surrounding structure so we can round-trip cleanly.
    """
    segments = []
    author = ""
    non_print_cmds = []
    for idx, sub in enumerate(inlined_cmds):
        sc = sub["type"]["class"]
        sd = sub["data"]
        if sc == "PrintText":
            t = get_param_str(sd.get("Text"))
            a = get_param_str(sd.get("AuthorId"))
            if a and not author:
                author = a
            segments.append({
                "inline_index": idx,
                "text": t,
                "has_dynamic": bool((sd.get("Text", {}).get("dynamicValue") or {}).get("Expressions")),
                "expressions": list((sd.get("Text", {}).get("dynamicValue") or {}).get("Expressions") or []),
            })
        elif sc == "Wait":
            wm = get_param_str(sd.get("WaitMode"))
            non_print_cmds.append({"inline_index": idx, "class": "Wait", "wait_mode": wm})
        else:
            non_print_cmds.append({"inline_index": idx, "class": sc})

    # Reconstruct combined text with inline tag markers between segments
    # Also find the exact tokens from line_text!
    # In Naninovel generic lines, inline commands are `[i]`, `[wait ...]`, `[back ...]`, etc.
    # Let's build a canonical segmented representation using the exact order of inlined_cmds.
    parts = []
    # Find author prefix if present in line_text
    author_prefix = ""
    if author:
        m = re.match(r"^([^:\s]+:\s*)", line_text)
        if m and m.group(1).split(":")[0] == author:
            author_prefix = m.group(1)

    for idx, sub in enumerate(inlined_cmds):
        sc = sub["type"]["class"]
        sd = sub["data"]
        if sc == "PrintText":
            parts.append(("TEXT", get_param_str(sd.get("Text"))))
        elif sc == "Wait":
            wm = get_param_str(sd.get("WaitMode"))
            if wm == "i":
                parts.append(("TAG", "[i]"))
            else:
                parts.append(("TAG", f"[wait {wm}]"))
        elif sc == "WaitForInput":
            parts.append(("TAG", "[i]"))
        elif sc == "ModifyBackground":
            # Pull exact [...] from line_text
            m = re.search(r"(\[back\b[^\]]*\])", line_text)
            parts.append(("TAG", m.group(1) if m else "[back]"))
        else:
            parts.append(("TAG", f"[{sc}]"))

    combined = "".join(v for _, v in parts)
    return {
        "author": author,
        "author_prefix": author_prefix,
        "segments": segments,
        "non_print_cmds": non_print_cmds,
        "combined_text": combined,
        "parts": parts,
    }


def extract_all(game_data: Path, output: Path):
    if output.is_relative_to(game_data):
        raise ValueError("Choose an output directory outside Annihilated_Data.")
    resources_path = stock_resources(game_data)
    scripts_output = output / "scripts"
    scripts_output.mkdir(parents=True, exist_ok=True)

    print("Loading bundle typetrees...")
    bundle_path = game_data / BUNDLE_PATH
    env_b = UnityPy.load(str(bundle_path))
    sample_obj = env_b.container["Assets/Novel/Opening.nani"].deref()
    nodes = sample_obj.serialized_type.node
    ref_types = sample_obj.assets_file.ref_types

    # Map lowercase script name -> bundle container key
    jp_containers = {}
    for k in env_b.container.keys():
        if k.lower().endswith(".nani"):
            stem = Path(k).stem.lower()
            jp_containers[stem] = k

    print("Loading globalgamemanagers ResourceManager...")
    env_ggm = UnityPy.load(str(game_data / "globalgamemanagers"))
    en_script_map = {}
    for obj in env_ggm.objects:
        if obj.type.name == "ResourceManager":
            rm = obj.read()
            for k, v in rm.m_Container:
                if k.lower().startswith("naninovel/localization/en/scripts/"):
                    en_script_map[v.m_PathID] = k.split("/")[-1]

    print(f"Loading original resources from {resources_path}...")
    env_res = UnityPy.load(str(resources_path))

    # 1. Extract I2Languages
    print("Extracting I2Languages...")
    i2_data = extract_i2languages(env_res)
    i2_path = output / "i2languages.json"
    i2_path.write_text(json.dumps(i2_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Wrote {i2_data['total_terms']} I2Languages terms to {i2_path}")

    # 2. Extract all 44 localized scripts
    manifest = {
        "game_data_dir": str(game_data),
        "bundle_path": str(bundle_path),
        "i2languages_terms": i2_data["total_terms"],
        "scripts": [],
    }

    total_editable = 0
    total_skipped = 0

    res_by_pid = {o.path_id: o for o in env_res.objects if o.path_id in en_script_map}
    for pid, sname in sorted(en_script_map.items(), key=lambda x: x[1]):
        robj = res_by_pid[pid]
        robj.assets_file.ref_types = ref_types
        en_tree = robj.read_typetree(nodes=nodes)
        refs = {r["rid"]: r for r in en_tree["references"]["RefIds"]}

        jp_key = jp_containers.get(sname.lower())
        jp_by_hash = {}
        if jp_key:
            jp_tree = env_b.container[jp_key].deref().read_typetree()
            jp_by_hash = parse_jp_script(jp_tree)

        entries = []
        cur_hash = None
        cur_label_line_index = None
        seen_hash_counts = {}

        for lr in en_tree["lines"]:
            r = refs[lr["rid"]]
            cls = r["type"]["class"]
            d = r["data"]
            if cls == "LabelScriptLine":
                cur_hash = d.get("labelText", "").strip()
                cur_label_line_index = d.get("lineIndex", -1)
            elif cls in ("GenericTextScriptLine", "CommandScriptLine"):
                if cur_hash is None:
                    continue
                occ = seen_hash_counts.get(cur_hash, 0)
                seen_hash_counts[cur_hash] = occ + 1

                jp_list = jp_by_hash.get(cur_hash, [])
                jp_info = jp_list[occ] if occ < len(jp_list) else (jp_list[0] if jp_list else {})

                entry = {
                    "id": f"{cur_hash}#{occ}" if occ > 0 else cur_hash,
                    "hash": cur_hash,
                    "occurrence": occ,
                    "en_line_index": d.get("lineIndex", -1),
                    "en_line_rid": lr["rid"],
                    "line_class": cls,
                    "scene_label": jp_info.get("scene_label", ""),
                    "jp_line": jp_info.get("jp_line", ""),
                    "en_line": d.get("lineText", ""),
                }

                if cls == "GenericTextScriptLine":
                    ic = [refs[c["rid"]] for c in d["inlinedCommands"]]
                    seg_info = extract_inline_segments(d.get("lineText", ""), ic)
                    entry["kind"] = "generic"
                    entry["editable"] = True
                    entry["author"] = seg_info["author"]
                    entry["author_prefix"] = seg_info["author_prefix"]
                    entry["segments"] = [s["text"] for s in seg_info["segments"]]
                    entry["segment_inline_indices"] = [s["inline_index"] for s in seg_info["segments"]]
                    entry["non_print_cmds"] = seg_info["non_print_cmds"]
                    entry["en_text"] = seg_info["combined_text"]
                    total_editable += 1
                else:
                    sub = refs[d["command"]["rid"]]
                    sc = sub["type"]["class"]
                    sd = sub["data"]
                    entry["command_class"] = sc
                    entry["command_rid"] = d["command"]["rid"]

                    field_map = {
                        "PrintText": "Text",
                        "AppendText": "Text",
                        "AddChoice": "ChoiceSummary",
                        "AddChoiceWithReplace": "ChoiceSummary",
                        "InputCustomVariable": "Summary",
                        "Text": "SetText",
                    }
                    target_field = field_map.get(sc)
                    if sc == "Comment" or target_field is None:
                        entry["kind"] = f"cmd:{sc}"
                        entry["editable"] = False
                        entry["en_text"] = ""
                        total_skipped += 1
                    else:
                        txt = get_param_str(sd.get(target_field))
                        # Skip pure variable/function placeholders or empty SetText
                        is_pure_var = bool(re.fullmatch(r"\s*\{[^{}]+\}\s*", txt))
                        if not txt or is_pure_var:
                            entry["kind"] = f"cmd:{sc}"
                            entry["editable"] = False
                            entry["target_field"] = target_field
                            entry["en_text"] = txt
                            total_skipped += 1
                        else:
                            entry["kind"] = f"cmd:{sc}"
                            entry["editable"] = True
                            entry["target_field"] = target_field
                            entry["en_text"] = txt
                            if sc in ("PrintText", "AppendText"):
                                entry["author"] = get_param_str(sd.get("AuthorId"))
                            total_editable += 1

                entries.append(entry)

        editable_cnt = sum(1 for e in entries if e["editable"])
        words = sum(len(e["en_text"].split()) for e in entries if e["editable"])

        script_out = {
            "script_name": sname,
            "path_id": pid,
            "jp_container": jp_key or "",
            "total_entries": len(entries),
            "editable_entries": editable_cnt,
            "approx_en_words": words,
            "entries": entries,
        }
        (scripts_output / f"{sname}.json").write_text(
            json.dumps(script_out, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        manifest["scripts"].append({
            "script_name": sname,
            "path_id": pid,
            "total_entries": len(entries),
            "editable_entries": editable_cnt,
            "approx_en_words": words,
        })

    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Extraction complete! Editable entries: {total_editable}, Skipped non-text/dev entries: {total_skipped}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract the original English and Japanese text from Annihilated")
    parser.add_argument("--game-data", type=Path, required=True, help="Path to Annihilated_Data directory")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output directory (default: translation/data/extracted)")
    args = parser.parse_args()
    try:
        extract_all(args.game_data.resolve(), args.output.resolve())
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
