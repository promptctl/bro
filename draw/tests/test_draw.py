import itertools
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


# ---- draw.py: putting the toolkit into a page ----


def test_inline_puts_one_copy_before_body_end_and_replaces_an_old_one():
    once = inline("<html><body><p>hi</p></body></html>", "OLD")
    twice = inline(once, "NEW")
    assert twice.count(TAG) == 1
    assert "OLD" not in twice
    assert re.search(r'<p>hi</p><script id="bro-draw">\nNEW</script>\n</body>', twice)


def test_inline_appends_when_there_is_no_body_end():
    assert inline("<p>fragment</p>", "JS").endswith('<script id="bro-draw">\nJS</script>\n')


def test_inline_goes_before_the_real_body_end_not_one_in_a_comment_script_or_template():
    page = '<html><body><script>const s = "</body>";</script><template></body></template><p>x</p></body></html>\n<!-- </body> -->'
    assert inline(page, "JS") == page.replace("<p>x</p></body>", '<p>x</p><script id="bro-draw">\nJS</script>\n</body>')


def test_inline_leaves_alone_a_page_script_that_mentions_the_toolkit_tag():
    page = f"<html><body><script>const tag = '{TAG}';</script><p>x</p></body></html>"
    assert "const tag = '" + TAG + "';</script><p>x</p>" in inline(page, "JS")


def test_inline_refuses_a_page_whose_old_toolkit_block_never_ends():
    with pytest.raises(ValueError, match="no </script>"):
        inline(f"<html><body>{TAG}old\n</body></html>", "JS")


def test_draw_leaves_a_page_it_refuses_exactly_as_it_was(tmp_path):
    page = tmp_path / "page.html"
    original = f"<html><body>{TAG}old\n</body></html>".encode()
    page.write_bytes(original)
    run = subprocess.run([sys.executable, str(DRAW), str(page)], capture_output=True, text=True)
    assert run.returncode != 0 and "no </script>" in run.stderr
    assert page.read_bytes() == original
    assert [p.name for p in tmp_path.iterdir()] == ["page.html"]


def test_inline_leaves_a_toolkit_block_inside_a_template_alone():
    page = f"<html><body><template>{TAG}KEEP</script></template><p>x</p></body></html>"
    assert f"<template>{TAG}KEEP</script></template>" in inline(page, "JS")


def test_inline_refuses_a_script_that_would_end_its_own_element():
    with pytest.raises(ValueError, match="</script"):
        inline("<body></body>", "const s = '</SCRIPT>';")


def test_the_toolkit_cannot_end_its_own_script_element():
    assert "</script" not in TOOLKIT.read_text().lower()


def test_draw_changes_nothing_in_the_page_but_the_toolkit_block(tmp_path):
    page = tmp_path / "page.html"
    page.write_bytes(b"<html>\r\n<body>\r\n<p>x</p>\r\n</body>\r\n</html>\r\n")
    subprocess.run([sys.executable, str(DRAW), str(page)], check=True, capture_output=True)
    written = page.read_bytes().decode()
    assert re.sub(r'<script id="bro-draw">.*?</script>\r\n', "", written, flags=re.S) == "<html>\r\n<body>\r\n<p>x</p>\r\n</body>\r\n</html>\r\n"
    assert "\n" not in written.replace("\r\n", "")  # the block takes the page's line ending too


def test_help_is_the_toolkit_header():
    shown = subprocess.run([sys.executable, str(DRAW), "--help"], capture_output=True, text=True, check=True).stdout
    assert '<x-arrow from="#a" to="#b">label</x-arrow>' in shown
    assert 'heads="both|none"' in shown and '<g data-fit="12">' in shown
    assert "//" not in shown and "(() =>" not in shown


# ---- the vendored copies the skills carry ----


def test_the_skills_with_a_draw_folder_are_the_skills_that_run_it():
    assert vendor.users(), "no skill runs draw"
    assert sorted(d.parent for d in vendor.SKILLS.glob("*/draw")) == vendor.users()


