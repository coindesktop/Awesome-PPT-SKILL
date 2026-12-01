// pptkit map renderer: <div data-pptx="map" data-source="json-id"> -> SVG preview + el.pptkitMap layout.
// The layout (colours, label boxes, legend, inset boxes, in element px) is what the PPT builder draws, so the
// preview and the editable PowerPoint map match. Spec keys: map, values, unit, colors [low, high], steps (0 =
// continuous), scale ('quantile' default | 'equal'), labels ('both' | 'name' | 'value' | 'none'), labelSize,
// legend, empty, stroke, source. Group names from the map data (수도권, 영남권 / 아세안, EU, 중동 ...) colour every
// member region; a region's own value wins over its group's.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const rgb = c => [0, 2, 4].map(i => parseInt(c.replace('#', '').slice(i, i + 2), 16));
  const mix = (a, b, t) => '#' + rgb(a).map((v, i) => Math.round(v + (rgb(b)[i] - v) * t).toString(16).padStart(2, '0')).join('').toUpperCase();
  const lum = c => { const [r, g, b] = rgb(c).map(v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const fmt = v => Number(v).toLocaleString('ko-KR', {maximumFractionDigits: Math.abs(v) >= 1 ? 1 : 3});
  const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

  function layout(el, spec) {
    const asset = window.PPTKIT_MAPS[spec.map || 'korea-sido'];
    if (!asset) throw new Error('unknown map ' + spec.map);
    const W = el.clientWidth, H = el.clientHeight, s = Math.min(W / asset.width, H / asset.height);
    // with room beside the map the legend stands outside it, and map + legend are centred together
    const LW = 150, side = spec.legend !== false && W - asset.width * s >= LW + 24;
    const ox = side ? (W - asset.width * s - LW - 24) / 2 : (W - asset.width * s) / 2, oy = (H - asset.height * s) / 2;
    const font = getComputedStyle(el).fontFamily.split(',')[0].replace(/["']/g, '').trim();
    const GROUPS = asset.groups || {};
    const index = {};
    asset.regions.forEach(r => r.aliases.concat([r.code]).forEach(a => { index[a] = r.code; }));
    const values = {}, unknown = [];
    for (const [k, v] of Object.entries(spec.values || {})) if (GROUPS[k]) GROUPS[k].forEach(m => { values[index[m]] = {v, group: k}; });
    for (const [k, v] of Object.entries(spec.values || {})) {
      if (GROUPS[k]) continue;
      if (index[k]) values[index[k]] = {v}; else unknown.push(k);
    }
    const nums = Object.values(values).map(x => x.v).filter(v => v !== null && isFinite(v));
    const lo = nums.length ? Math.min(...nums) : 0, hi = nums.length ? Math.max(...nums) : 1;
    // classes: quantile (equal counts, shows the ranking even when one region dwarfs the rest) or equal intervals
    // quantiles are taken over distinct values (a group value counted once, not once per member); with no more
    // distinct values than classes, each value gets its own class
    const uniq = [...new Set(nums)].sort((a, b) => a - b);
    const steps = Math.min(spec.steps ?? 5, uniq.length), [c0, c1] = spec.colors || ['#DCE5F1', '#1F3A68'];
    const exact = spec.scale !== 'equal' && uniq.length <= (spec.steps ?? 5);
    const breaks = spec.scale === 'equal' ? Array.from({length: steps + 1}, (_, i) => lo + (hi - lo) * i / steps)
      : exact ? uniq.concat([uniq[uniq.length - 1]])
      : Array.from({length: steps + 1}, (_, i) => uniq[Math.round(i * (uniq.length - 1) / steps)]);
    const cls = v => { for (let i = steps - 1; i > 0; i--) if (v >= breaks[i]) return i; return 0; };
    const choropleth = Object.keys(spec.values || {}).length > 0;
    const empty = choropleth ? (spec.empty || '#D9DCE1') : (spec.base || '#E4E9EF');  // a points-only map: quiet ground
    const missing = choropleth && asset.regions.some(r => values[r.code] === undefined);
    const colour = v => (v === undefined || v === null || !isFinite(v)) ? empty
      : steps ? mix(c0, c1, steps > 1 ? cls(v) / (steps - 1) : 1) : mix(c0, c1, (v - lo) / ((hi - lo) || 1));
    const regions = asset.regions.map(r => ({code: r.code, short: r.short, fill: colour(values[r.code]?.v),
      value: values[r.code]?.v ?? null}));
    const ink = spec.ink || '#1F2933', size = spec.labelSize || 13;
    const mode = spec.labels || (choropleth || !spec.points ? 'both' : 'none');  // points-only maps name the points, not regions
    const ctx = document.createElement('canvas').getContext('2d');
    const width = (t, bold, px) => { ctx.font = `${bold ? 700 : 400} ${px}px "${font}"`; return ctx.measureText(t).width; };
    const placed = [], labels = [], unlabeled = [];
    const paths = asset.regions.map(r => new Path2D(r.d));
    const under = (x, y) => {
      for (let i = paths.length - 1; i >= 0; i--) if (ctx.isPointInPath(paths[i], (x - ox) / s, (y - oy) / s)) return regions[i].fill;
      return null;
    };
    const samples = b => [0.15, 0.5, 0.85].flatMap(fx => [0.2, 0.5, 0.8].map(fy => under(b.x + b.w * fx, b.y + b.h * fy)));
    const boxes = (asset.boxes || []).map(b => ({x: ox + b.x * s, y: oy + b.y * s, w: b.w * s, h: b.h * s,
      label: b.label, size: Math.max(10, size - 2)}));
    boxes.forEach(b => placed.push({x: b.x, y: b.y, w: b.w, h: b.h}));
    const legend = [];
    if (spec.legend !== false && steps && nums.length) {
      const row = size + 8, lw = LW, lh = (spec.unit ? row : 0) + (steps + (missing ? 1 : 0)) * row;
      const lx = side ? ox + asset.width * s + 24 : asset.legend === 'left' ? ox : ox + asset.width * s - lw;
      const ly = oy + asset.height * s - lh;
      let y = ly;
      if (spec.unit) { legend.push({kind: 'text', x: lx, y, w: lw, h: row, text: `단위: ${spec.unit}`, size: size - 1, color: ink}); y += row; }
      for (let i = steps - 1; i >= 0; i--) {  // high values on top
        legend.push({kind: 'swatch', x: lx, y: y + 3, w: row - 8, h: row - 8, fill: mix(c0, c1, steps > 1 ? i / (steps - 1) : 1)});
        legend.push({kind: 'text', x: lx + row, y, w: lw - row, h: row, size: size - 1, color: ink,
          text: exact || breaks[i] === breaks[i + 1] ? fmt(breaks[i]) : `${fmt(breaks[i])} – ${fmt(breaks[i + 1])}`});
        y += row;
      }
      if (missing) {
        legend.push({kind: 'swatch', x: lx, y: y + 3, w: row - 8, h: row - 8, fill: empty});
        legend.push({kind: 'text', x: lx + row, y, w: lw - row, h: row, size: size - 1, color: ink, text: '자료 없음'});
      }
      placed.push({x: lx, y: ly, w: lw, h: lh});
    }
    // points: branches, plants, overseas offices. Explicit lat/lon, else a region of this map, else a known city.
    const project = (lon, lat) => {
      const P = asset.proj;
      let x, y;
      if (P.type === 'equalearth') {
        const A1 = 1.340264, A2 = -0.081106, A3 = 0.000893, A4 = 0.003796;
        const t = Math.asin(Math.sqrt(3) / 2 * Math.sin(Math.max(P.latmin, Math.min(P.latmax, lat)) * Math.PI / 180));
        const t2 = t * t, t6 = t2 * t2 * t2;
        x = 2 * Math.sqrt(3) * (lon * Math.PI / 180) * Math.cos(t) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)));
        y = -(t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)));
      } else { x = lon * Math.cos(P.lat0 * Math.PI / 180); y = -lat; }
      let px = (x - P.x0) * P.k, py = (y - P.y0) * P.k;
      for (const sh of P.shifts || []) if (lon >= sh.box[0] && lon <= sh.box[2] && lat >= sh.box[1] && lat <= sh.box[3]) { px += sh.dx; py += sh.dy; }
      return [ox + px * s, oy + py * s];
    };
    const cityIndex = {};
    (asset.cities || []).forEach(c => [c[0], ...c[1]].forEach(a => { cityIndex[a] = c; }));
    const rawPoints = Array.isArray(spec.points) ? spec.points : Object.entries(spec.points || {}).map(([name, value]) => ({name, value}));
    const points = [];
    for (const p of rawPoints) {
      const key = String(p.name).trim();
      let xy = null;
      if (p.lat != null && p.lon != null) xy = project(+p.lon, +p.lat);
      else if (index[key]) { const r = asset.regions.find(x => x.code === index[key]); xy = [ox + r.label[0] * s, oy + r.label[1] * s]; }
      else { const c = cityIndex[key] || cityIndex[key.replace(/(시|군)$/, '')]; if (c) xy = project(c[2], c[3]); }
      if (!xy) { unknown.push(key); continue; }
      points.push({name: p.label || key, value: p.value ?? null, x: xy[0], y: xy[1]});
    }
    const pv = points.map(p => p.value).filter(v => v !== null && isFinite(v));
    const pmax = pv.length ? Math.max(...pv) : 1;
    const pointColor = spec.pointColor || (choropleth ? '#E64D2D' : c1);
    for (const p of points) {
      p.r = p.value !== null && isFinite(p.value) ? 5 + 19 * Math.sqrt(Math.max(p.value, 0) / (pmax || 1)) : 7;
      p.fill = pointColor;
      placed.push({x: p.x - p.r, y: p.y - p.r, w: 2 * p.r, h: 2 * p.r});
    }
    points.sort((a, b) => b.r - a.r);  // big bubbles first, small ones stay visible on top
    for (const p of [...points].sort((a, b) => (b.value ?? 0) - (a.value ?? 0))) {
      const lines = [{text: p.name, bold: true, size}];
      if (p.value !== null && spec.pointValues !== false) lines.push({text: fmt(p.value), bold: false, size: size - 1});
      const w = Math.max(...lines.map(l => width(l.text, l.bold, l.size))) + 4, h = lines.reduce((a, l) => a + l.size * 1.25, 0);
      const spots = [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1]];
      let best = null;
      for (const k of [1, 2, 3]) {
        for (const [dx, dy] of spots) {
          const gx = dx * (p.r + 6 + (k - 1) * 24), gy = dy * (p.r + 4 + (k - 1) * 18);
          const bx = {x: p.x + gx - (dx < 0 ? w : dx === 0 ? w / 2 : 0), y: p.y + gy - (dy < 0 ? h : dy === 0 ? h / 2 : 0), w, h};
          if (bx.x < 0 || bx.y < 0 || bx.x + w > W || bx.y + h > H || placed.some(q => hit(q, bx))) continue;
          // stay near the point, but prefer pale ground over a dark region (a name on navy USA is unreadable)
          const busy = samples(bx).filter(f => f && lum(f) < 0.3).length;
          const score = busy * 10 + k * 3 + spots.findIndex(q => q[0] === dx && q[1] === dy) * 0.1;
          if (!best || score < best.score) best = {bx, k, score};
        }
      }
      if (!best) { unlabeled.push(p.name); continue; }
      placed.push(best.bx);
      const leader = best.k > 1 ? [p.x, p.y, Math.max(best.bx.x, Math.min(p.x, best.bx.x + w)), Math.max(best.bx.y, Math.min(p.y, best.bx.y + h))] : null;
      const back = samples(best.bx).map(f => f || '#FFFFFF');
      const contrast = (a, b) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05);
      const least = c => Math.min(...back.map(f => contrast(c, f)));
      labels.push({...best.bx, lines, color: least('#FFFFFF') > least(ink) ? '#FFFFFF' : ink, leader, code: 'point:' + p.name, align: 'left'});
    }
    for (let i = 0; i < asset.regions.length; i++) {  // provinces first: a city label that collides moves out with a leader
      const r = asset.regions[i], reg = regions[i];
      if (mode === 'none') break;
      if (!asset.labelAll && (values[r.code] === undefined || values[r.code].group)) continue;  // world: valued countries only
      const lines = [];
      if (mode !== 'value') lines.push({text: r.short, bold: true, size});
      if (mode !== 'name' && reg.value !== null && !values[r.code]?.group) lines.push({text: fmt(reg.value), bold: false, size: size - 1});
      if (!lines.length) continue;
      const w = Math.max(...lines.map(l => width(l.text, l.bold, l.size))) + 4, h = lines.reduce((a, l) => a + l.size * 1.25, 0);
      const ax = ox + r.label[0] * s, ay = oy + r.label[1] * s;
      let best = null;
      // a label wider or taller than its region (서울, 인천, 부산 ...) goes out to the side with a leader line
      const fits = w <= r.box[2] * s * 0.85 && h <= r.box[3] * s * 0.85;
      const dirs = [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]];
      const tries = [[0, 0, 0]].concat([1, 2, 3, 4].flatMap(k => dirs.map(([dx, dy]) => [dx * k, dy * k, k])));
      for (const [dx, dy, k] of tries) {
        if (!fits && !k) continue;
        const bx = {x: ax - w / 2 + dx * (w / 2 + 12), y: ay - h / 2 + dy * (h / 2 + 8), w, h};
        if (bx.x < 0 || bx.y < 0 || bx.x + w > W || bx.y + h > H) continue;
        if (placed.some(p => hit(p, bx))) continue;
        if (!k) { best = {bx, moved: false}; break; }
        // moved labels prefer open sea or pale ground; among those, the nearest
        const busy = samples(bx).filter(f => f && lum(f) < 0.6).length, cover = samples(bx).filter(f => f).length;
        const score = busy * 100 + k * 10 + cover;  // avoid dark fills first, then stay close
        if (!best || score < best.score) best = {bx, moved: true, score};
      }
      if (!best && !asset.labelAll) { unlabeled.push(r.short); continue; }  // no free spot: leave it to the legend
      if (!best) best = {bx: {x: ax - w / 2, y: ay - h / 2, w, h}, moved: false};
      placed.push(best.bx);
      // white or ink, whichever keeps more contrast against everything actually behind the label (sea = white)
      const behind = samples(best.bx).map(f => f || '#FFFFFF');
      const ratio = (a, b) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05);
      const worst = c => Math.min(...behind.map(f => ratio(c, f)));
      const color = worst('#FFFFFF') > worst(ink) ? '#FFFFFF' : ink;
      let leader = null;
      if (best.moved) {
        const cx = best.bx.x + w / 2, cy = best.bx.y + h / 2;
        const ex = Math.max(best.bx.x, Math.min(ax, best.bx.x + w)), ey = Math.max(best.bx.y, Math.min(ay, best.bx.y + h));
        leader = [ax, ay, ex === ax && ey === ay ? cx : ex, ex === ax && ey === ay ? cy : ey];
      }
      labels.push({...best.bx, lines, color, leader, code: r.code});
    }
    return {s, ox, oy, font, regions, labels, legend, boxes, unknown, unlabeled, points, title: asset.title, stroke: spec.stroke || '#FFFFFF',
      strokeWidth: spec.strokeWidth ?? 1, map: spec.map || 'korea-sido', unit: spec.unit || '', source: spec.source || ''};
  }

  function draw(el) {
    const node = document.getElementById(el.dataset.source);
    if (!node) return;
    const spec = JSON.parse(node.textContent), L = layout(el, spec), asset = window.PPTKIT_MAPS[L.map];
    el.pptkitMap = L;
    el.querySelectorAll('svg').forEach(n => n.remove());
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('width', '100%'); svg.setAttribute('height', '100%'); svg.style.display = 'block';
    const add = (parent, tag, attrs) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); parent.appendChild(n); return n; };
    const g = add(svg, 'g', {transform: `translate(${L.ox},${L.oy}) scale(${L.s})`});
    asset.regions.forEach((r, i) => add(g, 'path', {d: r.d, fill: L.regions[i].fill, stroke: L.stroke,
      'stroke-width': L.strokeWidth, 'vector-effect': 'non-scaling-stroke', 'stroke-linejoin': 'round'}));
    for (const b of L.boxes) {
      add(svg, 'rect', {x: b.x, y: b.y, width: b.w, height: b.h, fill: 'none', stroke: '#9AA3AD', 'stroke-width': 1});
      add(svg, 'text', {x: b.x + 6, y: b.y + b.size + 4, 'font-size': b.size, fill: '#5B6570', 'font-family': L.font}).textContent = b.label;
    }
    for (const p of L.points || []) add(svg, 'circle', {cx: p.x, cy: p.y, r: p.r, fill: p.fill, stroke: '#FFFFFF', 'stroke-width': 1.5});
    for (const l of L.labels) {
      if (l.leader) add(svg, 'line', {x1: l.leader[0], y1: l.leader[1], x2: l.leader[2], y2: l.leader[3], stroke: '#7A848E', 'stroke-width': 1});
      let y = l.y;
      for (const line of l.lines) {
        y += line.size * 1.25;
        add(svg, 'text', {x: l.align === 'left' ? l.x + 2 : l.x + l.w / 2, y: y - line.size * 0.3,
          'text-anchor': l.align === 'left' ? 'start' : 'middle', 'font-size': line.size,
          'font-weight': line.bold ? 700 : 400, fill: l.color, 'font-family': L.font}).textContent = line.text;
      }
    }
    for (const item of L.legend) {
      if (item.kind === 'swatch') add(svg, 'rect', {x: item.x, y: item.y, width: item.w, height: item.h, fill: item.fill});
      else add(svg, 'text', {x: item.x, y: item.y + item.h * 0.7, 'font-size': item.size, fill: item.color, 'font-family': L.font}).textContent = item.text;
    }
    el.appendChild(svg);
  }

  window.pptkitDrawMaps = () => document.querySelectorAll('[data-pptx="map"]').forEach(draw);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', window.pptkitDrawMaps);
  else window.pptkitDrawMaps();
})();
