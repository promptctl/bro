# draw

A drawing toolkit for the bro HTML skills. An agent writes its page however it likes, uses the toolkit's elements where
it wants them, then runs `python3 <skill>/draw/draw.py page.html` to inline the toolkit into the page.

- `<x-arrow from="#a" to="#b">label</x-arrow>` draws an arrow from the edge of one element to the edge of another,
  with its label beside the line, and redraws whenever the page changes. Its drawing lives in a shadow root, so page
  CSS does not reach it.
- `<g data-fit>` sizes an SVG group's rect to wrap the rest of the group.

`draw.py --help` lists the options. They come from the header comment of `draw.js`.

This folder is the source. Each skill that uses the toolkit carries a copy in its own `draw/` folder, because
`npx skills add` installs a skill's folder alone and skips symlinks that leave it. After changing `draw.js` or
`draw.py`, run `python3 vendor.py`; a test fails while any copy differs.

Tests: `uv run pytest`. The browser tests need Chrome or Chromium, and fail without one.
