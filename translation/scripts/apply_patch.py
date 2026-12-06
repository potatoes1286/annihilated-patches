#!/usr/bin/env python3
"""
One-click localization patcher for Annihilated (Steam AppID 2638080).

Reads localized data from:
  - data/localized/i2languages.json
  - data/localized/script_chunks/*.json

Modes:
  --test-identity           Verify lossless round-trip of I2Languages + all 44 scripts
  --build-test OUT_PATH     Build a patched resources.assets to OUT_PATH and verify it (does NOT touch Steam files)
  --apply                   Back up Steam's resources.assets (to resources.assets.bak.orig) and apply the patch!
  --inline-notes            Also append reader-facing Translator Notes in-game as subtle <size=72%><color=#aaaaaa>[TL: ...]</color></size> footnotes
"""

import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

WORKSPACE = Path(__file__).resolve().parents[1]
WORK_DIR = WORKSPACE / "data/work"
LOC_DIR = WORKSPACE / "data/localized"
BUNDLE_PATH = Path("StreamingAssets/aa/StandaloneWindows64/naninovel_assets_naninovel_61443b875941b7300db528a283993b03.bundle")
STOCK_HASHES = {
    BUNDLE_PATH: "fcb6d55aeed79dac5e7f87d0b3d5ad0c8daadf3763e9fdad86cd2d46f626e257",
    Path("globalgamemanagers"): "dcde5bffce79797e5a1178c24612ca4a2cb65f0761b47a67412c50bc083178e8",
}
ORIGINAL_RESOURCES_HASH = "35cd9089dfac4160c44208aba54248e9d7b70d024a354e59edfe2a489d0cfe4f"
RESOURCES = "resources.assets"
BACKUP = "resources.assets.bak.orig"

VAR_RE = re.compile(r"\{[^{}]+\}")

EDITORIAL_ONLY_RE = re.compile(
    r"(correcting the (earlier|old|previous|original) translation|unlocalized middle|fixed (old|earlier) EN|matches? (Character|Item|State)/)",
    re.I,
)


def format_inline_note(note: str, include_all: bool = False) -> str:
    """Format a translator note safely for in-game TMP display, or return '' if skipped."""
    note = (note or "").strip()
    if not note:
        return ""
    if not include_all and EDITORIAL_ONLY_RE.search(note):
        return ""
    # Flatten any <ruby="reading">base</ruby> inside note text so TMP tags don't nest
    note = re.sub(r'<ruby="([^"]+)">([^<]+)</ruby>', r'\2 (read: \1)', note)
    # Strip any stray XML/HTML tags from note text
    note = re.sub(r"<[^>]+>", "", note)
    # Normalize font-unsafe characters (macrons, em-dashes, smart quotes, ellipses)
    repl = {
        "\u2014": "\u2015", "\u2013": "\u2015",
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2026": "...", "\u3000": " ",
        "ā": "a", "ī": "i", "ū": "u", "ē": "e", "ō": "o",
        "Ā": "A", "Ī": "I", "Ū": "U", "Ē": "E", "Ō": "O",
    }
    for k, v in repl.items():
        note = note.replace(k, v)
    note = re.sub(r"\s+", " ", note).strip()
    if len(note) > 220:
        # Trim cleanly at sentence or word boundary
        cut = note[:217]
        if "." in cut[120:]:
            cut = cut[:cut.rfind(".") + 1]
        else:
            cut = cut.rsplit(" ", 1)[0].rstrip(",;:-") + "..."
        note = cut
    return f"<BR><size=72%><color=#aaaaaa>[TL: {note}]</color></size>"


def write_unity_str(buf: bytearray, s: str):
    b = s.encode("utf-8")
    buf += struct.pack("<I", len(b))
    buf += b
    pad = (-len(b)) & 3
    if pad:
        buf += b"\x00" * pad


