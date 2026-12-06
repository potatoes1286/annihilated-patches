#!/usr/bin/env python3
"""Install Annihilated patches or serve the scene tracker."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


MENU = (
    ("--re-translate", "Re-translate"),
    ("--re-translate-with-notes", "Re-translate with translator notes"),
    ("--skip-to-end", "Skip to end of map button"),
    ("--sword", "10,000-damage starter sword"),
    ("--scenes", "Start scene tracker server"),
    ("--restore-translation", "Restore original translation"),
    ("--restore-gameplay", "Restore original gameplay"),
)


def menu_options(parser):
    choices = {str(index): option for index, (option, _) in enumerate(MENU, 1)}
    for index, (_, label) in enumerate(MENU, 1):
        print(f"{index}. {label}")
    selection = input("Choose numbers separated by spaces (Enter to cancel): ").split()
    if any(number not in choices for number in selection):
        parser.error(f"choose numbers from 1 to {len(MENU)}")
    return [choices[number] for number in selection]


def change_game(args, game):
    from gameplay.build import build
    from gameplay.install import apply
    from translation.scripts.apply_patch import install_translation, restore_translation

    with TemporaryDirectory(prefix="annihilated-build-") as temporary:
        stage = None
        if args.skip_to_end or args.sword:
            stage = Path(temporary)
            build(game, stage, skip_to_end=args.skip_to_end, sword=args.sword)
        if args.translation:
            game_data = game / "Annihilated_Data"
            if args.translation == "restore":
                restore_translation(game_data)
            else:
                install_translation(game_data, inline_notes=args.translation == "notes")
        if args.restore_gameplay or stage is not None:
            apply(game, stage)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", nargs="?", type=Path, help="Steam game folder containing Annihilated_Data")
    translation = parser.add_mutually_exclusive_group()
    translation.add_argument("--re-translate", dest="translation", action="store_const", const="plain",
                             help="install the English translation")
    translation.add_argument("--re-translate-with-notes", dest="translation", action="store_const", const="notes",
                             help="install the English translation with inline notes")
    translation.add_argument("--restore-translation", dest="translation", action="store_const", const="restore",
                             help="restore the original translation")
    parser.add_argument("--skip-to-end", action="store_true", help="add the skip-to-end-of-map button")
    parser.add_argument("--sword", action="store_true", help="give the starter sword 10,000 damage")
    parser.add_argument("--restore-gameplay", action="store_true", help="restore the original gameplay files")
    parser.add_argument("--scenes", action="store_true", help="serve the scene tracker on localhost")
    parser.add_argument("--save-dir", type=Path, help="tracker folder containing GlobalSave.nson")
    parser.add_argument("--port", type=int, default=26381, help="tracker port (default 26381)")
    argv = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argv)
    interactive = not (args.translation or args.skip_to_end or args.sword or args.restore_gameplay or args.scenes)
    if interactive:
        selection = menu_options(parser)
        if not selection:
            return
        args = parser.parse_args([*argv, *selection])

    if args.restore_gameplay and (args.skip_to_end or args.sword):
        parser.error("--restore-gameplay cannot be combined with --skip-to-end or --sword")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    patching = args.translation or args.skip_to_end or args.sword or args.restore_gameplay
    if args.game is None and (patching or args.save_dir is None):
        if not interactive:
            parser.error("supply the Steam game folder or use --scenes with --save-dir")
        game_folder = input("Steam game folder (Enter to cancel): ").strip().strip('"')
        if not game_folder:
            return
        args.game = Path(game_folder)
    game = args.game.expanduser().resolve() if args.game else None
    if game and not (game / "Annihilated_Data").is_dir():
        parser.error(f"{game} does not contain Annihilated_Data")

    try:
        if patching:
            change_game(args, game)
        if args.scenes:
            from tracker.tracker import main as serve_scenes

            scene_args = [str(game)] if game else []
            if args.save_dir:
                scene_args.extend(["--save-dir", str(args.save_dir)])
            serve_scenes([*scene_args, "--port", str(args.port)])
    except ModuleNotFoundError as error:
        if error.name not in {"UnityPy", "lz4"}:
            raise
        parser.exit(1, "Install the patch dependencies with python -m pip install -r requirements.txt.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
