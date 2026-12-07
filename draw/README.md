# draw

A drawing toolkit for the bro HTML skills. An agent writes its page however it likes, uses the toolkit's elements where
it wants them, then runs `uv run --project <plugin>/draw draw page.html` to inline the toolkit into the page.

- `<x-arrow from="#a" to="#b">label</x-arrow>` draws an arrow from the edge of one element to the edge of another,
  with its label beside the line, and redraws when the page resizes.
- `<g data-fit>` sizes an SVG group's rect to wrap the rest of the group.

`uv run --project <plugin>/draw draw --help` lists the options. They come from the header of `src/draw/draw.js`.
Tests: `uv run pytest`. The browser tests need Chrome or Chromium.