def patch_i2languages_raw(orig_raw: bytes, en_overrides: dict) -> bytes:
    """
    Parse and re-serialize I2Languages raw bytes, replacing English (index 1)
    for any term index in en_overrides.
    """
    pos = 28
    nlen = struct.unpack_from("<I", orig_raw, pos)[0]
    pos += 4
    pos += (nlen + 3) & ~3
    pos += 12  # 3 header uint32s
    nterms = struct.unpack_from("<I", orig_raw, pos)[0]
    pos += 4

    out = bytearray(orig_raw[:pos])

    def read_str(b, p):
        l = struct.unpack_from("<I", b, p)[0]
        p += 4
        s = b[p:p + l].decode("utf-8")
        p += (l + 3) & ~3
        return s, p

    replaced = 0
    for i in range(nterms):
        term, pos = read_str(orig_raw, pos)
        term_type = struct.unpack_from("<I", orig_raw, pos)[0]
        pos += 4
        lang_cnt = struct.unpack_from("<I", orig_raw, pos)[0]
        pos += 4
        langs = []
        for _ in range(lang_cnt):
            s, pos = read_str(orig_raw, pos)
            langs.append(s)
        flag_cnt = struct.unpack_from("<I", orig_raw, pos)[0]
        pos += 4
        flags = orig_raw[pos:pos + flag_cnt]
        pos += (flag_cnt + 3) & ~3
        touch_cnt = struct.unpack_from("<I", orig_raw, pos)[0]
        pos += 4
        touches = []
        for _ in range(touch_cnt):
            s, pos = read_str(orig_raw, pos)
            touches.append(s)

        if i in en_overrides and len(langs) > 1:
            langs[1] = en_overrides[i]
            replaced += 1

        write_unity_str(out, term)
        out += struct.pack("<I", term_type)
        out += struct.pack("<I", len(langs))
        for ls in langs:
            write_unity_str(out, ls)
        out += struct.pack("<I", flag_cnt)
        out += flags
        pad = (-flag_cnt) & 3
        if pad:
            out += b"\x00" * pad
        out += struct.pack("<I", len(touches))
        for ts in touches:
            write_unity_str(out, ts)

    # Append exact trailer bytes
    out += orig_raw[pos:]
    return bytes(out), replaced


def set_param_str(param_dict: dict, new_text: str, fallback_spot: dict = None):
    """Update a Naninovel StringParameter dict cleanly for static or dynamic text."""
    exprs = VAR_RE.findall(new_text)
    param_dict["hasValue"] = 1
    if exprs:
        param_dict["value"] = ""
        dv = param_dict["dynamicValue"]
        dv["ValueText"] = new_text
        dv["Expressions"] = exprs
        if fallback_spot and not dv["PlaybackSpot"].get("scriptName"):
            dv["PlaybackSpot"] = dict(fallback_spot)
    else:
        param_dict["value"] = new_text
        dv = param_dict["dynamicValue"]
        dv["ValueText"] = ""
        dv["Expressions"] = []


