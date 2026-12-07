# Direction: let the HTML skills spend their effort on the idea

## The problem

`one-pager`, `storyboard` and `big-pics-little-words` ask the agent for one HTML page.
Today the agent writes that page from nothing. A large share of its work goes into geometry:
working out coordinates, sizing boxes to fit their text, drawing arrows by hand and keeping
shapes from overlapping. That effort goes to placement instead of to what the reader should
understand. When it goes wrong, the reader sees overlapping boxes and arrows that point nowhere.

## The direction

Give the agent a toolkit of drawing primitives that do the geometry for it, and leave the
composition to the agent.

- **Primitives, not a layout.** The agent should be able to take an arrow and point it at a shape,
  or make a box that automatically has the right size for what is in it. It still decides what
  goes where and how the page looks.
- **Not a neat static layout, and not a structured one.** The page is not poured into rows,
  columns and grids. The agent draws freely, and the toolkit removes the fiddly arithmetic.
- **The skills stay as minimal as they are.** Their few lines of guidance are why they work well.
  A skill gains, at most, a sentence or two on how to use the toolkit.
- **The skills run in other projects.** Each skill carries what the toolkit needs at run time in its own
  folder and reaches it from there, never from the current directory. `npx skills add` installs a skill's folder
  alone and skips symlinks that leave it, so a shared folder beside the skills is not there after that install.

## Where we are

1. `docs/trial/corpus/` holds pages made with the skills as they were, across seven projects. Its README shows where
   their geometry effort went. HTML boxes size themselves and are fine. The misses are in hand-placed SVG: labels on top
   of their lines, and arrow ends that only roughly meet their boxes.
2. The toolkit (`draw/`) answers those misses with two primitives the agent can use anywhere in its own page.
   `<x-arrow from to>` draws an arrow edge to edge between any two elements and puts its label in free space beside the
   line. `<g data-fit>` sizes an SVG rect to its contents. `draw.py page.html` inlines the toolkit, so the page stays one file.
   The skills gain two sentences saying how.
3. First trial (`docs/trial/toolkit/`): with the changed skills, fresh agents redrew the two corpus pages that had the
   most hand-placed geometry. They kept their own designs and used the toolkit on their own (37 and 19 arrows), and
   hand-placed SVG coordinates fell from 310 to 47 and from 464 to 68. The trial showed that the agent's small `bend`
   values carried arrows through other boxes, so `bend` is now a preference: an arrow curves further when its
   preferred path would cross an element.

## Tried and set aside

A renderer that turned a Markdown draft with `::: row` / `::: column` / `::: grid` / `::: card` / `::: arrow` blocks
into a page with a fixed layout stylesheet (pages in `docs/trial/after/`). It removed hand-written layout from the
one-pager, cutting 88 layout declarations to 7. But it forced every page into one structure, and the agents' own
varied layouts were never the problem.
