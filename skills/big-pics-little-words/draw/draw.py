#!/usr/bin/env python3
"""Inline the drawing toolkit (draw.js, beside this file) into an HTML page, in place. Standard library only, so any
python3 runs it from wherever the skill was installed."""

import argparse
import itertools
import os
import shutil
import re
from html.parser import HTMLParser
from pathlib import Path

TOOLKIT = Path(__file__).with_name("draw.js")
TAG = '<script id="bro-draw">'


class _Landmarks(HTMLParser):
    """Where the page's earlier toolkit blocks and its closing </body> tag sit, found by parsing the page as HTML, so a
    '</body>' or a toolkit tag written inside a script, a comment, an attribute or a <template> is not mistaken for the
    real one. A toolkit block with no end tag is refused: the browser would read everything after it as script."""

    def __init__(self, page: str):
        super().__init__(convert_charrefs=False)
        self._page = page
        self._line_starts = [0] + [m.end() for m in re.finditer("\n", page)]
        self._block_start = None
        self._templates = 0  # how many <template> elements the parser is inside; their contents are inert
        self.blocks = []  # (start, end) offsets of each earlier toolkit block, with the newline after it
        self.body_end = len(page)  # the last </body>, or the end of a page that has none
        self.feed(page)
        self.close()
        if self._block_start is not None:
            raise ValueError(f"the page has a {TAG} with no </script> after it")

    def _offset(self) -> int:
        line, column = self.getpos()
        return self._line_starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        self._templates += tag == "template"
        if tag == "script" and ("id", "bro-draw") in attrs and self._templates == 0:
            self._block_start = self._offset()

    def handle_endtag(self, tag):
        self._templates = max(0, self._templates - (tag == "template"))
        if tag == "body" and self._templates == 0:
            self.body_end = self._offset()
        if tag == "script" and self._block_start is not None:
            end = self._page.index(">", self._offset()) + 1
            self.blocks.append((self._block_start, re.compile(r"(\r?\n)?").match(self._page, end).end()))
            self._block_start = None


def inline(page: str, script: str) -> str:
    """Return `page` with exactly one copy of `script`, placed just before </body> (or at the end)."""
    if "</script" in script.lower():
        raise ValueError("the script contains '</script', which would end its own <script> element early")
    for start, end in reversed(_Landmarks(page).blocks):
        page = page[:start] + page[end:]
    at = _Landmarks(page).body_end
    newline = "\r\n" if "\r\n" in page else "\n"  # the page's own line ending
    block = f"{TAG}\n{script}</script>\n".replace("\n", newline)
    result = page[:at] + block + page[at:]
    copies = len(_Landmarks(result).blocks)
    if copies != 1:
        raise ValueError(f"the page would hold {copies} copies of the toolkit instead of one")
    return result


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
    # newline="" keeps the page's own line endings, so the toolkit block is the only change
    with open(page, encoding="utf-8", newline="") as f:
        updated = inline(f.read(), script)
    # [LAW:no-silent-failure] the page is replaced only by a finished result, in one step: a refusal or a crash part
    # way through leaves it as it was
    target = page.resolve()  # through a symlink, the file it points at
    staged = target.with_name(f".{target.name}.draw")
    try:
        with open(staged, "w", encoding="utf-8", newline="") as f:
            f.write(updated)
        shutil.copymode(target, staged)
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    print(page.resolve())


if __name__ == "__main__":
    main()
