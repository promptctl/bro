// bro draw: arrows that attach to the elements they connect, and SVG boxes that fit their contents.
//
//   <x-arrow from="#a" to="#b">label</x-arrow>
//     Draws an arrow from the edge of #a to the edge of #b, wherever the two sit on the page.
//     bend="40"          prefer a curve 40px to the left of the direction of travel (negative: to the right)
//                        The arrow takes the curve nearest its bend (default: straight) that crosses no other
//                        element or label, or the one that crosses fewest.
//     heads="both|none"  arrowheads at both ends, or none (default: at the end only)
//     The line takes `color`, `stroke-width` and `stroke-dasharray` from CSS; the label is any HTML, and it sits
//     beside the line, clear of other elements, labels and arrows where there is room.
//     data-crossing and data-label-covers on each arrow count what its line crosses and what its label covers.
//     An arrow that cannot be drawn says why, in red, where it would be.
//
//   <g data-fit="12"> <rect/> ...contents... </g>
//     Sizes the group's rect to wrap the rest of the group, with the given padding (default 10).
(() => {
  const SVG = "http://www.w3.org/2000/svg";
  const GAP = 6; // space between an arrow's end and the element it touches
  const SAMPLES = 32; // straight pieces a curve is cut into to measure it and test what it crosses
  const BENDS = [0, 30, -30, 60, -60, 100, -100, 150, -150]; // offsets from the preferred bend, in the order tried
  const STEPS = [0.5, 0.35, 0.65, 0.25, 0.75]; // where along its curve a label may sit, in the order tried
  // [LAW:parse-dont-validate] the heads attribute's three values, as which ends carry a head
  const HEADS = new Map([
    ["end", { start: false, end: true }],
    ["both", { start: true, end: true }],
    ["none", { start: false, end: false }],
  ]);

  const style = document.createElement("style");
  style.textContent = `
:where(x-arrow) { stroke-width: 1.75px; font-size: 0.8em; line-height: 1.25; }
x-arrow { position: absolute; left: 0; top: 0; width: 0; height: 0; overflow: visible; pointer-events: none; display: block; }
x-arrow > svg { position: absolute; left: 0; top: 0; overflow: visible; }
x-arrow > .x-arrow-label { position: absolute; width: max-content; max-width: 16em; text-align: center;
  padding: 1px 5px; border-radius: 4px; transform: translate(-50%, -50%); overflow-wrap: anywhere; box-sizing: border-box; }
x-arrow > .x-arrow-label:empty, x-arrow > .x-arrow-error:empty, x-arrow.x-arrow-broken > .x-arrow-label { display: none; }
x-arrow > .x-arrow-error { position: absolute; width: max-content; padding: 1px 5px; color: #b00020; background: #ffe9ec;
  font: 12px/1.4 ui-monospace, monospace; }
.x-fit-error { fill: #b00020; font: 12px ui-monospace, monospace; }
`;
  document.head.append(style);

  // ---- Geometry: pure functions of points and boxes, in one arrow's own coordinates. ----

  function unit(x, y) {
    const length = Math.hypot(x, y);
    return { x: x / length, y: y / length };
  }

  // A point on the quadratic curve, and the direction of travel there.
  function at(c, t) {
    return {
      x: (1 - t) ** 2 * c.start.x + 2 * (1 - t) * t * c.ctrl.x + t ** 2 * c.end.x,
      y: (1 - t) ** 2 * c.start.y + 2 * (1 - t) * t * c.ctrl.y + t ** 2 * c.end.y,
    };
  }
  function tangent(c, t) {
    return unit((1 - t) * (c.ctrl.x - c.start.x) + t * (c.end.x - c.ctrl.x), (1 - t) * (c.ctrl.y - c.start.y) + t * (c.end.y - c.ctrl.y));
  }
  const polyline = (c) => Array.from({ length: SAMPLES + 1 }, (_, i) => at(c, i / SAMPLES));
  const reversed = (c) => ({ start: c.end, ctrl: c.ctrl, end: c.start });

  // Where a ray from the shape's centre leaves it, then GAP further out. The shape is a rounded rectangle whose corners
  // are elliptical arcs of radii rx, ry; a circle or ellipse is the case where the corners meet (rx = hw, ry = hh).
  function edge(s, dx, dy) {
    const u = unit(dx, dy);
    const flat = Math.min(u.x ? s.hw / Math.abs(u.x) : Infinity, u.y ? s.hh / Math.abs(u.y) : Infinity);
    const kx = Math.sign(u.x) * (s.hw - s.rx), ky = Math.sign(u.y) * (s.hh - s.ry); // the centre of the corner arc it meets
    const onCorner = s.rx > 0 && s.ry > 0 && Math.abs(u.x * flat) > s.hw - s.rx && Math.abs(u.y * flat) > s.hh - s.ry;
    // On a corner, the far root of |(t·u - k) / r| = 1.
    const a = (u.x / s.rx) ** 2 + (u.y / s.ry) ** 2;
    const b = -2 * ((u.x * kx) / s.rx ** 2 + (u.y * ky) / s.ry ** 2);
    const c = (kx / s.rx) ** 2 + (ky / s.ry) ** 2 - 1;
    const t = onCorner ? (-b + Math.sqrt(b * b - 4 * a * c)) / (2 * a) : flat;
    return { x: s.cx + u.x * (t + GAP), y: s.cy + u.y * (t + GAP) };
  }

  // The curve between two shapes for a bend: its ends on the shapes' edges and its control point.
  function curve(sa, sb, bend) {
    // The left normal of the centre line: up for a left-to-right arrow. A positive bend bulges this way.
    const u = unit(sb.cx - sa.cx, sb.cy - sa.cy);
    const nx = u.y, ny = -u.x;
    // A quadratic curve's apex sits halfway to its control point, so the control point is 2 * bend out.
    const guide = { x: (sa.cx + sb.cx) / 2 + nx * 2 * bend, y: (sa.cy + sb.cy) / 2 + ny * 2 * bend };
    const start = edge(sa, guide.x - sa.cx, guide.y - sa.cy);
    const end = edge(sb, guide.x - sb.cx, guide.y - sb.cy);
    return { bend, start, end, ctrl: { x: (start.x + end.x) / 2 + nx * 2 * bend, y: (start.y + end.y) / 2 + ny * 2 * bend } };
  }

  // The part of the curve between parameters t0 and t1, as a quadratic of its own (blossoming), so a trimmed line still
  // lies exactly on the curve the arrow describes.
  function segment(c, t0, t1) {
    const k0 = (1 - t0) * (1 - t1), k1 = (1 - t0) * t1 + t0 * (1 - t1), k2 = t0 * t1;
    const s = at(c, t0), e = at(c, t1);
    return `M${s.x},${s.y} Q${k0 * c.start.x + k1 * c.ctrl.x + k2 * c.end.x},${k0 * c.start.y + k1 * c.ctrl.y + k2 * c.end.y} ${e.x},${e.y}`;
  }

  // The parameter at which the curve has run `distance` from its start.
  function paramAt(c, distance) {
    const line = polyline(c);
    let run = 0;
    for (let i = 1; i < line.length; i++) {
      const piece = Math.hypot(line[i].x - line[i - 1].x, line[i].y - line[i - 1].y);
      if (run + piece >= distance) return (i - 1 + (distance - run) / piece) / SAMPLES;
      run += piece;
    }
    return 1;
  }

  // A filled arrowhead with its tip at `tip`, pointing along `u`.
  function head(tip, u, size) {
    const bx = tip.x - u.x * size, by = tip.y - u.y * size, w = size * 0.42;
    return `M${tip.x},${tip.y} L${bx - u.y * w},${by + u.x * w} L${bx + u.y * w},${by - u.x * w} Z`;
  }

  // The area two boxes share.
  function overlap(r, s) {
    return Math.max(0, Math.min(r.right, s.right) - Math.max(r.left, s.left)) * Math.max(0, Math.min(r.bottom, s.bottom) - Math.max(r.top, s.top));
  }

  // The box shrunk by n on every side, down to its centre line at most, so grazing an edge is not crossing it.
  function inset(b, n) {
    const cx = (b.left + b.right) / 2, cy = (b.top + b.bottom) / 2;
    return { left: Math.min(b.left + n, cx), right: Math.max(b.right - n, cx), top: Math.min(b.top + n, cy), bottom: Math.max(b.bottom - n, cy) };
  }

  // Whether the segment p-q passes through the box (Liang-Barsky clipping).
  function hits(p, q, b) {
    let t0 = 0, t1 = 1;
    for (const [from, d, lo, hi] of [[p.x, q.x - p.x, b.left, b.right], [p.y, q.y - p.y, b.top, b.bottom]]) {
      if (d === 0 && (from < lo || from > hi)) return false;
      const a = d === 0 ? -Infinity : (lo - from) / d, z = d === 0 ? Infinity : (hi - from) / d;
      t0 = Math.max(t0, Math.min(a, z));
      t1 = Math.min(t1, Math.max(a, z));
    }
    return t0 <= t1;
  }
  const crosses = (line, box) => line.some((p, i) => i > 0 && hits(line[i - 1], p, box));

  // The route nearest the preferred bend that crosses fewest of the boxes: the first that crosses none, when one does.
  function route(sa, sb, bend, blocking) {
    return BENDS.map((offset) => curve(sa, sb, bend + offset))
      .map((c) => ({ ...c, line: polyline(c), crossing: 0 }))
      .map((r) => ({ ...r, crossing: blocking.filter((b) => crosses(r.line, inset(b, 2))).length }))
      .reduce((best, r) => (r.crossing < best.crossing ? r : best));
  }

  // Where the label's centre goes: beside the curve, clear of it by the label's own half-size. It tries the middle first,
  // on the outer side of the bend and then the inner, then points further along; it takes the spot that covers the
  // fewest boxes and lines, and of those the least area.
  function labelSpot(r, w, h, boxes, lines) {
    const outer = r.bend < 0 ? -1 : 1;
    return STEPS.flatMap((t) => [outer, -outer].map((side) => {
      const p = at(r, t), d = tangent(r, t);
      const lx = d.y * side, ly = -d.x * side;
      const clear = (Math.abs(lx) * w) / 2 + (Math.abs(ly) * h) / 2 + 3;
      const spot = { x: p.x + lx * clear, y: p.y + ly * clear };
      const box = { left: spot.x - w / 2, top: spot.y - h / 2, right: spot.x + w / 2, bottom: spot.y + h / 2 };
      const covered = boxes.map((b) => overlap(b, box)).filter((area) => area > 0);
      const covers = covered.length + lines.filter((line) => crosses(line, box)).length;
      return { spot, covers, area: covered.reduce((sum, area) => sum + area, 0) };
    })).reduce((best, s) => (s.covers < best.covers || (s.covers === best.covers && s.area < best.area) ? s : best));
  }

  // ---- Reading the page ----

  // [LAW:parse-dont-validate] an <x-arrow>'s attributes, read into what placing it needs, or every reason it can't be placed.
  function parseArrow(arrow) {
    const ends = ["from", "to"].map((name) => resolve(arrow, name));
    const headsText = arrow.getAttribute("heads") ?? "end";
    const bendText = arrow.getAttribute("bend") ?? "0";
    const bend = bendText.trim() === "" ? NaN : Number(bendText);
    const problems = [
      ...ends.flatMap((end) => end.problem ?? []),
      ...(HEADS.has(headsText) ? [] : [`heads="${headsText}" must be end, both or none`]),
      ...(Number.isFinite(bend) ? [] : [`bend="${bendText}" must be a number of pixels`]),
    ];
    return problems.length ? { problem: problems.join("; ") } : { from: ends[0], to: ends[1], heads: HEADS.get(headsText), bend };
  }

  function resolve(arrow, name) {
    const selector = arrow.getAttribute(name);
    if (selector === null) return { problem: `${name}="..." is missing` };
    try {
      const el = document.querySelector(selector);
      return el ? { name, selector, el } : { problem: `nothing matches ${name}="${selector}"` };
    } catch (error) {
      return { problem: `${name}="${selector}" is not a CSS selector (${error.message})` };
    }
  }

  // An arrow draws in its own coordinates. It sits at its containing block's origin, and every CSS transform above it
  // scales it; its SVG is one unit wide, so the SVG's width on screen is that scale. Rotations are not followed.
  function frameOf(parts) {
    const origin = parts.arrow.getBoundingClientRect();
    const scale = parts.svg.getBoundingClientRect().width;
    return {
      scale,
      box: (r) => ({ left: (r.left - origin.left) / scale, top: (r.top - origin.top) / scale, right: (r.right - origin.left) / scale, bottom: (r.bottom - origin.top) / scale }),
      point: (p) => ({ x: (p.x - origin.left) / scale, y: (p.y - origin.top) / scale }),
      client: (p) => ({ x: origin.left + p.x * scale, y: origin.top + p.y * scale }),
    };
  }

  // An element's corner radii in client pixels. An SVG circle or ellipse is all corner; an SVG rect has rx and ry, each
  // standing in for the other when left out; other elements have CSS border-radius, whose top-left corner speaks for all.
  function cornerRadii(el, r) {
    if (el instanceof SVGCircleElement || el instanceof SVGEllipseElement) return [r.width / 2, r.height / 2];
    const style = getComputedStyle(el);
    if (el instanceof SVGRectElement) {
      const scale = r.width / el.getBBox().width;
      const rx = parseFloat(style.rx), ry = parseFloat(style.ry); // "auto" reads as NaN
      return [rx || ry || 0, ry || rx || 0].map((v) => v * scale);
    }
    if (el instanceof HTMLElement) {
      const scale = r.width / el.offsetWidth;
      const [x, y = x] = style.borderTopLeftRadius.split(" ");
      const px = (v, size) => (v.endsWith("%") ? (parseFloat(v) / 100) * size : parseFloat(v));
      return [px(x, el.offsetWidth) * scale, px(y, el.offsetHeight) * scale];
    }
    return [0, 0];
  }

  // The two ends' shapes in the arrow's coordinates, or why there is no arrow to draw between them.
  function measure(spec, frame) {
    const ends = [spec.from, spec.to].map((end) => ({ ...end, rect: end.el.getBoundingClientRect() }));
    const hidden = ends.filter((end) => end.rect.width === 0 && end.rect.height === 0);
    if (hidden.length) return { problem: hidden.map((end) => `${end.name}="${end.selector}" is not rendered`).join("; ") };
    if (overlap(ends[0].rect, ends[1].rect) > 0) return { problem: "from and to overlap, so there is no gap for an arrow to cross" };
    return {
      shapes: ends.map(({ el, rect }) => {
        const b = frame.box(rect);
        const hw = (b.right - b.left) / 2, hh = (b.bottom - b.top) / 2;
        const [rx, ry] = cornerRadii(el, rect).map((v) => v / frame.scale);
        return { cx: b.left + hw, cy: b.top + hh, hw, hh, rx: Math.min(rx, hw), ry: Math.min(ry, hh) };
      }),
    };
  }

  // Everything an arrow could run through or a label could cover: every element with an area, outside the arrows.
  function survey() {
    return [...document.querySelectorAll("*")]
      .filter((el) => !el.closest("x-arrow") && !(el instanceof HTMLScriptElement) && !(el instanceof HTMLStyleElement))
      .map((el) => ({ el, rect: el.getBoundingClientRect() }))
      .filter(({ rect }) => rect.width > 0 && rect.height > 0);
  }

  // [LAW:single-enforcer] what an arrow may lie on: whatever holds it or its ends, since those surround the whole arrow.
  // Its line also runs into the ends and whatever they hold, where it starts and stops; its label does not.
  const holds = (el, spec, arrow) => el.contains(arrow) || el.contains(spec.from.el) || el.contains(spec.to.el);
  const inEnd = (el, spec) => spec.from.el.contains(el) || spec.to.el.contains(el);

  // The colour painted under a point: the last element in document order (standing in for paint order) that covers it
  // with a background that is not fully transparent, or else the page's canvas.
  function backdrop(p, elements) {
    const alpha = (color) => {
      const m = color.match(/rgba\(.*,\s*([\d.]+)\)$|\/\s*([\d.]+)%?\s*\)$/);
      return m ? parseFloat(m[1] ?? m[2]) : 1;
    };
    return elements
      .filter(({ rect }) => p.x >= rect.left && p.x <= rect.right && p.y >= rect.top && p.y <= rect.bottom)
      .map(({ el }) => getComputedStyle(el).backgroundColor)
      .filter((color) => alpha(color) > 0)
      .at(-1) ?? "Canvas";
  }

  // ---- Drawing ----

  // Each <x-arrow>'s drawing parts, made the first time a draw meets it: its own children move into the label.
  const built = new WeakMap();
  function partsOf(arrow) {
    if (!built.has(arrow)) {
      const label = document.createElement("span");
      label.className = "x-arrow-label";
      label.append(...arrow.childNodes);
      const error = document.createElement("span");
      error.className = "x-arrow-error";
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
      arrow.append(svg, label, error);
      built.set(arrow, { arrow, svg, line, heads, label, error });
    }
    return built.get(arrow);
  }

  // [LAW:types-are-the-program] each arrow leaves planning as one of two things: a route to draw, or the reason it has none.
  // The route keeps clear of the page's elements and of the labels already placed.
  function plan(parts, elements, placed) {
    const spec = parseArrow(parts.arrow);
    if (spec.problem) return { parts, problem: spec.problem };
    const frame = frameOf(parts);
    const measured = measure(spec, frame);
    if (measured.problem) return { parts, problem: measured.problem };
    const blocking = [...elements.filter(({ el }) => !holds(el, spec, parts.arrow) && !inEnd(el, spec)).map(({ rect }) => frame.box(rect)), ...placed.map(frame.box)];
    return { parts, spec, frame, route: route(...measured.shapes, spec.bend, blocking) };
  }

  function drawBroken({ parts, problem }) {
    parts.arrow.classList.add("x-arrow-broken");
    parts.error.textContent = `x-arrow: ${problem}`;
    parts.line.setAttribute("d", "");
    parts.heads.setAttribute("d", "");
    delete parts.arrow.dataset.crossing;
    delete parts.arrow.dataset.labelCovers;
    console.error(`x-arrow: ${problem}`, parts.arrow);
  }

  // Draws a routed arrow and places its label clear of the page's elements and of the labels and lines drawn before it;
  // its label's box and its line then join `placed` and `lines` for the arrows after it.
  function drawRouted({ parts, spec, frame, route: r }, elements, lines, placed) {
    parts.arrow.classList.remove("x-arrow-broken");
    parts.error.textContent = "";

    const size = 5 + 2.5 * parseFloat(getComputedStyle(parts.arrow).strokeWidth);
    // The line stops under each arrowhead's base.
    const t0 = spec.heads.start ? Math.min(0.45, paramAt(r, size * 0.8)) : 0;
    const t1 = spec.heads.end ? 1 - Math.min(0.45, paramAt(reversed(r), size * 0.8)) : 1;
    parts.line.setAttribute("d", segment(r, t0, t1));
    parts.heads.setAttribute("d", [
      spec.heads.end ? head(r.end, unit(r.end.x - r.ctrl.x, r.end.y - r.ctrl.y), size) : "",
      spec.heads.start ? head(r.start, unit(r.start.x - r.ctrl.x, r.start.y - r.ctrl.y), size) : "",
    ].join(" ").trim());

    // A label along a mostly horizontal line wraps to the line's length, so it stays between the two ends, but never
    // narrower than its longest word, unless that word is longer than 8em (a URL, say).
    const chord = unit(r.end.x - r.start.x, r.end.y - r.start.y);
    const length = Math.hypot(r.end.x - r.start.x, r.end.y - r.start.y);
    const label = parts.label;
    label.style.maxWidth = "";
    label.style.overflowWrap = "normal";
    label.style.width = "min-content";
    const word = Math.min(label.offsetWidth, 8 * parseFloat(getComputedStyle(label).fontSize));
    label.style.overflowWrap = label.style.width = "";
    label.style.maxWidth = Math.abs(chord.x) > 0.7 ? `${Math.max(length - 8, word)}px` : "";

    const boxes = [...elements.filter(({ el }) => !holds(el, spec, parts.arrow)).map(({ rect }) => frame.box(rect)), ...placed.map(frame.box)];
    const { spot, covers } = labelSpot(r, label.offsetWidth, label.offsetHeight, boxes, lines.map((line) => line.map(frame.point)));
    label.style.left = `${spot.x}px`;
    label.style.top = `${spot.y}px`;
    label.style.background = backdrop(frame.client(spot), elements);
    placed.push(label.getBoundingClientRect());
    lines.push(r.line.map(frame.client));

    // [LAW:nothing-unseen] when no route or spot is clear, what the arrow settled for stays readable on the page.
    parts.arrow.dataset.crossing = r.crossing;
    parts.arrow.dataset.labelCovers = covers;
    if (r.crossing || covers) console.warn(`x-arrow: its line crosses ${r.crossing} element(s), its label covers ${covers}`, parts.arrow);
  }

  // [LAW:parse-dont-validate] a data-fit group's rect, padding and contents, or why it cannot be fitted.
  function parseFit(g) {
    const rect = g.querySelector(":scope > rect");
    const pad = g.dataset.fit.trim() === "" ? 10 : Number(g.dataset.fit);
    const contents = [...g.children].filter((c) => c !== rect && c instanceof SVGGraphicsElement);
    const problems = [
      ...(rect ? [] : ["the group has no <rect> child to size"]),
      ...(Number.isFinite(pad) ? [] : [`data-fit="${g.dataset.fit}" must be a number of pixels`]),
      ...(contents.length ? [] : ["the group has nothing besides its rect to wrap"]),
    ];
    return problems.length ? { problem: problems.join("; ") } : { rect, pad, contents };
  }

  function fit(g) {
    g.querySelector(":scope > .x-fit-error")?.remove();
    const spec = parseFit(g);
    if (spec.problem) {
      const text = document.createElementNS(SVG, "text");
      text.setAttribute("class", "x-fit-error");
      text.setAttribute("y", "12");
      text.textContent = `data-fit: ${spec.problem}`;
      g.append(text);
      return console.error(`data-fit: ${spec.problem}`, g);
    }
    const boxes = spec.contents.map((c) => c.getBBox());
    const x = Math.min(...boxes.map((b) => b.x)), y = Math.min(...boxes.map((b) => b.y));
    const right = Math.max(...boxes.map((b) => b.x + b.width)), bottom = Math.max(...boxes.map((b) => b.y + b.height));
    spec.rect.setAttribute("x", x - spec.pad);
    spec.rect.setAttribute("y", y - spec.pad);
    spec.rect.setAttribute("width", right - x + 2 * spec.pad);
    spec.rect.setAttribute("height", bottom - y + 2 * spec.pad);
  }

  // One draw: fit the boxes, read the page, then route and label each arrow in document order. Each arrow keeps clear of
  // what the arrows before it drew - its line of their labels, its label of their labels and lines - so every label and
  // line on the page has been kept apart by whichever of the two came second.
  function draw() {
    document.querySelectorAll("g[data-fit]").forEach(fit);
    const elements = survey();
    const placed = []; // client boxes of the labels drawn so far
    const lines = []; // client polylines of the lines drawn so far
    for (const arrow of document.querySelectorAll("x-arrow")) {
      const p = plan(partsOf(arrow), elements, placed);
      p.route ? drawRouted(p, elements, lines, placed) : drawBroken(p);
    }
  }

  // [LAW:no-ambient-temporal-coupling] every draw goes through one scheduled frame, and anything that can move an arrow asks
  // for one: the page loading or resizing, fonts arriving, and an <x-arrow> joining the page, wherever and whenever
  // that happens.
  let pending = 0;
  function redraw() {
    cancelAnimationFrame(pending);
    pending = requestAnimationFrame(draw);
  }
  customElements.define("x-arrow", class extends HTMLElement {
    connectedCallback() {
      redraw();
    }
  });
  draw();
  for (const event of ["DOMContentLoaded", "load", "resize"]) addEventListener(event, redraw);
  document.fonts.ready.then(redraw);
  new ResizeObserver(redraw).observe(document.documentElement);
})();
