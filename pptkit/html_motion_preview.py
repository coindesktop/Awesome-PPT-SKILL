"""`pptkit html motion deck.html`: see a deck's animations without PowerPoint.

The browser plays each animated slide by the same clicks and timing the build writes (steps, "2+" cascades, the
opening group, durations and delays): a GIF per slide (motion/slide-NN.gif) and one storyboard of how every animated
slide looks after each click (motion/storyboard.png). The effects are drawn as close as CSS allows (a fade is a fade, a
fly comes from the slide's edge, a path is followed point by point); PowerPoint's own easing differs a little, so judge
order, rhythm and what each click shows here, and the final polish in the slide show. It also names motion that tends to
hurt a talk: too many clicks on one slide, too many kinds of effect, a path that ends off the slide, an emphasis or exit
before the element has come in, an effect slower than two seconds.
"""
from pathlib import Path

from .html_motion import DUR, clicks, path_end

COLLECT = r"""() => [...document.querySelectorAll('section.slide')].map((slide, s) => {
  const base = slide.getBoundingClientRect();
  const els = [...slide.querySelectorAll('[data-pptx]')].filter(el => !el.parentElement.closest('[data-pptx="text"],[data-pptx="table"],[data-pptx="chart"]'));
  const out = [];
  els.forEach((el, i) => {
    const d = el.dataset;
    if (!(d.anim || d.emph || d.exit || d.path)) return;
    el.setAttribute('data-motion-id', `${s}-${i}`);
    const r = el.getBoundingClientRect();
    out.push({id: `${s}-${i}`, kind: d.pptx, inShape: !!d.in, anim: d.anim || null, emph: d.emph || null, exit: d.exit || null, path: d.path || null,
      step: d.step ?? null, emphStep: d.emphStep ?? null, exitStep: d.exitStep ?? null, pathStep: d.pathStep ?? null,
      dur: d.dur ? +d.dur : null, delay: d.delay ? +d.delay : 0, pathDur: d.pathDur ? +d.pathDur : null, dir: d.dir || null,
      by: d.by || null, letters: (el.textContent || '').replace(/\s/g, '').length, timer: el.hasAttribute('data-timer'),
      box: {x: r.left - base.left, y: r.top - base.top, w: r.width, h: r.height}});
  });
  return {index: s, transition: slide.dataset.transition || '', dir: slide.dataset.dir || '', moves: out};
})"""

