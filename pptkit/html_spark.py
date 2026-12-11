"""Small trends where a number sits: `pptkit html spark 12,15,14,19,23` and `pptkit html stat …`.

spark: a sparkline (line, area, bars or win/loss) as an editable PowerPoint freeform, with a dot on the last (or the
highest, lowest) point and an optional band for the normal range. It goes in a table cell, beside a big number or
on a card.
stat: a row of KPI cards (label, value, change against the previous period with an up/down mark, a sparkline),
given as "label|value|change|series" or computed from a table (`--data sales.csv`: every measure's latest value,
its change and its trend, in the deck's accent). A change is green when it is good: for costs, returns, churn
and defects (or --down-good) a fall is good.
"""
import re

from .html_deco import _fill, _label, _measure, _n, _stroke, _vector

GOOD, BAD = '#1E7F4F', '#C2362B'
GOOD_DARK, BAD_DARK = '#5FD38F', '#FF8A80'
DOWN_GOOD = re.compile(r'(비용|원가|반품|환불|이탈|해지|불량|결함|사고|민원|대기|지연|오류|장애|cost|churn|return|defect|error|latency)', re.I)


def _values(values):
    if isinstance(values, str):
        values = [v for v in re.split(r'[\s,;]+', values) if v]
    out = []
    for v in values:
        try:
            out.append(float(str(v).replace(',', '')))
        except ValueError:
            raise ValueError(f'스파크라인 값은 숫자입니다: {v}')
    if len(out) < 2:
        raise ValueError('스파크라인에는 값이 둘 이상 필요합니다(예: 12,15,14,19).')
    return out


def spark(values, left=0, top=0, width=160, height=40, color='#1F3A68', kind='line', dot='last', band=None, stroke=2.5):
    """One sparkline. kind: line, area, bar, winloss. dot: last, max, min, ends or none. band: (low, high)."""
    vals = _values(values)
    lo, hi = min(vals), max(vals)
    if band:
        lo, hi = min(lo, band[0]), max(hi, band[1])
    pad = stroke + 3 if kind in ('line', 'area') else 0
    span = (hi - lo) or 1
    n = len(vals)
    x = lambda i: pad + (width - 2 * pad) * (i / (n - 1) if n > 1 else 0.5)
    y = lambda v: pad + (height - 2 * pad) * (1 - (v - lo) / span)
    paths = []
    if band:
        paths.append(_fill(f'M0 {_n(y(band[1]))}H{_n(width)}V{_n(y(band[0]))}H0Z', color, 0.12))
    if kind in ('line', 'area'):
        pts = [(x(i), y(v)) for i, v in enumerate(vals)]
        line = 'M' + ' L'.join(f'{_n(a)} {_n(b)}' for a, b in pts)
        if kind == 'area':
            paths.append(_fill(line + f' L{_n(pts[-1][0])} {_n(height)} L{_n(pts[0][0])} {_n(height)} Z', color, 0.16))
        paths.append(_stroke(line, color, stroke))
        picks = {'last': [n - 1], 'max': [vals.index(max(vals))], 'min': [vals.index(min(vals))], 'ends': [0, n - 1],
                 'none': []}.get(dot)
        if picks is None:
            raise ValueError('--dot은 last, max, min, ends, none 중 하나입니다.')
        r = stroke + 1.5
        for i in picks:
            cx, cy = pts[i]
            paths.append(_fill(f'M{_n(cx - r)} {_n(cy)}A{_n(r)} {_n(r)} 0 1 0 {_n(cx + r)} {_n(cy)}A{_n(r)} {_n(r)} 0 1 0 {_n(cx - r)} {_n(cy)}Z', color))
    elif kind in ('bar', 'winloss'):
        gap = max(1.5, width / n * 0.25)
        bw = (width - gap * (n - 1)) / n
        if kind == 'winloss':
            mid = height / 2
            for i, v in enumerate(vals):
                if v == 0:
                    continue
                bx = i * (bw + gap)
                top_, h_ = (mid - height * 0.42, height * 0.42) if v > 0 else (mid, height * 0.42)
                paths.append(_fill(f'M{_n(bx)} {_n(top_)}h{_n(bw)}v{_n(h_)}h{_n(-bw)}Z', color if v > 0 else BAD))
        else:
            base = min(0, lo)
            yb = lambda v: height * (1 - (v - base) / ((hi - base) or 1))
            for i, v in enumerate(vals):
                bx, ty = i * (bw + gap), yb(max(v, base))
                last = i == n - 1
                paths.append(_fill(f'M{_n(bx)} {_n(ty)}h{_n(bw)}V{_n(height)}h{_n(-bw)}Z', color, 1.0 if last else 0.45))
    else:
        raise ValueError('--kind는 line, area, bar, winloss 중 하나입니다.')
    return _vector(kind, left, top, width, height, paths, label=f'추세 {vals[0]:g} → {vals[-1]:g}', tag='spark')


