"""Build route timeline forks and endpoint placements from the tracker source dump."""
import re

from tracker_scenes import ALWAYS_FALSE, CHOICE, CONTINUATION, ROUTES, label_blocks



# Shared rows include aggregate scenes, so use only choices whose destinations
# enter distinct, catalogued scenes directly. The numbers are source lines.
SHARED_FORKS = (
    ("Opening3", "Hero offers moss", (
        (165, "heroTaberu", "Try the moss"),
        (166, "heroTabenai", "Decline the moss"),
    )),
    ("Opening3", "Mage’s cave conversation", (
        (769, "mageChoiceHokanoKoekake", "Reassure the Mage"),
        (770, "mageChoiceHokanoIwanai", "Stay quiet with the Mage"),
    )),
    ("Opening3", None, (
        (1432, "priestChoiceGisikiYes", "Accept the Priest’s ritual"),
        (1434, "priestChoiceGisikiNo", "Refuse the Priest’s ritual"),
    )),
    ("Opening3", None, (
        (2652, "MageChoiceYakutatazu", "Call the Mage’s staff useless"),
        (2653, "MageChoiceNotYakutatazu", "Defend the Mage’s staff"),
    )),
    ("Opening3", None, (
        (2862, "PriestChoiceConfirm", "Set out with the Priest"),
        (2863, "PriestChoiceCancel", "Reconsider going with the Priest"),
    )),
    ("Scenario", "The Priest’s offer after defeat", (
        (32, "PriestYes", "Take the Priest’s hand"),
        (33, "PriestNo", "Refuse the Priest’s hand"),
    )),
)

LOCAL_CHOICE = re.compile(r'@choice\s+.*?\bgoto:"?\.([A-Za-z0-9_]+)')

# For each recorded ending, use a scene on the floor where it actually resolves.
# The adjacent branches in scene-evidence.json also serve save inference and can
# include scenes from earlier floors or even a different ending.
ENDING_SCENES = {
    "hero": "Scenario_Hero5.HeroRoute5_End",
    "hero4Bad": "Scenario_Hero4.SlimeBattleAfterNotBelieve",
    "dropout_hero": "Scenario_Hero3.ChoiceDropoutWithoutHero",
    "warrior": "Scenario_Warrior5.NotKillEnding",
    "warrior_hakoniwa": "Scenario_Warrior5.NotKillEnding",
    "warriorKill": "Scenario_Warrior5.KillEnding",
    "warriorGlitchBad": "Scenario_Warrior5.WarriorGlitchEnd",
    "warriorAfterGlitch": "Scenario_Warrior5.NotKillEnding",
    "warriorAfterGlitch_hakoniwa": None,
    "dropout_warrior": "Scenario_Warrior3.ChoiceWarriorRakudaiWith",
    "mageMaryoku": "Scenario_Mage5.PriestBattleAfter",
    "mage5YakusokuSinaiBad": "Scenario_Mage5.PriestBattleBeforeBadRouteBunki",
    "mageNotMaryokuSuki": "Scenario_Mage5.MageNotMaryokuSukiEnd",
    "mageNotMaryokuIssyo": "Scenario_Mage5.MageNotMaryokuIssyoEnd",
    "mageNotMaryokuSpecialWin": "Scenario_Mage5.NotMaryokuSpecialWin",
    "dropout_priest": "Scenario_Priest3.ChoiceTakeHand",
    "priest4KilledBad": "Scenario_Priest4.SlimeSanLowBattleAfter",
    "priest4NoReachBad": "Scenario_Priest4.ChoicePriestJustLookedDown",
    "priestNod": "Scenario_Priest5.PriestUnazukuEpilogue",
    "priestNodAfterLowSan": "Scenario_Priest5.PriestUnazukuRollbackCoda",
    "priestLowLoop": "Scenario_Priest5.Epilogue",
    "priestHighLoop": "Scenario_Priest5.PriestEpilogueHighLoop",
}


def choice_groups(block):
    """Read adjacent choice commands offered together at one prompt."""
    options = []
    for line in block:
        source = line["text"].strip()
        if source.startswith("@choice "):
            options.append(line)
        elif not source or source.startswith((";", "@saveAlias ")):
            continue
        elif options:
            yield options
            options = []
    if options:
        yield options


