"""Build the tracker’s route scene catalogue from the installed story script dump."""
import json
import re
from collections import defaultdict
from pathlib import Path

from tracker_route_parts import route_parts

HERE = Path(__file__).resolve().parent
ROUTES = ("Hero", "Warrior", "Mage", "Priest")
FLOOR_EVENT = {1: "Outcast", 2: "Villainess", 3: "Dropout", 4: "Slime"}
CHOICE = re.compile(r'@choice\s+("(?:(?:\\.)|[^"\\])*"|\S+)\s+.*?\bgoto:\.([A-Za-z0-9_]+)')
MARKUP = re.compile(r"<[^>]+>|\[cif=.*?\]|\{zyouken\d+\}")
ALWAYS_FALSE = re.compile(r'\[cif=false\]|\sif:false\b')
STORY = {"PrintText", "PrintTextImmediate"}
FLOW = {"Goto", "Return", "Stop"}

# Scenes entered by the fixed Floor 5 map events or encounter callbacks.
FINALE = {
    "Hero": {
        "Floor5": ("First map scene", "Take the first scripted event tile on the final map."),
        "OutcastEvent": ("Second map scene", "Continue to the scripted event tile in the second section of the final map."),
        "OutcastMemory": ("Second map scene, continued", "Continue the second scripted map event."),
        "OutcastBattleAfter": ("Second section aftermath", "Win the encounter that starts in the second scripted map event."),
        "VillainessMemory": ("Third map scene", "Take the scripted event tile in the third section of the final map."),
        "VillainnessBattleAfter": ("Third section aftermath", "Win the encounter that starts in the third scripted map event."),
        "DropoutMemory": ("Fourth map scene", "Take the scripted event tile in the fourth section of the final map."),
        "DropoutBattleAfter": ("Fourth section aftermath", "Win the encounter that starts in the fourth scripted map event."),
        "PriestBattleBefore": ("Final encounter", "Take the final scripted event tile on the last map."),
        "HeroRoute5_Hit": ("Final timing check · success", "Win the final encounter and succeed at the timing check."),
        "HeroRoute5_Miss": ("Final timing check · miss", "Win the final encounter and let the timing check miss."),
        "HeroRoute5_End": ("Epilogue", "Finish the final encounter and its timing check."),
    },
    "Warrior": {
        "Floor5": ("First map scene", "Take the first scripted event tile on the final map."),
        "Last1": ("Second map scene", "Take the scripted event tile in the second section of the final map."),
        "Last1BattleAfter": ("Second section aftermath", "Win the encounter in the second section of the final map."),
        "Last2": ("Third map scene", "Take the scripted event tile in the third section of the final map."),
        "Last2BattleAfter": ("Third section aftermath", "Win the encounter in the third section of the final map."),
        "Last3": ("Fourth map scene", "Take the scripted event tile in the fourth section of the final map."),
        "Last3BattleAfter": ("Fourth section aftermath", "Win the encounter in the fourth section of the final map."),
        "WarriorBattleBefore": ("Final encounter", "Take the final scripted event tile on the last map."),
        "WarriorBattleAfter": ("Final encounter aftermath", "Complete the final encounter."),
        "WarriorLv1DuelAfter": ("Final duel aftermath", "Reach the alternate duel in the final encounter."),
        "NotKillEnding": ("Final decision · spare", "Complete the final duel on its nonlethal branch."),
        "KillEnding": ("Final decision · kill", "Complete the final duel on its lethal branch."),
    },
    "Mage": {
        "PriestBattleBefore": ("Final encounter", "Continue to the second scripted event on the final map after taking the magic branch."),
        "PriestBattleAfter": ("Final encounter aftermath", "Win the final encounter after taking the magic branch and making the promise."),
        "PriestBattleBeforeBadRouteBunki": ("Final encounter · alternate approach", "Take the magic branch and stay silent at the promise prompt."),
        "PriestBattleBadRouteBattleFinale": ("Final encounter · alternate resolution", "Take the magic branch, stay silent at the promise prompt, and resolve the ensuing encounter."),
        "ToDungeon5NotMaryokuRoute": ("Floor entrance · without magic", "Ask the Mage to leave their magic behind at the end of Floor 3."),
        "WakimitiRoute": ("Side path", "Take the side path on the final map after leaving the Mage’s magic behind."),
        "WakimitiRoute_AfterBattle1": ("Side path · first encounter", "Continue the side path to the next scripted tile."),
        "WakimitiRoute_AfterBattle2": ("Side path · second encounter", "Continue the side path to its last scripted tile."),
        "PriestBattleAfterNige": ("Side path · first encounter aftermath", "Complete the first encounter on the side path."),
        "NotWakimitiRoute": ("Main path", "Stay on the main path of the final map after leaving the Mage’s magic behind."),
        "NotMaryokuEpilogue": ("Side path epilogue", "Complete the last side-path encounter."),
        "MageNotMaryokuSukiEnd": ("Side path epilogue · first answer", "Complete the side path after choosing the more direct answer near the end of Floor 4."),
        "MageNotMaryokuIssyoEnd": ("Side path epilogue · second answer", "Complete the side path after choosing the more reserved answer near the end of Floor 4."),
        "NotMaryokuSpecialWin": ("Final encounter · special victory", "Trigger the special victory during a final encounter on the route without magic."),
    },
    "Priest": {
        "PriestBattleBefore": ("Final encounter", "Continue through the scripted event on the final map."),
        "PriestBattleAfterLowLoop": ("Final encounter aftermath · first path", "Win the final encounter after choosing the more dependent path at the Floor 3 boss."),
        "PriestBattleAfterHighLoop": ("Final encounter aftermath · second path", "Win the final encounter after choosing the more independent path at the Floor 3 boss."),
        "DemonLordBattleBefore": ("Additional encounter", "Continue beyond the final encounter on the first path."),
        "Epilogue": ("Additional encounter aftermath", "Complete the additional encounter on the first path."),
        "PriestEpilogueHighLoop": ("Epilogue · second path", "Complete the final encounter on the second path."),
        "PriestUnazukuEpilogue": ("Epilogue · nod", "Nod at the late invitation prompt on the final map."),
        "PriestBattleHighLoopBeforeForm4": ("Final encounter · late phase", "Reach the late phase of the final encounter on the second path."),
        "PriestBattleHighLoopFinisher": ("Final encounter · finishing sequence", "Reach the finishing sequence of the final encounter on the second path."),
    },
}