def _change(text):
    m = re.search(r'([+-]?\d[\d,]*(?:\.\d+)?)', str(text or ''))
    return float(m.group(1).replace(',', '')) if m else None


def _triangle(x, y, size, up, color):
    d = (f'M{_n(size / 2)} 0L{_n(size)} {_n(size)}H0Z' if up else f'M0 0H{_n(size)}L{_n(size / 2)} {_n(size)}Z')
    return _vector('up' if up else 'down', x, y, size, size, [_fill(d, color)], tag='spark')


def stat_cards(items, left=64, top=170, width=1152, height=176, color='#1F3A68', dark=False, down_good=False, gap=24):
    """items: [(label, value, change, series)], one card each across the area."""
    from .html_deco import _mix
    if not items:
        raise ValueError('카드가 없습니다. "라벨|값|증감|1,2,3" 형식이거나 --data 자료를 주세요.')
    n = len(items)
    w = (width - gap * (n - 1)) / n
    ink, muted = ('#F3F5F7', '#B5BAC2') if dark else ('#1B2430', '#5B6573')
    panel = _mix(color, '#161817' if dark else '#FFFFFF', 0.86 if dark else 0.93)
    from .html_theme import _readable
    good_c, bad_c = (GOOD_DARK, BAD_DARK) if dark else (_readable(GOOD, panel), _readable(BAD, panel))
    out = []
    for i, (label, value, change, series) in enumerate(items):
        x = left + i * (w + gap)
        out.append(f'<div data-pptx="shape" style="position:absolute;left:{x:.0f}px;top:{top:.0f}px;width:{w:.0f}px;'
                   f'height:{height:.0f}px;background:{panel};border-radius:12px"></div>')
        out.append(_label(x + 24, top + 20, w - 48, 22, label, 16, muted, True, 'left'))
        size = 40
        while size > 24 and _measure(value, size, True) > w - 48:
            size -= 2
        out.append(_label(x + 24, top + 50, w - 48, size * 1.25, value, size, ink, True, 'left'))
        c = _change(change)
        used = 0
        if change:
            better = c is None or c == 0 or ((c > 0) != (down_good or bool(DOWN_GOOD.search(str(label)))))
            tone = muted if c in (None, 0) else (good_c if better else bad_c)
            ty = top + height - 44
            if c:
                out.append(_triangle(x + 24, ty + 5, 12, c > 0, tone))
            used = (20 if c else 0) + _measure(change, 16, True)
            out.append(_label(x + (44 if c else 24), ty, used + 8, 22, change, 16, tone, True, 'left'))
        if series:  # the trend takes the room the change leaves, at most 180px
            sw = min(180, w - 48 - used - 20)
            if sw >= 48:
                out.append(spark(series, x + w - 24 - sw, top + height - 64, sw, 40, color))
    return '\n'.join(out)


def from_data(path, val=None, time=None, top=4):
    """Cards for a table: the main measure first, then the others; each its latest value, change against the
    previous period, and the trend over all periods."""
    from . import data
    from .kpi import _f, _sign, analyse
    r = analyse(path, val, time)
    t, periods = r['t'], r['periods']
    if not t or len(periods) < 2:
        raise ValueError('지표 카드는 기간 열이 있고 기간이 둘 이상인 자료에서 만듭니다(pptkit kpi로 확인).')
    df = data.load(path)
    items = []
    for m in ([r['main']] + [c for c in r['measures'] if c != r['main']])[:top]:
        s = df.groupby(t)[m].sum().reindex(periods)
        prev, last = s.iloc[-2], s.iloc[-1]
        ch = (last - prev) / abs(prev) * 100 if prev else None
        items.append((f'{m} · {periods[-1]} (직전 대비)', _f(last), _sign(ch) if ch is not None else '', [float(v) for v in s]))
    return items, r


def stat(items=None, data_path=None, val=None, time=None, left=64, top=170, width=1152, height=176, color=None, deck=None,
         down_good=False):
    from .html_accent import accent, deck_dark
    hexa, origin = accent(color, deck)
    dark = bool(deck_dark(deck)) if deck else False
    note = ''
    if data_path:
        parsed, r = from_data(data_path, val, time)
        note = f'<!-- stat from {r["name"]}: 숫자는 자료에서 계산했습니다. 새 자료면 다시 실행하세요 -->\n'
    else:
        parsed = []
        for item in items or []:
            p = [x.strip() for x in str(item).split('|')] + ['', '', '']
            parsed.append((p[0], p[1], p[2], _values(p[3]) if p[3] else None))
    return note + f'<!-- stat cards: accent {hexa} from {origin} -->\n' + stat_cards(
        parsed, left, top, width, height, hexa, dark, down_good)