def make_fork(script, first_choice, origin, options):
    return {
        "id": f"{script}:{first_choice['line']}",
        "script": script,
        "index": next(command["index"] for command in first_choice["commands"] if command["type"] == "AddChoice"),
        "from": origin,
        "options": options,
    }


def build_shared_forks(scripts, catalogue):
    shared = {(scene["script"], scene["name"]): scene for scene in catalogue}
    sources = {}
    for script in dict.fromkeys(fork[0] for fork in SHARED_FORKS):
        lines = scripts[script]
        blocks = label_blocks(lines)
        groups = [{line["line"] for line in group} for block in blocks.values() for group in choice_groups(block)]
        sources[script] = ({line["line"]: line for line in lines}, blocks, groups)

    def scene_id(scene):
        return f"{scene['script']}:{scene['indexes'][0]}"

    for script, origin_name, choices in SHARED_FORKS:
        lines, blocks, groups = sources[script]
        choice_lines = {line for line, _, _ in choices}
        if not any(choice_lines <= group for group in groups):
            raise ValueError(f"Choices do not belong to one shared prompt: {script}:{min(choice_lines)}")
        options = []
        for line, label, name in choices:
            target = shared[script, name]
            match = LOCAL_CHOICE.match(lines[line]["text"].strip())
            indexes = {command["index"] for source in blocks[label] for command in source["commands"]}
            if match is None or match[1] != label or target["indexes"][0] not in indexes:
                raise ValueError(f"Shared choice no longer enters its catalog scene: {script}:{line}")
            options.append({"to": scene_id(target), "line": line})
        origin = scene_id(shared[script, origin_name]) if origin_name else None
        fork = make_fork(script, lines[min(choice_lines)], origin, options)
        if (script, origin_name) == ("Scenario", "The Priest’s offer after defeat"):
            game_over = scripts["GameOver"]
            entry = next(line for line in game_over if line["text"].strip() == "@gosub Scenario.FirstDeadOnPriest")
            fork["entry"] = {"script": "GameOver", "index": entry["commands"][0]["index"]}
        yield fork


def build_forks(scripts, scenes):
    forks = []
    for route in ROUTES:
        for floor in range(1, 6):
            script = f"Scenario_{route}{floor}"
            source = scripts[script]
            continuations = {target: start for start, target in CONTINUATION.get(script, {}).items()}
            for label, block in label_blocks(source).items():
                origin = f"{script}.{continuations.get(label, label)}"
                for group in choice_groups(block):
                    options = {}
                    for line in group:
                        command = line["text"].strip()
                        match = CHOICE.match(command)
                        if match and not ALWAYS_FALSE.search(command):
                            target = f"{script}.{match[2]}"
                            options.setdefault(target, {"to": target, "line": line["line"]})
                    if len(options) < 2:
                        continue
                    first_choice = group[0]
                    first_line = first_choice["line"]
                    mapped = [option for target, option in options.items() if target in scenes]
                    missing = [target for target in options if target not in scenes]
                    if missing:
                        print(f"{script}:{first_line} has uncatalogued choice targets: {', '.join(missing)}")
                    if len(mapped) >= 2:
                        forks.append(make_fork(script, first_choice, origin if origin in scenes else None, mapped))
    return forks


def build_endings(scenes, catalog, scene_evidence):
    if {ending["id"] for ending in catalog} != ENDING_SCENES.keys():
        raise ValueError("Update ENDING_SCENES to cover the ending catalogue.")
    result = {}
    for ending in catalog:
        scene_id = ENDING_SCENES[ending["id"]]
        if scene_id is None:
            result[ending["id"]] = {"floor": None, "scenes": []}
            continue
        scene = scenes[scene_id]
        if scene["route"].lower() != ending["route"] or not set(ending["flags"]).intersection(scene_evidence[scene_id]):
            raise ValueError(f"Ending scene has no matching evidence: {ending['id']} at {scene_id}")
        result[ending["id"]] = {"floor": scene["chapter"], "scenes": [scene_id]}
    return result
