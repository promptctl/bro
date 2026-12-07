<style>
  :root { --bad: #d0453a; --good: #1f8a5b; }
  .kicker { font-size: .8rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
  .bad  { border-top: 4px solid var(--bad); }
  .good { border-top: 4px solid var(--good); }
  .tag  { font-size: .78rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; }
  .bad .tag  { color: var(--bad); }
  .good .tag { color: var(--good); }
  .glyph svg { display: block; width: 100%; max-width: 120px; margin: 0 auto .4rem; }
  .glyph { text-align: center; }
  .glyph p { color: var(--muted); font-size: .9rem; margin-top: .2rem; }
  .glyph code { font-size: 1rem; color: var(--fg); }
  .vocab { grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr)); }
  .muted { color: var(--muted); }
  .checks { list-style: none; padding-left: 0; }
  .checks li::before { content: "☐ "; color: var(--accent); font-weight: 700; }
  .step strong { display: block; font-size: .78rem; letter-spacing: .06em; text-transform: uppercase; color: var(--accent); }
  .here { outline: 2px dashed var(--accent); outline-offset: 4px; }
</style>

<p class="kicker">Direction · early, for your reactions</p>

# Let the HTML skills spend their effort on the idea

Our `one-pager`, `storyboard` and `big-pics-little-words` skills each ask an agent for one HTML page. Today the agent also has to do the layout by hand. We want a small package to take that job.

::: row

::: card bad
<span class="tag">✕ Today</span>

<svg viewBox="0 0 320 170" role="img" aria-label="A hand-placed page: boxes overlap, text spills out, an arrow points at nothing">
  <rect x="1" y="1" width="318" height="168" rx="10" fill="#faf9f6" stroke="#e2dfd8"/>
  <rect x="22" y="28" width="120" height="58" rx="8" fill="#e8eefb" stroke="#2f6fde"/>
  <rect x="96" y="58" width="128" height="58" rx="8" fill="#fbe9e7" stroke="#d0453a" opacity=".92"/>
  <text x="34" y="52" font-size="13" fill="#1c1c1e" font-family="system-ui">Step one does a</text>
  <text x="108" y="84" font-size="13" fill="#1c1c1e" font-family="system-ui">Step two is longer than its box</text>
  <rect x="200" y="122" width="100" height="36" rx="8" fill="#eef7f1" stroke="#1f8a5b"/>
  <text x="212" y="145" font-size="13" fill="#1c1c1e" font-family="system-ui">Step three</text>
  <path d="M142 40 C 210 20, 250 20, 290 34" fill="none" stroke="#6c6c70" stroke-width="2"/>
  <path d="M290 34 l-9 -6 M290 34 l-10 4" stroke="#6c6c70" stroke-width="2"/>
  <circle cx="120" cy="72" r="20" fill="none" stroke="#d0453a" stroke-width="2" stroke-dasharray="4 3"/>
  <circle cx="292" cy="34" r="13" fill="none" stroke="#d0453a" stroke-width="2" stroke-dasharray="4 3"/>
</svg>

The agent writes a whole stylesheet, sizes every box and draws every arrow. Effort goes to placement, and when it slips the reader gets **overlapping boxes and arrows that point nowhere**.
:::

::: card good
<span class="tag">✓ Direction</span>

<svg viewBox="0 0 320 170" role="img" aria-label="A laid-out page: three even boxes in a row joined by arrows, two below">
  <rect x="1" y="1" width="318" height="168" rx="10" fill="#faf9f6" stroke="#e2dfd8"/>
  <rect x="20" y="24" width="76" height="52" rx="8" fill="#fff" stroke="#e2dfd8"/>
  <rect x="122" y="24" width="76" height="52" rx="8" fill="#fff" stroke="#e2dfd8"/>
  <rect x="224" y="24" width="76" height="52" rx="8" fill="#fff" stroke="#e2dfd8"/>
  <path d="M100 50 h16 m-6 -5 l6 5 l-6 5" fill="none" stroke="#2f6fde" stroke-width="2"/>
  <path d="M202 50 h16 m-6 -5 l6 5 l-6 5" fill="none" stroke="#2f6fde" stroke-width="2"/>
  <rect x="32" y="40" width="52" height="6" rx="3" fill="#cfd8ea"/><rect x="32" y="52" width="38" height="6" rx="3" fill="#e2dfd8"/>
  <rect x="134" y="40" width="52" height="6" rx="3" fill="#cfd8ea"/><rect x="134" y="52" width="38" height="6" rx="3" fill="#e2dfd8"/>
  <rect x="236" y="40" width="52" height="6" rx="3" fill="#cfd8ea"/><rect x="236" y="52" width="38" height="6" rx="3" fill="#e2dfd8"/>
  <rect x="20" y="96" width="134" height="52" rx="8" fill="#fff" stroke="#e2dfd8"/>
  <rect x="166" y="96" width="134" height="52" rx="8" fill="#fff" stroke="#e2dfd8"/>
  <rect x="32" y="112" width="96" height="6" rx="3" fill="#cfd8ea"/><rect x="32" y="124" width="70" height="6" rx="3" fill="#e2dfd8"/>
  <rect x="178" y="112" width="96" height="6" rx="3" fill="#cfd8ea"/><rect x="178" y="124" width="70" height="6" rx="3" fill="#e2dfd8"/>
</svg>

The agent writes **what goes on the page** and names a few blocks. A package does the placing, so nothing can overlap.
:::

:::

## How it works

::: row

::: card
**1 · The agent writes a loose draft**

