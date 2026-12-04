"""Spoiler-free instructions for the script markers selected by tracker_scenes."""

# Keys are script name, without "Scenario_", and scene entry label.
# Opening and later instructions are separate when the script can skip an anchor.
HERO_FLOOR_3_SKIP = (
    "Read through the dialogue. To reach this part, avoid picking option 2 "
    "at both of the post-boss prompts on Floors 1 and 2 in the same run."
)
HERO_DISTRUST_PATH = "At the Floor 3 boss, choose the distrust answer when available (2+ distrust)."
HERO_NORMAL_PATH = "At the Floor 3 boss, choose to side with your current partner (available at 4 distrust or less)."
MAGE_MAGIC_PATH = "Choose option 1 at the Floor 3 post-boss prompt."
MAGE_NO_MAGIC_PATH = "Choose option 2 at the Floor 3 post-boss prompt."
WARRIOR_STOP_DUEL = "In the first Floor 5 duel, use the command to stop the fight once it appears."
PRIEST_EARLY_PATH = (
    "Shake your head at the Floor 5 decision on loop 8 or earlier, with no prior clear of the other three routes."
)
PRIEST_LATE_PATH = "Shake your head at the Floor 5 decision on loop 9 or later, or after clearing any of the other three routes."

OPENING_HINTS = {
    ("Hero3", "Dropout3SanSuccess"): "At the third Floor 3 event, have at least 5, 20, or 40 Sanity with two, one, or zero favorable answers respectively. Answer Yes at the first question and No at the second to get both.",
    ("Hero3", "Dropout3SanFail"): "At the third Floor 3 event, have below 5, 20, or 40 Sanity with two, one, or zero favorable answers respectively. Yes to the first question and No to the second each count as favorable.",
    ("Hero3", "DropoutBattleAfter"): "Win the Floor 3 boss fight after siding with your current partner or picking the distrust answer.",
    ("Hero4", "ToDungeon4"): f"{HERO_NORMAL_PATH} Finish the floor and take the transition to Floor 4.",
    ("Hero4", "Slime1"): f"{HERO_NORMAL_PATH} Finish section 1 of Floor 4.",
    ("Hero4", "Slime2"): f"{HERO_NORMAL_PATH} Finish section 2 of Floor 4.",
    ("Hero4", "Slime3"): f"{HERO_NORMAL_PATH} Take the final encounter tile in section 3 of Floor 4.",
    ("Hero4", "Slime3_EliteAfter"): f"{HERO_NORMAL_PATH} Win the elite encounter in section 3 of Floor 4.",
    ("Hero4", "SlimeBattleBefore"): f"{HERO_NORMAL_PATH} Take the Floor 4 boss tile.",
    ("Hero4", "SlimePastDungeonFlashback"): f"{HERO_NORMAL_PATH} Advance the Floor 4 boss approach through the scene change.",
    ("Hero4", "SlimeBattleAfter"): f"{HERO_NORMAL_PATH} Win the Floor 4 boss fight.",
    ("Hero4", "ToDungeon4NotBelieve"): f"{HERO_DISTRUST_PATH} Finish the floor and take the transition to Floor 4.",
    ("Hero4", "SlimeBattleBeforeNotBelieveRoute"): f"{HERO_DISTRUST_PATH} Take the Floor 4 boss tile.",
    ("Hero4", "SlimeBattleAfterNotBelieve"): f"{HERO_DISTRUST_PATH} Win the Floor 4 boss fight.",
    ("Hero5", "ToDungeon5"): f"{HERO_NORMAL_PATH} Win the Floor 4 boss fight and take the transition to Floor 5.",
    ("Hero5", "HeroRoute5_Hit"): "Stop the Floor 5 boss finishing gauge inside the orange band.",
    ("Hero5", "HeroRoute5_Miss"): "Stop the Floor 5 boss finishing gauge outside the orange band.",
    ("Hero5", "HeroRoute5_End"): "Stop the Floor 5 boss finishing gauge inside the orange band and continue.",
    ("Warrior2", "ToKorosuPoint"): "Choose option 2 after the Floor 1 boss. After the Floor 2 boss, keep the earlier decision at either confirmation.",
    ("Warrior2", "KorosanaiPoint"): "Choose any answer except option 2 after the Floor 1 boss. After the Floor 2 boss, keep the earlier decision at either confirmation.",
    ("Warrior5", "AfterToLv1"): f"{WARRIOR_STOP_DUEL} Continue to the rematch.",
    ("Warrior5", "WarriorBattleAfter"): f"Take option 1 at the second prompt in the final conversation. {WARRIOR_STOP_DUEL}",
    ("Warrior5", "WarriorLv1DuelAfter"): f"{WARRIOR_STOP_DUEL} Win the rematch.",
    ("Warrior5", "KillEnding"): "Choose option 2 after the Floor 1 boss. At the final conversation, take option 1 at the second prompt and complete both duels.",
    ("Warrior5", "NotKillEnding"): "Choose any answer except option 2 after the Floor 1 boss. At the final conversation, take option 1 at the second prompt and complete both duels.",
    ("Mage2", "PokerWin"): "At the Floor 2 section 3 card game, exchange five cards and play the hand.",
    ("Mage2", "PokerLoss"): "At the Floor 2 section 3 card game, exchange one or three cards and play the hand.",
    ("Mage5", "ToDungeon5NotMaryokuRoute"): f"{MAGE_NO_MAGIC_PATH} Take the transition to Floor 5.",
    ("Mage5", "PriestBattleBefore"): f"{MAGE_MAGIC_PATH} Take the second story tile on Floor 5.",
    ("Mage5", "PriestBattleBeforeBadRouteBunki"): f"{MAGE_MAGIC_PATH} Pick option 2 at the Floor 5 promise prompt, then take the second story tile.",
    ("Mage5", "PriestBattleAfter"): f"{MAGE_MAGIC_PATH} Pick option 1 at the Floor 5 promise prompt, then win the final encounter.",
    ("Mage5", "PriestBattleBadRouteBattleFinale"): f"{MAGE_MAGIC_PATH} Pick option 2 at the Floor 5 promise prompt, then win the final encounter.",
    ("Mage5", "WakimitiRoute"): f"{MAGE_NO_MAGIC_PATH} Take the side path on Floor 5.",
    ("Mage5", "NotWakimitiRoute"): f"{MAGE_NO_MAGIC_PATH} Take the main path on Floor 5.",
    ("Mage5", "PriestBattleAfterNige"): f"{MAGE_NO_MAGIC_PATH} Take the side path on Floor 5 and use Escape in its first encounter.",
    ("Mage5", "WakimitiRoute_AfterBattle2"): f"{MAGE_NO_MAGIC_PATH} Take the side path on Floor 5 and use Escape in both encounters.",
    ("Mage5", "NotMaryokuEpilogue"): f"{MAGE_NO_MAGIC_PATH} Take the Floor 5 side path, escape its first two encounters, then win the last encounter.",
    ("Mage5", "MageNotMaryokuSukiEnd"): f"{MAGE_NO_MAGIC_PATH} Choose option 1 after the Floor 4 boss, then complete the Floor 5 side path.",
    ("Mage5", "MageNotMaryokuIssyoEnd"): f"{MAGE_NO_MAGIC_PATH} Choose option 2 after the Floor 4 boss, then complete the Floor 5 side path.",
    ("Mage5", "NotMaryokuSpecialWin"): f"{MAGE_NO_MAGIC_PATH} Win the main-path encounter on Floor 5 or win one of the side-path fights that offers Escape.",
    ("Priest3", "BadEnding"): "On a run before the alternate Floor 4 ending, take the offered hand at the Floor 3 boss when the choice is available.",
    ("Priest3", "DropoutBattleAfterPriestDeny"): "Leave the hand untaken at the Floor 3 boss, then win the fight.",
    ("Priest3", "DropoutBattleAfterPriestBelieve"): "Look away at the offered-hand prompt, then win the Floor 3 boss fight.",
    ("Priest4", "SlimeSanLowBattleAfter"): "Look away at the Floor 3 offered-hand prompt, then win the Floor 4 boss fight.",
    ("Priest5", "PriestBattleBefore"): "Shake your head at the Floor 5 decision and continue into the encounter.",
    ("Priest5", "PriestBattleAfterLowLoop"): f"{PRIEST_EARLY_PATH} Win the final encounter.",
    ("Priest5", "DemonLordBattleBefore"): f"{PRIEST_EARLY_PATH} Win the final encounter and go to the next story tile.",
    ("Priest5", "Epilogue"): f"{PRIEST_EARLY_PATH} Win both encounters on Floor 5.",
    ("Priest5", "PriestBattleHighLoopBeforeForm4"): f"{PRIEST_LATE_PATH} Fight until the final encounter changes phase.",
    ("Priest5", "PriestBattleHighLoopFinisher"): f"{PRIEST_LATE_PATH} Reach the timing prompt near the end of the final encounter.",
    ("Priest5", "PriestBattleAfterHighLoop"): f"{PRIEST_LATE_PATH} Complete the final encounter's timing sequence.",
    ("Priest5", "PriestEpilogueHighLoop"): f"{PRIEST_LATE_PATH} Complete the final encounter and the prompts that follow.",
    ("Priest5", "PriestUnazukuEpilogue"): "Nod at the Floor 5 decision and continue through the scene change.",
    ("Priest5", "PriestUnazukuRollbackCoda"): "After returning from the low-Sanity Floor 4 ending, continue to Floor 5, nod at the decision, and advance through the first part of the scene.",
}