ADDITIONAL = {
    "Scenario_Hero2": {"VillainessAfterDealer": ("Section 3 aftermath", "Win the encounter at the end of Floor 2, section 3.")},
    "Scenario_Hero3": {
        "Dropout3_EliteAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 3, section 3."),
        "Dropout3SanSuccess": ("Section 3 check · pass", "Pass the sanity check at the end of Floor 3, section 3."),
        "Dropout3SanFail": ("Section 3 check · fail", "Fail the sanity check at the end of Floor 3, section 3."),
    },
    "Scenario_Hero4": {"Slime3_EliteAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 4, section 3.")},
    "Scenario_Warrior2": {"DealerBattleAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 2, section 3.")},
    "Scenario_Warrior4": {"GiantBattleAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 4, section 3.")},
    "Scenario_Mage3": {"Elite3BattleAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 3, section 3.")},
    "Scenario_Mage4": {"Slime3After": ("Section 3 aftermath", "Win the encounter at the end of Floor 4, section 3.")},
    "Scenario_Priest2": {"EliteBattleAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 2, section 3.")},
    "Scenario_Priest3": {"EliteBattle3After": ("Section 3 aftermath", "Win the encounter at the end of Floor 3, section 3.")},
    "Scenario_Priest4": {"Slime3BattleAfter": ("Section 3 aftermath", "Win the encounter at the end of Floor 4, section 3.")},
}

STORY_VARIANTS = {
    "Scenario_Mage2": [
        ("PokerWin", "Poker game · win", ["At the Floor 2, section 3 card game, exchange all five cards and then choose to play the hand."], [948, 1006]),
        ("PokerLoss", "Poker game · loss", ["At the Floor 2, section 3 card game, exchange one or three cards and then choose to play the hand."], [1202, 1271]),
    ],
    "Scenario_Priest5": [
        ("PriestUnazukuRollbackCoda", "Epilogue · after returning", ["Nod at the Floor 5 decision after being sent back by the low-Sanity Floor 4 ending."], [1632, 1679]),
    ],
}

CHOICE_PREREQUISITES = {
    "Scenario_Mage2": {
        label: "Exchange all five cards and then play the hand to make this prompt appear."
        for label in ("MageWishFuture", "MageWishLapPillow", "MageWishThinkLater")
    },
}