def test_every_skill_that_runs_draw_carries_the_current_toolkit():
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


# ---- draw.js in a browser ----

# Every page has a #stage that positioned boxes and arrows sit in, and these helpers: `drawn()` resolves after the
# toolkit's next draw (it announces each with a `bro-draw` event); `idle()` resolves once the page has loaded, the
# toolkit has drawn, and two frames have passed with no further draw, so the next draw can only come from a change the
# test makes; `report(data)` hands data back to the test; `at(sel)` is an element's box and `view(id)` what an arrow
# drew, both in #stage coordinates.
PAGE = r"""<!doctype html><html><head><style>
  body { margin: 0; font: 16px sans-serif; background: #fafafa; }
  #stage { position: relative; width: 700px; height: 600px; margin: 40px; }
  .box { position: absolute; width: 100px; height: 60px; border: 1px solid #333; box-sizing: border-box; }
</style><script>
const waiting = [];
document.addEventListener("bro-draw", () => waiting.splice(0).forEach((go) => go()));
const drawn = () => new Promise((go) => waiting.push(go));
const frame = () => new Promise((go) => requestAnimationFrame(go));
const loaded = () => new Promise((go) => (document.readyState === "complete" ? go() : addEventListener("load", go, { once: true })));
const idle = async () => {
  await loaded();
  await drawn();
  for (let drew = true; drew;) {
    drew = false;
    const mark = () => { drew = true; };
    document.addEventListener("bro-draw", mark);
    await frame();
    await frame();
    document.removeEventListener("bro-draw", mark);
  }
};
const report = (data) => console.log("report " + JSON.stringify(data));
const fromStage = (x, y) => { const s = document.getElementById("stage").getBoundingClientRect(); return [x - s.left, y - s.top]; };
const boxOf = (r) => { const [left, top] = fromStage(r.left, r.top), [right, bottom] = fromStage(r.right, r.bottom); return { left, top, right, bottom }; };
const at = (sel) => boxOf(document.querySelector(sel).getBoundingClientRect());
const view = (id) => {
  const el = document.getElementById(id), root = el.shadowRoot;
  const [line, heads] = root.querySelectorAll("path");
  const toStage = (x, y) => { const p = new DOMPoint(x, y).matrixTransform(line.getScreenCTM()); return fromStage(p.x, p.y); };
  const d = line.getAttribute("d") ?? "", n = d ? line.getTotalLength() : 0;
  const along = (f) => { const p = line.getPointAtLength(n * f); return toStage(p.x, p.y); };
  const label = root.querySelector(".label"), error = root.querySelector(".error");
  return {
    broken: el.classList.contains("x-arrow-broken"), error: error.hidden ? null : error.textContent, d,
    tips: [...(heads.getAttribute("d") ?? "").matchAll(/M([-\d.e]+),([-\d.e]+)/g)].map((t) => toStage(+t[1], +t[2])),
    line: d ? Array.from({ length: 41 }, (_, i) => along(i / 40)) : [],
    label: label.hidden ? null : boxOf(label.getBoundingClientRect()), text: el.textContent.trim(),
    crossing: el.dataset.crossing ?? null, covers: el.dataset.labelCovers ?? null,
  };
};
</script></head><body><div id="stage">BODY</div><script>SCRIPT</script></body></html>"""


def box(name, left, top, width=100, height=60, style="", kind="box"):
    return f'<div class="{kind}" id="{name}" style="left: {left}px; top: {top}px; width: {width}px; height: {height}px; {style}"></div>'


def settled(data):
    """A page script that reports `data` once the toolkit has drawn the page."""
    return f"drawn().then(() => report({data}));"


