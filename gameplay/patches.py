"""Gameplay edits for the serialized assets in Steam build 26845264."""
from copy import deepcopy
from hashlib import sha256


class Script:
    """Edit Naninovel lines and their compiled commands without shifting save positions."""

    def __init__(self, tree):
        self.lines = tree["lines"]
        self.entries = tree["references"]["RefIds"]
        self.refs = {entry["rid"]: entry for entry in self.entries}
        self.next_id = max(self.refs) + 1

    def entry(self, index):
        return self.refs[self.lines[index]["rid"]]

    def line(self, index):
        return self.entry(index)["data"]

    def command(self, index):
        return self.refs[self.line(index)["command"]["rid"]]["data"]

    def set_text(self, index, text):
        self.line(index).update(lineText=text, lineHash=sha256(text.encode()).hexdigest()[:8])

    def clone(self, target, source):
        """Fill a spare line, duplicating its command and relocating playback spots."""
        dest = self.entry(target)
        assert dest["type"]["class"] in ("CommentScriptLine", "EmptyScriptLine")
        original = self.entry(source)
        dest["type"] = deepcopy(original["type"])
        data = dest["data"] = deepcopy(original["data"])
        data["lineIndex"] = target
        if "command" not in data:
            return
        command = deepcopy(self.refs[data["command"]["rid"]])
        script = command["data"]["playbackSpot"]["scriptName"]

        def relocate(obj):
            if isinstance(obj, dict):
                if obj.get("scriptName") == script and obj.get("lineIndex") == source:
                    obj["lineIndex"] = target
                for value in obj.values():
                    relocate(value)
            elif isinstance(obj, list):
                for value in obj:
                    relocate(value)

        relocate(command["data"])
        command["rid"] = self.next_id
        self.refs[self.next_id] = command
        self.entries.append(command)
        data["command"]["rid"] = self.next_id
        self.next_id += 1


def literal(command, key, value):
    parameter = command[key]
    parameter.update(value=value, hasValue=1)
    parameter["dynamicValue"].update(ValueText="", Expressions=[])


RESET = "@vcam rotation:0,0,0 time:0 wait:true"


def patch_skip_to_end(tree):
    script = Script(tree)
    # Reuse the game's own end-of-section marker placement before processing
    # the final tile. The Mage detour has two different story endpoints.
    subroutine = "SkipSelectedMap"
    action = "skipToFinalTile"
    selected = f'mapChoiceAction=="{action}"'
    allowed = "xSwitchDungeonTutorial!=1&&(dungeonId!=9||sectionId!=2)&&dungeonX<GetLastSelectableMapX()"
    assert script.line(339)["lineText"].startswith("@clearChoice")
    assert script.line(352)["lineText"] == "@gosub Func.ReduceItemDurabilityOnMove if:reduceTarget>0"
    assert script.line(49)["lineText"] == "@return"
    script.clone(50, 20)
    script.line(50)["labelText"] = subroutine
    script.set_text(50, "# " + subroutine)
    for target, source in zip(range(51, 55), range(30, 34)):
        script.clone(target, source)
        condition = selected + "&&dungeonX>0" if source == 33 else selected
        literal(script.command(target), "ConditionalExpression", condition)
        original = script.line(source)["lineText"].strip().split(" if:")[0]
        script.set_text(target, original + " if:" + condition)
    script.clone(55, 352)
    script.clone(56, 49)
    script.set_text(352, "@gosub ." + subroutine)
    call = script.command(352)
    call["ConditionalExpression"] = deepcopy(script.command(49)["ConditionalExpression"])
    call["Path"] = deepcopy(script.command(2)["Path"])
    call["Path"]["value"]["value"]["value"] = subroutine

    script.clone(332, 335)
    choice = script.command(332)
    button = "Buttons/CustomChoiceHandlerButton_GrayBack"
    literal(choice, "ChoiceSummary", "Skip to end of map")
    literal(choice, "ConditionalExpression", allowed)
    literal(choice, "ButtonPath", button)
    choice["OnSelected"]["value"][0]["value"] = f'@set mapChoiceAction="{action}"'
    choice["ButtonPosition"] = deepcopy(script.command(4338)["ButtonPosition"])
    for component, position in zip(choice["ButtonPosition"]["value"], (0, -95)):
        component["value"] = float(position)
    script.set_text(332, f'@choice "Skip to end of map" button:{button} pos:0,-95 '
                    f'handler:ExplorationMapSide show:false do:"@set mapChoiceAction=\\"{action}\\"" isTrans:false if:{allowed}')