ANCHOR_LINES = {
    "Scenario_Hero4": {"SlimePastDungeonFlashback": [1213]},
    "Scenario_Priest5": {"PriestUnazukuEpilogue": [1530, 1606]},
    "Scenario_Warrior5": {"WarriorGlitchEnd": [1985, 2033]},
}

SKIP = {
    "Scenario_Hero1": {"Outcast3"},
    "Scenario_Hero5": {"PriestBattleAfter"},
    "Scenario_Mage1": {"Outcast3"},
    "Scenario_Warrior4": {"RouletteStartGoto", "RouletteStop", "ClearButtonAfter"},
    "Scenario_Mage5": {"RouletteDevour1", "RouletteDevour2", "RouletteDevour3"},
    "Scenario_Priest5": {"PriestHeartBladeSelected"},
}

# This entry label falls directly through to the following scene label.
CONTINUATION = {"Scenario_Hero3": {"Dropout2": "Dropout2_ViewChange"}}


def route_entries(route, floor):
    entries = {}
    if floor > 1:
        prior = floor - 1
        entries[f"ToDungeon{floor}"] = ("Floor entrance", f"Take the scripted transition tile at the end of Floor {prior}.")
    if floor == 5:
        entries.update(FINALE[route])
    else:
        stem = FLOOR_EVENT[floor]
        for stage in range(1, 4):
            if stage == 3 and floor > 1:
                condition = f"Take the final enemy or elite tile in Floor {floor}, section 3."
            elif route == "Warrior" and ((floor, stage) == (2, 1) or (floor == 4 and stage <= 2)):
                condition = f"Take the final scripted event tile in Floor {floor}, section {stage}."
            else:
                condition = f"Finish section {stage} of Floor {floor}."
            entries[f"{stem}{stage}"] = (f"Section {stage} story", condition)
        entries[f"{stem}BattleBefore"] = ("Floor boss · approach", f"Enter the boss tile on Floor {floor}.")
        entries[f"{stem}BattleAfter"] = ("Floor boss · aftermath", f"Win the boss encounter on Floor {floor}.")
    entries.update(ADDITIONAL.get(f"Scenario_{route}{floor}", {}))
    return entries


def label_blocks(lines):
    blocks = {}
    current = None
    for line in lines:
        if line["type"] == "LabelScriptLine":
            current = line["text"].strip().removeprefix("#").strip()
            blocks[current] = []
        elif current is not None:
            blocks[current].append(line)
    return blocks


def choice_options(lines):
    found = defaultdict(list)
    choices = []
    for line in lines:
        text = line["text"].strip()
        if text.startswith("@choice "):
            choices.append((line["line"], text))
        elif choices and text.startswith(("@stop", "@wait i", "@clearChoice", "# ")):
            group = list(dict.fromkeys(CHOICE.match(opt)[0] if CHOICE.match(opt) else opt for _, opt in choices))
            for source, opt in choices:
                match = CHOICE.match(opt)
                if match is None or ALWAYS_FALSE.search(opt):
                    continue
                summary, target = match.groups()
                summary = MARKUP.sub("", summary.strip('"')).replace("{itininsyouJp}", "私").strip()
                if summary:
                    found[target].append((source, choices[0][0], group.index(match[0]) + 1, summary))
            choices = []
    return found


def story_line(line):
    if line["type"] == "GenericTextScriptLine":
        return True
    return any(command["type"] in STORY for command in line["commands"])


def branch_anchor_lines(lines, *, must_have_story):
    """Select opening and later beats in the initial exclusive portion of a scene."""
    candidates = []
    fallback = []
    depth = 0
    for line in lines:
        raw = line["text"].strip()
        if raw.startswith("@if "):
            depth += 1
        elif raw == "@endif":
            depth = max(depth - 1, 0)
        elif not depth:
            if raw == "@stop" or raw.startswith(("@return", "@goto ")):
                if not re.search(r"\sif:", raw):
                    break
            elif story_line(line) and not re.search(r"\sif:", raw):
                candidates.append(line)
            elif raw.startswith(("@back ", "@char ", "@choice ", "@gosub ")):
                fallback.append(line)
    if not candidates and not must_have_story:
        candidates = fallback
    if len(candidates) >= 6:
        return [candidates[0], candidates[-1]]
    return candidates[:1]


