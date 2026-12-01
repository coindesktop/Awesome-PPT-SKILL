/* pptkit connectors: an arrow from one element to another on the same slide.
   <div data-pptx="connector" data-from="step-1" data-to="step-2"></div>
   Optional: data-from-side / data-to-side (top|left|bottom|right), data-mid (x or y of the middle leg, slide px),
   data-gap (px, for U turns), data-width (px), data-arrow (end|both|none), data-dash, CSS color.
   The route is worked out once here; the preview draws it and the extractor hands the same points to PowerPoint,
   where it becomes a connector glued to both shapes (move a box and the arrow follows). */
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const horiz = side => side === 'left' || side === 'right';
  const anchor = (b, side) => ({top: [b.x + b.w / 2, b.y], bottom: [b.x + b.w / 2, b.y + b.h],
    left: [b.x, b.y + b.h / 2], right: [b.x + b.w, b.y + b.h / 2]})[side];
  function sides(a, b) {
    if (b.x >= a.x + a.w - 1) return ['right', 'left'];
    if (b.x + b.w <= a.x + 1) return ['left', 'right'];
    return b.y >= a.y + a.h ? ['bottom', 'top'] : ['top', 'bottom'];
  }
  function route(a, b, sa, sb, gap, mid) {
    const p = anchor(a, sa), q = anchor(b, sb), near = (u, v) => Math.abs(u - v) < 0.5;
    if (horiz(sa) === horiz(sb)) {
      const [i, j] = horiz(sa) ? [0, 1] : [1, 0];          // i: the axis the first leg runs along
      const ahead = (sa === 'right' || sa === 'bottom') ? q[i] > p[i] : q[i] < p[i];
      if (near(p[j], q[j]) && ahead && isNaN(mid)) return [p, q];
      let m = (p[i] + q[i]) / 2;
      if (sa === sb) m = (sa === 'right' || sa === 'bottom') ? Math.max(p[i], q[i]) + gap : Math.min(p[i], q[i]) - gap;
      if (!isNaN(mid)) m = mid;
      const c1 = [...p], c2 = [...q];
      c1[i] = m; c2[i] = m;
      return [p, c1, c2, q];
    }
    return horiz(sa) ? [p, [q[0], p[1]], q] : [p, [p[0], q[1]], q];
  }
  function draw(el) {
    el.querySelector(':scope > svg')?.remove();
    el.pptkitRoute = null;
    const slide = el.closest('section.slide');
    if (!slide) return;
    const base = slide.getBoundingClientRect();
    const box = id => {
      const t = id && slide.querySelector('#' + CSS.escape(id));
      if (!t) return null;
      const r = t.getBoundingClientRect();
      return {x: r.left - base.left, y: r.top - base.top, w: r.width, h: r.height};
    };
    const a = box(el.dataset.from), b = box(el.dataset.to);
    if (!a || !b) return;
    const auto = sides(a, b);
    const sa = el.dataset.fromSide || auto[0], sb = el.dataset.toSide || auto[1];
    const pts = route(a, b, sa, sb, parseFloat(el.dataset.gap || '24'), parseFloat(el.dataset.mid));
    const width = parseFloat(el.dataset.width || '1.5'), arrow = el.dataset.arrow || 'end';
    const pad = 4 + width * 3;
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    const x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad;
    const w = Math.max(...xs) - Math.min(...xs) + 2 * pad, h = Math.max(...ys) - Math.min(...ys) + 2 * pad;
    Object.assign(el.style, {position: 'absolute', margin: '0', padding: '0', border: '0', width: w + 'px', height: h + 'px'});
    const holder = (el.offsetParent || slide).getBoundingClientRect();
    el.style.left = (x0 - (holder.left - base.left)) + 'px';
    el.style.top = (y0 - (holder.top - base.top)) + 'px';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('width', w); svg.setAttribute('height', h);
    svg.setAttribute('viewBox', `${x0} ${y0} ${w} ${h}`);
    svg.style.display = 'block';
    // PowerPoint's medium triangle: three line widths wide and long, the line stops at its base.
    const head = Math.max(6, width * 3), line = pts.map(p => [...p]);
    const tip = (from, to) => {
      const dx = to[0] - from[0], dy = to[1] - from[1], len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len;
      const bx = to[0] - ux * head, by = to[1] - uy * head;
      const poly = document.createElementNS(NS, 'polygon');
      poly.setAttribute('points', `${to[0]},${to[1]} ${bx - uy * head / 2},${by + ux * head / 2} ${bx + uy * head / 2},${by - ux * head / 2}`);
      poly.setAttribute('fill', 'currentColor');
      svg.appendChild(poly);
      return [bx, by];
    };
    const path = document.createElementNS(NS, 'polyline');
    svg.appendChild(path);
    if (arrow === 'end' || arrow === 'both') line[line.length - 1] = tip(pts[pts.length - 2], pts[pts.length - 1]);
    if (arrow === 'both') line[0] = tip(pts[1], pts[0]);
    path.setAttribute('points', line.map(p => p.join(',')).join(' '));
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', 'currentColor');
    path.setAttribute('stroke-width', width);
    if (el.hasAttribute('data-dash')) path.setAttribute('stroke-dasharray', `${width * 3} ${width * 2}`);
    el.appendChild(svg);
    el.pptkitRoute = {points: pts, sides: [sa, sb], from: el.dataset.from, to: el.dataset.to};
  }
  window.pptkitDrawConnectors = () => document.querySelectorAll('[data-pptx="connector"]').forEach(draw);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', window.pptkitDrawConnectors);
  else window.pptkitDrawConnectors();
  document.fonts?.ready.then(window.pptkitDrawConnectors);
})();