# Poses every animated element of one slide at a moment: plays[i] = {id, cls, effect, t0, dur, dir, path, box}
POSE = r"""([slideIndex, plays, now]) => {
  const slide = document.querySelectorAll('section.slide')[slideIndex];
  const W = 1280, H = 720, ease = p => 1 - Math.pow(1 - p, 2);
  const byId = {};
  for (const p of plays) (byId[p.id] = byId[p.id] || []).push(p);
  for (const [id, list] of Object.entries(byId)) {
    const el = slide.querySelector(`[data-motion-id="${id}"]`);
    if (!el) continue;
    let opacity = 1, tx = 0, ty = 0, scale = 1, rot = 0, clip = 'none', hidden = false;
    const entr = list.find(p => p.cls === 'entr');
    if (entr && now < entr.t0) hidden = true;
    for (const p of list) {
      if (now < p.t0) continue;
      const raw = p.dur > 0 ? Math.min(1, (now - p.t0) / p.dur) : 1, k = ease(raw), b = p.box;
      const off = d => d === 'left' ? [-(b.x + b.w), 0] : d === 'right' ? [W - b.x, 0] : d === 'up' ? [0, -(b.y + b.h)] : [0, H - b.y];
      const side = {left: `inset(0 ${100 - k * 100}% 0 0)`, right: `inset(0 0 0 ${100 - k * 100}%)`,
                    up: `inset(0 0 ${100 - k * 100}% 0)`, down: `inset(${100 - k * 100}% 0 0 0)`};
      if (p.cls === 'entr') {
        if (p.effect === 'fade') opacity = k;
        if (p.effect === 'rise') { opacity = k; ty += (1 - k) * 72; }
        if (p.effect === 'zoom') { opacity = k; scale *= Math.max(0.01, k); }
        if (p.effect === 'fly') { const [x, y] = off(p.dir || 'down'); tx += x * (1 - k); ty += y * (1 - k); }
        if (p.effect === 'wipe') clip = side[p.dir || 'left'];
        if (p.effect === 'type' || p.by) clip = `inset(0 ${100 - raw * 100}% 0 0)`;
      } else if (p.cls === 'emph') {
        if (p.effect === 'pulse') scale *= 1 + 0.05 * Math.sin(Math.PI * raw);
        if (p.effect === 'grow') scale *= 1 + 0.15 * k;
        if (p.effect === 'spin') rot += 360 * k;
        if (p.effect === 'teeter') rot += 4 * Math.sin(raw * Math.PI * 4) * (1 - raw);
        if (p.effect === 'dim') opacity *= 1 - 0.6 * k;
      } else if (p.cls === 'path') {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        svg.setAttribute('d', p.path);
        const pt = svg.getPointAtLength(svg.getTotalLength() * k);
        tx += pt.x; ty += pt.y;
      } else if (p.cls === 'exit') {
        if (raw >= 1) hidden = true;
        if (p.effect === 'fade') opacity *= 1 - k;
        if (p.effect === 'zoom') { opacity *= 1 - k; scale *= Math.max(0.01, 1 - k); }
        if (p.effect === 'fly') { const [x, y] = off(p.dir || 'down'); tx += x * k; ty += y * k; }
        if (p.effect === 'wipe') clip = side[p.dir || 'left'].replace(/[\d.]+%/, m => `${100 - parseFloat(m)}%`);
        if (p.effect === 'disappear') hidden = true;
      }
    }
    el.style.visibility = hidden ? 'hidden' : 'visible';
    el.style.opacity = String(opacity);
    el.style.transformOrigin = 'center center';
    el.style.transform = `translate(${tx}px, ${ty}px) scale(${scale}) rotate(${rot}deg)`;
    el.style.clipPath = clip;
  }
}"""


def _moves(m, preview=False):
    """The element's moves as the build plays them (same keys as html_motion.moves_of)."""
    def step(v):
        if v in (None, ''):
            return None, False
        return int(str(v).rstrip('+')), str(v).endswith('+')
    out = []
    for cls, effect, key in (('entr', m['anim'], 'step'), ('emph', m['emph'], 'emphStep'),
                             ('path', 'path' if m['path'] else None, 'pathStep'), ('exit', m['exit'], 'exitStep')):
        if not effect:
            continue
        s, after = step(m[key])
        dur = m['pathDur'] if cls == 'path' else m['dur']
        dur = dur if dur is not None else DUR[effect]
        if m.get('timer') and preview:  # a ten-minute timer plays in three seconds in the GIF and the storyboard
            dur = min(dur, 3000)
        out.append({'id': m['id'], 'kind': m.get('kind'), 'cls': cls, 'effect': effect, 'step': s, 'after': after,
                    'dur': dur, 'delay': m['delay'] if cls == 'entr' else 0, 'timer': bool(m.get('timer')),
                    'dir': m['dir'], 'by': m['by'] if cls == 'entr' else None, 'path': m['path'], 'box': m['box'],
                    'letters': m['letters']})
    return out


def _span(move):
    if move['effect'] == 'type' or (move.get('by') and move['cls'] == 'entr'):
        return move['delay'] + max(move['dur'], move['letters'] * 50)
    return move['delay'] + move['dur']


def schedule(moves):
    """[(label, [(move, start ms within the click)], length ms)] by click, as html_motion.timing groups them."""
    out = []
    for key, group in clicks(moves):
        seg_start, seg_len, plays = 0, 0, []
        for i, m in enumerate(group):
            if i and m.get('after'):
                seg_start += seg_len
                seg_len = 0
            plays.append((m, seg_start + m['delay']))
            seg_len = max(seg_len, _span(m))
        out.append(('자동' if key == 0 else '클릭', plays, seg_start + seg_len))
    return out


