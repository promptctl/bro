import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from draw import inline, toolkit

CHROME = next(
    (p for p in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"), shutil.which("chromium")] if p and Path(p).exists()),
    None,
)


def test_inline_puts_one_copy_before_body_end_and_replaces_an_old_one():
    once = inline("<html><body><p>hi</p></body></html>", "OLD")
    twice = inline(once, "NEW")
    assert twice.count('<script id="bro-draw">') == 1
    assert "OLD" not in twice
    assert re.search(r'<p>hi</p><script id="bro-draw">\nNEW</script>\n</body>', twice)


def test_inline_appends_when_there_is_no_body_end():
    assert inline("<p>fragment</p>", "JS").endswith('<script id="bro-draw">\nJS</script>\n')


def test_the_toolkit_cannot_end_its_own_script_element():
    assert "</script" not in toolkit()


FIXTURE = """<!doctype html><html><head><style>
  body { margin: 0; font: 16px sans-serif; background: #fafafa; }
  #stage { position: relative; width: 640px; height: 500px; margin: 40px; }
  .box { position: absolute; width: 100px; height: 60px; border: 1px solid #333; box-sizing: border-box; }
  #a { left: 20px; top: 200px; } #b { left: 420px; top: 200px; }
  #c { left: 250px; top: 20px; width: 60px; height: 60px; border-radius: 50%; }
  #e { left: 20px; top: 110px; } #f { left: 420px; top: 110px; }
  #blocker { position: absolute; left: 240px; top: 112px; width: 60px; height: 20px; background: #ddd; }
  #h { left: 20px; top: 320px; height: 40px; } #i { left: 200px; top: 320px; height: 40px; }
  #j { left: 20px; top: 420px; height: 40px; } #k { left: 420px; top: 420px; height: 40px; }
  #wall { position: absolute; left: 250px; top: 405px; width: 40px; height: 70px; background: #ccc; }
</style></head><body>
<div id="stage">
  <div class="box" id="a">A</div><div class="box" id="b">B</div><div class="box" id="c">C</div>
  <div class="box" id="e">E</div><div class="box" id="f">F</div><div id="blocker"></div>
  <div class="box" id="h">H</div><div class="box" id="i">I</div>
  <div class="box" id="j">J</div><div class="box" id="k">K</div><div id="wall"></div>
  <x-arrow id="straight" from="#a" to="#b">goes to</x-arrow>
  <x-arrow id="round" from="#a" to="#c"></x-arrow>
  <x-arrow id="bent" from="#a" to="#b" bend="60" heads="both"></x-arrow>
  <x-arrow id="lost" from="#missing" to="#b"></x-arrow>
  <x-arrow id="crowded" from="#e" to="#f">moved below</x-arrow>
  <x-arrow id="narrow" from="#h" to="#i">a label much longer than the gap it labels</x-arrow>
  <x-arrow id="detour" from="#j" to="#k"></x-arrow>
  <x-arrow id="preferred" from="#j" to="#k" bend="5" heads="none"></x-arrow>
  <svg width="300" height="120" style="position:absolute; left:0; top:0">
    <g id="fitted" data-fit="8"><rect fill="none" stroke="black"/><text x="40" y="60">a longer label than any fixed box</text></g>
  </svg>
</div>
<script>
addEventListener("load", () => requestAnimationFrame(() => {
  const stage = document.getElementById("stage").getBoundingClientRect();
  const box = (sel) => { const r = document.querySelector(sel).getBoundingClientRect();
    return { left: r.left - stage.left, top: r.top - stage.top, right: r.right - stage.left, bottom: r.bottom - stage.top }; };
  const path = (id) => document.querySelector(`#${id} svg path`);
  const ends = (id) => { const p = path(id), n = p.getTotalLength();
    const s = p.getPointAtLength(0), e = p.getPointAtLength(n), m = p.getPointAtLength(n / 2);
    return { start: [s.x, s.y], end: [e.x, e.y], mid: [m.x, m.y] }; };
  const tip = (id) => { const d = document.querySelector(`#${id} svg path + path`).getAttribute("d");
    const tips = [...d.matchAll(/M([-\\d.e]+),([-\\d.e]+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
    return { heads: tips.length, first: tips[0], tips }; };
  const samples = (id) => { const p = path(id), n = p.getTotalLength();
    return Array.from({ length: 41 }, (_, i) => { const q = p.getPointAtLength((n * i) / 40); return [q.x, q.y]; }); };
  const text = document.querySelector("#fitted text").getBBox(), rect = document.querySelector("#fitted rect").getBBox();
  document.body.insertAdjacentHTML("beforeend", `<pre id="result">${JSON.stringify({
    a: box("#a"), b: box("#b"), c: box("#c"),
    straight: { ...ends("straight"), tip: tip("straight"), label: box("#straight .x-arrow-label") },
    round: { tip: tip("round") },
    crowded: { label: box("#crowded .x-arrow-label"), blocker: box("#blocker") },
    narrow: { label: box("#narrow .x-arrow-label"), h: box("#h"), i: box("#i") },
    wall: box("#wall"), detour: samples("detour"), preferred: samples("preferred"),
    bent: { ...ends("bent"), tip: tip("bent") },
    lost: { broken: document.querySelector("#lost").classList.contains("x-arrow-broken"), text: document.querySelector("#lost").textContent },
    fit: { text: [text.x, text.y, text.width, text.height], rect: [rect.x, rect.y, rect.width, rect.height] },
  })}</pre>`);
}));
</script>
</body></html>
"""


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    if CHROME is None:
        pytest.skip("no Chrome or Chromium found; the browser checks need one")
    page = tmp_path_factory.mktemp("draw") / "fixture.html"
    page.write_text(inline(FIXTURE, toolkit()))
    # Chrome writes the DOM once the page has settled; its own shutdown afterwards sometimes stalls until its teardown
    # watchdog exits 2, which says nothing about the page. The contract is the report in the DOM, so read that either way.
    command = [CHROME, "--headless", "--disable-gpu", "--virtual-time-budget=3000", "--dump-dom", page.as_uri()]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=30)
        dom, log = run.stdout, run.stderr
    except subprocess.TimeoutExpired as stalled:
        dom, log = stalled.stdout or "", stalled.stderr or ""
        dom, log = (dom.decode() if isinstance(dom, bytes) else dom), (log.decode() if isinstance(log, bytes) else log)
    # the fixture's own script text also contains the marker; the report is the last element in the body
    found = re.findall(r'<pre id="result">(\{.*?)</pre>', dom, re.S)
    assert found, f"the fixture never reported. Chrome said:\n{log[-3000:]}\nDOM tail:\n{dom[-1000:]}"
    return json.loads(found[-1].replace("&quot;", '"').replace("&amp;", "&"))


