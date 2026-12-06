#!/usr/bin/env python3
"""Restore Annihilated's original resources.assets from resources.assets.bak.orig."""

import argparse
from pathlib import Path

from apply_patch import restore_translation


def main():
    ap = argparse.ArgumentParser(description="Restore original resources.assets backup for Annihilated")
    ap.add_argument("--game-data", type=Path, required=True, help="Path to Annihilated_Data directory")
    args = ap.parse_args()

    try:
        restore_translation(args.game_data)
    except (OSError, ValueError) as error:
        ap.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