def notes(n, moves, sched):
    """Motion that tends to hurt a talk, for slide n."""
    out = []
    n_clicks = sum(1 for label, _, _ in sched if label == '클릭')
    if n_clicks > 7:
        out.append(f'S{n}: 클릭이 {n_clicks}번입니다. 함께 나올 것은 같은 step으로 묶고, 이어서 나올 것은 "3+"처럼 붙이세요.')
    line = lambda m: m.get('kind') == 'vector' or min(m['box']['w'], m['box']['h']) <= 8  # a wipe that draws a line is not a style
    kinds = {m['effect'] for m in moves if m['cls'] == 'entr' and m['effect'] != 'appear' and not (m['effect'] == 'wipe' and line(m))}
    if len(kinds) > 2:
        out.append(f'S{n}: 등장 효과가 {len(kinds)}가지({", ".join(sorted(kinds))})입니다. 한 장에서는 한두 가지로 맞추세요.')
    for m in moves:
        if m['cls'] == 'path':
            x, y = path_end(m['path'])
            b = m['box']
            if b['x'] + x < -b['w'] / 2 or b['x'] + x > 1280 - b['w'] / 2 or b['y'] + y < -b['h'] / 2 or b['y'] + y > 720 - b['h'] / 2:
                out.append(f'S{n}: 경로가 슬라이드 밖에서 끝납니다(끝 {b["x"] + x:.0f}, {b["y"] + y:.0f}px).')
        if m['dur'] > 2000 and m['cls'] != 'path' and not m.get('timer'):
            out.append(f'S{n}: {m["effect"]} 효과가 {m["dur"] / 1000:.1f}초입니다. 발표에서는 0.3~0.8초가 알맞습니다.')
    entr = {m['id']: m['step'] for m in moves if m['cls'] == 'entr' and m['step'] is not None}
    for m in moves:
        if m['cls'] in ('emph', 'exit', 'path') and m['id'] in entr and m['step'] is not None and m['step'] < entr[m['id']]:
            out.append(f'S{n}: 나오기 전에 {"강조" if m["cls"] == "emph" else "퇴장" if m["cls"] == "exit" else "이동"}합니다'
                       f'(등장 {entr[m["id"]]}, {m["cls"]} {m["step"]}).')
    return list(dict.fromkeys(out))


def deck_notes(data):
    """The motion check for `preview` and `build`, from the extracted deck (no extra browser pass)."""
    out = []
    for n, slide in enumerate(data['slides'], 1):
        moves = []
        for k, e in enumerate(slide['entries']):
            m = e.get('motion')
            if not m or e.get('into'):  # a text written in a box moves with the box
                continue
            moves += _moves({'id': f'{n}-{k}', 'kind': e['kind'], 'anim': m.get('anim'), 'emph': m.get('emph'), 'exit': m.get('exit'),
                             'path': m.get('path'), 'step': m.get('step'), 'emphStep': m.get('emphStep'),
                             'exitStep': m.get('exitStep'), 'pathStep': m.get('pathStep'), 'dur': m.get('dur'),
                             'delay': m.get('delay', 0), 'pathDur': m.get('pathDur'), 'dir': m.get('dir'), 'by': m.get('by'),
                             'letters': 0, 'box': e['box'], 'timer': m.get('timer')})
        if moves:
            out += notes(n, moves, schedule(moves))
    return out