def test_a_straight_arrow_runs_edge_to_edge(measured):
    a, b, arrow = measured["a"], measured["b"], measured["straight"]
    assert arrow["start"] == pytest.approx([a["right"] + 6, 230], abs=0.5)
    assert arrow["tip"]["first"] == pytest.approx([b["left"] - 6, 230], abs=0.5)
    assert arrow["tip"]["heads"] == 1


def test_the_label_sits_beside_the_line_not_on_it(measured):
    label = measured["straight"]["label"]
    assert label["bottom"] < 230 - 1
    assert label["left"] < 270 < label["right"]  # centred on the midpoint between the two boxes


def test_an_arrow_meets_a_circle_at_its_rim(measured):
    c = measured["c"]
    cx, cy = (c["left"] + c["right"]) / 2, (c["top"] + c["bottom"]) / 2
    x, y = measured["round"]["tip"]["first"]
    assert ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 == pytest.approx(30 + 6, abs=0.5)


def test_bend_curves_to_the_left_of_travel_with_heads_at_both_ends(measured):
    bent = measured["bent"]
    (ex, ey), (sx, sy) = bent["tip"]["tips"]  # end tip first, then start tip
    assert ex > sx and ey == pytest.approx(sy)  # a left-to-right chord
    assert sy - bent["mid"][1] == pytest.approx(60, abs=1.5)  # the middle bulges 60px above the line between the tips
    assert bent["tip"]["heads"] == 2


def test_a_missing_target_is_shown_on_the_page(measured):
    assert measured["lost"]["broken"]
    assert 'nothing matches from="#missing"' in measured["lost"]["text"]


def test_a_fitted_rect_wraps_its_contents_with_the_padding(measured):
    tx, ty, tw, th = measured["fit"]["text"]
    assert measured["fit"]["rect"] == pytest.approx([tx - 8, ty - 8, tw + 16, th + 16], abs=0.5)


def test_a_label_moves_to_the_other_side_when_its_first_spot_is_taken(measured):
    label, blocker = measured["crowded"]["label"], measured["crowded"]["blocker"]
    assert label["top"] > 140  # below the line at y=140, since the space above is covered
    assert label["top"] >= blocker["bottom"] or label["bottom"] <= blocker["top"]


def test_a_label_on_a_short_horizontal_line_wraps_to_stay_between_its_ends(measured):
    label, h, i = measured["narrow"]["label"], measured["narrow"]["h"], measured["narrow"]["i"]
    assert label["left"] >= h["right"] and label["right"] <= i["left"]


def test_every_skill_that_runs_draw_points_at_this_package():
    skills = Path(__file__).resolve().parents[2] / "skills"
    users = [s for s in skills.glob("*/SKILL.md") if "${CLAUDE_SKILL_DIR}/../../draw" in s.read_text()]
    assert users, "no skill runs draw"
    for skill in users:
        assert (skill.parent / "../../draw/pyproject.toml").resolve().is_file(), f"{skill} points at a draw package that is not there"


def _inside(point, box):
    x, y = point
    return box["left"] < x < box["right"] and box["top"] < y < box["bottom"]


def test_without_a_bend_an_arrow_curves_around_what_stands_in_its_way(measured):
    assert not any(_inside(p, measured["wall"]) for p in measured["detour"])


def test_a_given_bend_that_would_cross_an_element_curves_further_instead(measured):
    assert not any(_inside(p, measured["wall"]) for p in measured["preferred"])