def changed(change, data, before="null"):
    """A page script that waits until the toolkit is idle, notes `before`, makes `change`, and reports `before` and
    `data` after the draw that the change causes."""
    return f"idle().then(async () => {{ const before = {before}; {change}; await drawn(); report({{ before, after: {data} }}); }});"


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
        self._buffer, self._ids = b"", itertools.count(1)

    def send(self, method, params=None, session=None):
        request = next(self._ids)
        message = {"id": request, "method": method, "params": params or {}, **({"sessionId": session} if session else {})}
        os.write(self._to_chrome, json.dumps(message).encode() + b"\0")
        return request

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

    def call(self, method, params=None, session=None, deadline=None):
        request = self.send(method, params, session)
        found = next((m for m in self.messages(deadline or time.monotonic() + 10) if m.get("id") == request), None)
        assert found and "error" not in found, f"Chrome did not answer {method}: {found}"
        return found["result"]

    def load(self, page: Path):
        """Opens the page in a tab of its own and returns what it logs as `report <json>`. An uncaught error on the page
        fails at once with its message; no report within 20 seconds fails with everything the page logged."""
        target = self.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = self.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        self.call("Runtime.enable", session=session)
        self.send("Page.navigate", {"url": page.as_uri()}, session)
        logged = []
        for message in self.messages(time.monotonic() + 20):
            if message.get("sessionId") != session:
                continue
            params = message.get("params", {})
            assert message.get("method") != "Runtime.exceptionThrown", f"the page threw: {params['exceptionDetails']}"
            if message.get("method") == "Runtime.consoleAPICalled":
                text = " ".join(str(arg.get("value", arg.get("description", ""))) for arg in params["args"])
                if text.startswith("report "):
                    self.call("Target.closeTarget", {"targetId": target})
                    return json.loads(text[len("report "):])
                logged.append(f"{params['type']}: {text}")
        pytest.fail(f"{page.name} never reported within 20s. It logged:\n" + "\n".join(logged))

    def close(self):
        self._chrome.kill()
        self._chrome.wait()
        os.close(self._to_chrome)
        os.close(self._from_chrome)


@pytest.fixture(scope="module")
def show(tmp_path_factory):
    """Renders a page of its own for one test - the test's body inside #stage, and its script - with the toolkit inlined,
    and returns what the page reports."""
    if CHROME is None:
        pytest.fail("no Chrome or Chromium found; the browser checks need one")
    folder = tmp_path_factory.mktemp("draw")
    chrome = _DevTools(folder / "profile")
    numbers = itertools.count()

    def render(body, script):
        page = folder / f"page{next(numbers)}.html"
        page.write_text(inline(PAGE.replace("BODY", body).replace("SCRIPT", script), TOOLKIT.read_text()))
        return chrome.load(page)

    yield render
    chrome.close()


A_AND_B = box("a", 20, 200) + box("b", 420, 200)  # centres (70, 230) and (470, 230), 300px apart edge to edge


def _distance(p, q):
    return ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5


def _inside(point, b):
    x, y = point
    return b["left"] < x < b["right"] and b["top"] < y < b["bottom"]


def test_a_straight_arrow_runs_edge_to_edge_with_its_label_beside_the_line(show):
    r = show(A_AND_B + '<x-arrow id="x" from="#a" to="#b">goes to</x-arrow>', settled('{ a: at("#a"), b: at("#b"), x: view("x") }'))
    x = r["x"]
    assert x["line"][0] == pytest.approx([r["a"]["right"] + 6, 230], abs=0.5)
    assert x["tips"] == [pytest.approx([r["b"]["left"] - 6, 230], abs=0.5)]
    assert x["label"]["bottom"] < 230 - 1
    assert x["label"]["left"] < 270 < x["label"]["right"]  # centred on the midpoint between the two boxes
    assert x["crossing"] == "0" and x["covers"] == "0"


def test_page_css_aimed_at_svg_does_not_reach_the_arrow(show):
    page_rule = "<style>#stage svg { width: 64px; height: 64px; }</style>"
    r = show(page_rule + A_AND_B + '<x-arrow id="x" from="#a" to="#b"></x-arrow>', settled('{ a: at("#a"), b: at("#b"), x: view("x") }'))
    assert r["x"]["line"][0] == pytest.approx([r["a"]["right"] + 6, 230], abs=0.5)
    assert r["x"]["tips"] == [pytest.approx([r["b"]["left"] - 6, 230], abs=0.5)]


