#!/usr/bin/env python3
"""Inline the drawing toolkit (draw.js, beside this file) into an HTML page, in place. Standard library only, so any
python3 runs it from wherever the skill was installed."""

import argparse
import itertools
import re
from html.parser import HTMLParser
from pathlib import Path

TOOLKIT = Path(__file__).with_name("draw.js")
TAG = '<script id="bro-draw">'


class _Landmarks(HTMLParser):
    """Where the page's earlier toolkit blocks and its closing </body> tag sit, found by parsing the page as HTML, so a
    '</body>' or a toolkit tag written inside a script, a comment or an attribute is not mistaken for the real one."""

    def __init__(self, page: str):
        super().__init__(convert_charrefs=False)
        self._page = page
        self._line_starts = [0] + [m.end() for m in re.finditer("\n", page)]
        self._block_start = None
        self.blocks = []  # (start, end) offsets of each earlier toolkit block, with the newline after it
        self.body_end = len(page)  # the last </body>, or the end of a page that has none
        self.feed(page)
        self.close()

    def _offset(self) -> int:
        line, column = self.getpos()
        return self._line_starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag == "script" and ("id", "bro-draw") in attrs:
            self._block_start = self._offset()

    def handle_endtag(self, tag):
        if tag == "body":
            self.body_end = self._offset()
        if tag == "script" and self._block_start is not None:
            end = self._page.index(">", self._offset()) + 1
            self.blocks.append((self._block_start, end + self._page.startswith("\n", end)))
            self._block_start = None


def inline(page: str, script: str) -> str:
    """Return `page` with exactly one copy of `script`, placed just before </body> (or at the end)."""
    if "</script" in script.lower():
        raise ValueError("the script contains '</script', which would end its own <script> element early")
    for start, end in reversed(_Landmarks(page).blocks):
        page = page[:start] + page[end:]
    at = _Landmarks(page).body_end
    return page[:at] + f"{TAG}\n{script}</script>\n" + page[at:]


def usage(script: str) -> str:
    """The toolkit's header comment, which is its manual: the leading // lines of draw.js, without their slashes."""
    header = list(itertools.takewhile(lambda line: line.startswith("//"), script.splitlines()))
    if not header:
        raise ValueError(f"{TOOLKIT} has no // header comment to show as help")
    return "\n".join(re.sub(r"^// ?", "", line) for line in header)


def main() -> None:
    script = TOOLKIT.read_text(encoding="utf-8")
    parser = argparse.ArgumentParser(
        prog="draw.py",
        description="Inline the drawing toolkit into an HTML page, in place. Running it again replaces the old copy.",
        epilog=usage(script),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("page", type=Path, help="the HTML page to update")
    page = parser.parse_args().page
    page.write_text(inline(page.read_text(encoding="utf-8"), script), encoding="utf-8")
    print(page.resolve())


if __name__ == "__main__":
    main()
