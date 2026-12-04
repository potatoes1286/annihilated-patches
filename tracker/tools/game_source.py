"""Read the stock bundle's script text and command indexes used by the tracker."""
from pathlib import Path
import UnityPy

from tracker_choice_english import localized_scripts, script_choices, map_choices


def source_lines(tree):
    references = {entry['rid']: entry for entry in tree['references']['RefIds']}
    index = 0
    for line_index, pointer in enumerate(tree['lines']):
        entry = references[pointer['rid']]
        data = entry['data']
        assert data['lineIndex'] == line_index
        commands = []
        pointers = [data['command']] if 'command' in data else data.get('inlinedCommands', [])
        for reference in pointers:
            command = references.get(reference['rid'])
            if command:
                spot = command['data']['playbackSpot']
                assert (spot['lineIndex'], spot['inlineIndex']) == (line_index, len(commands))
                commands.append({'index': index, 'type': command['type']['class']})
                index += 1
        yield {
            'line': data['lineIndex'],
            'text': data['lineText'],
            'type': entry['type']['class'],
            'commands': commands,
        }


def read_game(game, english_resources=None):
    data = game / "Annihilated_Data"
    bundle = data / "StreamingAssets/aa/StandaloneWindows64/naninovel_assets_naninovel_61443b875941b7300db528a283993b03.bundle"
    localized = dict(localized_scripts(data, english_resources or data / "resources.assets"))
    env = UnityPy.load(str(bundle))
    scripts = {}
    english = {}
    for path, ref in env.container.items():
        if not path.endswith(".nani"):
            continue
        name = Path(path).stem
        if name in scripts:
            raise ValueError(f"Duplicate script {name}")
        obj = ref.deref()
        scripts[name] = list(source_lines(obj.read_typetree()))
        if name.lower() in localized:
            choices, _ = map_choices(script_choices(obj.get_raw_data()), script_choices(localized[name.lower()]))
            english[name] = choices
    return scripts, english