def test_an_arrow_meets_a_circle_at_its_rim(show):
    body = box("a", 20, 200) + box("c", 250, 20, 60, 60, "border-radius: 50%") + '<x-arrow id="x" from="#a" to="#c"></x-arrow>'
    r = show(body, settled('{ c: at("#c"), x: view("x") }'))
    c = r["c"]
    assert _distance(r["x"]["tips"][0], [(c["left"] + c["right"]) / 2, (c["top"] + c["bottom"]) / 2]) == pytest.approx(30 + 6, abs=0.5)


def test_an_arrow_meets_a_rounded_corner_on_its_arc(show):
    # s sits exactly down-left of r's centre, so the arrow arrives through r's bottom-left corner
    body = box("r", 420, 100, 100, 100, "border-radius: 30px") + box("s", 300, 280, 40, 40) + '<x-arrow id="x" from="#s" to="#r"></x-arrow>'
    r = show(body, settled('{ r: at("#r"), x: view("x") }'))
    arc = [r["r"]["left"] + 30, r["r"]["bottom"] - 30]  # the centre of the bottom-left corner's 30px arc
    assert _distance(r["x"]["tips"][0], arc) == pytest.approx(30 + 6, abs=0.5)


def test_bend_curves_to_the_left_of_travel_with_heads_at_both_ends(show):
    r = show(A_AND_B + '<x-arrow id="x" from="#a" to="#b" bend="60" heads="both"></x-arrow>', settled('view("x")'))
    (ex, ey), (sx, sy) = r["tips"]  # end tip first, then start tip
    assert ex > sx and ey == pytest.approx(sy)  # a left-to-right chord
    assert sy - r["line"][20][1] == pytest.approx(60, abs=1.5)  # the middle bulges 60px above the line between the tips


def test_heads_none_draws_no_arrowhead(show):
    r = show(A_AND_B + '<x-arrow id="x" from="#a" to="#b" heads="none"></x-arrow>', settled('view("x")'))
    assert r["d"] and r["tips"] == []


@pytest.mark.parametrize(
    ("attributes", "reason"),
    [
        ('from="#a" to="#a"', "from and to overlap"),
        ('from="#a" to="#ghost"', 'to="#ghost" is not rendered'),
        ('from="#a" to="#b" heads="up"', 'heads="up" must be end, both or none'),
        ('from="#a" to="#b" bend=""', 'bend="" must be a number'),
        ('from="#a" to="#b" bend="Infinity"', 'bend="Infinity" must be a number'),
        ('from="#a"', 'to="..." is missing'),
        ('from="#nope" to="#b"', 'from="#nope" matches nothing'),
        ('from=".twin" to="#b"', 'from=".twin" matches 2 elements'),
        ('from="##" to="#b"', 'from="##" is not a CSS selector'),
        ('from="#n1" to="#n2"', "too short for its arrowheads"),
        ('from="#n1" to="#n2" heads="none"', "too short for its arrowheads"),
    ],
)
def test_an_arrow_that_cannot_be_drawn_says_why_and_draws_nothing(show, attributes, reason):
    body = (A_AND_B + box("ghost", 20, 20, style="display: none") + box("t1", 200, 20, 40, 40, kind="box twin")
            + box("t2", 300, 20, 40, 40, kind="box twin") + box("n1", 20, 400) + box("n2", 124, 400)  # n1 and n2 4px apart
            + f'<x-arrow id="x" {attributes}>the label</x-arrow>')
    r = show(body, settled('view("x")'))
    assert r["broken"] and reason in r["error"] and '"the label"' in r["error"]
    assert r["d"] == "" and r["label"] is None


def test_an_arrow_whose_target_appears_later_is_drawn_with_its_label(show):
    body = box("a", 20, 200) + '<x-arrow id="x" from="#a" to="#late">kept label</x-arrow>'
    r = show(body, changed(f"document.getElementById('stage').insertAdjacentHTML('beforeend', '{box('late', 420, 200)}')", "view('x')", "view('x')"))
    assert r["before"]["broken"] and 'to="#late" matches nothing' in r["before"]["error"]
    after = r["after"]
    assert not after["broken"] and after["error"] is None and after["d"]
    assert after["label"] is not None and after["text"] == "kept label"