LATER_HINTS = {
    ("Hero3", "Dropout1"): ("Conditional dialogue", f"Finish section 1 of Floor 3. {HERO_FLOOR_3_SKIP}"),
    ("Hero3", "Dropout3"): ("Conditional dialogue", f"Take the final encounter tile in section 3 of Floor 3. {HERO_FLOOR_3_SKIP}"),
    ("Hero3", "Dropout3_EliteAfter"): ("Conditional dialogue", f"Win the section 3 elite fight on Floor 3. {HERO_FLOOR_3_SKIP}"),
    ("Hero3", "DropoutBattleAfter"): ("Closing narration", "Win the Floor 3 boss fight and read the aftermath through the fade to black."),
    ("Hero4", "ToDungeon4NotBelieve"): ("Closing narration", f"{HERO_DISTRUST_PATH} Take the transition to Floor 4 and read through the fade to black."),
    ("Warrior1", "OutcastBattleBefore"): ("Before the fight", "Enter the Floor 1 boss tile and advance the introduction until the fight begins."),
    ("Warrior4", "Slime1"): ("After the encounter", "Take the final scripted tile of Floor 4 section 1, win the fight, and advance the following dialogue."),
    ("Warrior5", "WarriorGlitchEnd"): ("Later sequence", "Take the only option at the first prompt in the final conversation. Choose option 2 at the second prompt and advance through the scene change."),
    ("Mage5", "ToDungeon5"): ("Before the promise prompt", f"{MAGE_MAGIC_PATH} Enter Floor 5 and advance to the promise prompt."),
    ("Mage5", "PriestBattleBefore"): ("After making the promise", "Pick option 1 at the Floor 5 promise prompt. Take the second story tile and advance the encounter introduction."),
    ("Priest4", "ToDungeon4"): ("Arrival", "Take the transition to Floor 4 and let the arrival scene begin."),
    ("Priest5", "DemonLordBattleBefore"): ("After the encounter", "On the earlier-loop path, take the next story tile after the first Floor 5 fight, then win the additional encounter."),
    ("Priest5", "PriestBattleHighLoopFinisher"): ("After the timing input", "At the end of the later-loop fight, select the single available command. Complete the timing input and advance the scene."),
    ("Priest5", "PriestBattleAfterHighLoop"): ("After the item prompt", "Complete the final encounter’s timing sequence and advance until the single item appears. Select it once it becomes available, then continue."),
}

