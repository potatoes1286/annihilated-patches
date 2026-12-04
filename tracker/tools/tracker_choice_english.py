"""Map choice commands to installed English display text."""
from collections import defaultdict
import re
import struct

import UnityPy

PREFIX = 'naninovel/localization/en/scripts/'
def serialized_line_type(name):
    return b''.join(
        struct.pack('<I', len(field)) + field + b'\0' * (-len(field) % 4)
        for field in (name, b'Naninovel', b'Elringus.Naninovel.Runtime')
    )


COMMAND_RECORD = serialized_line_type(b'CommandScriptLine')
LABEL_RECORD = serialized_line_type(b'LabelScriptLine')
LINE_RECORD = re.compile(b'|'.join(map(re.escape, (COMMAND_RECORD, LABEL_RECORD))))
CHOICE = re.compile(r'^\s*@choice\s+("(?:\\.|[^"\\])*"|\S+)(.*)$')
CONDITION = re.compile(r'^\[cif=.*?\]', re.IGNORECASE)


def localized_scripts(game_data, english_resources):
    manager = UnityPy.load(str(game_data / 'globalgamemanagers'))
    resources = UnityPy.load(str(english_resources))
    objects = {obj.path_id: obj for obj in resources.objects}
    manager_object, = (obj for obj in manager.objects if obj.type.name == 'ResourceManager')
    for path, pointer in manager_object.read_typetree()['m_Container']:
        if path.startswith(PREFIX):
            yield path[len(PREFIX):], objects[pointer['m_PathID']].get_raw_data()


def script_choices(raw):
    current_label = ''
    choices = []
    for entry in LINE_RECORD.finditer(raw):
        start = entry.end()
        line_index, hash_length = struct.unpack_from('<II', raw, start)
        assert 0 <= hash_length <= 8, (line_index, hash_length)
        line_hash = raw[start + 8:start + 8 + hash_length].decode('ascii')
        length_offset = start + 8 + ((hash_length + 3) & ~3)
        length, = struct.unpack_from('<I', raw, length_offset)
        offset = length_offset + 4
        text = raw[offset:offset + length].decode('utf-8')
        if entry.group() == LABEL_RECORD:
            # Localization labels store the hash of the original source line.
            current_label = text.removeprefix('# ').strip()
        elif text.lstrip().startswith('@choice '):
            choices.append((line_index, line_hash, current_label, text))
    assert choices == sorted(choices), 'Choice lines must be in source order'
    return choices


def choice_label(text):
    match = CHOICE.fullmatch(text.replace(r'\[', '[').replace(r'\]', ']'))
    if not match:
        return None
    label = match[1]
    label = label.strip('"').replace(r'\"', '"')
    condition = CONDITION.match(label)
    if condition:
        label = label[condition.end():]
    return label


def map_choices(source, english):
    source_groups = defaultdict(list)
    english_groups = defaultdict(list)
    for line, line_hash, _, text in source:
        label = choice_label(text)
        if label is not None:
            source_groups[line_hash].append((line, label))
    for line, _, source_hash, text in english:
        label = choice_label(text)
        if label:
            english_groups[source_hash].append((line, label))
    matched = {}
    misses = []
    for key, options in source_groups.items():
        localized = english_groups[key]
        if len(options) == len(localized):
            matched.update((str(line), text) for (line, _), (_, text) in zip(options, localized, strict=True))
        elif len(texts := {text for _, text in localized}) == 1:
            matched.update((str(line), next(iter(texts))) for line, _ in options)
        else:
            misses.extend(options)
    return matched, misses
