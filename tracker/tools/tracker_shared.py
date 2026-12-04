"""Build shared story checkpoints from the current extracted Naninovel scripts."""

PARTS_BY_SCRIPT_LINE = {
    "Opening": {
        57: ("Opening narration", "Start a new game and read the first narration before the character choice."),
        181: ("After character selection", "Choose either character and continue through the narration before the name prompt."),
        243: ("Before entering your name", "Continue after the character choice until the name entry screen appears."),
        286: ("Before the slime fight", "Confirm your name and advance the narration to the first battle."),
        330: ("After the slime fight", "Win the opening slime fight and read the first narration afterward."),
        344: ("The quiet after the fight", "Continue through the quiet stretch after the slime fight."),
        347: ("Leaving the opening area", "Read to the end of the post-fight narration before the first item and area transition."),
    },
    "Opening2": {
        37: ("Finding the card table", "Continue through the opening until you reach the party and see what they're playing."),
        101: ("Getting a hand of cards", "Play through the introduction until you're holding cards and the Mage starts explaining the rules."),
        225: ("Middle of the table conversation", "Continue the table conversation past the rules explanation."),
        307: ("Late table conversation", "Continue at the table through the introductions and the next card call."),
        318: ("Last round", "Keep advancing through the last round of the card game."),
    },
    "Opening3": {
        40: ("The card game ends", "Continue past the last round and read the first narration after the game."),
        50: ("Thinking over the conversation", "After the others leave the card table, continue through the player's recap."),
        60: ("Before choosing whom to talk to", "Read through the end of the recap until the cave conversation menu opens."),
        109: ("Approach the Hero", "Choose to talk to the Hero from the cave conversation menu."),
        132: ("Ask what he's eating", "Take the food question when it appears in the Hero's introduction."),
        162: ("Before the moss choice", "Continue the food conversation until the eat-or-decline prompt."),
        173: ("First reply", "At the Hero’s food prompt, choose the first option and read the reply."),
        207: ("End of the exchange", "Continue after the first food option until the Hero’s question menu appears."),
        217: ("First reply", "At the Hero’s food prompt, choose the second option and read the reply."),
        233: ("End of the exchange", "Continue after the second food option until the Hero’s question menu appears."),
        273: ("What happened here", "Ask the Hero what happened here after the food exchange."),
        315: ("Whether it's safe to stay", "Ask the Hero whether you can stay where you are."),
        354: ("What to do next", "Ask the Hero what you should do from here."),
        404: ("Whether he understands you", "Ask the Hero if he understands what you're saying."),
        473: ("Approach the Mage", "Choose to talk to the Mage from the cave conversation menu."),
        531: ("What happened here", "Ask the Mage what happened here."),
        625: ("Whether it's safe to stay", "Ask the Mage whether you can stay where you are."),
        650: ("What to do next", "Ask the Mage what you should do from here."),
        699: ("The other party members", "Ask the Mage about the others."),
        781: ("First reply", "Ask the Mage about the others, then choose the first reply."),
        807: ("End of the exchange", "After the first reply, keep reading until the question menu returns."),
        820: ("Second reply", "Ask the Mage about the others, then choose the second reply."),
        855: ("Approach the Warrior", "Choose to talk to the Warrior from the cave conversation menu."),
        983: ("What happened here", "Ask the Warrior what happened here."),
        1068: ("Whether it's safe to stay", "Ask the Warrior whether you can stay where you are."),
        1143: ("What to do next", "Ask the Warrior what you should do from here."),
        1228: ("His expression", "Ask the Warrior why his expression never changes."),
        1306: ("Approach the Priest", "Choose to talk to the Priest from the cave conversation menu."),
        1403: ("Whether escape was possible", "Ask the Priest about getting out and read the start of his response."),
        1594: ("What happened to everyone", "Ask the Priest what happened to the others."),
        1681: ("Food in the cave", "Ask the Priest how everyone is getting food here."),
        1736: ("What to do next", "Ask the Priest what comes next and whether everyone could leave together."),
        1555: ("Declining the ritual", "Ask the Priest about escape, then decline when he offers a ritual."),
        1580: ("End of the refusal", "Read the rest of the exchange after declining, until the Priest's questions return."),
        1443: ("Agreeing to the ritual", "Ask the Priest about escape, then agree when he offers a ritual."),
        1489: ("Middle of the ritual scene", "Continue past the ritual setup and read through the next cutscene."),
        1507: ("End of the ritual scene", "Stay through the Priest's closing dialogue before the scene transitions."),
        1863: ("Weighing your options", "Finish a cave conversation, then choose to think about how to escape and read the opening narration."),
        1900: ("Group discussion", "Continue through the first part of the planning conversation."),
        1945: ("After the discussion", "Read through the group conversation to the narration before partner selection."),
        1950: ("Before the partner menu", "Finish the player's narration after the Mage's final reply to reach partner selection."),
        2105: ("Ask the Hero to come", "Select the Hero and confirm both prompts to begin the departure scene."),
        2152: ("Party conversation", "Continue after asking the Hero and read the party’s last exchange before leaving."),
        2204: ("At the maze door", "Advance past the party conversation to the doorway with the Hero."),
        2329: ("End of the walk out", "After crossing the doorway with the Hero, read through the last exchange before exploration."),
        3008: ("Ask the Warrior to come", "Select the Warrior and confirm both prompts to begin the departure scene."),
        3106: ("Leaving the cave", "Continue the Warrior's departure through the last lines before the doorway."),
        3134: ("At the maze door", "Advance past the party conversation to the doorway with the Warrior."),
        3245: ("End of the walk out", "Keep reading the Warrior's conversation past the door until exploration begins."),
        2377: ("The Mage's first response", "Select the Mage and confirm the two general partner prompts to reach her own follow-up questions."),
        2415: ("First Mage confirmation", "Insist on going with the Mage at her first follow-up prompt."),
        2487: ("Second Mage confirmation", "Insist again at the Mage's second follow-up prompt and continue until you reach the door together."),
        2535: ("Opening the maze door", "After both Mage confirmations, advance until you open the door."),
        2774: ("After the staff conversation", "Take either staff reply and read through the shared departure dialogue until exploration."),
        2502: ("Backing out", "Reconsider at either of the Mage’s two follow-up prompts and read her first reply before the partner menu returns."),
        2511: ("Returning to the partner menu", "After backing out with the Mage, finish her response and the player's narration."),
        2668: ("After the first reply", "At the two-option prompt past the maze door with the Mage, choose the first reply and advance one line."),
        2694: ("End of the exchange", "After the first reply past the door, read through the rest of the exchange."),
        2716: ("After the second reply", "At the two-option prompt past the maze door with the Mage, choose the second reply and advance one line."),
        2744: ("End of the exchange", "After the second reply past the door, read through the rest of the exchange."),
        2871: ("Agreeing to the Priest's terms", "Choose the Priest once available, confirm the general prompts, then accept his terms."),
        2886: ("Setting out after agreeing", "After accepting the Priest’s terms, read through the narration on the black screen before the maze entrance appears."),
        2922: ("At the maze entrance", "After accepting the Priest's terms, advance to the scene at the open maze door."),
        2958: ("Invitation to proceed", "Keep reading through the Priest's exchange at the entrance before exploration."),
        2894: ("Ask for more time", "Choose the Priest from the regular partner menu, ask for more time at his own prompt, and read his first reply."),
        2899: ("Returning to the partner menu", "After asking for more time, finish the Priest's reply and the player's narration."),
    },
    "Scenario": {
        8: ("Opening of the post-defeat scene", "Get an eligible Game Over on Floor 1 or 2 before unlocking the Priest and read the opening narration."),
        18: ("The Priest speaks", "After the eligible Game Over, continue from the opening footsteps to the Priest's first line."),
        28: ("Before the response choice", "Read the Priest's post-defeat offer through to the yes-or-no prompt."),
        53: ("Accepting the offer", "Say yes to the Priest's post-defeat offer and let his reply play through the transition."),
        95: ("First reply after the prompt", "At the post-defeat yes-or-no prompt, choose the second option and read the first reply."),
        104: ("End of the exchange", "After the second option, continue until the post-defeat conversation ends."),
        124: ("Scrolling text before battle", "On the Hero, Mage, or Priest route, play the Floor 1 boss introduction until the text starts scrolling."),
        138: ("Cutscene introduction", "On the Hero, Mage, or Warrior route, win the Floor 1 boss fight and advance to the following cutscene."),
        182: ("Middle of the meeting", "Continue the cutscene past the point where the image has fully brightened."),
        230: ("End of the meeting", "Continue through the last exchange and read the final narration as the screen darkens."),
        474: ("After the choice", "Take the offer on one of the listed routes and let the first scene after the choice begin."),
        537: ("Mid-scene conversation", "After taking the offer, advance through the opening narration and the conversation that follows."),
        636: ("Closing narration", "Read through the whole sequence after taking the offer. Let the last image settle and the centered text appear."),
    },
    "Dungeon": {
        2210: ("Event introduction", "Find the cell event and read its first narration."),
        2211: ("Before the event choice", "Advance the cell event to its first choice prompt."),
        2576: ("Event introduction", "Read the first narration when the talking monster event begins."),
        2579: ("First dialogue", "Read through the introduction to the first dialogue before the event choices."),
        2681: ("Event introduction", "Find the statue event and read its first narration."),
        2683: ("Before the event choice", "Read through the statue event’s introduction to the choice prompt."),
        2822: ("Event introduction", "Read the first narration when this room event begins."),
        2826: ("End of the introduction", "Read the room description through the line immediately before the choice prompt."),
        3156: ("Event introduction", "Find the mirror event and read its first narration."),
        3158: ("Before the event choice", "Read through the mirror event’s introduction to the choice prompt."),
        3453: ("Event introduction", "Find the fish event and read its first text."),
        3457: ("Before the event choice", "Read past the first two lines and continue to the event menu."),
        3649: ("Event introduction", "Find the body event and read its first narration."),
        3651: ("Second narration line", "Read the next narration line before any partner reaction."),
        3788: ("Event introduction", "Find the congregation event and read its first narration."),
        3791: ("First dialogue", "Read through the introduction to the first dialogue before the event choices."),
        4023: ("Event introduction", "Find the grinder event and read its first narration."),
        4024: ("Before the event choice", "Read the machine room’s description through to the choice prompt."),
        3198: ("First response", "Ask who is there and succeed on the roulette, then read past any partner response."),
        3201: ("End of the exchange", "On a successful roll after asking who is there, read through the branch’s closing narration."),
        3825: ("After the roll", "Choose to pray, succeed on the roulette, and read past any partner response."),
        3829: ("End of the exchange", "On a successful prayer roll, read through the branch’s closing narration."),
        4080: ("After the alternate choice", "The alternate grinder option needs a living partner and at most 50 Sanity. Confirm if prompted and read through the first lines."),
        4092: ("Middle of the sequence", "After taking the alternate option, read past the first dialogue."),
        4098: ("End of the sequence", "Read through the rest of the alternate branch before the event ends."),
    },
    "Battle": {
        12256: ("Early defeat, first line", "Fall in the final battle at Self-Contradiction 0 or 1 and read the first line before the retry prompt."),
        12257: ("Early defeat, second line", "At the same early defeat, continue through the second line before choosing Never Give Up."),
        12284: ("Defeat at 2 Self-Contradiction", "Use Never Give Up and fall in the final battle at a Self-Contradiction count of 2."),
        12292: ("Defeat at 3 Self-Contradiction", "Use Never Give Up and fall in the final battle at a Self-Contradiction count of 3."),
        12300: ("Defeat at 4+ Self-Contradiction", "Use Never Give Up and fall in the final battle at a Self-Contradiction count of at least 4."),
        12939: ("First successful recovery", "Take lethal damage in the final battle with enough Curse to recover to 1 HP, then read the first line."),
        12940: ("Reply after recovery", "On your first successful Curse recovery in the final battle, continue through both lines after the recovery animation."),
        13032: ("First shortage dialogue", "Take lethal damage without enough Curse to reach 1 HP and let the one-time shortage dialogue begin."),
        13082: ("End of the shortage scene", "Let the one-time shortage sequence play through the closing text before retrying."),
        **{
            line: (f"Shortage count {count}", f"Keep retrying the same final-battle sequence and run short of Curse on lethal damage {count} times.")
            for line, count in [(12945, 2), (12950, 3), (12955, 4), (12960, 5)]
        },
        12965: ("Shortage count 6+", "Keep retrying the same final-battle sequence and run short of Curse on lethal damage at least six times."),
    },
}


