// bro draw: arrows that attach to the elements they connect, and SVG boxes that fit their contents.
//
//   <x-arrow from="#a" to="#b">label</x-arrow>
//     Draws an arrow from the edge of #a to the edge of #b, wherever the two sit on the page.
//     bend="40"          prefer a curve 40px to the left of the direction of travel (negative: to the right)
//                        The arrow takes the curve nearest its bend (default: straight) that crosses no other
//                        element, or the one that crosses fewest.
//     heads="both|none"  arrowheads at both ends, or none (default: at the end only)
//     The line takes `color`, `stroke-width` and `stroke-dasharray` from CSS; the label is any HTML.
//
//   <g data-fit="12"> <rect/> ...contents... </g>
//     Sizes the group's rect to wrap the rest of the group, with the given padding (default 10).
(() => {
  const SVG = "http://www.w3.org/2000/svg";
  const GAP = 6; // space between an arrow's end and the element it touches

  const style = document.createElement("style");
  style.textContent = `
:where(x-arrow) { stroke-width: 1.75px; font-size: 0.8em; line-height: 1.25; }
x-arrow { position: absolute; left: 0; top: 0; width: 0; height: 0; overflow: visible; pointer-events: none; display: block; }
x-arrow > svg { position: absolute; left: 0; top: 0; overflow: visible; }
x-arrow > .x-arrow-label { position: absolute; width: max-content; max-width: 16em; text-align: center;
  padding: 1px 5px; border-radius: 4px; transform: translate(-50%, -50%); overflow-wrap: anywhere; box-sizing: border-box; }
x-arrow > .x-arrow-label:empty { display: none; }
x-arrow.x-arrow-broken > .x-arrow-label { transform: none; color: #b00020; background: #ffe9ec; font: 12px/1.4 ui-monospace, monospace; }
`;
  document.head.append(style);

  // The nearest opaque background behind an element, so a label can sit on the line without the line showing through.
  function backdrop(el) {
    for (let node = el; node instanceof Element; node = node.parentElement) {
      const color = getComputedStyle(node).backgroundColor;
      if (color && !/rgba\(.*,\s*0\)$|transparent/.test(color)) return color;
    }
    return "white";
  }

  function setup(arrow) {
    const label = document.createElement("span");
    label.className = "x-arrow-label";
    label.append(...arrow.childNodes);
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("width", "1");
    svg.setAttribute("height", "1");
    const line = document.createElementNS(SVG, "path");
    line.setAttribute("fill", "none");
    line.setAttribute("stroke", "currentColor");
    const heads = document.createElementNS(SVG, "path");
    heads.setAttribute("fill", "currentColor");
    heads.setAttribute("stroke", "none");
    svg.append(line, heads);
    arrow.append(svg, label);
    label.style.background = backdrop(arrow.parentElement);
    return { arrow, label, line, heads };
  }

  // A target's box in the arrow's coordinates. The arrow sits at its containing block's origin,
  // so its own position is the origin every other point is measured from.
  function shapeOf(el, origin) {
    const r = el.getBoundingClientRect();
    const radius = getComputedStyle(el).borderTopLeftRadius || "0px";
    const round =
      el instanceof SVGCircleElement || el instanceof SVGEllipseElement ||
      (radius.endsWith("%") ? parseFloat(radius) >= 50 : Math.abs(r.width - r.height) < 2 && parseFloat(radius) >= r.width / 2 - 1);
    return { cx: r.left + r.width / 2 - origin.left, cy: r.top + r.height / 2 - origin.top, hw: r.width / 2, hh: r.height / 2, round };
  }

  // Where a ray from the shape's centre, heading along (dx, dy), leaves the shape - then GAP further out.
  function edge(s, dx, dy) {
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len, uy = dy / len;
    const t = s.round
      ? 1 / Math.hypot(ux / s.hw, uy / s.hh)
      : Math.min(ux ? s.hw / Math.abs(ux) : Infinity, uy ? s.hh / Math.abs(uy) : Infinity);
    return { x: s.cx + ux * (t + GAP), y: s.cy + uy * (t + GAP) };
  }

  // A filled arrowhead with its tip at `tip`, pointing along (ux, uy).
  function head(tip, ux, uy, size) {
    const bx = tip.x - ux * size, by = tip.y - uy * size, w = size * 0.42;
    return `M${tip.x},${tip.y} L${bx - uy * w},${by + ux * w} L${bx + uy * w},${by - ux * w} Z`;
  }

  // The part of the quadratic curve p0-c-p2 between parameters t0 and t1, as a quadratic of its own (blossoming),
  // so a trimmed line still lies exactly on the curve the arrow describes.
  function segment(p0, c, p2, t0, t1) {
    const at = (t) => ({
      x: (1 - t) ** 2 * p0.x + 2 * (1 - t) * t * c.x + t ** 2 * p2.x,
      y: (1 - t) ** 2 * p0.y + 2 * (1 - t) * t * c.y + t ** 2 * p2.y,
    });
    const k0 = (1 - t0) * (1 - t1), k1 = (1 - t0) * t1 + t0 * (1 - t1), k2 = t0 * t1;
    const s = at(t0), e = at(t1);
    return `M${s.x},${s.y} Q${k0 * p0.x + k1 * c.x + k2 * p2.x},${k0 * p0.y + k1 * c.y + k2 * p2.y} ${e.x},${e.y}`;
  }

  function unit(dx, dy) {
    const len = Math.hypot(dx, dy) || 1;
    return [dx / len, dy / len];
  }

  function broken(a, message) {
    a.arrow.classList.add("x-arrow-broken");
    a.label.textContent = `x-arrow: ${message}`;
    a.line.setAttribute("d", "");
    a.heads.setAttribute("d", "");
    console.error(`x-arrow: ${message}`, a.arrow);
  }

  function target(a, name) {
    const selector = a.arrow.getAttribute(name);
    try {
      return document.querySelector(selector) ?? `nothing matches ${name}="${selector}"`;
    } catch {
      return `${name}="${selector}" is not a CSS selector`;
    }
  }

  // The curve between two shapes for a bend: its ends on the shapes' edges and its control point.
  function curve(sa, sb, bend) {
    // The left normal of the centre line: up for a left-to-right arrow. A positive bend bulges this way.
    const [ux, uy] = unit(sb.cx - sa.cx, sb.cy - sa.cy);
    const nx = uy, ny = -ux;
    // A quadratic curve's apex sits halfway to its control point, so the control point is 2 * bend out.
    const guide = { x: (sa.cx + sb.cx) / 2 + nx * 2 * bend, y: (sa.cy + sb.cy) / 2 + ny * 2 * bend };
    const start = edge(sa, guide.x - sa.cx, guide.y - sa.cy);
    const end = edge(sb, guide.x - sb.cx, guide.y - sb.cy);
    return { start, end, ctrl: { x: (start.x + end.x) / 2 + nx * 2 * bend, y: (start.y + end.y) / 2 + ny * 2 * bend } };
  }

  // How many of the blocking elements the curve passes through, sampled along its length.
  function crossings({ start, end, ctrl }, origin, blocking) {
    const hit = new Set();
    for (let i = 1; i < 32; i++) {
      const t = i / 32;
      const x = origin.left + (1 - t) ** 2 * start.x + 2 * (1 - t) * t * ctrl.x + t ** 2 * end.x;
      const y = origin.top + (1 - t) ** 2 * start.y + 2 * (1 - t) * t * ctrl.y + t ** 2 * end.y;
      for (const o of blocking) {
        if (x > o.rect.left + 2 && x < o.rect.right - 2 && y > o.rect.top + 2 && y < o.rect.bottom - 2) hit.add(o.el);
      }
    }
    return hit.size;
  }

  function place(a) {
    const from = target(a, "from"), to = target(a, "to");
    for (const end of [from, to]) if (typeof end === "string") return broken(a, end);
    const heads = a.arrow.getAttribute("heads") ?? "end";
    if (!["end", "both", "none"].includes(heads)) return broken(a, `heads="${heads}" must be end, both or none`);
    const given = a.arrow.getAttribute("bend");
    if (given !== null && Number.isNaN(Number(given))) return broken(a, `bend="${given}" is not a number`);

    const origin = a.arrow.getBoundingClientRect();
    const sa = shapeOf(from, origin), sb = shapeOf(to, origin);
    // What the line must not cross: other elements and labels, but not the two ends, what they hold, or what holds them.
    const blocking = obstacles.filter((o) => o.owner !== a.arrow && !o.el.contains(from) && !o.el.contains(to) &&
      !o.el.contains(a.arrow) && !from.contains(o.el) && !to.contains(o.el));
    // The candidates run from the preferred bend to wider curves on alternating sides; the arrow takes the first that
    // crosses nothing, or the one crossing least.
    const preferred = Number(given ?? 0);
    const bends = [0, 30, -30, 60, -60, 100, -100, 150, -150].map((offset) => preferred + offset);
    const routes = bends.map((bend) => ({ bend, ...curve(sa, sb, bend) }))
      .map((route) => ({ ...route, crossings: crossings(route, origin, blocking) }));
    const { bend, start, end, ctrl } = routes.find((r) => r.crossings === 0) ??
      routes.reduce((best, r) => (r.crossings < best.crossings ? r : best));

    const size = 5 + 2.5 * parseFloat(getComputedStyle(a.arrow).strokeWidth || "1.75");
    // The line stops under each arrowhead's base; the trim is a share of the curve's length (chord-and-polygon estimate).
    const length = (Math.hypot(end.x - start.x, end.y - start.y) + Math.hypot(ctrl.x - start.x, ctrl.y - start.y) + Math.hypot(end.x - ctrl.x, end.y - ctrl.y)) / 2;
    const trim = Math.min(0.45, (size * 0.8) / length);
    const endHead = heads === "none" ? "" : head(end, ...unit(end.x - ctrl.x, end.y - ctrl.y), size);
    const startHead = heads === "both" ? head(start, ...unit(start.x - ctrl.x, start.y - ctrl.y), size) : "";
    a.line.setAttribute("d", segment(start, ctrl, end, startHead ? trim : 0, endHead ? 1 - trim : 1));
    a.heads.setAttribute("d", `${endHead} ${startHead}`.trim());

    // The label sits beside the curve, clear of the line by its own half-size. It tries the middle first, on the outer
    // side of the bend and then the inner, then points further along; it takes the first spot that covers no other
    // element or label, or the spot that covers least.
    const [cx, cy] = unit(end.x - start.x, end.y - start.y);
    // A label along a mostly horizontal line wraps to the line's length, so it stays between the two ends.
    const chord = Math.hypot(end.x - start.x, end.y - start.y);
    // It never wraps narrower than its longest word, so words stay whole, unless that word is longer than 8em (a URL, say).
    a.label.style.maxWidth = "";
    a.label.style.overflowWrap = "normal";
    a.label.style.width = "min-content";
    const word = Math.min(a.label.offsetWidth, 8 * parseFloat(getComputedStyle(a.label).fontSize));
    a.label.style.overflowWrap = a.label.style.width = "";
    a.label.style.maxWidth = Math.abs(cx) > 0.7 ? `${Math.max(chord - 8, word)}px` : "";
    const w = a.label.offsetWidth, h = a.label.offsetHeight;
    const outer = bend < 0 ? -1 : 1;
    const spots = [0.5, 0.35, 0.65, 0.25, 0.75].flatMap((t) => [outer, -outer].map((side) => {
      const px = (1 - t) ** 2 * start.x + 2 * (1 - t) * t * ctrl.x + t ** 2 * end.x;
      const py = (1 - t) ** 2 * start.y + 2 * (1 - t) * t * ctrl.y + t ** 2 * end.y;
      const [tx, ty] = unit((1 - t) * (ctrl.x - start.x) + t * (end.x - ctrl.x), (1 - t) * (ctrl.y - start.y) + t * (end.y - ctrl.y));
      const lx = ty * side, ly = -tx * side;
      const clear = Math.abs(lx) * w / 2 + Math.abs(ly) * h / 2 + 3;
      return { x: px + lx * clear, y: py + ly * clear };
    }));
    const covered = (spot) => {
      const box = { left: origin.left + spot.x - w / 2, top: origin.top + spot.y - h / 2, right: origin.left + spot.x + w / 2, bottom: origin.top + spot.y + h / 2 };
      return obstacles
        .filter((o) => o.owner !== a.arrow && !o.el.contains(from) && !o.el.contains(to) && !o.el.contains(a.arrow))
        .reduce((area, o) => area + overlap(o.rect, box), 0);
    };
    const scored = spots.map((spot) => ({ spot, area: covered(spot) }));
    const { spot } = scored.find((s) => s.area === 0) ?? scored.reduce((best, s) => (s.area < best.area ? s : best));
    a.label.style.left = `${spot.x}px`;
    a.label.style.top = `${spot.y}px`;
    obstacles.push({ el: a.label, owner: a.arrow, rect: a.label.getBoundingClientRect() });
  }

  // The area two boxes share.
  function overlap(r, s) {
    return Math.max(0, Math.min(r.right, s.right) - Math.max(r.left, s.left)) * Math.max(0, Math.min(r.bottom, s.bottom) - Math.max(r.top, s.top));
  }

  // Everything a label could cover: every element with an area, outside the arrows themselves. Placed labels join as they land.
  let obstacles = [];
  function survey() {
    obstacles = [...document.body.querySelectorAll("*")]
      .filter((el) => !el.closest("x-arrow") && !(el instanceof HTMLScriptElement) && !(el instanceof HTMLStyleElement))
      .map((el) => ({ el, owner: null, rect: el.getBoundingClientRect() }))
      .filter((o) => o.rect.width > 0 && o.rect.height > 0);
  }

  function fit(g) {
    const rect = g.querySelector(":scope > rect");
    if (!rect) return console.error("data-fit: the group has no rect child to size", g);
    const pad = g.dataset.fit === "" ? 10 : Number(g.dataset.fit);
    const boxes = [...g.children].filter((c) => c !== rect && c instanceof SVGGraphicsElement).map((c) => c.getBBox());
    if (boxes.length === 0) return console.error("data-fit: the group has nothing besides its rect to wrap", g);
    const x = Math.min(...boxes.map((b) => b.x)), y = Math.min(...boxes.map((b) => b.y));
    const right = Math.max(...boxes.map((b) => b.x + b.width)), bottom = Math.max(...boxes.map((b) => b.y + b.height));
    rect.setAttribute("x", x - pad);
    rect.setAttribute("y", y - pad);
    rect.setAttribute("width", right - x + 2 * pad);
    rect.setAttribute("height", bottom - y + 2 * pad);
  }

  const arrows = [...document.querySelectorAll("x-arrow")].map(setup);
  function draw() {
    document.querySelectorAll("g[data-fit]").forEach(fit);
    survey();
    arrows.forEach(place);
  }
  let frame = 0;
  function redraw() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(draw);
  }
  draw();
  addEventListener("load", redraw);
  addEventListener("resize", redraw);
  document.fonts.ready.then(redraw);
  new ResizeObserver(redraw).observe(document.body);
})();