def load_overrides():
    combined = {}
    for file in ("tracker_hero_hints.json", "tracker_warrior_hints.json", "tracker_mage_priest_hints.json"):
        path = HERE / file
        combined.update(json.loads(path.read_text(encoding="utf-8")))
    return combined


def build(scripts, english):
    overrides = load_overrides()
    catalog = []
    for route in ROUTES:
        for floor in range(1, 6):
            script = f"Scenario_{route}{floor}"
            lines = scripts[script]
            source_lines = {line["line"]: line for line in lines}
            entries = route_entries(route, floor)
            blocks = label_blocks(lines)
            choices = choice_options(lines)
            hints = overrides.get(script, {})
            prompt_groups = list(dict.fromkeys(group for options in choices.values() for _, group, _, _ in options))
            prompt_groups.sort()
            entry_lines = {
                line["text"].strip().removeprefix("#").strip(): line["line"]
                for line in lines if line["type"] == "LabelScriptLine"
            }
            entry_starts = sorted(entry_lines[label] for label in entries if label in entry_lines)

            def choice_hint(options):
                _, group_start, position, _ = options[0]
                low = max((line for line in entry_starts if line < group_start), default=0)
                high = min((line for line in entry_starts if line > group_start), default=float("inf"))
                local_groups = [group for group in prompt_groups if low < group < high]
                prompt = f"prompt {local_groups.index(group_start) + 1}" if len(local_groups) > 1 else "the dialogue prompt"
                return position, prompt

            current_name = "Floor story"
            current_conditions = [f"Continue the story on Floor {floor}."]
            for label, block in blocks.items():
                if label in SKIP.get(script, set()):
                    continue
                hint = hints.get(label, {})
                choice = choices.get(label, [])
                if label in entries:
                    current_name, condition = entries[label]
                    current_conditions = [condition]
                    name, conditions, reveal = current_name, current_conditions, []
                elif hint:
                    name, conditions, reveal = label, current_conditions, []
                elif choice:
                    position, prompt = choice_hint(choice)
                    heading = f"{prompt.capitalize()} · " if prompt != "the dialogue prompt" else ""
                    name = f"{current_name} · {heading}option {position}"
                    conditions = current_conditions + [f"Choose the answer listed in the reveal at {prompt} (option {position} in script order)."]
                    reveal = []
                    for source, _, _, japanese in choice:
                        localized = english.get(script, {}).get(str(source))
                        if localized:
                            reveal.append(f"Choice: {MARKUP.sub('', localized).strip()}")
                        else:
                            reveal.append(f"Source Japanese choice: 「{japanese}」")
                    reveal = list(dict.fromkeys(reveal))
                    prereq = CHOICE_PREREQUISITES.get(script, {}).get(label)
                    if prereq:
                        conditions = current_conditions + [prereq, "Choose the answer listed in the reveal."]
                else:
                    continue
                name = hint.get("name", name)
                conditions = hint.get("conditions", conditions)
                reveal = hint.get("reveal", reveal)
                continuation = CONTINUATION.get(script, {}).get(label)
                if continuation:
                    block = blocks[continuation]
                explicit = ANCHOR_LINES.get(script, {}).get(label)
                anchors = (
                    [source_lines[line] for line in explicit]
                    if explicit else branch_anchor_lines(block, must_have_story=bool(choice and not hint))
                )
                indexes = [anchor_index(line) for line in anchors if line["commands"]]
                if not indexes:
                    continue
                row = {
                    "id": f"{script}.{label}",
                    "route": route,
                    "chapter": floor,
                    "script": script,
                    "name": name,
                    "conditions": conditions,
                    "indexes": sorted(set(indexes)),
                }
                row["parts"] = route_parts(
                    row, entries[label][1] if label in entries else None,
                    choice_context=(choice[0][1], *choice_hint(choice)) if choice else None,
                    current_name=current_name,
                )
                if reveal:
                    row["reveal"] = reveal
                catalog.append(row)
            for variant, name, conditions, anchors in STORY_VARIANTS.get(script, []):
                row = {
                    "id": f"{script}.{variant}",
                    "route": route,
                    "chapter": floor,
                    "script": script,
                    "name": name,
                    "conditions": conditions,
                    "indexes": [anchor_index(source_lines[line]) for line in anchors],
                }
                row["parts"] = route_parts(row)
                catalog.append(row)
    return catalog


def anchor_index(line):
    commands = line["commands"]
    return next((c["index"] for c in reversed(commands) if c["type"] in STORY), commands[-1]["index"])