# Prompt positions that depend on an earlier choice or fail to describe what is visible.
CHOICE_PROMPTS = {
    ("Hero3", 923): "the first question in the Floor 3 section 2 scene",
    ("Hero3", 1050): "the second question in the Floor 3 section 2 scene",
    ("Warrior2", 3485): "the first decision after the Floor 2 boss",
    ("Warrior2", 3516): "the follow-up prompt after choosing option 1 at the first decision after the Floor 2 boss",
    ("Warrior3", 772): "the enabled prompt following the disabled options in the Floor 3 section 2 scene",
    ("Warrior5", 1148): "the second prompt in the final conversation",
    ("Mage1", 304): "the follow-up prompt after picking option 5 at the second prompt in the Floor 1 section 1 scene",
    ("Mage2", 158): "the follow-up prompt after picking option 3 at the first Floor 2 prompt",
    ("Mage2", 847): "the card exchange in Floor 2 section 3",
    ("Mage2", 929): "the second prompt in the Floor 2 section 3 card game",
    ("Mage2", 1026): "the follow-up prompt after exchanging five cards and playing the hand in Floor 2 section 3",
    ("Mage4", 383): "the first Floor 4 section 1 prompt on the option 2 path from the Floor 3 post-boss choice",
    ("Mage4", 618): "the Floor 4 section 2 prompt on the option 1 path from the Floor 3 post-boss choice",
    ("Mage4", 1573): "the Floor 4 post-boss prompt on the option 2 path from the Floor 3 post-boss choice",
    ("Mage5", 251): "the Floor 5 promise prompt on the option 1 path from the Floor 3 post-boss choice",
    ("Priest2", 540): "the follow-up prompt after picking option 1 at the first Floor 2 section 2 prompt",
    ("Priest2", 820): "the follow-up prompt after picking option 2 at the first Floor 2 section 2 prompt",
    ("Priest3", 1430): "the follow-up prompt after leaving the hand untaken at the Floor 3 boss",
    ("Priest3", 1531): "the next prompt after choosing option 2 at the first follow-up to leaving the hand untaken at the Floor 3 boss",
    ("Priest5", 51): "the first prompt during the transition into Floor 5",
    ("Priest4", 1656): "the Floor 4 section 2 prompt after leaving the hand untaken on Floor 3",
    ("Priest4", 2912): "the Floor 4 post-boss prompt after leaving the hand untaken on Floor 3",
}

