"""Connect the tracked story beats using the installed game's script export."""
import re

ROUTES = ("Hero", "Warrior", "Mage", "Priest")
FLOOR_CHANGE = "Dungeon:435–456, 541–548"
SECTIONS = "Dungeon:550–568, 4558–4562"
ELITE = "Dungeon:389–403, 4558–4562"
BOSS = "Dungeon:483–504, 4558–4562"

# Required intermediate scenes for endings that share a resolution scene or
# depend on a prior choice the graph can otherwise route around.
ENDING_WAYPOINTS = {
    "hero": ["Scenario_Hero3.ChoiceDropoutWithHero"],
    "hero4Bad": ["Scenario_Hero3.ChoiceDropoutNobody"],
    "warrior": ["Scenario_Warrior2.KorosanaiPoint"],
    "warrior_hakoniwa": ["Scenario_Warrior2.ChoiceWarriorBattleAfterKorosu"],
    "warriorKill": ["Scenario_Warrior1.ChoiceOutcastFinalB"],
    "warriorAfterGlitch": ["Scenario_Warrior5.WarriorGlitchEnd"],
    "mageMaryoku": ["Scenario_Mage5.MageChoiceYakusokuSuru"],
    "mage5YakusokuSinaiBad": ["Scenario_Mage5.MageChoiceYakusokuSinai"],
    "mageNotMaryokuSuki": ["Scenario_Mage4.MageChoicekokuhakusuki"],
    "mageNotMaryokuIssyo": ["Scenario_Mage4.MageChoicekokuhakuflat"],
    "priestNodAfterLowSan": ["Scenario_Priest4.SlimeSanLowBattleAfter", "Scenario_Priest3.ChoiceRefuseHand"],
}