def test_an_arrow_redraws_when_its_label_changes(show):
    r = show(A_AND_B + '<x-arrow id="x" from="#a" to="#b">old</x-arrow>',
             changed("document.getElementById('x').textContent = 'a new label'", 'view("x")'))["after"]
    assert r["d"] and r["label"] is not None and r["text"] == "a new label"


def test_an_arrow_follows_a_change_to_its_to_attribute(show):
    r = show(A_AND_B + box("m", 220, 400) + '<x-arrow id="x" from="#a" to="#b"></x-arrow>',
             changed("document.getElementById('x').setAttribute('to', '#m')", '{ m: at("#m"), x: view("x") }'))["after"]
    tip, m = r["x"]["tips"][0], r["m"]
    assert m["left"] - 7 <= tip[0] <= m["right"] + 7 and m["top"] - 7 <= tip[1] <= m["top"]


def test_an_arrow_follows_its_target_when_the_target_moves(show):
    r = show(box("m1", 20, 400) + box("m2", 300, 400) + '<x-arrow id="x" from="#m1" to="#m2"></x-arrow>',
             changed("document.getElementById('m2').style.left = '500px'", '{ m2: at("#m2"), x: view("x") }'))["after"]
    assert r["m2"]["left"] == pytest.approx(500)
    assert r["x"]["tips"][0][0] == pytest.approx(500 - 6, abs=0.5)


def test_an_arrow_a_page_script_adds_later_is_drawn(show):
    r = show(A_AND_B, changed("document.getElementById('stage').insertAdjacentHTML('beforeend', '<x-arrow id=\"x\" from=\"#a\" to=\"#b\"></x-arrow>')", 'view("x")'))["after"]
    assert r["d"] and len(r["tips"]) == 1


def test_an_arrow_in_a_hidden_panel_draws_nothing_until_the_panel_shows(show):
    body = A_AND_B + '<div id="panel" style="display: none"><x-arrow id="x" from="#a" to="#b">l</x-arrow></div>'
    r = show(body, changed("document.getElementById('panel').style.display = 'block'", "view('x')", "view('x')"))
    assert not r["before"]["broken"] and r["before"]["error"] is None and r["before"]["d"] == ""
    assert r["after"]["d"] and not r["after"]["broken"]


def test_an_arrow_inside_a_scaled_element_still_meets_its_ends(show):
    body = ('<div style="position: absolute; left: 0; top: 100px; width: 600px; height: 120px; transform: scale(0.5); transform-origin: 0 0">'
            + box("sa", 0, 0) + box("sb", 400, 0) + '<x-arrow id="x" from="#sa" to="#sb"></x-arrow></div>')
    r = show(body, settled('{ sa: at("#sa"), sb: at("#sb"), x: view("x") }'))
    sa, sb = r["sa"], r["sb"]
    assert r["x"]["line"][0] == pytest.approx([sa["right"] + 6 * 0.5, (sa["top"] + sa["bottom"]) / 2], abs=0.5)
    assert r["x"]["tips"][0][0] == pytest.approx(sb["left"] - 6 * 0.5, abs=0.5)


def test_an_arrow_inside_a_rotated_element_still_meets_its_ends(show):
    # turned a quarter clockwise about its top-left corner: ta's right side faces down towards tb
    body = ('<div style="position: absolute; left: 300px; top: 50px; width: 600px; height: 60px; transform: rotate(90deg); transform-origin: 0 0">'
            + box("ta", 0, 0) + box("tb", 400, 0) + '<x-arrow id="x" from="#ta" to="#tb"></x-arrow></div>')
    r = show(body, settled('{ ta: at("#ta"), tb: at("#tb"), x: view("x") }'))
    ta, tb = r["ta"], r["tb"]
    centre_x = (ta["left"] + ta["right"]) / 2
    assert r["x"]["line"][0] == pytest.approx([centre_x, ta["bottom"] + 6], abs=0.5)
    assert r["x"]["tips"][0] == pytest.approx([centre_x, tb["top"] - 6], abs=0.5)


