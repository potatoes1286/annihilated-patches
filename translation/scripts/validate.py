#!/usr/bin/env python3
"""
Validate sparse I2Languages and Naninovel overlays against locally extracted stock text.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
EXTRACTED = WORKSPACE / "data/extracted"
WORK_DIR = WORKSPACE / "data/work"
LOC_DIR = WORKSPACE / "data/localized"

VAR_RE = re.compile(r"\{[^{}]+\}")
SPRITE_RE = re.compile(r"<sprite\b[^>]*>")
JP_CHAR_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff\u3001\u3002\u300c\u300d\uff01\uff1f]")
TAG_PAIRS = ["B", "size", "color", "shake", "wave", "bounce", "ruby"]


def normalize_font_safe(s: str) -> str:
    """Normalize characters to PixelMplus12-Regular-RASTER safe glyphs."""
    s = s.replace("\u2014", "\u2015")  # em-dash -> horizontal bar (confirmed in game font)
    s = s.replace("\u2013", "\u2015")  # en-dash -> horizontal bar
    s = s.replace("\u2018", "'").replace("\u2019", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2026", "...")
    s = s.replace("\u3000", " ")       # fullwidth space -> ASCII space
    return s


def check_tags_balanced(text: str):
    errs = []
    for tag in TAG_PAIRS:
        opens = len(re.findall(rf"<{tag}(?:[=\s][^>]*)?>", text))
        closes = len(re.findall(rf"</{tag}>", text))
        if opens != closes:
            errs.append(f"unbalanced <{tag}> (open={opens}, close={closes})")
    return errs


def read_overlay(path, field, metadata):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get(field), list):
        raise ValueError(f"Expected '{field}' list in {path}")
    if data.keys() - {field, metadata}:
        raise ValueError(f"Unexpected fields in {path}")
    return data


def check_text(label, original, replacement, alternatives=()):
    errors = []
    original_vars = Counter(VAR_RE.findall(original))
    replacement_vars = Counter(VAR_RE.findall(replacement))
    if replacement_vars != original_vars and replacement_vars not in alternatives:
        errors.append(f"{label}: placeholder mismatch src={dict(original_vars)} loc={dict(replacement_vars)}")
    if Counter(SPRITE_RE.findall(original)) != Counter(SPRITE_RE.findall(replacement)):
        errors.append(f"{label}: <sprite> mismatch")
    if not check_tags_balanced(original):
        errors.extend(f"{label}: {error}" for error in check_tags_balanced(replacement))
    if original.strip() and not replacement.strip():
        errors.append(f"{label}: localized text is empty")
    return errors


def validate_i2(src_path: Path, loc_path: Path, fix_glyphs=False):
    source = json.loads(src_path.read_text(encoding="utf-8"))
    by_index = {term["index"]: term for term in source["terms"]}
    loc = read_overlay(loc_path, "items", "total_localized")
    errors = []
    seen = set()
    changed = False

    for item in loc["items"]:
        if not isinstance(item, dict) or type(item.get("index")) is not int:
            errors.append("I2 entry must have an integer index")
            continue
        idx = item["index"]
        if idx in seen:
            errors.append(f"Duplicate I2 index {idx}")
            continue
        seen.add(idx)
        term = by_index.get(idx)
        if term is None:
            errors.append(f"Unknown I2 index {idx}")
            continue

        label = f"index {idx} ({term['term']})"
        if item.keys() - {"index", "term", "en", "note"}:
            errors.append(f"{label}: unexpected fields")
        if item.get("term", term["term"]) != term["term"]:
            errors.append(f"{label}: term key does not match the original")
        note = item.get("note", "")
        if not isinstance(note, str):
            errors.append(f"{label}: 'note' must be a string")
            continue
        if "en" not in item:
            if not note.strip():
                errors.append(f"{label}: no replacement or note")
            continue

        replacement = item["en"]
        if not isinstance(replacement, str):
            errors.append(f"{label}: 'en' must be a string")
            continue
        if fix_glyphs:
            normalized = normalize_font_safe(replacement)
            changed |= normalized != replacement
            replacement = item["en"] = normalized
        if replacement == term["en"]:
            errors.append(f"{label}: stored English matches the original")
        jp_vars = Counter(VAR_RE.findall(term["jp"]))
        errors.extend(check_text(label, term["en"], replacement, (jp_vars,)))
        if not term["term"].startswith("Credit/") and JP_CHAR_RE.search(replacement):
            errors.append(f"{label}: stray Japanese character in replacement")

    if changed and not errors:
        loc_path.write_text(json.dumps(loc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return errors


def validate_script_chunk(src_path: Path, loc_path: Path, fix_glyphs=False):
    source = json.loads(src_path.read_text(encoding="utf-8"))
    script_name = source.get("script_name")
    source_entries = {
        (entry.get("script_name", script_name), entry["id"]): entry
        for entry in source["entries"]
    }
    loc = read_overlay(loc_path, "entries", "chunk_name")
    errors = []
    seen = set()
    changed = False

    for entry in loc["entries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            errors.append("Script entry must have a string id")
            continue
        script = entry.get("script_name", script_name)
        if not isinstance(script, str):
            errors.append("Script entry must have a string script name")
            continue
        key = (script, entry["id"])
        label = f"{script}:{entry['id']}"
        if key in seen:
            errors.append(f"{label}: duplicate entry")
            continue
        seen.add(key)
        original = source_entries.get(key)
        if original is None:
            errors.append(f"{label}: unknown entry")
            continue

        field = "segments" if original["kind"] == "generic" else "en_text"
        if entry.keys() - {"id", "script_name", "note", field}:
            errors.append(f"{label}: unexpected fields")
        note = entry.get("note", "")
        if not isinstance(note, str):
            errors.append(f"{label}: 'note' must be a string")
            continue
        if field not in entry:
            if not note.strip():
                errors.append(f"{label}: no replacement or note")
            continue

        if field == "segments":
            old_segments = original["segments"]
            segments = entry["segments"]
            if not isinstance(segments, list) or len(segments) != len(old_segments):
                errors.append(f"{label}: expected {len(old_segments)} segments")
                continue
            if not all(piece is None or isinstance(piece, str) for piece in segments):
                errors.append(f"{label}: segments must be strings or null")
                continue
            if not note.strip() and all(piece is None for piece in segments):
                errors.append(f"{label}: no replacement or note")
            if fix_glyphs:
                normalized = [normalize_font_safe(piece) if piece is not None else None for piece in segments]
                changed |= normalized != segments
                segments = entry["segments"] = normalized
            merged = []
            for index, (old, new) in enumerate(zip(old_segments, segments, strict=True)):
                merged.append(old if new is None else new)
                if new is None:
                    continue
                if new == old:
                    errors.append(f"{label}: segment {index} matches the original")
                if re.search(r"\[(i|wait\b|back\b)", new):
                    errors.append(f"{label}: inline command tag in segment {index}")
                if JP_CHAR_RE.search(new):
                    errors.append(f"{label}: stray Japanese character in segment {index}")
            errors.extend(check_text(label, "".join(old_segments), "".join(merged)))
        else:
            old = original[field]
            new = entry[field]
            if not isinstance(new, str):
                errors.append(f"{label}: 'en_text' must be a string")
                continue
            continuation = "reset:false" in original["en_line"]
            needs_leading_space = (continuation or original["kind"] == "cmd:AppendText") and old.startswith(" ")
            if fix_glyphs:
                normalized = normalize_font_safe(new)
                if needs_leading_space and not normalized.startswith(" "):
                    normalized = " " + normalized
                if (continuation or "@append" in original["en_line"]) and old.endswith(" ") and not normalized.endswith(" "):
                    normalized += " "
                changed |= normalized != new
                new = entry[field] = normalized
            if needs_leading_space and not new.startswith(" "):
                errors.append(f"{label}: missing leading space on continuation line")
            if new == old:
                errors.append(f"{label}: stored English matches the original")
            if JP_CHAR_RE.search(new):
                errors.append(f"{label}: stray Japanese character in replacement")
            errors.extend(check_text(label, old, new))

    if changed and not errors:
        loc_path.write_text(json.dumps(loc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=["i2", "script", "all"], default="all")
    ap.add_argument("--src", type=Path)
    ap.add_argument("--loc", type=Path)
    ap.add_argument("--fix-glyphs", action="store_true")
    args = ap.parse_args()

    if bool(args.src) != bool(args.loc):
        ap.error("--src and --loc must be used together")

    try:
        checks = []
        if args.src:
            validator = validate_i2 if args.type == "i2" else validate_script_chunk
            checks.append((validator, args.src, args.loc))
        else:
            if args.type in ("i2", "all"):
                checks.append((validate_i2, EXTRACTED / "i2languages.json", LOC_DIR / "i2languages.json"))
            if args.type in ("script", "all"):
                chunks = json.loads((WORK_DIR / "chunk_manifest.json").read_text(encoding="utf-8"))
                for chunk in chunks:
                    checks.append((
                        validate_script_chunk,
                        WORKSPACE / chunk["path"],
                        LOC_DIR / "script_chunks" / f"{chunk['chunk_name']}.json",
                    ))

        total_errors = 0
        for validator, source, overlay in checks:
            errors = validator(source, overlay, fix_glyphs=args.fix_glyphs)
            if errors:
                print(f"{overlay.name}: FAIL ({len(errors)} errors)")
                for error in errors[:40 if args.src else 10]:
                    print("  -", error)
            total_errors += len(errors)
    except (OSError, ValueError) as error:
        ap.exit(1, f"{error}\n")
    print(f"Total validation errors: {total_errors}")
    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
