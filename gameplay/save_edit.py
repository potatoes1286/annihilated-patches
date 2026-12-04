"""Make an edited copy of an Annihilated .nson save (Steam build 26845264)."""
import argparse
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import zlib


def kill_outcast(state, text):
    variables = state["LocalVariableMap"]
    names = variables["keys"]
    values = variables["values"]
    if len(names) != len(values) or len(set(names)) != len(names):
        raise ValueError("Malformed local variable map.")
    flags = dict(zip(names, values))
    if (flags.get("scenarioCharacter") or flags.get("partnerCharacter")) != "warrior":
        raise ValueError("Kill Outcast requires a Warrior run.")
    prefix = "xSwitchChoiceOutcastFinal"
    choices = [prefix + suffix for suffix in "ABCDE"]
    if any(flags[name] not in ("0", "1") for name in choices if name in flags):
        raise ValueError("Unrecognized Outcast choice value.")
    active = [name for name in choices if flags.get(name) == "1"]
    if len(active) != 1:
        raise ValueError("Expected one active Outcast judgment after the choice.")
    old = active[0]
    target = prefix + "B"
    if old == target:
        return text

    # Swap the two key names if B was explicitly stored as inactive. This
    # keeps every other key, value and character in the nested save intact.
    replacements = {old: target}
    if target in flags:
        replacements[target] = old
    variables["keys"] = [replacements.get(name, name) for name in names]
    pattern = '"(' + '|'.join(re.escape(key) for key in replacements) + ')"'
    return re.sub(pattern, lambda m: '"' + replacements[m[1]] + '"', text)


def level_camera(state, text):
    rotation = state["vcamRotation"]
    if set(rotation) != {"x", "y", "z", "w"}:
        raise ValueError("Unrecognized camera rotation.")
    identity = {"x": 0.0, "y": 0.0, "z": 0.0, "w": 1.0}
    if rotation == identity:
        return text
    state["vcamRotation"] = identity
    quat = json.dumps(identity, separators=(",", ":"))
    changed, count = re.subn(r'("vcamRotation"\s*:\s*)\{[^{}]*\}',
                             lambda m: m[1] + quat, text)
    if count != 1:
        raise ValueError("Expected one camera rotation in the asset service.")
    return changed


def edit_save(action, data):
    manager, transform = {
        "kill-outcast": ("Naninovel.CustomVariableManager+GameState,", kill_outcast),
        "level-camera": ("AssetService+AssetServiceSaveState,", level_camera),
    }[action]
    raw = zlib.decompress(data, wbits=-15)
    expected = json.loads(raw)
    mapping = expected["objectJsonMap"]
    indices = [i for i, name in enumerate(mapping["keys"]) if name.startswith(manager)]
    if len(indices) != 1 or len(mapping["values"]) != len(mapping["keys"]):
        raise ValueError("Expected one matching save-state manager.")
    index = indices[0]
    text = mapping["values"][index]
    state = json.loads(text)
    edited = transform(state, text)
    if json.loads(edited) != state:
        raise ValueError("Nested state verification failed.")
    if edited == text:
        return data

    # Naninovel stores each manager as an escaped JSON string in an outer map.
    # Replacing that exact token preserves the thumbnail, rollback and all
    # unrelated byte representations, including original floating-point text.
    token = json.dumps(text, ensure_ascii=False).encode()
    if raw.count(token) != 1:
        raise ValueError("Could not uniquely locate the serialized manager.")
    patched = raw.replace(token, json.dumps(edited, ensure_ascii=False).encode(), 1)
    mapping["values"][index] = edited
    if json.loads(patched) != expected:
        raise ValueError("Save state verification failed.")
    compressor = zlib.compressobj(wbits=-15)
    result = compressor.compress(patched) + compressor.flush()
    if zlib.decompress(result, wbits=-15) != patched:
        raise ValueError("Compressed save failed verification.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("kill-outcast", "level-camera"))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="new .nson file to create")
    args = parser.parse_args()
    try:
        result = edit_save(args.action, args.input.read_bytes())
        with NamedTemporaryFile(dir=args.output.parent) as staged:
            staged.write(result)
            staged.flush()
            # Publish only a complete new file, never replace an existing slot.
            os.link(staged.name, args.output)
    except (OSError, ValueError, KeyError, TypeError, zlib.error) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