def test_an_empty_element_with_nothing_drawn_is_not_in_the_way(show):
    spacer = '<div style="position: absolute; left: 240px; top: 200px; width: 60px; height: 60px"></div>'
    r = show(A_AND_B + spacer + '<x-arrow id="x" from="#a" to="#b"></x-arrow>', settled('view("x")'))
    assert r["line"][20][1] == pytest.approx(230, abs=0.5) and r["crossing"] == "0"


def test_a_draw_settles_when_a_bro_draw_listener_writes_to_the_page(show):
    listener = "document.addEventListener('bro-draw', () => { document.getElementById('status').textContent = 'arrows drawn'; });"
    r = show(A_AND_B + '<p id="status"></p><x-arrow id="x" from="#a" to="#b"></x-arrow>', listener + "idle().then(() => report(view('x')));")
    assert r["d"] and not r["broken"]


def test_a_data_fit_group_outside_svg_is_reported_and_the_arrows_still_draw(show):
    stray = '<g id="stray" data-fit><rect></rect>oops</g>'
    r = show(FITS + stray + A_AND_B + '<x-arrow id="x" from="#a" to="#b"></x-arrow>',
             "idle().then(() => report({ x: view('x'), stray: document.querySelector('#stray .x-fit-error')?.textContent ?? null }));")
    assert r["x"]["d"] and not r["x"]["broken"]
    assert "not inside an <svg>" in r["stray"]


def test_a_label_of_only_whitespace_shows_no_label(show):
    r = show(A_AND_B + '<x-arrow id="x" from="#a" to="#b">\n   \n</x-arrow>', settled('view("x")'))
    assert r["d"] and r["label"] is None


def test_a_label_moves_to_the_other_side_when_its_first_spot_is_taken(show):
    blocker = '<div id="blocker" style="position: absolute; left: 240px; top: 112px; width: 60px; height: 20px; background: #ddd"></div>'
    r = show(box("e", 20, 110) + box("f", 420, 110) + blocker + '<x-arrow id="x" from="#e" to="#f">moved below</x-arrow>',
             settled('{ blocker: at("#blocker"), x: view("x") }'))
    label, blocker = r["x"]["label"], r["blocker"]
    assert label["top"] > 140  # below the line at y=140, since the space above is covered
    assert label["top"] >= blocker["bottom"] or label["bottom"] <= blocker["top"]


def test_a_label_on_a_short_horizontal_line_wraps_to_stay_between_its_ends(show):
    r = show(box("h", 20, 320, height=40) + box("i", 200, 320, height=40) + '<x-arrow id="x" from="#h" to="#i">a label much longer than the gap it labels</x-arrow>',
             settled('{ h: at("#h"), i: at("#i"), x: view("x") }'))
    assert r["x"]["label"]["left"] >= r["h"]["right"] and r["x"]["label"]["right"] <= r["i"]["left"]


def test_labels_and_lines_of_crossing_arrows_keep_clear_of_each_other(show):
    body = (box("q1", 230, 20, 60, 30) + box("p1", 20, 100, 80, 40) + box("p2", 440, 100, 80, 40) + box("q2", 230, 200, 60, 30)
            + '<x-arrow id="across" from="#p1" to="#p2">p</x-arrow><x-arrow id="down" from="#q1" to="#q2">q</x-arrow>')
    r = show(body, settled('{ across: view("across"), down: view("down") }'))
    assert not any(_inside(p, r["across"]["label"]) for p in r["down"]["line"])
    assert not any(_inside(p, r["down"]["label"]) for p in r["across"]["line"])


WALL = '<div id="wall" style="position: absolute; left: 250px; top: 85px; width: 40px; height: 70px; background: #ccc"></div>'
J_AND_K = box("j", 20, 100, height=40) + box("k", 420, 100, height=40)


