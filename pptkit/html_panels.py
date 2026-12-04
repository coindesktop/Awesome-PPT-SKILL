"""`pptkit html panels`: one slide that carries more than one intent, laid out on a shared grid.

A slide may hold a claim and its evidence, two things compared, a short chain (problem, cause, fix) or a summary
with its detail. Each pattern here gives the panels' rectangles on the 1280x720 slide, a header line per panel
(the primary panel ruled in the accent, the others in grey), the words or arrows that say how the panels relate,
and the --left/--top/--width/--height to fill each panel with `pptkit html framework`, a chart or cards. The
secondary colour printed with it keeps supporting frameworks from competing with the main one.
"""
from html import escape

from .html_diagrams import _box, _mix, _text

INK, MUTED, RULE = '#1B2430', '#4E5968', '#C9D1D9'
PATTERNS = {
    'lead': '결론 한 문장(왼쪽 1/3) + 근거 하나(오른쪽 2/3)',
    'main-side': '주 근거(왼쪽 2/3) + 해석·수치(오른쪽 1/3)',
    'side-main': '해석·수치(왼쪽 1/3) + 주 근거(오른쪽 2/3)',
    'split': '같은 기준의 두 대상을 나란히(1:1), 사이에 vs·대신 같은 관계어',
    'flow3': '세 단계 흐름(문제 → 원인 → 대책), 사이에 관계어 화살표',
    'kpi-top': '위에 핵심 수치 띠, 아래 근거 두 칸(한 장 요약)',
    'stack': '위에 넓은 주 근거, 아래 보조 세 칸',
}


def muted(accent):
    """The secondary panels' accent: the same hue pulled toward grey, so it supports instead of competing."""
    return _mix(accent, '#8C96A1', 0.55)


def _rects(pattern, left, top, width, height, n_kpi):
    g = 24
    if pattern == 'lead':
        w = round(width * 0.32)
        return [(left, top, w, height, 'lead'), (left + w + g, top, width - w - g, height, 'main')]  # heads: claim, then evidence
    if pattern in ('main-side', 'side-main'):
        main = round((width - g) * 2 / 3)
        side = width - g - main
        if pattern == 'main-side':
            return [(left, top, main, height, 'main'), (left + main + g, top, side, height, 'side')]
        return [(left + side + g, top, main, height, 'main'), (left, top, side, height, 'side')]
    if pattern == 'split':
        g = 56
        w = (width - g) / 2
        return [(left, top, w, height, 'main'), (left + w + g, top, w, height, 'main')]
    if pattern == 'flow3':
        g = 64
        w = (width - 2 * g) / 3
        return [(left + k * (w + g), top, w, height, 'main' if k == 2 else 'side') for k in range(3)]
    if pattern == 'kpi-top':
        kh = 104
        w = (width - g) / 2
        return ([(left + k * (width + g) / n_kpi, top, (width + g) / n_kpi - g, kh, 'kpi') for k in range(n_kpi)]
                + [(left, top + kh + g, w, height - kh - g, 'main'), (left + w + g, top + kh + g, w, height - kh - g, 'side')])
    if pattern == 'stack':
        th = round(height * 0.56)
        w = (width - 2 * g) / 3
        return [(left, top, width, th, 'main')] + [(left + k * (w + g), top + th + g, w, height - th - g, 'side') for k in range(3)]
    raise ValueError(f'panels 구도는 {", ".join(PATTERNS)} 중 하나입니다.')