def escape_nani_quoted(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def update_cmd_linetext(orig_line: str, old_val: str, new_val: str) -> str:
    """Best-effort update of lineText alongside compiled command parameter."""
    old_esc = '"' + escape_nani_quoted(old_val) + '"'
    new_esc = '"' + escape_nani_quoted(new_val) + '"'
    if old_esc in orig_line:
        return orig_line.replace(old_esc, new_esc, 1)
    if old_val and old_val in orig_line:
        return orig_line.replace(old_val, new_val, 1)
    return orig_line


def load_localized_overrides():
    """Load all localized I2Languages terms and script entries."""
    terms = json.loads((LOC_DIR / "i2languages.json").read_text(encoding="utf-8"))["items"]
    i2_overrides = {term["index"]: term["en"] for term in terms if "en" in term}
    script_overrides = {}
    manifest = json.loads((WORK_DIR / "chunk_manifest.json").read_text(encoding="utf-8"))
    for chunk in manifest:
        path = LOC_DIR / "script_chunks" / f"{chunk['chunk_name']}.json"
        entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
        for entry in entries:
            script_name = entry.get("script_name") or chunk["script_name"]
            script = script_overrides.setdefault(script_name, {})
            if entry["id"] in script:
                raise ValueError(f"Duplicate translation for {script_name}:{entry['id']}.")
            script[entry["id"]] = entry
    return i2_overrides, script_overrides


def get_param_str(param_dict):
    if not param_dict or not param_dict.get("hasValue"):
        return ""
    dv = param_dict.get("dynamicValue") or {}
    if dv.get("ValueText") or dv.get("Expressions"):
        return dv.get("ValueText", "")
    return param_dict.get("value", "")


def apply_to_resources(
    game_data_dir: Path,
    out_path: Path,
    i2_overrides: dict,
    script_overrides: dict,
    identity_test=False,
    inline_notes=False,
    inline_notes_all=False,
    source_resources=None,
):
    import UnityPy

    bundle_path = game_data_dir / BUNDLE_PATH
    resources_path = source_resources or game_data_dir / RESOURCES
    ggm_path = game_data_dir / "globalgamemanagers"

    print("Loading bundle typetrees...")
    env_b = UnityPy.load(str(bundle_path))
    sample_obj = env_b.container["Assets/Novel/Opening.nani"].deref()
    nodes = sample_obj.serialized_type.node
    ref_types = sample_obj.assets_file.ref_types

    print("Loading ResourceManager...")
    env_ggm = UnityPy.load(str(ggm_path))
    en_script_map = {}
    for obj in env_ggm.objects:
        if obj.type.name == "ResourceManager":
            rm = obj.read()
            for k, v in rm.m_Container:
                if k.lower().startswith("naninovel/localization/en/scripts/"):
                    en_script_map[v.m_PathID] = k.split("/")[-1]

    print(f"Loading {resources_path}...")
    env_res = UnityPy.load(resources_path.read_bytes())

    i2_patched = 0
    scripts_patched = 0
    lines_patched = 0
    notes_injected = 0
    identity_mismatches = 0

    for robj in env_res.objects:
        if robj.type.name != "MonoBehaviour":
            continue

        # 1. I2Languages
        if robj.peek_name() == "I2Languages":
            orig_raw = bytes(robj.get_raw_data())
            overrides = {} if identity_test else i2_overrides
            new_raw, rep = patch_i2languages_raw(orig_raw, overrides)
            if identity_test:
                if new_raw != orig_raw:
                    print(f"ERROR: I2Languages identity mismatch! orig={len(orig_raw)} new={len(new_raw)}")
                    identity_mismatches += 1
                else:
                    print(f"OK: I2Languages byte-for-byte identity verified ({len(orig_raw)} bytes)")
            else:
                robj.set_raw_data(new_raw)
                i2_patched = rep
                print(f"Patched I2Languages: {rep} terms updated")
            continue

        # 2. Localized EN Naninovel scripts
        if robj.path_id in en_script_map:
            sname = en_script_map[robj.path_id]
            orig_raw = bytes(robj.get_raw_data())
            robj.assets_file.ref_types = ref_types
            tree = robj.read_typetree(nodes=nodes)

            if identity_test:
                robj.save_typetree(tree, nodes=nodes)
                new_raw = bytes(robj.get_raw_data())
                if new_raw != orig_raw:
                    print(f"ERROR: Script {sname} identity mismatch! orig={len(orig_raw)} new={len(new_raw)}")
                    identity_mismatches += 1
                continue

            sover = script_overrides.get(sname)
            if not sover:
                continue

            refs = {r["rid"]: r for r in tree["references"]["RefIds"]}
            cur_hash = None
            seen_hash_counts = {}
            sc_lines_patched = 0

            field_map = {
                "PrintText": "Text",
                "AppendText": "Text",
                "AddChoice": "ChoiceSummary",
                "AddChoiceWithReplace": "ChoiceSummary",
                "InputCustomVariable": "Summary",
                "Text": "SetText",
            }

            for lr in tree["lines"]:
                r = refs[lr["rid"]]
                cls = r["type"]["class"]
                d = r["data"]
                if cls == "LabelScriptLine":
                    cur_hash = d.get("labelText", "").strip()
                elif cls in ("GenericTextScriptLine", "CommandScriptLine") and cur_hash is not None:
                    occ = seen_hash_counts.get(cur_hash, 0)
                    seen_hash_counts[cur_hash] = occ + 1
                    eid = f"{cur_hash}#{occ}" if occ > 0 else cur_hash
                    le = sover.get(eid)
                    if not le:
                        continue

                    if cls == "GenericTextScriptLine":
                        inlined_cmds = [refs[c["rid"]] for c in d["inlinedCommands"]]
                        print_cmds = [c for c in inlined_cmds if c["type"]["class"] == "PrintText"]
                        replacements = le.get("segments", [None] * len(print_cmds))
                        if len(replacements) != len(print_cmds):
                            raise ValueError(f"{sname}:{eid}: segment count mismatch ({len(replacements)} vs {len(print_cmds)})")
                        new_segs = [
                            replacement if replacement is not None else get_param_str(command["data"]["Text"])
                            for replacement, command in zip(replacements, print_cmds, strict=True)
                        ]

                        # Optionally append subtle in-game TL note to the final PrintText segment
                        if (inline_notes or inline_notes_all) and new_segs:
                            tl_suffix = format_inline_note(le.get("note", ""), include_all=inline_notes_all)
                            if tl_suffix:
                                new_segs[-1] = new_segs[-1] + tl_suffix
                                notes_injected += 1

                        # Rebuild lineText
                        orig_lt = d.get("lineText", "")
                        author = ""
                        for pc in print_cmds:
                            a = get_param_str(pc["data"].get("AuthorId"))
                            if a:
                                author = a
                                break
                        author_prefix = ""
                        if author:
                            m = re.match(r"^([^:\s]+:\s*)", orig_lt)
                            if m and m.group(1).split(":")[0] == author:
                                author_prefix = m.group(1)

                        seg_iter = iter(new_segs)
                        rebuilt_parts = [author_prefix]
                        for c in inlined_cmds:
                            sc = c["type"]["class"]
                            sd = c["data"]
                            if sc == "PrintText":
                                seg_val = next(seg_iter)
                                set_param_str(sd["Text"], seg_val, sd.get("playbackSpot"))
                                rebuilt_parts.append(seg_val)
                            elif sc == "Wait":
                                wm = get_param_str(sd.get("WaitMode"))
                                rebuilt_parts.append("[i]" if wm == "i" else f"[wait {wm}]")
                            elif sc == "WaitForInput":
                                rebuilt_parts.append("[i]")
                            elif sc == "ModifyBackground":
                                m = re.search(r"(\[back\b[^\]]*\])", orig_lt)
                                rebuilt_parts.append(m.group(1) if m else "[back]")
                        d["lineText"] = "".join(rebuilt_parts)
                        sc_lines_patched += 1

                    elif cls == "CommandScriptLine":
                        sub = refs[d["command"]["rid"]]
                        sc = sub["type"]["class"]
                        sd = sub["data"]
                        tf = field_map.get(sc)
                        if tf:
                            old_val = get_param_str(sd.get(tf))
                            new_val = le.get("en_text", old_val)
                            # Optionally append in-game TL note on standalone PrintText lines (skip waitInput:false / choices / appends)
                            if (inline_notes or inline_notes_all) and sc == "PrintText" and "waitInput:false" not in d.get("lineText", ""):
                                tl_suffix = format_inline_note(le.get("note", ""), include_all=inline_notes_all)
                                if tl_suffix:
                                    new_val = new_val + tl_suffix
                                    notes_injected += 1
                            set_param_str(sd[tf], new_val, sd.get("playbackSpot"))
                            d["lineText"] = update_cmd_linetext(d.get("lineText", ""), old_val, new_val)
                            sc_lines_patched += 1

            robj.save_typetree(tree, nodes=nodes)
            scripts_patched += 1
            lines_patched += sc_lines_patched

    if identity_test:
        if identity_mismatches:
            print(f"IDENTITY TEST FAILED: {identity_mismatches} mismatches!")
            sys.exit(1)
        print("OK: All 44 localized scripts + I2Languages passed byte-for-byte identity test!")
        return

    expected_lines = sum(len(entries) for entries in script_overrides.values())
    if (lines_patched, i2_patched) != (expected_lines, len(i2_overrides)):
        raise ValueError(f"Translation coverage mismatch: patched {lines_patched}/{expected_lines} script lines "
                         f"and {i2_patched}/{len(i2_overrides)} I2 terms.")

    note_msg = f", {notes_injected} inline TL notes" if (inline_notes or inline_notes_all) else ""
    print(f"Writing patched resources.assets to {out_path} ({scripts_patched} scripts, {lines_patched} lines, {i2_patched} I2 terms{note_msg})...")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Write main serialized file
    data_bytes = env_res.file.save()
    out_path.write_bytes(data_bytes)

    # Verify reload with UnityPy!
    print("Verifying patched file by reloading with UnityPy...")
    env_chk = UnityPy.load(out_path.read_bytes())
    chk_i2 = False
    chk_scripts = 0
    for obj in env_chk.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        if obj.peek_name() == "I2Languages":
            raw = bytes(obj.get_raw_data())
            # Ensure it parses cleanly with zero errors
            patch_i2languages_raw(raw, {})
            chk_i2 = True
        elif obj.path_id in en_script_map:
            obj.assets_file.ref_types = ref_types
            t = obj.read_typetree(nodes=nodes)
            assert len(t["lines"]) > 0 or en_script_map[obj.path_id] in ("getitem", "test2", "title")
            chk_scripts += 1
    assert chk_i2, "I2Languages missing after save!"
    assert chk_scripts == len(en_script_map), f"Expected {len(en_script_map)} scripts, found {chk_scripts}"
    print(f"VERIFIED OK! Reloaded {chk_scripts} scripts + I2Languages cleanly from {out_path} ({len(data_bytes):,} bytes).")


def verify_stock_file(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Expected the original Steam build 26845264 file at {path}. "
                         "Verify the game files in Steam before patching.")


def stock_resources(game_data):
    for relative_path, expected in STOCK_HASHES.items():
        verify_stock_file(game_data / relative_path, expected)
    backup = game_data / BACKUP
    source = backup if backup.exists() else game_data / RESOURCES
    verify_stock_file(source, ORIGINAL_RESOURCES_HASH)
    return source


def build_translation(game_data, output, *, inline_notes=False, inline_notes_all=False):
    source = stock_resources(game_data)
    i2_overrides, script_overrides = load_localized_overrides()
    apply_to_resources(game_data, output, i2_overrides, script_overrides,
                       inline_notes=inline_notes, inline_notes_all=inline_notes_all,
                       source_resources=source)


def install_translation(game_data, *, inline_notes=False, inline_notes_all=False):
    target = game_data / RESOURCES
    backup = game_data / BACKUP
    with TemporaryDirectory(prefix=".translation-", dir=game_data) as temporary:
        stage = Path(temporary)
        output = stage / RESOURCES
        build_translation(game_data, output, inline_notes=inline_notes, inline_notes_all=inline_notes_all)
        if not backup.exists():
            pending_backup = stage / BACKUP
            shutil.copy2(target, pending_backup)
            verify_stock_file(pending_backup, ORIGINAL_RESOURCES_HASH)
            pending_backup.replace(backup)
        output.replace(target)
    print(f"Installed English translation in {target}.")


def restore_translation(game_data):
    target = game_data / RESOURCES
    source = stock_resources(game_data)
    if source == target:
        print("Original translation already installed.")
        return
    with TemporaryDirectory(prefix=".translation-", dir=game_data) as temporary:
        output = Path(temporary) / RESOURCES
        shutil.copy2(source, output)
        verify_stock_file(output, ORIGINAL_RESOURCES_HASH)
        output.replace(target)
    print(f"Restored original translation in {target}.")


def main():
    ap = argparse.ArgumentParser(description="Annihilated English Re-Localization Patcher")
    ap.add_argument("--game-data", type=Path, required=True, help="Path to Annihilated_Data directory")
    ap.add_argument("--test-identity", action="store_true", help="Verify byte-for-byte round-trip with zero edits")
    ap.add_argument("--build-test", type=Path, help="Build a patched resources.assets to this path without touching Steam files")
    ap.add_argument("--apply", action="store_true", help="Back up and patch resources.assets in the Steam installation")
    ap.add_argument("--inline-notes", action="store_true", help="Append reader-facing Translator Notes in-game as subtle footnotes")
    ap.add_argument("--inline-notes-all", action="store_true", help="Append all script notes in-game (including editorial notes)")
    args = ap.parse_args()

    if args.test_identity:
        apply_to_resources(args.game_data, Path("/tmp/unused"), {}, {}, identity_test=True)
        return

    if args.build_test:
        build_translation(
            args.game_data,
            args.build_test,
            inline_notes=args.inline_notes,
            inline_notes_all=args.inline_notes_all,
        )
        return

    if args.apply:
        install_translation(
            args.game_data,
            inline_notes=args.inline_notes,
            inline_notes_all=args.inline_notes_all,
        )
        return

    ap.print_help()


if __name__ == "__main__":
    main()