def test_without_a_bend_an_arrow_curves_around_what_stands_in_its_way(show):
    r = show(J_AND_K + WALL + '<x-arrow id="x" from="#j" to="#k"></x-arrow>', settled('{ wall: at("#wall"), x: view("x") }'))
    assert not any(_inside(p, r["wall"]) for p in r["x"]["line"])
    assert r["x"]["crossing"] == "0"


def test_a_given_bend_that_would_cross_an_element_curves_further_instead(show):
    r = show(J_AND_K + WALL + '<x-arrow id="x" from="#j" to="#k" bend="5"></x-arrow>', settled('{ wall: at("#wall"), x: view("x") }'))
    assert not any(_inside(p, r["wall"]) for p in r["x"]["line"])


def test_an_arrow_with_no_clear_route_reports_what_it_crosses(show):
    tall = '<div style="position: absolute; left: 320px; top: 20px; width: 30px; height: 560px; background: #ccc"></div>'
    r = show(box("x1", 20, 250, 60, 40) + box("y1", 600, 250, 60, 40) + tall + '<x-arrow id="x" from="#x1" to="#y1"></x-arrow>', settled('view("x")'))
    assert r["d"] and r["crossing"] == "1"


FITS = r"""<svg width="600" height="500" style="position: absolute; left: 0; top: 0">
  <g id="plain" data-fit="8"><rect fill="none" stroke="black"/><text x="40" y="60">a longer label than any fixed box</text></g>
  <g id="moved" data-fit="0"><rect fill="none"/><g transform="translate(200, 0)"><circle cx="20" cy="150" r="10"/></g></g>
  <g id="spare" data-fit="0"><rect fill="none"/><circle cx="300" cy="200" r="20"/><g></g></g>
  <g id="outer" data-fit="5"><rect fill="none"/><g id="inner" data-fit="5"><rect fill="none"/><circle cx="100" cy="300" r="10"/></g></g>
  <g id="bad" data-fit="12px"><rect fill="none"/><text x="10" y="400">t</text></g>
</svg>"""
FIT_REPORT = """(() => {
  const rect = (id) => ["x", "y", "width", "height"].map((a) => document.querySelector(`#${id} > rect`).getAttribute(a));
  const text = document.querySelector("#plain text").getBBox();
  return { text: [text.x, text.y, text.width, text.height], plain: rect("plain"), moved: rect("moved"), spare: rect("spare"),
    outer: rect("outer"), inner: rect("inner"), bad: rect("bad"), error: document.querySelector("#bad .x-fit-error")?.textContent ?? null };
})()"""


@pytest.fixture(scope="module")
def fits(show):
    return show(FITS, settled(FIT_REPORT))


def _numbers(rect):
    return [float(v) for v in rect]


def test_a_fitted_rect_wraps_its_contents_with_the_padding(fits):
    tx, ty, tw, th = fits["text"]
    assert _numbers(fits["plain"]) == pytest.approx([tx - 8, ty - 8, tw + 16, th + 16], abs=0.5)


def test_a_fitted_rect_wraps_a_child_where_its_transform_puts_it(fits):
    assert _numbers(fits["moved"]) == pytest.approx([210, 140, 20, 20], abs=0.5)


def test_a_child_with_nothing_in_it_does_not_stretch_the_fitted_rect(fits):
    assert _numbers(fits["spare"]) == pytest.approx([280, 180, 40, 40], abs=0.5)


def test_an_outer_fitted_rect_wraps_an_inner_one_after_it_is_fitted(fits):
    assert _numbers(fits["inner"]) == pytest.approx([85, 285, 30, 30], abs=0.5)
    assert _numbers(fits["outer"]) == pytest.approx([80, 280, 40, 40], abs=0.5)


def test_a_group_that_cannot_be_fitted_says_why_on_the_page(fits):
    assert fits["bad"] == [None, None, None, None]
    assert 'data-fit="12px" must be a number of pixels' in fits["error"]
