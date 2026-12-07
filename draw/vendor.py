#!/usr/bin/env python3
"""Vendor the toolkit into every skill that runs it. Each skill folder is installed on its own (`npx skills add` copies
only the skill's folder and skips symlinks that leave it), so each skill carries a copy in its own draw/ folder.
This folder is the source; run this after changing draw.js or draw.py."""

# [LAW:one-source-of-truth] the copies under skills/*/draw/ are derived from this folder and synchronised by this
# script; tests/test_draw.py fails while a copy differs or a skill's draw/ folder and its SKILL.md disagree.

import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent / "skills"
FILES = ("draw.js", "draw.py")
COMMAND = "/draw/draw.py"  # how a skill's text runs its copy


def users() -> list:
    """The skill folders whose SKILL.md runs the toolkit."""
    return sorted(s.parent for s in SKILLS.glob("*/SKILL.md") if COMMAND in s.read_text(encoding="utf-8"))


def main() -> None:
    if not users():
        raise SystemExit(f"no SKILL.md under {SKILLS} runs {COMMAND}; nothing to vendor")
    for skill in users():
        (skill / "draw").mkdir(exist_ok=True)
        for name in FILES:
            shutil.copyfile(HERE / name, skill / "draw" / name)
        print(skill / "draw")


if __name__ == "__main__":
    main()