def motion_preview(deck, out=None, fps=10, only=None):
    from PIL import Image, ImageDraw, ImageFont
    from .html_deck import _playwright
    deck = Path(deck).resolve()
    out = Path(out) if out else deck.with_name(deck.stem + '.motion')
    out.mkdir(parents=True, exist_ok=True)
    lines, rows, warn = [], [], []
    with _playwright()() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={'width': 1280, 'height': 720}, device_scale_factor=0.5)
            page.goto(deck.as_uri(), wait_until='load')
            page.evaluate('async () => { await document.fonts.ready; }')
            slides = page.evaluate(COLLECT)
            shots = page.locator('section.slide')
            for s in slides:
                n = s['index'] + 1
                if not s['moves'] or (only and n not in only):
                    continue
                moves = [mv for m in s['moves'] for mv in _moves(m, preview=True)]
                counted = [mv for m in s['moves'] if not m['inShape'] for mv in _moves(m, preview=True)]  # a text in its box moves with it
                sched = schedule(moves)
                warn += notes(n, counted, sched)
                # absolute time: each click starts after the previous click's motion has settled and a short pause
                plays, t, marks = [], 0, []
                for label, group, length in sched:
                    for m, start in group:
                        plays.append({**m, 't0': t + start})
                    marks.append((label, t, t + length))
                    t += length + 600
                frames, durations, ends = [], [], []
                target = shots.nth(s['index'])

                def grab(now, hold):
                    page.evaluate(POSE, [s['index'], plays, now])
                    frames.append(Image.open(__import__('io').BytesIO(target.screenshot(animations='disabled'))).convert('RGB'))
                    durations.append(hold)
                if not any(label == '자동' for label, _, _ in sched):
                    grab(-1, 700)
                    ends.append(('시작', frames[-1]))
                click_no = 0
                for label, start, end in marks:
                    steps = max(2, int((end - start) / 1000 * fps))
                    for k in range(1, steps + 1):
                        grab(start + (end - start) * k / steps, int(1000 / fps))
                    durations[-1] = 900
                    click_no += label == '클릭'
                    ends.append((f'클릭 {click_no}' if label == '클릭' else '열릴 때', frames[-1]))
                gif = out / f'slide-{n:02d}.gif'
                frames[0].save(gif, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
                rows.append((n, s['transition'], ends))
                n_clicks = sum(1 for label, _, _ in sched if label == '클릭')
                kinds = sorted({m['effect'] for m in counted})
                lines.append(f'S{n}: 클릭 {n_clicks}번' + (' · 열리자마자 1묶음' if any(l == '자동' for l, *_ in sched) else '')
                             + f' · 효과 {len(counted)}개({", ".join(kinds)})' + (f' · 전환 {s["transition"]}' if s['transition'] else '')
                             + f' → {gif.name}')
        finally:
            browser.close()
    if not rows:
        return '움직임이 있는 장이 없습니다(data-anim·data-emph·data-path·data-exit).'
    # storyboard: one row per animated slide, its state after each click
    tw, th, pad, head = 320, 180, 16, 28
    cols = max(len(e) for _, _, e in rows)
    board = Image.new('RGB', (pad + cols * (tw + pad) + 60, pad + len(rows) * (th + head + pad)), (236, 238, 233))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype(str(Path(__file__).parent / 'html_runtime' / 'system' / 'fonts' / 'Pretendard-Bold.otf'), 16)
    except OSError:
        font = ImageFont.load_default()
    for r, (n, trans, ends) in enumerate(rows):
        y = pad + r * (th + head + pad)
        draw.text((pad, y + 4), f'S{n} {ends[0][0]}' + (f' · 전환 {trans}' if trans else ''), fill=(32, 34, 31), font=font)
        for c, (label, im) in enumerate(ends):
            x = pad + c * (tw + pad)
            board.paste(im.resize((tw, th)), (x, y + head))
            if c:  # the row's own label sits over the first column's head
                draw.text((x, y + 4), label, fill=(185, 54, 26), font=font)
    board.save(out / 'storyboard.png')
    return '\n'.join([f'움직임 미리보기 → {out}/ (장마다 GIF, 클릭별 장면 storyboard.png)'] + lines
                     + [f'모션 점검 {w}' for w in warn]
                     + ['GIF는 순서·리듬·클릭마다 보이는 것을 보는 용도입니다. 가속·감속은 PowerPoint 슬라이드 쇼에서 최종 확인하세요.'])
