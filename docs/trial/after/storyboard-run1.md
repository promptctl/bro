<style>
:root { --bg:#f3efe7; --fg:#1f1d1a; --muted:#7a746a; --line:#ddd6c8; --accent:#c96442; --gap:1.1rem; }
main { max-width: 1180px; }
h1 { font-family: ui-serif, Georgia, serif; font-weight: 500; }
h1 + p { max-width: 46rem; }
h2 { font-family: ui-serif, Georgia, serif; font-weight: 500; display:flex; align-items:baseline; gap:.7rem; }
h2 .n { font: 600 .8rem/1 ui-monospace, Menlo, monospace; color:#fff; background:var(--fg); border-radius:99px; padding:.35rem .6rem; transform: translateY(-.2rem); }
.legend { display:flex; gap:1.4rem; flex-wrap:wrap; font-size:.9rem; color:var(--muted); }
/* who acts: you (orange, solid) vs. the machine (slate, dashed) */
.who { display:inline-flex; align-items:center; gap:.4rem; font: 600 .72rem/1 ui-monospace, Menlo, monospace; letter-spacing:.06em; text-transform:uppercase; border-radius:99px; padding:.32rem .6rem; }
.who.you { background:var(--accent); color:#fff; }
.who.auto { border:1.5px dashed #5a6b82; color:#3d4b5e; background:#e8ecf1; }
.who.model { border:1.5px dashed #6b5a82; color:#4d3d5e; background:#eee8f3; }
.beat { display:flex; flex-direction:column; gap:.55rem; }
.beat > * { margin:0; }
.beat > .who, .lane > .who, .path > .who { align-self:flex-start; }
.row > .lane { flex: 2.2 1 22rem; }
.board { max-width: 44rem; }
.notes { display:flex; flex-direction:column; gap:1rem; justify-content:center; font-size:.95rem; }
.notes > * { margin:0; border-left:3px solid var(--accent); padding-left:.8rem; }
.notes b { display:block; }
.cap { font-size:.92rem; color:var(--muted); line-height:1.4; }
.cap b { color:var(--fg); font-weight:600; }
/* terminal crop */
.term { background:#1b1a18; color:#e9e4da; border-radius:12px; padding:1rem 1.1rem; font: 13.5px/1.6 ui-monospace, SFMono-Regular, Menlo, monospace; box-shadow: 0 10px 30px rgb(40 30 20 / .18); overflow:hidden; white-space:pre-wrap; }
.term.cropped { -webkit-mask-image: linear-gradient(to bottom, transparent 0, #000 2.2rem); mask-image: linear-gradient(to bottom, transparent 0, #000 2.2rem); padding-top:1.8rem; }
.term .d { color:#7d776c; }
.term .o { color:#d97757; }
.term .g { color:#8cc58a; }
.term .r { color:#ec7b6d; }
.term .w { color:#fff; }
.term .hl { background:rgb(217 119 87 / .22); color:#fff; border-radius:3px; padding:0 2px; }
.pbox { border:1px solid #6a655c; border-radius:8px; padding:.35rem .7rem; margin:.5rem 0 .25rem; color:#fff; }
.pbox { white-space:nowrap; }
.pbox.typed { border-color:#d97757; box-shadow:0 0 0 3px rgb(217 119 87 / .18); }
.caret { display:inline-block; width:.55em; height:1.1em; background:#e9e4da; vertical-align:-.2em; }
.sugg { margin-left:.2rem; }
.sugg .sel { background:#2d2b28; border-radius:4px; padding:0 .3rem; }
/* machine lane */
.lane { border:1.5px dashed #5a6b82; background: repeating-linear-gradient(135deg, #eef1f5 0 10px, #e9edf2 10px 20px); border-radius:12px; padding:1rem 1.2rem; display:flex; flex-direction:column; gap:.7rem; }
.lane.model { border-color:#6b5a82; background: repeating-linear-gradient(135deg, #f2eef6 0 10px, #ede8f2 10px 20px); }
.lane > * { margin:0; }
.steps { display:flex; align-items:center; flex-wrap:wrap; gap:.5rem; font-size:.92rem; }
.steps > * { margin:0; }
.chip { font: 12.5px/1.3 ui-monospace, Menlo, monospace; background:#fff; border:1px solid #c9d0da; border-radius:7px; padding:.3rem .55rem; color:#26303d; }
.chip.hot { border-color:var(--accent); color:var(--accent); font-weight:600; }
.sep { color:#5a6b82; font-size:1.1rem; }
.skills { display:flex; flex-wrap:wrap; gap:.35rem; }
.skills > * { margin:0; }
/* fork */
.fork { display:grid; grid-template-columns: 1fr 1fr; gap:1.4rem; }
.fork > * { margin:0; }
.path { border-top:3px solid var(--fg); padding-top:.7rem; display:flex; flex-direction:column; gap:.6rem; }
.path > * { margin:0; }
.path.bad { border-top-color:#c4473a; }
.path.alt { border-top-color:#6b5a82; }
.path h3 { font-size:.95rem; text-transform:uppercase; letter-spacing:.05em; }
.loop { font-size:.9rem; color:#c4473a; font-weight:600; }
.decode { display:flex; gap:1.2rem; font-size:.88rem; color:var(--muted); padding-left:.3rem; }
.decode > * { margin:0; }
.decode code { color:var(--accent); background:none; }
.match { font: 12.5px/1.5 ui-monospace, Menlo, monospace; background:#fff; border:1px solid #d4cbe0; border-radius:8px; padding:.6rem .8rem; color:#3b3148; }
.match mark { background:#efe1b8; padding:0 2px; }
.board { font-size:12.5px; line-height:1.55; }
.end { display:grid; grid-template-columns: repeat(auto-fit, minmax(15rem,1fr)); gap:1rem; }
.end > * { margin:0; }
.end div { background:#fff; border:1px solid var(--line); border-radius:12px; padding:1rem 1.1rem; font-size:.95rem; }
.end div b { display:block; font-size:1.6rem; font-family: ui-serif, Georgia, serif; font-weight:500; }
@media (max-width:760px) { .fork { grid-template-columns:1fr; } }
</style>

# Install bro, then ask "where are we?"

Two slash commands add the plugin. After that, plain questions about progress get a status board.

<div class="legend"><span><span class="who you">✋ You</span> &nbsp;you type or read</span><span><span class="who auto">⚙ Claude Code</span> &nbsp;happens on its own</span><span><span class="who model">✦ The model</span> &nbsp;decides on its own</span></div>

## <span class="n">1</span> Add the marketplace

::: row
<div class="beat"><span class="who you">✋ You · start here</span><div class="term cropped"><span class="d">⏺ Done. The sign-in tests pass on both browsers.</span>
<div class="pbox">&gt; <span class="caret"></span></div><span class="d">  ? for shortcuts</span></div><div class="cap">A normal Claude Code session, mid-work.</div></div>
::: arrow
:::
<div class="beat"><span class="who you">✋ You type</span><div class="term"><div class="pbox typed">&gt; <span class="hl">/plugin marketplace add promptctl/bro</span><span class="caret"></span></div><span class="sugg"><span class="sel"><span class="w">/plugin</span>   <span class="d">Manage Claude Code plugins</span></span></span></div><div class="cap"><b>promptctl/bro</b> is the GitHub repo. Press Enter.</div></div>
:::

<div class="lane"><span class="who auto">⚙ Claude Code, automatically</span><div class="steps"><span class="chip">github.com/promptctl/bro</span><span class="sep">→</span><span class="chip">.claude-plugin/marketplace.json</span><span class="sep">→</span><span class="chip">catalog "bro" · 1 plugin: bro</span><span class="sep">→</span><span class="chip">saved to your marketplaces</span></div></div>

<div class="fork">
<div class="path"><h3>✓ Repo found</h3><div class="term"><span class="w">&gt; /plugin marketplace add promptctl/bro</span>
<span class="d">  ⎿ </span><span class="g">✓ Added marketplace bro</span></div><div class="cap">Go on to step 2.</div></div>
<div class="path bad"><h3>✗ Name typed wrong</h3><div class="term"><span class="w">&gt; /plugin marketplace add promptctl/<span class="hl">bros</span></span>
<span class="d">  ⎿ </span><span class="r">✗ Couldn't add marketplace: repository promptctl/bros not found</span></div><div class="loop">↺ Fix the name and press Enter again. Nothing was added.</div></div>
</div>

## <span class="n">2</span> Install the plugin

::: row
<div class="beat"><span class="who you">✋ You type</span><div class="term"><div class="pbox typed">&gt; <span class="hl">/plugin install bro@bro</span><span class="caret"></span></div></div><div class="decode"><span><code>bro</code> the plugin</span><span><code>@bro</code> from the bro marketplace</span></div></div>
::: arrow
:::
<div class="lane"><span class="who auto">⚙ Claude Code, automatically</span><div class="steps"><span class="chip">fetch promptctl/bro</span><span class="sep">→</span><span class="chip">.claude-plugin/plugin.json</span><span class="sep">→</span><span class="chip">13 skills</span></div><div class="skills"><span class="chip">bro</span><span class="chip">facts</span><span class="chip">readback</span><span class="chip">recap</span><span class="chip">clean-room</span><span class="chip hot">status</span><span class="chip">ladder</span><span class="chip">big-pics-little-words</span><span class="chip">one-pager</span><span class="chip">converge</span><span class="chip">regret-minimization</span><span class="chip">storyboard</span><span class="chip">sharpen</span></div></div>
::: arrow
:::
<div class="beat"><span class="who you">✋ You see</span><div class="term"><span class="w">&gt; /plugin install bro@bro</span>
<span class="d">  ⎿ </span><span class="g">✓ Installed bro</span></div><div class="cap">Each skill now has a name like <b>bro:status</b>.</div></div>
:::

## <span class="n">3</span> Later: "where are we?"

<div class="fork">
<div class="path"><h3>Ask in plain words</h3><div class="term cropped"><span class="d">⏺ Dedupe pass is running. Report layout is next.</span>
<div class="pbox typed">&gt; <span class="hl">where are we?</span><span class="caret"></span></div></div><div class="cap">No command. Just the question.</div></div>
<div class="path alt"><h3>Or call it by name</h3><div class="term"><div class="pbox typed">&gt; <span class="hl">/bro:status</span><span class="caret"></span></div><span class="sugg"><span class="sel"><span class="w">/bro:status</span>  <span class="d">Render the state of the work in flight…</span></span></span></div><div class="cap">Use the full name. Bare <b>/status</b> opens Claude Code's own account and version panel.</div></div>
</div>

<div class="lane model"><span class="who model">✦ The model, on its own</span><div class="row" style="align-items:center"><div class="match">"where are we?"<br>matches the <b>bro:status</b> skill:<br>"Render the <mark>state of the work in flight</mark> as an ASCII status board…"</div><div class="steps" style="flex:0 1 auto"><span class="sep">→</span><span class="chip hot">loads bro:status</span><span class="sep">→</span><span class="chip">checks what it can vouch for</span><span class="sep">→</span><span class="chip">draws the board</span></div></div><div class="cap" style="color:#4d3d5e">The by-name path skips the matching and loads the skill directly. Both end at the same board.</div></div>

::: arrow
:::

::: row
<div class="beat" style="flex:3 1 30rem"><span class="who you">✋ You see · the end</span><div class="term board"><span class="d">⏺ </span><span class="o">Skill</span><span class="d">(bro:status)</span>
<span class="d">  ⎿ Loaded</span>
&nbsp;
<span class="w">SIGN-IN ─────────────────────────────────────────────────────────────</span>
login form ......................... <span class="g">✅</span>  new fields, matches design
session tokens ..................... <span class="g">✅</span>  expire after 30 days
browser tests ...................... <span class="g">✅</span>  pass in Chrome and Safari
&nbsp;
<span class="w">DATA CLEANUP ────────────────────────────────────────────────────────</span>
dedupe pass ........................ 🔨️  running, ~200 dupes so far
report layout ...................... ⬜  ← waits on dedupe pass
csv export ......................... ✖  dropped, nobody asked for it
&nbsp;
<span class="w">RELEASE ─────────────────────────────────────────────────────────────</span>
staging deploy ..................... 🟡  ← waits on your approval
rollback note ...................... ⬜  not verified
&nbsp;
<span class="w">WAITING ON YOU ──────────────────────────────────────────────────────</span>
approve the staging deploy
pick the report layout: one page, or one per region
&nbsp;
<span class="o">RUNNING NOW:</span> dedupe pass, about 5 minutes left</div><div class="cap">One board instead of a paragraph. ✅ done · 🔨 in progress · 🟡 waiting · ⬜ not started · ✖ dropped.</div></div>
<div class="notes" style="flex:1 1 13rem"><div><b>Grouped by stream</b>one header per piece of work</div><div><b>One mark per row</b>only what the model can vouch for</div><div><b>Your part, last</b>approvals and decisions in one place</div></div>
:::

## Where it ends up

<div class="end"><div><b>1 marketplace</b>bro, remembered by Claude Code</div><div><b>13 skills</b>installed, each named bro:…</div><div><b>Any time</b>"where are we?" or /bro:status brings back the board</div></div>