CHOICE_HINTS = {
    ("Hero3", "Dropout2HeroChoice2"): "At the Floor 3 section 2 scene, pick option 1 at the first question. Then choose any of the four identical options.",
    ("Hero3", "ChoiceDropoutWithHero"): "At the Floor 3 boss, choose to side with your current partner. The choice is available at 4 distrust or less.",
    ("Hero3", "ChoiceDropoutWithoutHero"): "At the Floor 3 boss, choose to side with the person asking. This choice is always available.",
    ("Hero3", "ChoiceDropoutNobody"): HERO_DISTRUST_PATH,
    ("Warrior2", "ChoiceWarriorBattleAfterKorosu"): "Choose any answer except option 2 after the Floor 1 boss. After the Floor 2 boss, choose option 1 at both prompts, then select the only answer offered.",
    ("Warrior2", "ChoiceWarriorBattleAfterKorosanai"): "Choose option 2 after the Floor 1 boss. After the Floor 2 boss, choose option 1 at both prompts, then select the only answer offered.",
    ("Warrior5", "WarriorTomeru"): "Select the only option at the first prompt in the final conversation.",
    ("Warrior5", "WarriorGlitchEnd"): "Select the only option at the first prompt in the final conversation. Choose option 2 at the second prompt when available.",
    ("Priest3", "ChoicePriestLook"): "Look away at the offered-hand prompt at the Floor 3 boss. This option needs a choice score of at least 2 and can be disabled after a return.",
    ("Priest3", "ChoiceRefuseHand"): "Leave the hand untaken at the Floor 3 boss. This option needs a choice score of 4 or less before a return.",
    ("Priest3", "ChoiceHeroRefuse"): "Leave the hand untaken at the Floor 3 boss, win the fight, then choose option 1 at the post-boss prompt when it appears.",
    ("Priest3", "ChoiceEllipsis2"): "Leave the hand untaken at the Floor 3 boss, win the fight, then choose option 2 at the post-boss prompt when it appears.",
    ("Priest3", "ChoiceTakeHand"): "Take the hand at the Floor 3 boss. This option needs a choice score of 4 or less and can be disabled after a return.",
    ("Priest5", "ChoicePriestShakeHead"): "At the Floor 5 decision, choose to shake your head when available.",
    ("Priest5", "ChoicePriestNod"): "At the Floor 5 decision, choose to nod.",
}

