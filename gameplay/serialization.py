"""Serialize modified Unity assets, including Battle's null managed reference."""
import struct

from UnityPy.helpers.TypeTreeHelper import TypeTreeConfig, read_typetree, write_value
from UnityPy.streams.EndianBinaryReader import EndianBinaryReader
from UnityPy.streams.EndianBinaryWriter import EndianBinaryWriter


def encode_battle(obj, original, revised):
    # UnityPy reads the null managed reference but its whole-tree writer
    # expects a data field there. Preserve the original array's bytes and
    # serialize only changed or appended records.
    root = obj._get_typetree_node()
    nodes = [root]
    while nodes:
        node = nodes.pop()
        if node.m_Type == "ReferencedObject":
            break
        nodes.extend(node.m_Children)
    else:
        raise ValueError("Missing Battle managed-reference schema.")

    endian = obj.reader.endian
    config = TypeTreeConfig(True, obj.assets_file, True)

    def encode(entry):
        writer = EndianBinaryWriter(endian=endian)
        if "data" in entry:
            write_value(entry, node, writer, config)
        else:
            if entry["rid"] != -2 or any(entry["type"].values()):
                raise ValueError("Unknown empty managed reference.")
            for child in node.m_Children:
                if child.m_Type != "ReferencedObjectData":
                    write_value(entry[child.m_Name], child, writer, config)
        return writer.bytes

    old_ids = [entry["rid"] for entry in original]
    ids = [entry["rid"] for entry in revised]
    if ids[:len(original)] != old_ids or len(set(ids)) != len(ids) or revised[0] != original[0]:
        raise ValueError("Battle managed references changed identity.")

    raw = obj.get_raw_data()
    # The reference array ends at the end of this object.
    count = struct.pack(endian + "i", len(original))
    head = count + encode(original[0]) + encode(original[1])
    if raw.count(head) != 1 or not raw.endswith(encode(original[-1])):
        raise ValueError("Unexpected Battle reference array layout.")
    start = raw.index(head)
    records = raw[start + len(count):]
    for old, new in zip(original, revised):
        if old != new:
            before = encode(old)
            if records.count(before) != 1:
                raise ValueError(f"Ambiguous Battle reference {old['rid']}.")
            records = records.replace(before, encode(new), 1)
    extra = b"".join(encode(entry) for entry in revised[len(original):])
    return raw[:start] + struct.pack(endian + "i", len(revised)) + records + extra


def patch_object(obj, change, *, battle=False):
    tree = obj.read_typetree()
    change(tree)
    if battle:
        old = obj.read_typetree()["references"]["RefIds"]
        raw = encode_battle(obj, old, tree["references"]["RefIds"])
        obj.set_raw_data(raw)
    else:
        raw = obj.save_typetree(tree)
    reader = EndianBinaryReader(raw, endian=obj.reader.endian)
    actual = read_typetree(obj._get_typetree_node(), reader, byte_size=len(raw), assetsfile=obj.assets_file)
    if actual != tree:
        raise ValueError("Modified asset failed its serialization check.")
    return raw