def panels(pattern, heads=(), kpis=(), relations=(), left=64, top=170, width=1152, height=480, accent='#164F46'):
    """The HTML fragment: a rule and a header per panel, KPI tiles, relation words; the first comment line lists
    each panel's content box for the parts that fill it."""
    kpis = [[p.strip() for p in str(k).split('|')] + ['', ''] for k in kpis]
    if pattern == 'kpi-top' and not 2 <= len(kpis) <= 4:
        raise ValueError('kpi-top은 --kpi "지표|값|변화"를 2~4개 줍니다.')
    rects = _rects(pattern, left, top, width, height, len(kpis))
    second = muted(accent)
    out, boxes, k_head = [], [], 0
    for n, (x, y, w, h, role) in enumerate(rects):
        if role == 'kpi':
            label, value, delta = kpis[n][:3]
            out.append(_box(x, y, w, h, _mix('#FFFFFF', accent, 0.07), 10))
            out.append(_text(x + 18, y + 14, w - 36, 20, label, 14, MUTED, True))
            out.append(_text(x + 18, y + 38, w - 36, 44, value, 34, INK, True))
            if delta:  # green when it got better: the word decides ("이탈 -5%p 개선"), else the sign
                up = ('개선' in delta or '좋아' in delta) or ('악화' not in delta and not delta.strip().startswith(('-', '−', '▼')))
                out.append(_text(x + 18, y + 80, w - 36, 18, delta, 13, '#17734A' if up else '#B3261E', True))
            continue
        head = heads[k_head] if k_head < len(heads) else ''
        k_head += 1
        primary = role in ('main', 'lead') and pattern != 'split'  # split: two equals, the parts inside carry the emphasis
        if role == 'lead':  # the claim itself, large, against an accent rule as tall as its lines
            claim = head or '결론 한 문장'
            per = max(4, int((w - 24) / (30 * 0.95)))
            lines = min(5, -(-len(claim) // per))
            out.append(_box(x, y, 4, lines * 42 + 6, accent, 2))
            out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{x + 24:.0f}px;top:{y:.0f}px;'
                       f'width:{w - 24:.0f}px;height:{lines * 42 + 6:.0f}px;font-size:30px;line-height:42px;font-weight:700;'
                       f'color:{INK}">{escape(claim)}</p>')
            below = y + lines * 42 + 30
            boxes.append((len(boxes) + 1, 'lead', x + 24, below, w - 24, y + h - below))
            continue
        out.append(_box(x, y, w, 2 if primary else 1.5, accent if primary else RULE))
        if head:
            out.append(_text(x, y + 10, w, 24, head, 16, _mix(accent, INK, 0.3) if primary else INK, True))
        boxes.append((len(boxes) + 1, 'main' if primary else 'side', x, y + 44, w, h - 44))  # KPI tiles are not numbered
    gaps = []
    if pattern == 'flow3':
        gaps = [(rects[k][0] + rects[k][2], rects[k + 1][0]) for k in range(2)]
    elif pattern == 'split':
        gaps = [(rects[0][0] + rects[0][2], rects[1][0])]
    for k, (a, b) in enumerate(gaps):  # how the panels relate, in words, where the eye crosses
        word = relations[k] if k < len(relations) else ('vs' if pattern == 'split' else '그래서')
        cx, cy = (a + b) / 2, (top + height / 2 if pattern == 'split' else top + 22)  # flow: on the header line, where the eye reads
        if pattern == 'split':
            out.append(_box(cx - 20, cy - 20, 40, 40, '#FFFFFF', 20, f';border:1.5px solid {RULE}'))
            out.append(_text(cx - 20, cy - 20, 40, 40, word, 13 if len(word) <= 2 else 11, MUTED, True, 'center'))
        else:
            out.append(f'<div data-pptx="shape" data-shape="arrow-right" style="position:absolute;left:{cx - 16:.0f}px;'
                       f'top:{cy - 10:.0f}px;width:32px;height:20px;background:{_mix(accent, "#FFFFFF", 0.35)};--tip:12px"></div>')
            out.append(_text(cx - (b - a) / 2, cy + 14, b - a, 20, word, 12, MUTED, True, 'center'))
    plan = '; '.join(f'{n} {role} --left {x:.0f} --top {y:.0f} --width {w:.0f} --height {h:.0f}' for n, role, x, y, w, h in boxes)
    hints = [f'<!-- panel {n} ({w:.0f}x{h:.0f}) fits: facts {" ".join(fits(w, h))} -->' for n, role, x, y, w, h in boxes]
    return '\n'.join([f'<!-- panel {pattern}: {plan}; secondary accent {second} -->'] + hints + out)


def fits(w, h):
    """Frameworks measured to fit a panel of about this size without overflow (pptkit/panel_fit.json, made by
    scripts/build_panel_fit.py): the measured size no larger than this panel, closest in area."""
    import json
    from pathlib import Path
    try:
        table = json.loads((Path(__file__).parent / 'panel_fit.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    sizes = [(int(k.split('x')[0]), int(k.split('x')[1]), k) for k in table]
    under = [t for t in sizes if t[0] <= w + 4 and t[1] <= h + 4]
    if not under:
        return []
    return [k.replace('priority-rice', 'priority(RICE)') for k in table[max(under, key=lambda t: t[0] * t[1])[2]]]


def facts(items, left=64, top=170, width=360, height=480, accent='#164F46'):
    """Big numbers that read a panel: "48%|첫 주문 전 이탈" stacked, the first in the accent, a hairline between.
    The value says how much, the line says of what and compared with what."""
    rows = [[p.strip() for p in str(i).split('|')] + [''] for i in items]
    if not rows:
        raise ValueError('facts는 "값|설명"을 하나 이상 줍니다(예: "48%|첫 주문 전 이탈").')
    rh = min(124, height / len(rows))
    size = 40 if rh >= 110 else 32 if rh >= 88 else 26
    out = [f'<!-- facts: {len(rows)} -->']
    if rh < size + 54:  # short rows: the number and its line side by side
        size = max(14, min(26, rh * 0.55))
        vw = max(len(v) for v, *_ in rows) * size * 0.62 + 12
        for k, (value, label, *_) in enumerate(rows):
            y = top + k * rh
            if k:
                out.append(_box(left, y, width, 1, RULE))
            out.append(_text(left, y, vw, rh, value, size, accent if k == 0 else INK, True))
            out.append(_text(left + vw + 8, y, width - vw - 8, rh, label, max(11, min(14, size * 0.6)), MUTED))
        return '\n'.join(out)
    for k, (value, label, *_) in enumerate(rows):
        y = top + k * rh
        if k:
            out.append(_box(left, y, width, 1, RULE))
        out.append(_text(left, y + 12, width, size + 8, value, size, accent if k == 0 else INK, True))
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{left:.0f}px;top:{y + size + 24:.0f}px;'
                   f'width:{width:.0f}px;height:{rh - size - 32:.0f}px;font-size:15px;line-height:21px;color:{MUTED}">'
                   f'{escape(label)}</p>')
    return '\n'.join(out)


def guide():
    lines = ['한 장에 의도가 둘 이상일 때의 구도(pptkit html panels <구도> --heads "머리말" ...):']
    lines += [f'  {k}: {v}' for k, v in PATTERNS.items()]
    lines.append('주 패널은 강조색, 보조 패널은 출력된 secondary accent를 --accent로. 판단 기준: references/multi-intent.md')
    return '\n'.join(lines)
