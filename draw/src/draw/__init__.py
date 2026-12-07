"""Command line: `draw PAGE` inlines the drawing toolkit into an HTML page, in place."""

import argparse
import re
from importlib.resources import files
from pathlib import Path

_TAG = '<script id="bro-draw">'
_PREVIOUS = re.compile(r'<script id="bro-draw">.*?</script>\n?', re.S)
_BODY_END = re.compile(r"</body\s*>", re.I)


def toolkit() -> str:
    return files("draw").joinpath("draw.js").read_text(encoding="utf-8")


def inline(page: str, script: str) -> str:
    """Return `page` with exactly one copy of `script`, placed just before </body> (or at the end)."""
    page = _PREVIOUS.sub("", page)
    block = f"{_TAG}\n{script}</script>\n"
    ends = list(_BODY_END.finditer(page))
    # [LAW:dataflow-not-control-flow] the insertion point is a value: the last </body>, or the end of the page
    at = ends[-1].start() if ends else len(page)
    return page[:at] + block + page[at:]


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="draw",
        description="Inline the drawing toolkit into an HTML page, in place. Running it again replaces the old copy.",
        epilog=toolkit().split("\n(() =>", 1)[0].replace("// ", "").replace("//", ""),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("page", type=Path, help="the HTML page to update")
    args = parser.parse_args()
    args.page.write_text(inline(args.page.read_text(encoding="utf-8"), toolkit()), encoding="utf-8")
    print(args.page.resolve())