def build_catalogue(scripts):
    scenes = []

    def add(chapter, script, name, source_lines, *conditions, route="Shared"):
        indexes = []
        parts = []
        for number in source_lines:
            line = scripts[script][number]
            text_commands = [command["index"] for command in line["commands"]
                             if command["type"] in {"PrintText", "Text"}]
            if not text_commands:
                raise ValueError(f"{script}:{number} is not a narrative text anchor: {line['text']}")
            indexes.append(text_commands[0])
            label, hint = PARTS_BY_SCRIPT_LINE[script][number]
            parts.append(dict(label=label, hint=hint))
        scenes.append(dict(route=route, chapter=chapter, script=script, name=name,
                           conditions=conditions, indexes=indexes, parts=parts))

    def opening(script, name, indexes, *conditions):
        add("Opening", script, name, indexes, *conditions)

    def cave(name, indexes, *conditions):
        opening("Opening3", name, indexes, *conditions)

    opening("Opening", "The search party", [57, 181, 243, 286],
            "Start a new game and continue through the character and name choices.")
    opening("Opening", "Alone in the maze", [330, 344, 347],
            "Win the opening slime fight.")
    opening("Opening2", "A game of cards", [37, 101, 225, 307, 318],
            "Continue after the opening slime fight to find the Hero’s party.")
    cave("After the card game", [40, 50, 60],
         "Finish the card game and continue to the conversation menu.")

    cave("Hero offers moss", [109, 132, 162],
         "Talk to the Hero in the cave and ask what he is eating.")
    cave("Try the moss", [173, 207], "Accept the Hero’s offer and eat the moss.")
    cave("Decline the moss", [217, 233], "Decline the moss when the Hero offers it.")

    shared_questions = "Ask what happened, whether it is safe to stay, and what to do next."
    cave("Hero’s cave conversation", [273, 315, 354, 404],
         "Talk to the Hero and ask all four questions before ending the conversation.",
         shared_questions + " Also ask whether he understands you.")
    cave("Mage’s cave conversation", [473, 531, 625, 650, 699],
         "Talk to the Mage and ask all four questions before ending the conversation.",
         shared_questions + " Also ask about the others.")
    cave("Reassure the Mage", [781, 807],
         "Ask the Mage about the others, then tell her you’re there for her.")
    cave("Stay quiet with the Mage", [820],
         "Ask the Mage about the others, then choose to say nothing.")
    cave("Warrior’s cave conversation", [855, 983, 1068, 1143, 1228],
         "Talk to the Warrior and ask all four questions before ending the conversation.",
         shared_questions + " Also ask why his expression never changes.")
    cave("Priest’s cave conversation", [1306, 1403, 1594, 1681, 1736],
         "Talk to the Priest and ask all four questions before ending the conversation.",
         "Ask about getting out, what happened to everyone, food, and what to do next. Decline the ritual to finish the conversation.")
    cave("Refuse the Priest’s ritual", [1555, 1580],
         "Ask the Priest if escape was really impossible, then refuse the ritual.")
    cave("Accept the Priest’s ritual", [1443, 1489, 1507],
         "Ask the Priest if escape was really impossible, then agree to the ritual.",
         "The scene returns you to the earlier save after it finishes.")
    cave("The escape plan", [1863, 1900, 1945, 1950],
         "Finish at least one cave conversation, then choose to think about how to escape. Speak to everyone first to hear all their answers.")

    cave("Set out with the Hero", [2105, 2152, 2204, 2329],
         "Choose the Hero as your partner and confirm both prompts.")
    cave("Set out with the Warrior", [3008, 3106, 3134, 3245],
         "Choose the Warrior as your partner and confirm both prompts.")
    cave("Set out with the Mage", [2377, 2415, 2487, 2535, 2774],
         "Choose the Mage as your partner, then insist on going with her at both follow-up prompts.")
    cave("Reconsider going with the Mage", [2502, 2511],
         "Choose the Mage as your partner, then back out at either of her follow-up prompts.")
    cave("Call the Mage’s staff useless", [2668, 2694],
         "Set out with the Mage. When her staff comes up on the way out, say it’s useless too.")
    cave("Defend the Mage’s staff", [2716, 2744],
         "Set out with the Mage. When her staff comes up on the way out, say it’s far from useless.")
    cave("Set out with the Priest", [2871, 2886, 2922, 2958],
         "Unlock the Priest by seeing his offer after an early dungeon death. Choose him as your partner and accept his terms.")
    cave("Reconsider going with the Priest", [2894, 2899],
         "Choose the Priest from the regular partner menu and ask for more time when he explains his terms.",
         "The option is unavailable if you just accepted his first-death offer.")

    death = "Get a Game Over on Floor 1 or 2 with the Hero, Mage, or Warrior before unlocking the Priest. The opening slime fight and tutorial do not qualify."
    add("Early dungeon", "Scenario", "The Priest’s offer after defeat", [8, 18, 28], death)
    add("Early dungeon", "Scenario", "Take the Priest’s hand", [53],
        death, "Accept the Priest’s offer to go straight to a Priest-only partner choice.")
    add("Early dungeon", "Scenario", "Refuse the Priest’s hand", [95, 104],
        death, "Decline the Priest’s offer. He still becomes available at the partner menu.")
    add("Floor 1", "Scenario", "A meeting in the dark", [138, 182, 230],
        "Defeat the Floor 1 boss on the Hero, Mage, or Warrior route and continue through the following cutscenes.")
    add("Floor 1", "Scenario", "The Outcast’s memories", [124],
        "Reach the Floor 1 boss with the Hero, Mage, or Priest. The text scrolls during the confrontation before the fight.")
    add("Floor 3", "Scenario", "Take the Dropout’s offer", [474, 537, 636],
        "Hero route: tell the Dropout you’ll save the world with him.",
        "Warrior route: give up on rescuing the Hero’s party and agree to defeat the Demon Lord with the Dropout.",
        "Priest route: take the Dropout’s hand at the first offer while the option is available, before the conversation rewinds.")

    events = [
        ("A voice in the cell", [2210, 2211]),
        ("A monster asks to talk", [2576, 2579]),
        ("The outstretched statue", [2681, 2683]),
        ("A room full of comforts", [2822, 2826]),
        ("The reflection", [3156, 3158]),
        ("The fish with legs", [3453, 3457]),
        ("A body in the passage", [3649, 3651]),
        ("The robed congregation", [3788, 3791]),
        ("The meat grinder", [4023, 4024]),
    ]
    for name, indexes in events:
        add("Dungeon encounters", "Dungeon", name, indexes,
            "Explore dungeon event tiles until you roll this encounter.")
    add("Dungeon encounters", "Dungeon", "Speak to the reflection", [3198, 3201],
        "Ask who is there during the mirror encounter and succeed on the roulette.")
    add("Dungeon encounters", "Dungeon", "Join the congregation’s prayer", [3825, 3829],
        "Pray with the robed congregation and succeed on the roulette.")
    add("Dungeon encounters", "Dungeon", "The grinder’s other option", [4080, 4092, 4098],
        "Find the meat grinder with a living partner and 50 Sanity or less. Choose to put your partner in the grinder.",
        "At 20 Sanity or higher, confirm when prompted.")

    hero_retry = "On the Hero route, fall in battle against the final boss. Choose Never Give Up to retry and reach later variations."
    for name, indexes, count in [
        ("Resolve after defeat", [12256, 12257], "0 or 1"),
        ("The second return", [12284], "2"),
        ("Another return", [12292], "3"),
        ("A silent return", [12300], "4 or higher"),
    ]:
        add("Floor 5", "Battle", name, indexes, hero_retry,
            f"This dialogue triggers at a Self-Contradiction count of {count}.", route="Hero")

    add("Floor 5", "Battle", "Curse brings you back", [12939, 12940],
        "Take lethal damage against the Priest while you have enough Curse to recover to 1 HP.", route="Priest")
    add("Floor 5", "Battle", "Curse runs out", [13032, 13082],
        "Take lethal damage against the Priest without enough Curse to recover to 1 HP.", route="Priest")
    for number, index in enumerate((12945, 12950, 12955, 12960, 12965), start=2):
        count = str(number) if number < 6 else "6 or more"
        add("Floor 5", "Battle", f"Curse shortage — retry {number}", [index],
            f"Run out of Curse on lethal damage against the Priest {count} times in the same final-boss sequence.", route="Priest")

    return scenes