FLOOR_4_EVENTS = {
    "ToDungeon4": "Take the transition to Floor 4.",
    "Slime1": "Finish section 1 of Floor 4.",
    "Slime2": "Finish section 2 of Floor 4.",
    "Elite4BattleAfter": "Win the elite fight in section 3 of Floor 4.",
    "SlimeBattleBefore": "Enter the boss tile on Floor 4.",
    "SlimeBattleAfter": "Win the Floor 4 boss fight.",
}


def opening_hint(key, entry_hint):
    if key in OPENING_HINTS:
        return OPENING_HINTS[key]
    script, label = key
    if script == "Mage4":
        for suffix, guide in (("NotMaryokuRoute", MAGE_NO_MAGIC_PATH), ("MaryokuRoute", MAGE_MAGIC_PATH)):
            if label.endswith(suffix):
                return f"{guide} {FLOOR_4_EVENTS[label.removesuffix(suffix)]}"
    if script == "Priest4":
        for suffix, answer in (("SanLow", "look away"), ("SanHigh", "leave the hand untaken")):
            if label.endswith(suffix):
                return f"At the Floor 3 offered-hand prompt, {answer}. {FLOOR_4_EVENTS[label.removesuffix(suffix)]}"
    if entry_hint:
        return entry_hint
    raise ValueError(f"Missing opening hint for {key}")


def choice_checkpoint_hint(key, choice_context, current_name, floor):
    if key in CHOICE_HINTS:
        return CHOICE_HINTS[key]
    group_start, position, prompt = choice_context
    context = CHOICE_PROMPTS.get((key[0], group_start))
    if context is None:
        if current_name == "Floor entrance":
            location = f"the transition into Floor {floor}"
        elif current_name == "Floor boss · approach":
            location = f"the Floor {floor} pre-boss"
        elif current_name == "Floor boss · aftermath":
            location = f"the Floor {floor} post-boss"
        else:
            location = f"the Floor {floor} {current_name.lower()}"
        if prompt == "the dialogue prompt":
            context = f"the prompt during {location}" if current_name == "Floor entrance" else f"{location} prompt"
        else:
            context = f"{prompt} during {location}" if current_name == "Floor entrance" else f"{location} scene’s {prompt}"
    return f"At {context}, choose option {position}."


def route_parts(scene, entry_hint=None, *, choice_context=None, current_name=None):
    script, label = scene["id"].split(".", 1)
    key = (script.removeprefix("Scenario_"), label)
    has_later = len(scene["indexes"]) > 1
    if choice_context:
        first = choice_checkpoint_hint(key, choice_context, current_name, scene["chapter"])
    else:
        first = opening_hint(key, entry_hint)
    first_label = "Choice response" if choice_context else "Opening" if has_later else "Checkpoint"
    first_label = {
        ("Priest5", "DemonLordBattleBefore"): "Encounter setup",
        ("Priest5", "PriestBattleHighLoopFinisher"): "Timing prompt",
        ("Priest4", "ToDungeon4"): "Transition",
    }.get(key, first_label)
    parts = [{"label": first_label, "hint": first}]
    if has_later:
        later_label, later = LATER_HINTS.get(key, ("Later dialogue", None))
        if later is None:
            followup = "Read through the response." if choice_context else "Advance through the later part of the scene."
            later = f"{first} {followup}"
        parts.append({"label": later_label, "hint": later})
    return parts