def build(scripts, route_scenes, shared, paths):
    scenes = {scene["id"] for scene in route_scenes}
    scenes.update(f"{scene['script']}:{scene['indexes'][0]}" for scene in shared)
    links = {}

    def link(start, end, label, source, kind="progression"):
        if start not in scenes or end not in scenes or start == end:
            raise ValueError(f"Invalid flow edge {start} → {end}")
        if (start, end) in links:
            raise ValueError(f"Duplicate flow edge {start} → {end}")
        for ref in source.split("; "):
            script, refs = ref.split(":")
            lines = scripts[script]
            for number in re.findall(r"\d+", refs):
                if not 0 <= int(number) < len(lines):
                    raise ValueError(f"Missing source line {script}:{number}")
        links[start, end] = {"from": start, "to": end, "kind": kind, "label": label, "source": source}

    def chain(script, ids, label, source, kind="progression"):
        for start, end in zip(ids, ids[1:]):
            link(f"{script}.{start}", f"{script}.{end}", label, source, kind)

    def within(script, start, end, label, refs, kind="progression"):
        chain(script, [start, end], label, f"{script}:{refs}", kind)

    def next_floor(route, floor, start, end=None, label=None, kind="progression", source=FLOOR_CHANGE):
        link(f"Scenario_{route}{floor}.{start}", f"Scenario_{route}{floor + 1}.{end or f'ToDungeon{floor + 1}'}",
             label or f"Clear Floor {floor} and take the passage onward", source, kind)

    link("Opening:35", "Opening:237", "Win the opening Slime fight", "Opening:290–330")
    link("Opening:237", "Opening2:25", "Continue to the Hero’s party", "Opening:385")
    link("Opening2:25", "Opening3:30", "Finish the card game", "Opening2:377")
    for target, partner, line in [(73, "Hero", 77), (281, "Mage", 78), (499, "Warrior", 79), (736, "Priest", 80)]:
        link("Opening3:30", f"Opening3:{target}", f"Talk to the {partner}", f"Opening3:{line}", "conditional")
    link("Opening3:112", "Opening3:168", "Continue the Hero’s conversation", "Opening3:211, 239–265")
    link("Opening3:140", "Opening3:168", "Continue the Hero’s conversation", "Opening3:236–265")
    for scene, line in [(168, 462), (281, 846), (499, 1294), (736, 1807)]:
        link(f"Opening3:{scene}", "Opening3:1148", "Finish a conversation and plan the escape", f"Opening3:81, {line}", "conditional")
    for scene, line in [(464, 812), (487, 824), (923, 1585)]:
        link(f"Opening3:{scene}", "Opening3:1148", "Finish the conversation and plan the escape", f"Opening3:81, {line}", "conditional")
    link("Opening3:832", "Opening3:923", "Return to the ritual choice and refuse", "Opening3:1432–1434, 1547", "return")
    link("Opening3:736", "Opening3:832", "Ask about escape and accept the ritual", "Opening3:1389, 1432", "conditional")
    link("Opening3:736", "Opening3:923", "Ask about escape and refuse the ritual", "Opening3:1389, 1434", "conditional")
    opening = {"Hero": (1312, 1986, 2357), "Warrior": (1919, 1987, 3268),
               "Mage": (1475, 1988, 2797), "Priest": (1818, 1989, 2990)}
    for route, (scene, choice, departure) in opening.items():
        condition = "Choose and confirm the Priest after unlocking the route" if route == "Priest" else f"Choose and confirm the {route}"
        link("Opening3:1148", f"Opening3:{scene}", condition, f"Opening3:{choice}, 2020–2033", "conditional")
        if route != "Mage":
            link(f"Opening3:{scene}", f"Scenario_{route}1.Outcast1", "Set out and finish the first section",
                 f"Opening3:{departure}; {SECTIONS}")
    for target, label, line in [(1666, "Call the staff useless", 2652), (1700, "Defend the staff", 2653)]:
        link("Opening3:1475", f"Opening3:{target}", label, f"Opening3:{line}", "conditional")
        link(f"Opening3:{target}", "Scenario_Mage1.Outcast1", "Set out and finish the first section",
             f"Opening3:2797; {SECTIONS}")
    for start, end, line in [(1475, 1552, 2471), (1148, 1838, 2863)]:
        link(f"Opening3:{start}", f"Opening3:{end}", "Reconsider your choice", f"Opening3:{line}", "conditional")
    for start, line in [(1552, 2513), (1838, 2903)]:
        for route, (scene, choice, _) in opening.items():
            link(f"Opening3:{start}", f"Opening3:{scene}", f"Return to partner selection and choose the {route}",
                 f"Opening3:{choice}, {line}", "return")
    link("Scenario:40", "Opening3:1818", "Accept the Priest’s offer and confirm", "Scenario:85; Opening3:1989, 2862", "conditional")

    for scene, destination, label, source in [
        ("Dungeon:2346", "Dungeon:2380", "Ask who is there and succeed on the roulette", "Dungeon:3196–3198"),
        ("Dungeon:2792", "Dungeon:2819", "Pray and succeed on the roulette", "Dungeon:3823–3825"),
        ("Dungeon:2968", "Dungeon:3008", "Choose the partner option and confirm if prompted", "Dungeon:4029–4033, 4066–4080"),
        ("Scenario_Hero1.OutcastBattleBefore", "Scenario:77", "Read the Outcast’s memories at the confrontation", "Scenario_Hero1:392"),
        ("Scenario_Mage1.OutcastBattleBefore", "Scenario:77", "Read the Outcast’s memories at the confrontation", "Scenario_Mage1:745"),
        ("Scenario_Priest1.OutcastBattleBefore", "Scenario:77", "Read the Outcast’s memories at the confrontation", "Scenario_Priest1:593"),
        ("Scenario_Hero3.ChoiceDropoutWithoutHero", "Scenario:286", "Join the Dropout", "Scenario_Hero3:2280"),
        ("Scenario_Warrior3.ChoiceWarriorRakudaiWith", "Scenario:286", "Join the Dropout", "Scenario_Warrior3:1580"),
        ("Scenario_Priest3.BadEnding", "Scenario:286", "Join the Dropout before the rollback", "Scenario_Priest3:1747"),
    ]:
        link(scene, destination, label, source, "conditional")

    for route in ROUTES:
        script = f"Scenario_{route}1"
        sections = ["Outcast1", "Outcast2"]
        if route in ("Warrior", "Priest"):
            sections.append("Outcast3")
        chain(script, sections, "Finish the next section", SECTIONS)
        chain(script, [sections[-1], "OutcastBattleBefore"], "Advance to the floor boss", BOSS)
        chain(script, ["OutcastBattleBefore", "OutcastBattleAfter"], "Win the Outcast fight",
              f"{script}:" + {"Hero": "570–571", "Warrior": "1297–1305", "Mage": "829–835", "Priest": "680–686"}[route])
        post = {
            "Hero": ["OutcastChoiceBelieveHero", "OutcastChoiceCantTrustHero", "OutcastChoiceUnknown"],
            "Warrior": [f"ChoiceOutcastFinal{answer}" for answer in "ABCDE"],
            "Mage": ["MageChoiceRiyuuHuyou", "MageChoiceRiyuuToku"],
            "Priest": ["PriestChoiceTrust", "PriestChoiceNotTrust"],
        }[route]
        for start in post:
            next_floor(route, 1, start)
        if route != "Priest":
            link(f"{script}.OutcastBattleBefore", "Scenario:4", "First qualifying defeat on Floor 1 or 2", "GameOver:38–50", "failure")

    chains = {
        "Hero2": ["ToDungeon2", "Villainess2", "Villainess3", "VillainessAfterDealer", "VillainessBattleBefore"],
        "Warrior2": ["ToDungeon2", "Villainess1", "Villainess2", "Villainess3", "DealerBattleAfter", "VillainessBattleBefore"],
        "Mage2": ["ToDungeon2", "Villainess1", "Villainess2", "Villainess3", "VillainessBattleBefore"],
        "Priest2": ["ToDungeon2", "Villainess1", "Villainess2", "Villainess3", "EliteBattleAfter", "VillainessBattleBefore"],
        "Hero3": ["ToDungeon3", "Dropout1", "Dropout2", "Dropout3", "Dropout3_EliteAfter", "DropoutBattleBefore"],
        "Warrior3": ["ToDungeon3", "Dropout1", "Dropout2", "Dropout3", "DropoutBattleBefore"],
        "Mage3": ["ToDungeon3", "Dropout1", "Dropout2", "Elite3BattleAfter", "DropoutBattleBefore"],
        "Priest3": ["ToDungeon3", "Dropout1", "Dropout2", "Dropout3", "EliteBattle3After", "DropoutBattleBefore"],
        "Hero4": ["ToDungeon4", "Slime1", "Slime2", "Slime3", "Slime3_EliteAfter", "SlimeBattleBefore"],
        "Warrior4": ["ToDungeon4", "Slime1", "Slime2", "Slime3", "GiantBattleAfter", "SlimeBattleBefore"],
    }
    for suffix, ids in chains.items():
        for start, end in zip(ids, ids[1:]):
            source = BOSS if end.endswith("BattleBefore") else ELITE if end.endswith(("EliteAfter", "BattleAfter", "AfterDealer", "3")) else SECTIONS
            if suffix in {"Warrior2", "Warrior4"} and end in {"Villainess1", "Slime1", "Slime2"}:
                source = "Dungeon:457–470, 558–568"
            chain(f"Scenario_{suffix}", [start, end], "Advance through the floor", source)

    for route, refs in [("Hero", "1338–1342"), ("Warrior", "3359–3366"), ("Mage", "2314–2316"), ("Priest", "1499–1501")]:
        script = f"Scenario_{route}2"
        within(script, "VillainessBattleBefore", "VillainessBattleAfter", "Win the Villainess fight", refs)
        if route != "Priest":
            link(f"{script}.VillainessBattleBefore", "Scenario:4", "First qualifying defeat on Floor 1 or 2", "GameOver:38–50", "failure")
    for start in ("ChoiceVillainessLastTsurai", "ChoiceVillainessLastKaibutsu", "ChoiceVillainessLastWakaranai"):
        next_floor("Hero", 2, start)
    for start in ("ToKorosuPoint", "KorosanaiPoint", "ChoiceWarriorBattleAfterKorosu", "ChoiceWarriorBattleAfterKorosanai"):
        next_floor("Warrior", 2, start)
    next_floor("Mage", 2, "VillainessBattleAfter")
    next_floor("Priest", 2, "VillainessBattleAfter")

    hero3 = "Scenario_Hero3"
    within(hero3, "Dropout2HeroChoice1Hai", "Dropout2HeroChoice2", "Continue the conversation after saying yes", "927–941")
    for branch, label in [("Dropout3SanSuccess", "Meet the Sanity threshold of 5, 20 or 40, based on earlier choices"),
                          ("Dropout3SanFail", "Fall below the Sanity threshold set by earlier choices")]:
        within(hero3, "Dropout3", branch, label, "1560–1587", "conditional")
        within(hero3, branch, "Dropout3_EliteAfter", "Win the elite encounter and continue", "1632–1687")
    for start in ("ChoiceDropoutWithHero", "ChoiceDropoutNobody"):
        within("Scenario_Hero3", start, "DropoutBattleAfter", "Defeat the Dropout", "2220–2221" if start.endswith("WithHero") else "2356–2358")
    next_floor("Hero", 3, "DropoutBattleAfter", label="Clear Floor 3 and continue to Floor 4")
    within("Scenario_Hero4", "ToDungeon4", "ToDungeon4NotBelieve", "If you chose to trust no one", "3–12", "conditional")
    chain("Scenario_Hero4", ["ToDungeon4NotBelieve", "SlimeBattleBeforeNotBelieveRoute"], "Advance to the Slime on the distrust path",
          f"{BOSS}; Scenario_Hero4:1133–1135", "conditional")
    within("Scenario_Hero4", "SlimeBattleBeforeNotBelieveRoute", "SlimeBattleAfterNotBelieve", "Win the Slime fight on the distrust path", "1732–1743")
    within("Scenario_Hero4", "SlimeBattleBefore", "SlimePastDungeonFlashback", "Continue through the flashback on the Hero’s side", "1194–1195", "conditional")
    within("Scenario_Hero4", "SlimePastDungeonFlashback", "SlimeBattleAfter", "Continue and win the Slime fight", "1194–1195, 1434–1438", "conditional")
    next_floor("Hero", 4, "SlimeBattleAfter")
    within("Scenario_Warrior3", "ChoiceWarriorRakudaiKotowaru", "DropoutBattleAfter", "Refuse the Dropout and win the fight", "1545–1550")
    next_floor("Warrior", 3, "DropoutBattleAfter")
    next_floor("Warrior", 4, "SlimeBattleBefore", label="Win the Slime fight and take the passage onward",
               source=f"Scenario_Warrior4:1356; {FLOOR_CHANGE}")
    within("Scenario_Mage3", "DropoutBattleBefore", "DropoutBattleAfter", "Win the Dropout fight", "960–966")
    for choice, suffix, label in (("MageChoiceGetMaryoku", "MaryokuRoute", "Regain magic"),
                                   ("MageChoiceNotMaryoku", "NotMaryokuRoute", "Leave magic behind")):
        next_floor("Mage", 3, choice, f"ToDungeon4{suffix}", label, "conditional",
                   f"{FLOOR_CHANGE}; Scenario_Mage4:38–39")
        chain("Scenario_Mage4", [f"ToDungeon4{suffix}", f"Slime1{suffix}", f"Slime2{suffix}", f"SlimeBattleBefore{suffix}"],
              f"Advance through Floor 4 · {label}", f"{SECTIONS}; {BOSS}", "conditional")
        chain("Scenario_Mage4", [f"SlimeBattleBefore{suffix}", f"SlimeBattleAfter{suffix}"],
              f"Win the Slime fight · {label}", "Scenario_Mage4:1319–1334", "conditional")
    next_floor("Mage", 4, "SlimeBattleAfterMaryokuRoute", label="Enter Floor 5 with restored magic", kind="conditional",
               source=f"{FLOOR_CHANGE}; Dungeon:1265–1271")
    for start in ("MageChoicekokuhakusuki", "MageChoicekokuhakuflat"):
        next_floor("Mage", 4, start, "ToDungeon5NotMaryokuRoute", "Enter Floor 5 without restored magic", "conditional",
                   f"{FLOOR_CHANGE}; Dungeon:1265–1271; Scenario_Mage5:34")

    within("Scenario_Priest3", "ChoiceTakeHand", "BadEnding", "Take the Dropout’s hand before the rollback", "1700–1704, 1735–1747", "conditional")
    within("Scenario_Priest3", "DropoutBattleAfter", "DropoutBattleAfterPriestDeny", "After refusing the Dropout’s hand", "1752–1764", "conditional")

    for choice, suffix, label in (("ChoicePriestLook", "SanLow", "Look toward the Priest"),
                                   ("ChoiceRefuseHand", "SanHigh", "Refuse the Dropout’s hand")):
        within("Scenario_Priest3", choice, "DropoutBattleAfter", "Win the Dropout fight",
               "1382–1384" if suffix == "SanLow" else "1691–1693")
        link("Scenario_Priest3.DropoutBattleAfter", f"Scenario_Priest4.ToDungeon4{suffix}", label,
             f"{FLOOR_CHANGE}; Scenario_Priest4:21–26", "conditional")
        chain("Scenario_Priest4", [f"ToDungeon4{suffix}", f"Slime1{suffix}", f"Slime2{suffix}",
                                  f"Elite4BattleAfter{suffix}", f"SlimeBattleBefore{suffix}"],
              f"Advance through Floor 4 · {label}", f"{SECTIONS}; {ELITE}; {BOSS}", "conditional")
    within("Scenario_Priest4", "SlimeBattleBeforeSanLow", "SlimeSanLowBattleAfter", "Reach the low-Sanity aftermath", "2116–2119, 2242–2255", "conditional")
    within("Scenario_Priest4", "SlimeBattleBeforeSanHigh", "SlimeBattleAfterSanHigh", "Win the Slime fight on the other branch", "2232, 2242–2250", "conditional")
    link("Scenario_Priest4.SlimeSanLowBattleAfter", "Scenario_Priest3.DropoutBattleBefore", "Story rolls back to the Floor 3 choice",
         "Scenario_Priest4:2642–2644, 2670–2686", "return")
    next_floor("Priest", 4, "ChoicePriestDontWantToDie", label="Choose to keep the Priest alive and continue", kind="conditional")

    # Prompts in uncatalogued continuation labels still belong to these scenes.
    origins = {
        "Scenario_Hero2:1493": ("VillainessBattleAfter",),
        "Scenario_Hero3:1050": ("Dropout2HeroChoice1Hai", "Dropout2HeroChoice1Iie"),
        "Scenario_Warrior1:1540": ("OutcastBattleAfter",),
        "Scenario_Warrior2:2957": ("VillainessBattleBefore",),
        "Scenario_Warrior3:772": ("Dropout2",),
        "Scenario_Warrior5:1148": ("WarriorTomeru",),
        "Scenario_Mage1:197": ("ChoiceMageSearchFloor", "ChoiceMageSearchWall"),
        "Scenario_Mage1:1099": ("OutcastBattleAfter",),
        "Scenario_Mage2:554": ("AgreedTraitor", "AlsoSuspected"),
        "Scenario_Mage2:929": ("MagePokerDraw3", "MagePokerDraw1", "MagePokerDraw5"),
        "Scenario_Mage2:1939": ("VillainessBattleBefore",),
        "Scenario_Mage2:2047": ("VChoiceAtama", "VChoiceItizu", "VChoiceKao", "VChoiceNai"),
        "Scenario_Mage3:1169": ("DropoutBattleAfter",),
        "Scenario_Priest1:1158": ("PriestChoiceSlash", "PriestChoiceNotSlash"),
        "Scenario_Priest3:261": ("ToDungeon3",),
        "Scenario_Priest3:1164": ("DropoutBattleBefore",),
        "Scenario_Priest4:2912": ("SlimeBattleAfterSanHigh",),
        "Scenario_Priest5:141": ("ChoicePriestUnderstand", "ChoicePriestHappy"),
    }
    by_id = {fork["id"]: fork for fork in paths["forks"]}
    for fork_id, starts in origins.items():
        fork = by_id[fork_id]
        for start in starts:
            for option in fork["options"]:
                link(f"{fork['script']}.{start}", option["to"], "Choose at the dialogue prompt",
                     f"{fork['script']}:{option['line']}", "conditional")

    warrior2 = "Scenario_Warrior2"
    for end, label, refs in [
        ("ChoiceWarriorBattleAfterKorosu", "Reverse the decision and execute the Villainess if you spared the Outcast", "3544–3545"),
        ("ChoiceWarriorBattleAfterKorosanai", "Reverse the decision and spare the Villainess if you executed the Outcast", "3546–3547"),
    ]:
        within(warrior2, "ChoiceWarriorBattleAfterKutsugaesuS", end, label, refs, "conditional")
    for start in ("ChoiceWarriorBattleAfterTsuranuku", "ChoiceWarriorBattleAfterTsuranukuS"):
        within(warrior2, start, "ToKorosuPoint", "Keep the decision to execute the Outcast", "3706–3720", "conditional")
        within(warrior2, start, "KorosanaiPoint", "Keep the decision to spare or defer judgment on the Outcast", "3709–3715", "conditional")

    hero = "Scenario_Hero5"
    for start in ["ChoiceHeroCantDefeatForWorld", "ChoiceHeroWillDefeatForWorld"]:
        chain(hero, [start, "Floor5"], "Enter the final floor", "Dungeon:1357–1360")
    for start, end, refs in [
        ("Floor5", "OutcastEvent", "1360–1365"),
        ("OutcastEvent", "OutcastMemory", "1365"),
        ("OutcastBattleAfter", "VillainessMemory", "1365–1370"),
        ("VillainnessBattleAfter", "DropoutMemory", "1370–1375"),
        ("DropoutBattleAfter", "PriestBattleBefore", "1375–1381"),
    ]:
        chain(hero, [start, end], "Advance through Floor 5", f"Dungeon:{refs}")
    for start, end in [("OutcastMemory", "OutcastBattleAfter"), ("VillainessMemory", "VillainnessBattleAfter"), ("DropoutMemory", "DropoutBattleAfter")]:
        within(hero, start, end, "Win the encounter", "581–604, 898–929, 1243–1245")
    for end, label in [("HeroRoute5_Hit", "Succeed at the final timing check"), ("HeroRoute5_Miss", "Miss the final timing check")]:
        for start in ("ChoiceHeroMaybePriestRight", "ChoiceHeroDisagreePriest"):
            within(hero, start, end, label, "1577, 1582–1589, 1955–1957", "conditional")
    within(hero, "HeroRoute5_Hit", "HeroRoute5_End", "Continue after the successful strike", "1718–1800")
    for scene, label, line in [
        (9988, "Fall with Self-Contradiction 0 or 1", 402),
        (10013, "Fall with Self-Contradiction 2", 403),
        (10017, "Fall with Self-Contradiction 3", 404),
        (10021, "Fall with Self-Contradiction 4 or higher", 405),
    ]:
        link(f"{hero}.PriestBattleBefore", f"Battle:{scene}", label, f"GameOver:{line}", "failure")

    warrior = "Scenario_Warrior5"
    for start, end, refs in [
        ("ToDungeon5", "Floor5", "1386"), ("Floor5", "Last1", "1386–1391"),
        ("Last1BattleAfter", "Last2", "1391–1396"), ("Last2BattleAfter", "Last3", "1396–1401"),
        ("Last3BattleAfter", "WarriorBattleBefore", "1401–1407"),
    ]:
        chain(warrior, [start, end], "Advance through Floor 5", f"Dungeon:{refs}")
    for start, end, line in [("Last1", "Last1BattleAfter", "263–292"), ("Last2", "Last2BattleAfter", "456–474"),
                             ("Last3", "Last3BattleAfter", "567–615")]:
        within(warrior, start, end, "Win the encounter", line)
    within(warrior, "WarriorBattleBefore", "WarriorTomeru", "Try to stop the Warrior", "1101–1105", "conditional")
    within(warrior, "WarriorTomeru2", "WarriorBattleAfter", "Stop the Warrior and resolve the fight", "1294–1308")
    within(warrior, "WarriorGlitchEnd", "WarriorBattleBefore", "Return after the Glitch Interlude", "2203–2217", "return")
    within(warrior, "WarriorBattleAfter", "AfterToLv1", "Continue to the level-one duel", "1441")
    within(warrior, "AfterToLv1", "WarriorLv1DuelAfter", "Resolve the level-one duel", "1544–1546")
    for end, label in [("NotKillEnding", "If you did not execute the Outcast"), ("KillEnding", "If you chose to execute the Outcast")]:
        within(warrior, "WarriorLv1DuelAfter", end, label, "1598–1602, 1962–1970", "conditional")

    mage = "Scenario_Mage5"
    for start, end, label, refs in [
        ("MageChoiceYakusokuSuru", "PriestBattleBefore", "Make the promise and reach the Priest", "251, 318, 398"),
        ("MageChoiceYakusokuSinai", "PriestBattleBeforeBadRouteBunki", "Stay silent and reach the Priest", "253, 371, 488"),
        ("PriestBattleBefore", "PriestBattleAfter", "Win the fight after making the promise", "488, 624–627"),
        ("PriestBattleBeforeBadRouteBunki", "PriestBattleBadRouteBattleFinale", "Continue through the broken-promise fight", "958–1038"),
        ("WakimitiRoute", "PriestBattleAfterNige", "Resolve the side path’s first battle", "1637–1829"),
        ("PriestBattleAfterNige", "WakimitiRoute_AfterBattle2", "Continue through the side path", "1829–1978"),
        ("WakimitiRoute_AfterBattle2", "NotMaryokuEpilogue", "Finish the side path", "1978–2542"),
        ("NotMaryokuEpilogue", "MageNotMaryokuSukiEnd", "If you confessed on Floor 4", "2688"),
        ("NotMaryokuEpilogue", "MageNotMaryokuIssyoEnd", "If you called the Mage important on Floor 4", "2689"),
        ("NotWakimitiRoute", "NotMaryokuSpecialWin", "Win the direct fight", "2909–2967"),
    ]:
        within(mage, start, end, label, refs, "conditional")
    for end, label, refs in [
        ("WakimitiRoute", "Take the side path", "1444–1445"),
        ("NotWakimitiRoute", "Take the direct fight", "484–487, 1438–1439"),
    ]:
        chain(mage, ["ToDungeon5NotMaryokuRoute", end], label, f"Dungeon:{refs}", "conditional")

    priest = "Scenario_Priest5"
    for start, end, label, refs, kind in [
        ("ChoicePriestShakeHead", "PriestBattleBefore", "Shake your head and continue to the Priest fight before any rollback", "145–161, 244", "conditional"),
        ("ChoicePriestShakeHead", "ChoicePriestNod", "After the rollback, return to the dialogue prompt", "139–161", "return"),
        ("ChoicePriestNod", "PriestUnazukuEpilogue", "Nod and continue to the epilogue", "1379–1616", "conditional"),
        ("PriestUnazukuEpilogue", "PriestUnazukuRollbackCoda", "If the low-Sanity rollback occurred", "1611–1687", "conditional"),
        ("PriestBattleBefore", "PriestBattleAfterLowLoop", "Win at loop 8 or earlier with zero qualifying clears", "299–309", "conditional"),
        ("PriestBattleAfterLowLoop", "DemonLordBattleBefore", "Continue to the Demon Lord", "381–392", "progression"),
        ("DemonLordBattleBefore", "Epilogue", "Resolve the Demon Lord fight", "390–414", "progression"),
        ("PriestBattleBefore", "PriestBattleHighLoopBeforeForm4", "Reach the later-loop fight at loop 9+ or after a qualifying clear", "299–309, 630", "conditional"),
        ("PriestBattleHighLoopBeforeForm4", "PriestBattleHighLoopFinisher", "Advance to the finisher", "770–794", "progression"),
        ("PriestBattleHighLoopFinisher", "PriestBattleAfterHighLoop", "Resolve the fight", "911–964", "progression"),
        ("PriestBattleAfterHighLoop", "PriestEpilogueHighLoop", "Continue to the epilogue", "1220–1224", "progression"),
    ]:
        within(priest, start, end, label, refs, kind)

    return {"links": list(links.values()), "endingWaypoints": ENDING_WAYPOINTS}
