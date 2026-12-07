import json
import os
import re
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

import vendor
from draw import TAG, TOOLKIT, inline

CHROME = next(
    (p for p in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"), shutil.which("chromium")] if p and Path(p).exists()),
    None,
)
DRAW = Path(__file__).resolve().parents[1] / "draw.py"


def test_inline_puts_one_copy_before_body_end_and_replaces_an_old_one():
    once = inline("<html><body><p>hi</p></body></html>", "OLD")
    twice = inline(once, "NEW")
    assert twice.count(TAG) == 1
    assert "OLD" not in twice
    assert re.search(r'<p>hi</p><script id="bro-draw">\nNEW</script>\n</body>', twice)


def test_inline_appends_when_there_is_no_body_end():
    assert inline("<p>fragment</p>", "JS").endswith('<script id="bro-draw">\nJS</script>\n')


def test_inline_goes_before_the_real_body_end_not_one_in_a_comment_or_script():
    page = '<html><body><script>const s = "</body>";</script><p>x</p></body></html>\n<!-- old </body> -->'
    assert inline(page, "JS") == page.replace("<p>x</p></body>", '<p>x</p><script id="bro-draw">\nJS</script>\n</body>')


def test_inline_leaves_alone_a_page_script_that_mentions_the_toolkit_tag():
    page = f"<html><body><script>const tag = '{TAG}';</script><p>x</p></body></html>"
    assert "const tag = '" + TAG + "';</script><p>x</p>" in inline(page, "JS")


def test_inline_refuses_a_script_that_would_end_its_own_element():
    with pytest.raises(ValueError, match="</script"):
        inline("<body></body>", "const s = '</SCRIPT>';")


def test_the_toolkit_cannot_end_its_own_script_element():
    assert "</script" not in TOOLKIT.read_text().lower()


def test_help_is_the_toolkit_header():
    shown = subprocess.run([sys.executable, str(DRAW), "--help"], capture_output=True, text=True, check=True).stdout
    assert '<x-arrow from="#a" to="#b">label</x-arrow>' in shown
    assert 'heads="both|none"' in shown and '<g data-fit="12">' in shown
    assert "//" not in shown and "(() =>" not in shown


def test_every_skill_that_runs_draw_carries_the_current_toolkit():
    assert vendor.users(), "no skill runs draw"
    for skill in vendor.users():
        for name in vendor.FILES:
            copy = skill / "draw" / name
            assert copy.is_file() and copy.read_bytes() == (DRAW.parent / name).read_bytes(), (
                f"{copy} is not the current {name}: run python3 draw/vendor.py"
            )


def test_a_skill_folder_installed_on_its_own_can_inline_a_page(tmp_path):
    # npx skills copies only the skill's folder and skips symlinks that leave it, so the copy must stand alone
    skill = shutil.copytree(vendor.users()[0], tmp_path / "skill", symlinks=True)
    assert not [p for p in skill.rglob("*") if p.is_symlink()]
    page = tmp_path / "page.html"
    page.write_text("<html><body><p>x</p></body></html>")
    subprocess.run([sys.executable, str(skill / "draw" / "draw.py"), str(page)], check=True, capture_output=True)
    assert page.read_text().count(TAG) == 1


FIXTURE = r"""<!doctype html><html><head><style>
  body { margin: 0; font: 16px sans-serif; background: #fafafa; }
  #stage { position: relative; width: 700px; height: 1760px; margin: 40px; }
  .box { position: absolute; width: 100px; height: 60px; border: 1px solid #333; box-sizing: border-box; }
  #a { left: 20px; top: 200px; } #b { left: 420px; top: 200px; }
  #c { left: 250px; top: 20px; width: 60px; height: 60px; border-radius: 50%; }
  #e { left: 20px; top: 110px; } #f { left: 420px; top: 110px; }
  #blocker { position: absolute; left: 240px; top: 112px; width: 60px; height: 20px; background: #ddd; }
  #h { left: 20px; top: 320px; height: 40px; } #i { left: 200px; top: 320px; height: 40px; }
  #j { left: 20px; top: 420px; height: 40px; } #k { left: 420px; top: 420px; height: 40px; }
  #wall { position: absolute; left: 250px; top: 405px; width: 40px; height: 70px; background: #ccc; }
  #q1 { left: 230px; top: 520px; width: 60px; height: 30px; } #q2 { left: 230px; top: 700px; width: 60px; height: 30px; }
  #p1 { left: 20px; top: 600px; width: 80px; height: 40px; } #p2 { left: 440px; top: 600px; width: 80px; height: 40px; }
  #r { left: 420px; top: 780px; width: 100px; height: 100px; border-radius: 30px; }
  #s { left: 300px; top: 960px; width: 40px; height: 40px; }
  #x { left: 20px; top: 1200px; height: 40px; width: 60px; } #y { left: 600px; top: 1200px; height: 40px; width: 60px; }
  #tall { position: absolute; left: 320px; top: 1010px; width: 30px; height: 430px; background: #ccc; }
  #scaled { position: absolute; left: 0; top: 1460px; width: 600px; height: 120px; transform: scale(0.5); transform-origin: 0 0; }
  #m1 { left: 20px; top: 1640px; } #m2 { left: 300px; top: 1640px; }
  #ghost { display: none; }
</style></head><body>
<div id="stage">
  <div class="box" id="a">A</div><div class="box" id="b">B</div><div class="box" id="c">C</div>
  <div class="box" id="e">E</div><div class="box" id="f">F</div><div id="blocker"></div>
  <div class="box" id="h">H</div><div class="box" id="i">I</div>
  <div class="box" id="j">J</div><div class="box" id="k">K</div><div id="wall"></div>
  <div class="box" id="q1"></div><div class="box" id="q2"></div><div class="box" id="p1"></div><div class="box" id="p2"></div>
  <div class="box" id="r"></div><div class="box" id="s"></div>
  <div class="box" id="x"></div><div class="box" id="y"></div><div id="tall"></div>
  <div class="box" id="m1"></div><div class="box" id="m2"></div><div class="box" id="ghost"></div>
  <div id="scaled">
    <div class="box" id="sa" style="left: 0; top: 0"></div><div class="box" id="sb" style="left: 400px; top: 0"></div>
    <x-arrow id="shrunk" from="#sa" to="#sb"></x-arrow>
  </div>
  <x-arrow id="straight" from="#a" to="#b">goes to</x-arrow>
  <x-arrow id="round" from="#a" to="#c"></x-arrow>
  <x-arrow id="bent" from="#a" to="#b" bend="60" heads="both"></x-arrow>
  <x-arrow id="lost" from="#missing" to="#b"></x-arrow>
  <x-arrow id="crowded" from="#e" to="#f">moved below</x-arrow>
  <x-arrow id="narrow" from="#h" to="#i">a label much longer than the gap it labels</x-arrow>
  <x-arrow id="detour" from="#j" to="#k"></x-arrow>
  <x-arrow id="preferred" from="#j" to="#k" bend="5" heads="none"></x-arrow>
  <x-arrow id="across" from="#p1" to="#p2">p</x-arrow>
  <x-arrow id="down" from="#q1" to="#q2">q</x-arrow>
  <x-arrow id="corner" from="#s" to="#r"></x-arrow>
  <x-arrow id="walled" from="#x" to="#y"></x-arrow>
  <x-arrow id="follow" from="#m1" to="#m2"></x-arrow>
  <x-arrow id="waiting" from="#a" to="#late">kept label</x-arrow>
  <x-arrow id="self" from="#a" to="#a"></x-arrow>
  <x-arrow id="unrendered" from="#a" to="#ghost"></x-arrow>
  <x-arrow id="badheads" from="#a" to="#b" heads="up"></x-arrow>
  <x-arrow id="emptybend" from="#a" to="#b" bend=""></x-arrow>
  <x-arrow id="infbend" from="#a" to="#b" bend="Infinity"></x-arrow>
  <x-arrow id="noto" from="#a"></x-arrow>
  <svg width="300" height="120" style="position:absolute; left:0; top:0">
    <g id="fitted" data-fit="8"><rect fill="none" stroke="black"/><text x="40" y="60">a longer label than any fixed box</text></g>
    <g id="badfit" data-fit="12px"><rect fill="none" stroke="black"/><text x="10" y="100">t</text></g>
  </svg>
</div>
<script>
function report() {
  const stage = document.getElementById("stage").getBoundingClientRect();
  const client = (sel) => { const r = document.querySelector(sel).getBoundingClientRect();
    return { left: r.left, top: r.top, right: r.right, bottom: r.bottom }; };
  const box = (sel) => { const r = client(sel);
    return { left: r.left - stage.left, top: r.top - stage.top, right: r.right - stage.left, bottom: r.bottom - stage.top }; };
  const path = (id) => document.querySelector(`#${id} svg path`);
  const ends = (id) => { const p = path(id), n = p.getTotalLength();
    const s = p.getPointAtLength(0), e = p.getPointAtLength(n), m = p.getPointAtLength(n / 2);
    return { start: [s.x, s.y], end: [e.x, e.y], mid: [m.x, m.y] }; };
  const tip = (id) => { const d = document.querySelector(`#${id} svg path + path`).getAttribute("d");
    const tips = [...d.matchAll(/M([-\d.e]+),([-\d.e]+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
    return { heads: tips.length, first: tips[0], tips }; };
  const samples = (id) => { const p = path(id), n = p.getTotalLength();
    return Array.from({ length: 41 }, (_, i) => { const q = p.getPointAtLength((n * i) / 40); return [q.x, q.y]; }); };
  const onScreen = (id) => { const p = path(id), m = p.getScreenCTM(), s = p.getPointAtLength(0).matrixTransform(m);
    const t = new DOMPoint(...tip(id).first).matrixTransform(m); return { start: [s.x, s.y], tip: [t.x, t.y] }; };
  const state = (id) => { const el = document.getElementById(id);
    return { broken: el.classList.contains("x-arrow-broken"), text: el.textContent, d: path(id).getAttribute("d"),
      label: el.querySelector(".x-arrow-label").textContent, crossing: el.dataset.crossing ?? null }; };
  const text = document.querySelector("#fitted text").getBBox(), rect = document.querySelector("#fitted rect").getBBox();
  console.log("report " + JSON.stringify({
    a: box("#a"), b: box("#b"), c: box("#c"),
    straight: { ...ends("straight"), tip: tip("straight"), label: box("#straight .x-arrow-label") },
    round: { tip: tip("round") },
    crowded: { label: box("#crowded .x-arrow-label"), blocker: box("#blocker") },
    narrow: { label: box("#narrow .x-arrow-label"), h: box("#h"), i: box("#i") },
    wall: box("#wall"), detour: samples("detour"), preferred: samples("preferred"), preferredTip: tip("preferred"),
    bent: { ...ends("bent"), tip: tip("bent") },
    lost: state("lost"),
    fit: { text: [text.x, text.y, text.width, text.height], rect: [rect.x, rect.y, rect.width, rect.height] },
    badfit: { width: document.querySelector("#badfit rect").getAttribute("width"),
      error: document.querySelector("#badfit .x-fit-error")?.textContent ?? null },
    across: { label: box("#across .x-arrow-label"), line: samples("across") },
    down: { label: box("#down .x-arrow-label"), line: samples("down") },
    corner: { tip: tip("corner"), r: box("#r") },
    walled: state("walled"), detourState: state("detour"),
    follow: { tip: tip("follow"), m2: box("#m2") },
    waiting: state("waiting"), added: { ...state("added"), heads: tip("added").heads },
    shrunk: { ...onScreen("shrunk"), sa: client("#sa"), sb: client("#sb") },
    broken: Object.fromEntries(["self", "unrendered", "badheads", "emptybend", "infbend", "noto"].map((id) => [id, state(id)])),
  }));
}
// After the first draw, change the page the way a page script might, then report once a draw has run over the changed
// page: that draw builds the added arrow's parts, and the observer hears about it once the whole draw has finished.
addEventListener("load", () => requestAnimationFrame(() => {
  document.getElementById("stage").insertAdjacentHTML("beforeend",
    '<div class="box" id="late" style="left: 600px; top: 20px"></div><x-arrow id="added" from="#e" to="#f"></x-arrow>');
  document.getElementById("m2").style.left = "500px";
  new MutationObserver((_, seen) => { seen.disconnect(); report(); }).observe(document.getElementById("added"), { childList: true });
  dispatchEvent(new Event("resize"));
}));
</script>
</body></html>
"""


class _DevTools:
    """Headless Chrome driven over the DevTools protocol on its --remote-debugging-pipe: commands go in on the child's fd 3
    and replies and events come back on its fd 4, each message one JSON object ended by a NUL byte."""

    def __init__(self, profile: Path):
        child_in, self._to_chrome = os.pipe()
        self._from_chrome, child_out = os.pipe()

        def wire():
            os.dup2(child_in, 3)
            os.dup2(child_out, 4)

        self._chrome = subprocess.Popen(
            [CHROME, "--headless", "--remote-debugging-pipe", "--no-first-run", "--no-default-browser-check",
             f"--user-data-dir={profile}", "about:blank"],
            preexec_fn=wire, pass_fds=(3, 4), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        os.close(child_in)
        os.close(child_out)
        self._buffer, self._ids = b"", 0

    def send(self, method, params=None, session=None):
        self._ids += 1
        message = {"id": self._ids, "method": method, "params": params or {}, **({"sessionId": session} if session else {})}
        os.write(self._to_chrome, json.dumps(message).encode() + b"\0")
        return self._ids

    def messages(self, deadline):
        """Every message Chrome sends, until the deadline passes."""
        while True:
            while b"\0" in self._buffer:
                message, self._buffer = self._buffer.split(b"\0", 1)
                yield json.loads(message)
            ready, _, _ = select.select([self._from_chrome], [], [], max(0, deadline - time.monotonic()))
            chunk = os.read(self._from_chrome, 1 << 16) if ready else b""
            if not chunk:
                return
            self._buffer += chunk

    def reply(self, request, deadline):
        found = next((m for m in self.messages(deadline) if m.get("id") == request), None)
        assert found and "error" not in found, f"Chrome did not answer request {request}: {found}"
        return found["result"]

    def close(self):
        self._chrome.kill()
        self._chrome.wait()
        os.close(self._to_chrome)
        os.close(self._from_chrome)


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    """Loads the fixture in Chrome and returns what it logs as `report <json>`. An uncaught error on the page fails at
    once with its message; no report within the deadline fails with everything the page logged."""
    if CHROME is None:
        pytest.fail("no Chrome or Chromium found; the browser checks need one")
    folder = tmp_path_factory.mktemp("draw")
    page = folder / "fixture.html"
    page.write_text(inline(FIXTURE, TOOLKIT.read_text()))
    chrome = _DevTools(folder / "profile")
    try:
        deadline = time.monotonic() + 30
        target = chrome.reply(chrome.send("Target.createTarget", {"url": "about:blank"}), deadline)["targetId"]
        session = chrome.reply(chrome.send("Target.attachToTarget", {"targetId": target, "flatten": True}), deadline)["sessionId"]
        chrome.reply(chrome.send("Runtime.enable", session=session), deadline)
        chrome.send("Page.navigate", {"url": page.as_uri()}, session)
        logged = []
        for message in chrome.messages(deadline):
            params = message.get("params", {})
            assert message.get("method") != "Runtime.exceptionThrown", f"the fixture threw: {params['exceptionDetails']}"
            if message.get("method") == "Runtime.consoleAPICalled":
                text = " ".join(str(arg.get("value", arg.get("description", ""))) for arg in params["args"])
                if text.startswith("report "):
                    return json.loads(text[len("report "):])
                logged.append(f"{params['type']}: {text}")
        pytest.fail("the fixture never reported within 30s. It logged:\n" + "\n".join(logged))
    finally:
        chrome.close()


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


def test_an_arrow_meets_a_rounded_corner_on_its_arc(measured):
    r = measured["corner"]["r"]
    arc_x, arc_y = r["left"] + 30, r["bottom"] - 30  # the centre of the bottom-left corner's 30px arc
    x, y = measured["corner"]["tip"]["first"]
    assert ((x - arc_x) ** 2 + (y - arc_y) ** 2) ** 0.5 == pytest.approx(30 + 6, abs=0.5)


def test_bend_curves_to_the_left_of_travel_with_heads_at_both_ends(measured):
    bent = measured["bent"]
    (ex, ey), (sx, sy) = bent["tip"]["tips"]  # end tip first, then start tip
    assert ex > sx and ey == pytest.approx(sy)  # a left-to-right chord
    assert sy - bent["mid"][1] == pytest.approx(60, abs=1.5)  # the middle bulges 60px above the line between the tips
    assert bent["tip"]["heads"] == 2


def test_heads_none_draws_no_arrowhead(measured):
    assert measured["preferredTip"]["heads"] == 0


def test_a_missing_target_is_shown_on_the_page(measured):
    assert measured["lost"]["broken"]
    assert 'nothing matches from="#missing"' in measured["lost"]["text"]


@pytest.mark.parametrize(
    ("arrow", "reason"),
    [
        ("self", "from and to overlap"),
        ("unrendered", 'to="#ghost" is not rendered'),
        ("badheads", 'heads="up" must be end, both or none'),
        ("emptybend", 'bend="" must be a number'),
        ("infbend", 'bend="Infinity" must be a number'),
        ("noto", 'to="..." is missing'),
    ],
)
def test_an_arrow_that_cannot_be_drawn_says_why_and_draws_nothing(measured, arrow, reason):
    state = measured["broken"][arrow]
    assert state["broken"] and reason in state["text"]
    assert state["d"] == ""


def test_an_arrow_whose_target_appears_later_is_drawn_with_its_label_intact(measured):
    waiting = measured["waiting"]
    assert not waiting["broken"] and waiting["d"]
    assert waiting["label"] == "kept label" and "x-arrow:" not in waiting["text"]


def test_an_arrow_a_page_script_adds_later_is_drawn(measured):
    assert measured["added"]["d"] and measured["added"]["heads"] == 1


def test_an_arrow_follows_its_target_when_the_page_redraws(measured):
    m2 = measured["follow"]["m2"]
    assert m2["left"] == pytest.approx(500)
    assert measured["follow"]["tip"]["first"][0] == pytest.approx(m2["left"] - 6, abs=0.5)


def test_an_arrow_inside_a_scaled_element_still_meets_its_ends(measured):
    shrunk = measured["shrunk"]
    sa, sb = shrunk["sa"], shrunk["sb"]
    assert shrunk["start"][0] == pytest.approx(sa["right"] + 6 * 0.5, abs=0.5)
    assert shrunk["tip"][0] == pytest.approx(sb["left"] - 6 * 0.5, abs=0.5)
    assert shrunk["start"][1] == pytest.approx((sa["top"] + sa["bottom"]) / 2, abs=0.5)


def test_a_fitted_rect_wraps_its_contents_with_the_padding(measured):
    tx, ty, tw, th = measured["fit"]["text"]
    assert measured["fit"]["rect"] == pytest.approx([tx - 8, ty - 8, tw + 16, th + 16], abs=0.5)


def test_a_group_that_cannot_be_fitted_says_why_on_the_page(measured):
    assert measured["badfit"]["width"] is None
    assert 'data-fit="12px" must be a number of pixels' in measured["badfit"]["error"]


def test_a_label_moves_to_the_other_side_when_its_first_spot_is_taken(measured):
    label, blocker = measured["crowded"]["label"], measured["crowded"]["blocker"]
    assert label["top"] > 140  # below the line at y=140, since the space above is covered
    assert label["top"] >= blocker["bottom"] or label["bottom"] <= blocker["top"]


def test_a_label_on_a_short_horizontal_line_wraps_to_stay_between_its_ends(measured):
    label, h, i = measured["narrow"]["label"], measured["narrow"]["h"], measured["narrow"]["i"]
    assert label["left"] >= h["right"] and label["right"] <= i["left"]


def _inside(point, box):
    x, y = point
    return box["left"] < x < box["right"] and box["top"] < y < box["bottom"]


def test_a_label_does_not_cover_another_arrows_line(measured):
    across, down = measured["across"], measured["down"]
    assert not any(_inside(p, across["label"]) for p in down["line"])
    assert not any(_inside(p, down["label"]) for p in across["line"])


def test_without_a_bend_an_arrow_curves_around_what_stands_in_its_way(measured):
    assert not any(_inside(p, measured["wall"]) for p in measured["detour"])
    assert measured["detourState"]["crossing"] == "0"


def test_a_given_bend_that_would_cross_an_element_curves_further_instead(measured):
    assert not any(_inside(p, measured["wall"]) for p in measured["preferred"])


def test_an_arrow_with_no_clear_route_reports_what_it_crosses(measured):
    walled = measured["walled"]
    assert walled["d"] and walled["crossing"] == "1"
