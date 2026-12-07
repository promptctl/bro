# Corpus: pages made with the skills as they were

Each page was made by a headless `claude -p "/bro:<skill> <subject>. Save the finished page as …"` run inside the named
repo, using the installed plugin at commit `08f40b4`. That is the original skill text, which the skills here still carry,
apart from the frontmatter that let them be model-invoked. Made on 2026-12-07.

| page | skill | subject given | time | cost |
|---|---|---|---|---|
| `links-issue-tracker-big-pics-little-words.html` | big-pics-little-words | how the project works: its main parts and how an issue moves through them | 675 s | $2.61 |
| `cc-hands-storyboard.html` | storyboard | the main end-to-end flow, from what the user does to what they get back | 224 s | $1.45 |
| `home-infra-big-pics-little-words.html` | big-pics-little-words | the homelab's machines, their services, and how they connect | 445 s | $1.37 |
| `low-talker-one-pager.html` | one-pager | a recap of the most recent work (git log), for teammates | 248 s | $0.93 |
| `vhid-storyboard.html` | storyboard | an agent finding a button on screen, clicking it, checking the result | 290 s | $1.58 |
| `cc-candybar-one-pager.html` | one-pager | what the project is and why it exists | 263 s | $1.30 |
| `loom99-animations-one-pager.html` | one-pager | what the project is and how it is put together | 763 s | $1.86 |

The two pages in `../before/` come from the same skill text, made by subagents in this repo.

## Where the geometry goes

Counts below come from `docs/trial/measure.py`. `layout` counts hand-written CSS layout declarations. `coords` counts
numeric SVG position and size attributes. `pathpts` counts numbers inside SVG path data. `arrows` counts arrowheads and
arrow glyphs.

| page | layout | abs | svg | coords | pathpts | arrows |
|---|---|---|---|---|---|---|
| links-issue-tracker | 107 | 2 | 21 | 464 | 435 | 35 |
| home-infra | 79 | 1 | 8 | 310 | 172 | 29 |
| loom99-animations | 101 | 2 | 9 | 127 | 48 | 10 |
| vhid | 196 | 13 | 1 | 67 | 20 | 9 |
| cc-hands | 145 | 2 | 5 | 22 | 43 | 8 |
| cc-candybar | 124 | 6 | 0 | 0 | 0 | 4 |
| low-talker | 78 | 1 | 2 | 0 | 106 | 2 |

Boxes drawn as HTML size themselves and rarely go wrong. The misses are in hand-placed SVG, where every endpoint and
label position is a number the agent computed:

- **home-infra**, main diagram: the "③ forward by name" label sits on the arrow into `ops`, and "②" sits on the
  You→caddy arrowhead. The "nightly backups" dotted line starts at no box. Each caddy→VM curve is a hand-written path
  whose end only roughly meets the box edge.
- **links-issue-tracker**, status map: the "close --resolution obsolete" label is drawn across its own curve. In
  "Who talks to what", the push·fetch path is routed by hand around the store and ends beside the cloud.