~~~
# Why we cache
::: row
::: card
Before: 2 s per page
:::
::: arrow
cache
:::
::: card
After: 80 ms
:::
:::
~~~

<p class="muted">Mostly Markdown, or bare HTML.</p>
:::

::: arrow
rendered by the `page` package
:::

::: card
**2 · Out comes one HTML file**

<svg viewBox="0 0 120 80" width="120" role="img" aria-label="A single HTML file">
  <path d="M30 6 h44 l18 18 v50 a4 4 0 0 1 -4 4 h-58 a4 4 0 0 1 -4 -4 v-64 a4 4 0 0 1 4 -4z" fill="#fff" stroke="#2f6fde" stroke-width="2"/>
  <path d="M74 6 v18 h18" fill="none" stroke="#2f6fde" stroke-width="2"/>
  <text x="58" y="56" text-anchor="middle" font-size="13" font-weight="700" fill="#2f6fde" font-family="ui-monospace, Menlo, monospace">.html</text>
</svg>

- Opens offline: no outside links
- Layout stylesheet injected for you
- Diagram library inlined **only** if the page has a diagram
:::

:::

## The whole layout vocabulary

::: grid vocab

::: glyph
<svg viewBox="0 0 120 60"><rect x="4" y="14" width="32" height="32" rx="5" fill="#e8eefb" stroke="#2f6fde"/><rect x="44" y="14" width="32" height="32" rx="5" fill="#e8eefb" stroke="#2f6fde"/><rect x="84" y="14" width="32" height="32" rx="5" fill="#e8eefb" stroke="#2f6fde"/></svg>

`row`
<p>side by side; wraps on narrow screens</p>
:::

::: glyph
<svg viewBox="0 0 120 60"><rect x="30" y="4" width="60" height="14" rx="4" fill="#e8eefb" stroke="#2f6fde"/><rect x="30" y="23" width="60" height="14" rx="4" fill="#e8eefb" stroke="#2f6fde"/><rect x="30" y="42" width="60" height="14" rx="4" fill="#e8eefb" stroke="#2f6fde"/></svg>

`column`
<p>stacked top to bottom</p>
:::

::: glyph
<svg viewBox="0 0 120 60"><g fill="#e8eefb" stroke="#2f6fde"><rect x="14" y="4" width="28" height="24" rx="4"/><rect x="46" y="4" width="28" height="24" rx="4"/><rect x="78" y="4" width="28" height="24" rx="4"/><rect x="14" y="32" width="28" height="24" rx="4"/><rect x="46" y="32" width="28" height="24" rx="4"/><rect x="78" y="32" width="28" height="24" rx="4"/></g></svg>

`grid`
<p>equal tiles that fill the width</p>
:::

::: glyph
<svg viewBox="0 0 120 60"><rect x="28" y="8" width="64" height="46" rx="8" fill="#e2dfd8" transform="translate(2 3)"/><rect x="28" y="6" width="64" height="46" rx="8" fill="#fff" stroke="#2f6fde"/><rect x="38" y="18" width="40" height="5" rx="2.5" fill="#2f6fde"/><rect x="38" y="29" width="44" height="5" rx="2.5" fill="#cfd8ea"/><rect x="38" y="39" width="30" height="5" rx="2.5" fill="#cfd8ea"/></svg>

`card`
<p>one boxed unit</p>
:::

::: glyph
<svg viewBox="0 0 120 60"><path d="M18 30 h80 m-10 -9 l10 9 l-10 9" fill="none" stroke="#2f6fde" stroke-width="3"/><text x="58" y="20" text-anchor="middle" font-size="11" fill="#6c6c70" font-family="system-ui">label</text></svg>

`arrow`
<p>a connector, its text the label</p>
:::

::: glyph
<svg viewBox="0 0 120 60"><g fill="#e8eefb" stroke="#2f6fde"><rect x="6" y="22" width="24" height="16" rx="3"/><path d="M54 14 l14 16 l-14 16 l-14 -16z"/><rect x="88" y="4" width="26" height="16" rx="3"/><rect x="88" y="40" width="26" height="16" rx="3"/></g><path d="M30 30 h10 M68 30 l20 -18 M68 30 l20 18" stroke="#2f6fde" fill="none"/></svg>

` ```mermaid `
<p>anything that branches or loops</p>
:::

:::

<p class="muted">Nothing fits? Write plain HTML. There is no schema and no required structure.</p>

## What stays the same

::: grid

::: card
**The agent still writes freely**

The draft stays loose. The blocks are offered, never required.
:::

::: card
**The skills stay a handful of lines**

Their short guidance is why they work. We add *how to render*, not rules about what goes on the page.
:::

::: card
**They work in any project**

The render command points into the installed plugin, never at the current folder.
:::

:::

## How we try it

::: row

::: card step
**Step 1**

Make a few pages with the skills as they are today, e.g. a one-pager over the direction doc.
:::

::: arrow
:::

::: card step
**Step 2**

Build the package: a small Python package in this repo, run with `uv run`.
:::

::: arrow
:::

::: card step here
**Step 3**

Make the same pages with the changed skills. Compare side by side.

*This page is one of them.*
:::

:::

## We call it a success if

::: card

<ul class="checks">
<li>A fresh agent, given only the changed skill, makes a page with <b>no overlapping shapes</b> and <b>no hand-built positioning</b>.</li>
<li>The page <b>opens offline as a single file</b>.</li>
<li>The skill text is <b>still a handful of lines</b>.</li>
</ul>

:::

<p class="muted">Your first reaction is what we're after: does this make the idea on a page easier to see? Source: <code>docs/html-layout-direction.md</code>.</p>
