// bro draw: arrows that attach to the elements they connect, and SVG boxes that fit their contents.
//
//   <x-arrow from="#a" to="#b">label</x-arrow>
//     Draws an arrow from the edge of the element matching `from` to the edge of the one matching `to`, wherever the
//     two sit on the page. Each selector must match exactly one element.
//     bend="40"          prefer a curve 40px to the left of the direction of travel (negative: to the right)
//                        The arrow takes the curve nearest its bend (default: straight) that crosses nothing drawn
//                        on the page, or the one that crosses least.
//     heads="both|none"  arrowheads at both ends, or none (default: end, a head at the `to` end only)
//     The line takes `color`, `stroke-width` and `stroke-dasharray` from CSS; the label is any HTML, and it sits
//     beside the line, clear of what is drawn on the page, of other labels and of other arrows' lines where there is room.
//     data-crossing and data-label-covers on each drawn arrow count what its line crosses and what its label covers.
//     An arrow that cannot be drawn turns red and says why. Arrows redraw when the page changes.
//
//   <g data-fit="12"> <rect/> ...contents... </g>
//     Sizes the group's rect to wrap the rest of the group, with the given padding (default 10).
//
//   After each draw the document receives a `bro-draw` event. Changes made while handling it do not start another draw.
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

  // [LAW:decomposition] an arrow's drawing lives in its shadow root: page CSS cannot restyle it and page scripts that
  // rewrite the arrow's children only change the label, which the shadow root shows through its <slot>.
  const SHEET = new CSSStyleSheet();
  SHEET.replaceSync(`
:host { position: absolute; left: 0; top: 0; width: 0; height: 0; overflow: visible; pointer-events: none; display: block;
  stroke-width: 1.75px; font-size: 0.8em; line-height: 1.25; }
svg { position: absolute; left: 0; top: 0; overflow: visible; }
.label { position: absolute; width: max-content; text-align: center; padding: 1px 5px; border-radius: 4px;
  transform: translate(-50%, -50%); overflow-wrap: anywhere; box-sizing: border-box; }
.error { position: absolute; width: max-content; padding: 1px 5px; color: #b00020; background: #ffe9ec;
  font: 12px/1.4 ui-monospace, monospace; }
[hidden] { display: none; }
`);
  const FIT_ERROR = "x-fit-error";
  const style = document.createElement("style");
  style.textContent = `.${FIT_ERROR} { fill: #b00020; font: 12px ui-monospace, monospace; }`;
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

  // The parameter at which the curve has run `distance` from its start; 1 when the curve is shorter than that.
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

  // Where the line stops under each arrowhead's base, or why the arrow does not fit between its ends: when the two are
  // closer than the gaps the arrow leaves at each end, its ends cross and it would point backwards.
  function trims(c, sa, sb, heads, size) {
    const forward = (c.end.x - c.start.x) * (sb.cx - sa.cx) + (c.end.y - c.start.y) * (sb.cy - sa.cy) > 0;
    const t0 = heads.start ? paramAt(c, size * 0.8) : 0;
    const t1 = heads.end ? 1 - paramAt(reversed(c), size * 0.8) : 1;
    return forward && t0 < t1
      ? { kind: "fits", t0, t1 }
      : { kind: "broken", problem: "the gap between from and to is too short for its arrowheads" };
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
      .map((c) => ({ ...c, line: polyline(c) }))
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
      ...ends.flatMap((end) => (end.kind === "broken" ? [end.problem] : [])),
      ...(HEADS.has(headsText) ? [] : [`heads="${headsText}" must be end, both or none`]),
      ...(Number.isFinite(bend) ? [] : [`bend="${bendText}" must be a number of pixels`]),
    ];
    return problems.length
      ? { kind: "broken", problem: problems.join("; ") }
      : { kind: "spec", from: ends[0], to: ends[1], heads: HEADS.get(headsText), bend };
  }

  function resolve(arrow, name) {
    const selector = arrow.getAttribute(name);
    if (selector === null) return { kind: "broken", problem: `${name}="..." is missing` };
    try {
      const found = document.querySelectorAll(selector);
      return found.length === 1
        ? { kind: "end", name, selector, el: found[0] }
        : { kind: "broken", problem: `${name}="${selector}" matches ${found.length ? `${found.length} elements` : "nothing"}` };
    } catch (error) {
      return { kind: "broken", problem: `${name}="${selector}" is not a CSS selector (${error.message})` };
    }
  }

  const rendered = (rect) => rect.width > 0 && rect.height > 0;

  // An arrow draws in its own coordinates: those of the SVG in its shadow root, which sits at the arrow's containing
  // block's origin. The SVG's screen matrix carries every CSS transform above it, so client points map in and out
  // through it; an axis-aligned client box maps to the box around its four mapped corners.
  function frameOf(arrow, svg) {
    if (!arrow.checkVisibility()) return { kind: "hidden" }; // display: none on the arrow or above it
    const m = svg.getScreenCTM();
    if (m.a * m.d - m.b * m.c === 0) return { kind: "hidden" }; // scaled to nothing: no point on screen maps back
    const through = (matrix) => (p) => {
      const q = new DOMPoint(p.x, p.y).matrixTransform(matrix);
      return { x: q.x, y: q.y };
    };
    const point = through(m.inverse());
    const box = (r) => {
      const corners = [[r.left, r.top], [r.right, r.top], [r.left, r.bottom], [r.right, r.bottom]].map(([x, y]) => point({ x, y }));
      const xs = corners.map((c) => c.x), ys = corners.map((c) => c.y);
      return { left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) };
    };
    return { kind: "frame", point, client: through(m), box, scale: Math.hypot(m.a, m.b) };
  }

  // An element's corner radii in client pixels. An SVG circle or ellipse is all corner; an SVG rect has rx and ry, each
  // standing in for the other when left out; other elements have CSS border-radius, whose top-left corner speaks for all.
  function cornerRadii(el, r) {
    if (el instanceof SVGCircleElement || el instanceof SVGEllipseElement) return [r.width / 2, r.height / 2];
    const style = getComputedStyle(el);
    if (el instanceof SVGRectElement) {
      const scale = r.width / el.getBBox().width;
      const rx = parseFloat(style.rx), ry = parseFloat(style.ry); // "auto" reads as NaN
      return [Number.isNaN(rx) ? ry : rx, Number.isNaN(ry) ? rx : ry].map((v) => (Number.isNaN(v) ? 0 : v * scale));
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
    const flat = ends.filter((end) => !rendered(end.rect));
    if (flat.length) return { kind: "broken", problem: flat.map((end) => `${end.name}="${end.selector}" is not rendered (it has no area)`).join("; ") };
    if (overlap(ends[0].rect, ends[1].rect) > 0) return { kind: "broken", problem: "from and to overlap, so there is no gap for an arrow to cross" };
    return {
      kind: "shapes",
      shapes: ends.map(({ el, rect }) => {
        const b = frame.box(rect);
        const hw = (b.right - b.left) / 2, hh = (b.bottom - b.top) / 2;
        const [rx, ry] = cornerRadii(el, rect).map((v) => v / frame.scale);
        return { cx: b.left + hw, cy: b.top + hh, hw, hh, rx: Math.min(rx, hw), ry: Math.min(ry, hh) };
      }),
    };
  }

  // A colour's alpha: the fourth rgba() value, or the value after "/" in the newer colour syntaxes; otherwise opaque.
  function alpha(color) {
    const m = color.match(/rgba\(.*,\s*([\d.]+)\)$|\/\s*([\d.]+)(%?)\s*\)$/);
    return m ? parseFloat(m[1] ?? m[2]) / (m[3] ? 100 : 1) : 1;
  }

  // HTML that shows content of its own however it is styled, and the SVG elements that draw.
  const REPLACED = [HTMLImageElement, HTMLCanvasElement, HTMLVideoElement, HTMLIFrameElement, HTMLObjectElement, HTMLEmbedElement,
    HTMLInputElement, HTMLTextAreaElement, HTMLSelectElement, HTMLButtonElement, SVGGeometryElement, SVGTextContentElement,
    SVGImageElement, SVGUseElement];

  // Whether an element puts anything on the page itself: replaced content, text of its own, or a visible background or
  // border. A layout wrapper or an empty spacer draws nothing, so nothing has to keep clear of it.
  function paints(el, style) {
    const sides = ["Top", "Right", "Bottom", "Left"];
    return style.visibility === "visible" && (
      REPLACED.some((type) => el instanceof type) ||
      [...el.childNodes].some((n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim() !== "") ||
      alpha(style.backgroundColor) > 0 || style.backgroundImage !== "none" ||
      sides.some((side) => parseFloat(style[`border${side}Width`]) > 0 && style[`border${side}Style`] !== "none" && alpha(style[`border${side}Color`]) > 0)
    );
  }

  // Everything drawn on the page, outside the arrows: what a line or label keeps clear of, and what a label sits on.
  function survey() {
    return [...document.querySelectorAll("*")]
      .filter((el) => !el.closest("x-arrow") && !(el instanceof HTMLScriptElement) && !(el instanceof HTMLStyleElement))
      .map((el) => ({ el, rect: el.getBoundingClientRect(), style: getComputedStyle(el) }))
      .filter(({ el, rect, style }) => rendered(rect) && paints(el, style));
  }

  // [LAW:single-enforcer] what an arrow's line or label keeps clear of: what is drawn on the page, except whatever holds
  // the arrow or its ends (those surround the whole arrow) - and, for the line, the ends and what they hold, where it
  // starts and stops - and the labels drawn before it.
  function obstacles(role, spec, arrow, elements, placed, frame) {
    const holds = (el) => el.contains(arrow) || el.contains(spec.from.el) || el.contains(spec.to.el);
    const inEnd = (el) => spec.from.el.contains(el) || spec.to.el.contains(el);
    return [
      ...elements.filter(({ el }) => !holds(el) && (role === "label" || !inEnd(el))).map(({ rect }) => frame.box(rect)),
      ...placed.map(frame.box),
    ];
  }

  // The colour drawn under a point: the background of the last element in document order (standing in for paint order)
  // that covers the point with a background, or else the page's canvas. A background image or gradient has no single
  // colour to match, so a label on one is left transparent.
  function backdrop(p, elements) {
    const under = elements
      .filter(({ rect }) => p.x >= rect.left && p.x <= rect.right && p.y >= rect.top && p.y <= rect.bottom)
      .map(({ style }) => style)
      .filter((s) => s.backgroundImage !== "none" || alpha(s.backgroundColor) > 0)
      .at(-1);
    return under === undefined ? "Canvas" : under.backgroundImage !== "none" ? "transparent" : under.backgroundColor;
  }

  // ---- Drawing ----

  // Each arrow's shadow parts, made when the arrow is created.
  const partsOf = new WeakMap();
  class XArrow extends HTMLElement {
    constructor() {
      super();
      const root = this.attachShadow({ mode: "open" });
      root.adoptedStyleSheets = [SHEET];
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
      const label = document.createElement("span");
      label.className = "label";
      const slot = document.createElement("slot");
      label.append(slot);
      const error = document.createElement("span");
      error.className = "error";
      error.hidden = true;
      root.append(svg, label, error);
      partsOf.set(this, { arrow: this, svg, line, heads, label, slot, error });
    }
  }

  // [LAW:types-are-the-program] each arrow leaves planning as one of three kinds: routed (a route to draw), broken (the
  // reason it has none), or hidden (it is not rendered, so there is nothing to draw and nothing wrong).
  function plan(parts, elements, placed) {
    const frame = frameOf(parts.arrow, parts.svg);
    if (frame.kind === "hidden") return { kind: "hidden", parts };
    const spec = parseArrow(parts.arrow);
    if (spec.kind === "broken") return { kind: "broken", parts, problem: spec.problem };
    const measured = measure(spec, frame);
    if (measured.kind === "broken") return { kind: "broken", parts, problem: measured.problem };
    const r = route(...measured.shapes, spec.bend, obstacles("line", spec, parts.arrow, elements, placed, frame));
    const size = 5 + 2.5 * parseFloat(getComputedStyle(parts.arrow).strokeWidth);
    const cut = trims(r, ...measured.shapes, spec.heads, size);
    if (cut.kind === "broken") return { kind: "broken", parts, problem: cut.problem };
    return { kind: "routed", parts, spec, frame, route: r, cut, size };
  }

  // Writes the state every kind of arrow shares: whether it is broken, its error, its line and heads, its counts.
  function show(parts, { problem, line, heads, crossing, covers }) {
    parts.arrow.classList.toggle("x-arrow-broken", problem !== null);
    parts.error.hidden = problem === null;
    parts.error.textContent = problem ?? "";
    parts.line.setAttribute("d", line);
    parts.heads.setAttribute("d", heads);
    for (const [name, value] of [["crossing", crossing], ["labelCovers", covers]]) {
      if (value === null) delete parts.arrow.dataset[name];
      else parts.arrow.dataset[name] = value;
    }
  }

  function drawHidden({ parts }) {
    parts.label.hidden = true;
    show(parts, { problem: null, line: "", heads: "", crossing: null, covers: null });
  }

  function drawBroken({ parts, problem }) {
    const label = parts.arrow.textContent.trim();
    const message = `x-arrow${label ? ` "${label}"` : ""}: ${problem}`;
    parts.label.hidden = true;
    show(parts, { problem: message, line: "", heads: "", crossing: null, covers: null });
    console.error(message, parts.arrow);
  }

  // Draws a routed arrow and places its label clear of what is drawn on the page and of the labels and lines drawn
  // before it; its label's box and its line then join `placed` and `lines` for the arrows after it.
  function drawRouted({ parts, spec, frame, route: r, cut, size }, elements, lines, placed) {
    const line = segment(r, cut.t0, cut.t1);
    const heads = [
      spec.heads.end ? head(r.end, unit(r.end.x - r.ctrl.x, r.end.y - r.ctrl.y), size) : "",
      spec.heads.start ? head(r.start, unit(r.start.x - r.ctrl.x, r.start.y - r.ctrl.y), size) : "",
    ].join(" ").trim();

    const label = parts.label;
    label.hidden = !parts.slot.assignedNodes().some((n) => n.nodeType === Node.ELEMENT_NODE || n.textContent.trim() !== "");
    // A label never runs past its line's ends: its extent along the line is held to the line's length. It wraps no
    // narrower than its longest word, unless that word is longer than 8em (a URL, say), and no wider than 16em.
    const chord = unit(r.end.x - r.start.x, r.end.y - r.start.y);
    const length = Math.hypot(r.end.x - r.start.x, r.end.y - r.start.y);
    const em = parseFloat(getComputedStyle(label).fontSize);
    label.style.maxWidth = "none";
    label.style.overflowWrap = "normal";
    label.style.width = "min-content";
    const word = Math.min(label.offsetWidth, 8 * em);
    label.style.overflowWrap = label.style.width = "";
    label.style.maxWidth = `${Math.max(word, Math.min(16 * em, (length - 8) / Math.abs(chord.x)))}px`;

    const boxes = obstacles("label", spec, parts.arrow, elements, placed, frame);
    const { spot, covers } = label.hidden
      ? { spot: at(r, 0.5), covers: 0 }
      : labelSpot(r, label.offsetWidth, label.offsetHeight, boxes, lines.map((points) => points.map(frame.point)));
    label.style.left = `${spot.x}px`;
    label.style.top = `${spot.y}px`;
    label.style.background = backdrop(frame.client(spot), elements);
    placed.push(...(label.hidden ? [] : [label.getBoundingClientRect()]));
    lines.push(r.line.map(frame.client));

    // [LAW:nothing-unseen] when no route or spot is clear, what the arrow settled for stays readable on the page.
    show(parts, { problem: null, line, heads, crossing: r.crossing, covers });
    if (r.crossing || covers) console.warn(`x-arrow: its line crosses ${r.crossing} element(s), its label covers ${covers}`, parts.arrow);
  }

  const DRAWERS = { routed: drawRouted, broken: drawBroken, hidden: drawHidden };

  // [LAW:parse-dont-validate] a data-fit group's rect, padding and the corners of its contents in its own coordinates,
  // or why it cannot be fitted. A child's box is carried through its own transform into the group's coordinates; a
  // child with no geometry (an empty group, say) has no box to wrap.
  function parseFit(g) {
    if (!(g instanceof SVGGElement)) return { kind: "broken", problem: "data-fit works on an SVG <g>, and this one is not inside an <svg>" };
    if (!g.checkVisibility()) return { kind: "hidden" }; // display: none on the group or above it
    const rect = g.querySelector(":scope > rect");
    const pad = g.dataset.fit.trim() === "" ? 10 : Number(g.dataset.fit);
    const toGroup = g.getCTM().inverse();
    const boxes = [...g.children]
      .filter((c) => c !== rect && c instanceof SVGGraphicsElement && c.checkVisibility())
      .map((c) => ({ b: c.getBBox(), m: toGroup.multiply(c.getCTM()) }))
      .filter(({ b }) => b.width > 0 || b.height > 0)
      .map(({ b, m }) => [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
        .map(([x, y]) => new DOMPoint(x, y).matrixTransform(m)));
    const problems = [
      ...(rect ? [] : ["the group has no <rect> child to size"]),
      ...(Number.isFinite(pad) ? [] : [`data-fit="${g.dataset.fit}" must be a number of pixels`]),
      ...(boxes.length ? [] : ["the group has nothing besides its rect to wrap"]),
    ];
    return problems.length ? { kind: "broken", problem: problems.join("; ") } : { kind: "fit", rect, pad, corners: boxes.flat() };
  }

  // Shows why a group was not fitted, inside it: as SVG text in an SVG group, as a span anywhere else.
  function fitBroken(g, problem) {
    const note = g instanceof SVGElement ? document.createElementNS(SVG, "text") : document.createElement("span");
    note.setAttribute("class", FIT_ERROR);
    note.setAttribute("y", "12");
    note.textContent = `data-fit: ${problem}`;
    g.append(note);
    console.error(`data-fit: ${problem}`, g);
  }

  function fit(g) {
    g.querySelector(`:scope > .${FIT_ERROR}`)?.remove();
    const spec = parseFit(g);
    ({
      hidden: () => {},
      broken: () => fitBroken(g, spec.problem),
      fit: () => {
        const xs = spec.corners.map((p) => p.x), ys = spec.corners.map((p) => p.y);
        spec.rect.setAttribute("x", Math.min(...xs) - spec.pad);
        spec.rect.setAttribute("y", Math.min(...ys) - spec.pad);
        spec.rect.setAttribute("width", Math.max(...xs) - Math.min(...xs) + 2 * spec.pad);
        spec.rect.setAttribute("height", Math.max(...ys) - Math.min(...ys) + 2 * spec.pad);
      },
    })[spec.kind]();
  }

  // One draw: fit the boxes, innermost first so an outer box wraps fitted inner ones; read the page; then route and
  // label each arrow in document order. Each arrow keeps clear of what the arrows before it drew - its line of their
  // labels, its label of their labels and lines - so every label and line pair has been kept apart by whichever of the
  // two came second.
  function draw() {
    for (const g of [...document.querySelectorAll("g[data-fit]")].reverse()) guarded(() => fit(g), (problem) => fitBroken(g, problem));
    const elements = survey();
    const placed = []; // client boxes of the labels drawn so far
    const lines = []; // client polylines of the lines drawn so far
    for (const arrow of document.querySelectorAll("x-arrow")) {
      const parts = partsOf.get(arrow);
      guarded(() => {
        const p = plan(parts, elements, placed);
        DRAWERS[p.kind](p, elements, lines, placed);
      }, (problem) => drawBroken({ parts, problem }));
    }
  }

  // [LAW:no-silent-failure] one unit of a draw - fitting one group, drawing one arrow - that throws is shown broken, with
  // the error, where it is; the rest of the draw goes on.
  function guarded(work, broken) {
    try {
      work();
    } catch (error) {
      broken(`drawing failed: ${error.message}`);
    }
  }

  // [LAW:no-ambient-temporal-coupling] every draw runs in one scheduled frame, asked for by the changes a page makes to
  // its document (elements, attributes, text), by the viewport or the root resizing, and by the page, an image or a font
  // loading. Movement through CSS alone (hover, transitions, animations) and scrolling inside a container do not ask.
  // The observer is off for the whole draw, its bro-draw event included, so nothing a draw writes - nor anything a
  // listener writes in reply - can ask for another draw, whether the draw finishes or throws.
  const WATCHED = { subtree: true, childList: true, attributes: true, characterData: true };
  const watch = new MutationObserver(redraw);
  function drawUnwatched() {
    watch.disconnect();
    try {
      draw();
      document.dispatchEvent(new Event("bro-draw"));
    } finally {
      watch.observe(document, WATCHED);
    }
  }
  let pending = 0;
  function redraw() {
    cancelAnimationFrame(pending);
    pending = requestAnimationFrame(drawUnwatched);
  }
  watch.observe(document, WATCHED);
  customElements.define("x-arrow", XArrow);
  addEventListener("resize", redraw);
  addEventListener("load", redraw);
  document.addEventListener("load", redraw, true); // an image's load event reaches the document, not the window
  document.fonts.addEventListener("loadingdone", redraw);
  new ResizeObserver(redraw).observe(document.documentElement);
  redraw();
})();