def patch_dungeon_camera(tree):
    script = Script(tree)
    # Give true map-to-story transitions a level camera. The new entry point
    # falls through into the existing UI helper, which stories also call mid-scene.
    entry = "EnterStoryFromMap"
    assert script.line(576)["lineText"] == "@goto .MapMove"
    assert script.line(579)["labelText"] == "BeforeNovelHideUI"
    script.clone(577, 579)
    script.line(577)["labelText"] = entry
    script.set_text(577, "# " + entry)
    script.clone(578, 384)
    camera = script.command(578)
    camera["Offset"] = deepcopy(camera["OffsetAdd"])
    assert not camera["Offset"]["hasValue"] and not camera["Offset"]["dynamicValue"]["Expressions"]
    camera["Wait"]["value"] = 1
    camera["Duration"]["value"] = 0.0
    script.set_text(578, RESET)

    for index in (392, 443, 458, 465, 486, 497, 560, 1287):
        line = script.line(index)
        assert line["lineText"].strip().split(" if:")[0] == "@gosub .BeforeNovelHideUI"
        target = script.command(index)["Path"]["value"]["value"]
        assert target["value"] == "BeforeNovelHideUI"
        line["lineText"] = line["lineText"].replace(".BeforeNovelHideUI", "." + entry)
        target["value"] = entry


def patch_battle(tree):
    script = Script(tree)
    assert script.line(5033)["lineText"] == "@vcam offset:,0,-100 rotation:0,0,0 time:0.5 wait:false"
    assert script.line(5034)["lineText"] == "@vcam offset:,0,-100 rotation:0,0,0 time:2 wait:false"
    # Complete the rotation before the asynchronous camera movement starts.
    camera = script.command(5033)
    camera["Offset"].update(value=[], hasValue=0)
    camera["Duration"]["value"] = 0.0
    camera["Wait"]["value"] = 1
    script.line(5033)["lineText"] = RESET

    # Both terminal paths also level the camera after victory effects and
    # inventory prompts, just before they return control to the caller.
    for index in (5203, 5294):
        assert script.line(index)["lineText"] == ";"
        assert script.line(index + 1)["lineText"] == "@resetGosubReturnSpots Battle"
        script.clone(index, 5033)
        script.set_text(index, RESET)


def patch_mage(tree):
    script = Script(tree)
    assert script.line(813)["lineText"].strip() == "@vcam offset:0,-1.74 rotation:0,0,0 time:0.5 wait:false"
    rotation = script.command(813)["Rotation"]
    # An existing save inside the flashback can be past the map transition.
    # Preserve the original line hashes used to resume the scene.
    for index, position in ((377, "0,0,{vcamDefaultZ}"), (393, "0,0,{vcamDefaultZ+20}")):
        line = script.line(index)
        assert line["lineText"].strip() == f"@vcam pos:{position} time:1 wait:false"
        move = script.command(index)
        assert not move["Rotation"]["hasValue"]
        move["Rotation"] = deepcopy(rotation)
        line["lineText"] = f"@vcam pos:{position} rotation:0,0,0 time:1 wait:false"


def patch_sword(table_name, tree):
    def row(key, value):
        match, = [record for record in tree["datas"] if record[key] == value]
        return match

    if table_name == "Item":
        hand = row("resourceName", "default")
        assert hand["battleActionSet"] == "emptyHand" and hand["useLimit"] == -1
        hand["cursorWidth"] = row("resourceName", "debug")["cursorWidth"]
        return
    if table_name != "ActionSet":
        raise ValueError(f"Unknown sword table {table_name!r}")

    attack = row("name", "emptyHand")
    all_enemies = row("name", "atkEnemyAll")
    assert attack["actionNames"] == all_enemies["actionNames"] == [1]
    attack["actionTargets"] = deepcopy(all_enemies["actionTargets"])
    attack["actionValues"] = [10_000.0]
    attack["actionStatusCalcs"] = ["0"]
    for source_name, effect in (("scythe", "ignoreStateEffects"), ("lasorSword", "ignoreBlock")):
        source = row("name", source_name)
        effect_index = source["exEffects"].index(effect)
        for key in ("exEffects", "exEffectOptions", "exEffectStatusCalcs",
                    "exConditions", "exConditionStatusCalcs", "exConditionOptions"):
            attack[key].append(source[key][effect_index])
