"""Schedule (Gantt) and organisation charts from a CSV, as editable contract HTML.

`pptkit html gantt plan.csv` and `pptkit html org team.csv` print shapes and text boxes placed to the pixel, so the
two slides every proposal needs (추진 일정, 추진 체계) come out editable in PowerPoint and match the browser preview.
"""
import math
import re
from datetime import date, timedelta
from html import escape

PALETTE = ['#1F3A68', '#E64D2D', '#164F46', '#8A5A00', '#5B4B8A', '#2F6F9F']
COLS = {
    'task': ['과제', '작업', '업무', '항목', '내용', 'task', 'name', '활동'],
    'start': ['시작', '시작일', '착수', 'start', 'from', '시작월'],
    'end': ['종료', '종료일', '완료', '마감', 'end', 'to', 'finish', '종료월'],
    'owner': ['담당', '담당자', '담당부서', '주관', 'owner'],
    'group': ['구분', '단계', '분류', 'phase', 'group', '단위'],
    'milestone': ['마일스톤', 'milestone', '이정표'],
    'name': ['이름', '성명', '조직', '부서', '팀', 'name', '명칭'],
    'title': ['직책', '직위', '역할', 'title', 'role', '직급'],
    'parent': ['상위', '상위조직', '보고', '소속', 'parent', 'reports_to', 'manager'],
}


def _col(df, key, required=True):
    for c in df.columns:
        if str(c).strip().lower() in COLS[key]:
            return c
    if required:
        raise ValueError(f"'{COLS[key][0]}' 열이 필요합니다({', '.join(COLS[key][:4])} 중 하나). 열: {', '.join(map(str, df.columns))}")
    return None


def _date(v, end=False):
    """2027-03-15 / 2027.03.15 / 2027-03 / 2027.3 / 2027년 3월 -> date (a bare month means its first day, or its
    last day for an end date)."""
    s = re.sub(r'[년월일./\s]+', '-', str(v).strip()).strip('-')
    parts = [int(p) for p in s.split('-') if p.isdigit()]
    if len(parts) < 2:
        raise ValueError(f'날짜를 읽지 못했습니다: {v} (예: 2027-03-15, 2027-03)')
    y, m = parts[0] + (2000 if parts[0] < 100 else 0), parts[1]
    if len(parts) >= 3:
        return date(y, m, parts[2])
    if end:
        return date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return date(y, m, 1)


def _text(x, y, w, h, text, size, color='#1B2430', bold=False, align='left', extra=''):
    """One line of text centred in the slot (x, y, w, h): the box is as tall as the line, not the slot, so the
    glyphs sit in the same place in the browser and in PowerPoint."""
    weight = 'font-weight:700;' if bold else ''
    lh = round(size * 1.35)
    top = y + max(0, (h - lh) / 2)
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{top:.0f}px;width:{w:.0f}px;'
            f'height:{lh}px;font-size:{size}px;line-height:{lh}px;color:{color};{weight}text-align:{align}{extra}">'
            f'{escape(str(text))}</p>')


def _box(x, y, w, h, color, radius=0, extra=''):
    return (f'<div data-pptx="shape" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{max(w, 1):.0f}px;'
            f'height:{max(h, 1):.0f}px;background:{color};border-radius:{radius:.0f}px{extra}"></div>')


def _units(first, last, unit):
    """(start, end, label) per column of the time axis."""
    out = []
    if unit == 'week':
        d = first - timedelta(days=first.weekday())
        while d <= last:
            out.append((d, d + timedelta(days=6), f'{d.month}/{d.day}'))
            d += timedelta(days=7)
        return out
    step = 3 if unit == 'quarter' else 1
    y, m = first.year, ((first.month - 1) // step) * step + 1
    while date(y, m, 1) <= last:
        ny, nm = (y + (m + step - 1) // 12, (m + step - 1) % 12 + 1)
        end = date(ny, nm, 1) - timedelta(days=1)
        out.append((date(y, m, 1), end, f'{(m - 1) // 3 + 1}분기' if unit == 'quarter' else f'{m}월'))
        y, m = ny, nm
    return out


def gantt(df, left=64, top=150, width=1152, height=None, unit=None, start=None, end=None, today=None, accent=None):
    t, s, e = _col(df, 'task'), _col(df, 'start'), _col(df, 'end')
    o, g, ms = _col(df, 'owner', False), _col(df, 'group', False), _col(df, 'milestone', False)
    rows = []
    for _, r in df.iterrows():
        if str(r[t]).strip() in ('', 'nan'):
            continue
        a = _date(r[s])
        b = _date(r[e], end=True) if str(r[e]).strip() not in ('', 'nan') else a
        mark = (ms is not None and str(r[ms]).strip().lower() in ('1', 'y', 'yes', 'true', 'o', '●', '◆', '예')) or a == b
        rows.append({'task': str(r[t]).strip(), 'a': a, 'b': b, 'owner': str(r[o]).strip() if o is not None and str(r[o]) != 'nan' else '',
                     'group': str(r[g]).strip() if g is not None and str(r[g]) != 'nan' else '', 'mark': mark})
    if not rows:
        raise ValueError('일정 행이 없습니다.')
    first = _date(start) if start else min(r['a'] for r in rows)
    last = _date(end, end=True) if end else max(r['b'] for r in rows)
    span = (last - first).days + 1
    unit = unit or ('week' if span <= 70 else 'month' if span <= 400 else 'quarter')
    cols = _units(first, last, unit)
    t0, t1 = cols[0][0], cols[-1][1]
    days = (t1 - t0).days + 1
    groups = list(dict.fromkeys(r['group'] for r in rows if r['group']))
    colours = ([accent] if accent else []) + [c for c in PALETTE if c.lower() != (accent or '').lower()]
    colour = {grp: colours[i % len(colours)] for i, grp in enumerate(groups)}
    has_owner = any(r['owner'] for r in rows)
    label_w = width * (0.30 if has_owner else 0.26)
    owner_w = width * 0.11 if has_owner else 0
    tx, tw = left + label_w + owner_w, width - label_w - owner_w
    head = 46 if unit != 'quarter' else 34
    lines = len(rows) + len(groups)
    row_h = min(44, ((height or 520) - head) / max(lines, 1))
    size = 16 if row_h >= 36 else 14 if row_h >= 28 else 12
    x_of = lambda d: tx + (d - t0).days / days * tw
    out = [f'<!-- gantt {len(rows)} tasks, {unit}, {t0:%Y-%m-%d}..{t1:%Y-%m-%d} -->']
    # header: years over months (or months for weeks), unit labels, rule
    years = {}
    for a, b, _ in cols:
        years.setdefault(a.year if unit != 'week' else (a.year, a.month), []).append((a, b))
    for key, spans in years.items():
        x0, x1 = x_of(spans[0][0]), x_of(spans[-1][1] + timedelta(days=1))
        label = f'{key}년' if unit != 'week' else f'{key[0]}.{key[1]}'
        out.append(_text(x0 + 4, top, x1 - x0 - 4, 18, label, 12, '#5B6570', True))
    for a, b, label in cols:
        x0, x1 = x_of(a), x_of(b + timedelta(days=1))
        out.append(_text(x0, top + 20, x1 - x0, 22, label, 13 if (x1 - x0) > 34 else 11, '#1B2430', False, 'center'))
    out.append(_text(left, top + 20, label_w, 22, '과제', 13, '#5B6570', True))
    if has_owner:
        out.append(_text(left + label_w, top + 20, owner_w, 22, '담당', 13, '#5B6570', True))
    body_top = top + head
    body_h = row_h * lines
    out.append(_box(left, body_top - 1, width, 2, '#1B2430'))
    for a, b, _ in cols[1:]:  # unit gridlines
        out.append(_box(x_of(a), body_top + 1, 1, body_h, '#E3E7EC'))
    y = body_top + 1
    current = None
    for i, r in enumerate(sorted(rows, key=lambda r: groups.index(r['group']) if r['group'] else 0) if groups else rows):
        if r['group'] and r['group'] != current:
            current = r['group']
            out.append(_box(left, y, width, row_h, '#F3F5F8'))
            out.append(_box(left, y + row_h * 0.25, 4, row_h * 0.5, colour[current]))
            out.append(_text(left + 12, y, label_w - 12, row_h, current, size, '#1B2430', True))
            y += row_h
        out.append(_text(left + (12 if groups else 0), y, label_w - (16 if groups else 4), row_h, r['task'], size))
        if has_owner:
            out.append(_text(left + label_w, y, owner_w - 6, row_h, r['owner'], size - 2, '#5B6570'))
        c = colour.get(r['group'], accent or PALETTE[0])
        if r['mark']:
            d = row_h * 0.42
            cx = x_of(r['a']) + tw / days / 2
            out.append(_shape(cx - d / 2 - 1, y + (row_h - d) / 2 - 1, d + 2, d + 2, c, 'diamond'))  # milestone
            label = f'{r["a"].month}.{r["a"].day}'
            if cx + d / 2 + 4 + 48 <= left + width:
                out.append(_text(cx + d / 2 + 4, y, 48, row_h, label, size - 3, '#5B6570'))
            else:  # no room at the right edge: the date goes left of the dot
                out.append(_text(cx - d / 2 - 52, y, 48, row_h, label, size - 3, '#5B6570', False, 'right'))
        else:
            x0, x1 = x_of(r['a']), x_of(r['b'] + timedelta(days=1))
            bh = row_h * 0.48
            out.append(_box(x0, y + (row_h - bh) / 2, max(x1 - x0, 4), bh, c, bh / 2 if x1 - x0 > bh else 2))
        out.append(_box(left, y + row_h - 1, width, 1, '#EEF1F4'))
        y += row_h
    if today:
        d = _date(today)
        if t0 <= d <= t1:
            x = x_of(d)
            out.append(_box(x - 1, body_top - 6, 2, body_h + 8, '#E64D2D'))
            out.append(_text(x - 30, body_top + body_h + 4, 60, 18, f'오늘 {d.month}.{d.day}', 12, '#B9361A', True, 'center'))
    if groups:
        out.append(f'<!-- 색: {", ".join(f"{g_} {c_}" for g_, c_ in colour.items())} -->')
    return '\n'.join(out)


def org(df, left=64, top=150, width=1152, height=None, accent='#1F3A68'):
    n, ti, pa = _col(df, 'name'), _col(df, 'title', False), _col(df, 'parent', False)
    people = []
    for _, r in df.iterrows():
        if str(r[n]).strip() in ('', 'nan'):
            continue
        people.append({'name': str(r[n]).strip(), 'title': str(r[ti]).strip() if ti is not None and str(r[ti]) != 'nan' else '',
                       'parent': str(r[pa]).strip() if pa is not None and str(r[pa]) not in ('nan', '') else ''})
    names = {p['name'] for p in people}
    unknown = [p['parent'] for p in people if p['parent'] and p['parent'] not in names]
    if unknown:
        raise ValueError(f"상위에 적힌 이름이 목록에 없습니다: {', '.join(sorted(set(unknown)))}")
    kids = {p['name']: [c for c in people if c['parent'] == p['name']] for p in people}
    roots = [p for p in people if not p['parent']]
    if len(roots) != 1:
        raise ValueError('맨 위(상위가 빈 칸)는 한 명(한 조직)이어야 합니다: ' + ', '.join(p['name'] for p in roots))
    root, teams = roots[0], kids[roots[0]['name']]
    if not teams:
        raise ValueError('맨 위 아래에 조직이 없습니다.')
    gap = 20 if len(teams) > 5 else 28
    tw = min(240, (width - gap * (len(teams) - 1)) / len(teams))
    total = tw * len(teams) + gap * (len(teams) - 1)
    x0 = left + (width - total) / 2
    rh, th, mh = 66, 60, 46
    line = '#9AA3AD'
    out = [f'<!-- org chart: 1 + {len(teams)} teams + {len(people) - 1 - len(teams)} members -->']
    def card(x, y, w, h, p, fill, ink, sub, border=''):
        bits = [_box(x, y, w, h, fill, 8, border)]
        if p['title']:
            big = h > 50
            bits.append(_text(x + 8, y + h * 0.1, w - 16, h * 0.44, p['name'], 17 if big else 14, ink, True, 'center'))
            bits.append(_text(x + 8, y + h * 0.54, w - 16, h * 0.36, p['title'], 13 if big else 12, sub, False, 'center'))
        else:
            bits.append(_text(x + 8, y, w - 16, h, p['name'], 17 if h > 50 else 15, ink, True, 'center'))
        return bits
    rw = min(280, width * 0.3)
    rx = left + (width - rw) / 2
    out += card(rx, top, rw, rh, root, accent, '#FFFFFF', '#D9E2F0')
    bus = top + rh + 26
    out.append(_box(left + width / 2 - 1, top + rh, 2, bus - top - rh, line))
    centres = [x0 + i * (tw + gap) + tw / 2 for i in range(len(teams))]
    out.append(_box(centres[0], bus - 1, centres[-1] - centres[0], 2, line))
    ty = bus + 22
    deepest = ty + th
    for i, team in enumerate(teams):
        x = x0 + i * (tw + gap)
        out.append(_box(centres[i] - 1, bus, 2, ty - bus, line))
        out += card(x, ty, tw, th, team, '#EAF0F8', '#1B2430', '#5B6570')
        members = kids[team['name']]
        # members stack under their team, hung from a rail on the left (subteams of members are listed after them)
        stack, queue = [], [(m, 0) for m in members]
        while queue:
            m, depth = queue.pop(0)
            stack.append((m, depth))
            queue = [(c, depth + 1) for c in kids[m['name']]] + queue
        y = ty + th + 14
        rail_x = x + 12
        for m, depth in stack:
            mx = x + 26 + depth * 14
            out.append(_box(rail_x, y + mh / 2 - 1, mx - rail_x, 2, line))
            out += card(mx, y, x + tw - mx, mh, m, '#FFFFFF', '#1B2430', '#5B6570', ';border:1px solid #D5D9DF')
            last_mid = y + mh / 2
            y += mh + 10
        if stack:
            out.append(_box(rail_x, ty + th, 2, last_mid - ty - th + 1, line))
        deepest = max(deepest, y)
    if height and deepest - top > height:
        out.append(f'<!-- 높이 {deepest - top:.0f}px가 --height {height:.0f}px를 넘습니다. 팀원을 줄이거나 장을 나누세요 -->')
    return '\n'.join(out)


# ---------- diagrams from short item lists: pptkit html diagram <kind> "라벨|설명" ... ----------

def _rgb(c):
    c = c.lstrip('#')
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def _mix(a, b, t):
    return '#' + ''.join(f'{round(x + (y - x) * t):02X}' for x, y in zip(_rgb(a), _rgb(b)))


def _ink(fill, dark='#1B2430'):
    """White or dark text, whichever reads better on `fill`."""
    lum = lambda c: sum(w * ((v / 255) / 12.92 if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4)
                        for w, v in zip((0.2126, 0.7152, 0.0722), _rgb(c)))
    ratio = lambda a, b: (max(lum(a), lum(b)) + 0.05) / (min(lum(a), lum(b)) + 0.05)
    return '#FFFFFF' if ratio('#FFFFFF', fill) > ratio(dark, fill) else dark


def _para(x, y, w, text, size, color='#4E5968', lines=2, bold=False, align='center'):
    """A wrapping paragraph with room for `lines` lines."""
    lh = round(size * 1.4)
    weight = 'font-weight:700;' if bold else ''
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;'
            f'height:{lh * lines}px;font-size:{size}px;line-height:{lh}px;color:{color};{weight}text-align:{align}">'
            f'{escape(str(text))}</p>')


def _shape(x, y, w, h, color, kind, tip=24, extra=''):
    return (f'<div data-pptx="shape" data-shape="{kind}" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;'
            f'width:{w:.0f}px;height:{h:.0f}px;background:{color};--tip:{tip:.0f}px{extra}"></div>')


def _items(raw):
    out = []
    for item in raw:
        parts = [p.strip() for p in str(item).split('|')]
        out.append(parts + [''] * (3 - len(parts)))
    return out


def _tints(n, accent, low=0.35):
    return [_mix('#FFFFFF', accent, low + (1 - low) * (i / max(n - 1, 1))) for i in range(n)]


def process(items, left, top, width, height, accent):
    rows = _items(items)
    n, tip, overlap = len(rows), 26, 18
    cw = (width + (n - 1) * overlap) / n
    ch = 72
    out = [f'<!-- process {n} steps -->']
    for i, (label, desc, _) in enumerate(rows):
        x = left + i * (cw - overlap)
        fill = _tints(n, accent)[i]
        out.append(_shape(x, top, cw, ch, fill, 'arrow' if i == 0 else 'chevron', tip))
        pad = tip + 6 if i else 14
        out.append(_text(x + pad, top, cw - pad - tip - 4, ch, label, 20, _ink(fill), True, 'center'))  # 20px bold: large text
        if desc:
            out.append(_para(x + (12 if i == 0 else tip), top + ch + 16, cw - tip - 16, desc, 15, '#4E5968', 3))
    return '\n'.join(out)


def funnel(items, left, top, width, height, accent):
    rows = _items(items)
    n = len(rows)
    gap = 6
    bh = min(76, (height - gap * (n - 1)) / n)
    fw = width * 0.62
    widths = [fw * (1 - 0.62 * i / n) for i in range(n + 1)]
    cx = left + fw / 2
    out = [f'<!-- funnel {n} stages -->']
    values = []
    for v in (r[1] for r in rows):
        try:
            values.append(float(str(v).replace(',', '')))
        except ValueError:
            values.append(None)
    for i, (label, value, _) in enumerate(rows):
        y = top + i * (bh + gap)
        w0, w1 = widths[i], widths[i + 1]
        fill = _tints(n, accent, 0.45)[n - 1 - i]
        out.append(_shape(cx - w0 / 2, y, w0, bh, fill, 'funnel', (w0 - w1) / 2))
        text = f'{label}  {value}' if value else label
        out.append(_text(cx - w1 / 2, y, w1, bh, text, 20, _ink(fill), True, 'center'))
        if i and values[i] is not None and values[i - 1]:
            rate = values[i] / values[i - 1] * 100
            out.append(_text(left + fw + 28, y - gap / 2 - 13, width - fw - 28, 26, f'↘ 전환 {rate:.1f}%', 15, '#4E5968'))
    if values[0] and values[-1] is not None and n > 1:
        out.append(_text(left + fw + 28, top + n * (bh + gap) - bh / 2 - 14, width - fw - 28, 28,
                         f'전체 {values[-1] / values[0] * 100:.1f}%', 17, accent, True))
    return '\n'.join(out)


def timeline(items, left, top, width, height, accent):
    rows = _items(items)
    n = len(rows)
    step = width / n
    line_y = top + 64
    out = [f'<!-- timeline {n} points -->', _box(left, line_y - 1, width, 3, '#C9D1DB')]
    for i, (when, what, more) in enumerate(rows):
        cx = left + step * i + step / 2
        last = i == n - 1
        d = 22 if last else 16
        out.append(_box(cx - d / 2, line_y - d / 2 + 0.5, d, d, accent if last else '#FFFFFF', d / 2,
                        '' if last else f';border:3px solid {accent}'))
        out.append(_text(cx - step / 2, top, step, 36, when, 22, accent if last else '#1B2430', True, 'center'))
        out.append(_para(cx - step / 2 + 8, line_y + 26, step - 16, what, 16, '#1B2430', 2, True))
        if more:
            out.append(_para(cx - step / 2 + 8, line_y + 74, step - 16, more, 14, '#5B6570', 3))
    return '\n'.join(out)


def pyramid(items, left, top, width, height, accent):
    rows = _items(items)
    n = len(rows)
    gap = 6
    pw = min(width * 0.5, height * 1.15)
    bh = (height - gap * (n - 1)) / n
    out = [f'<!-- pyramid {n} levels -->']
    for i, (label, desc, _) in enumerate(rows):
        y = top + i * (bh + gap)
        w_top = pw * (y - top) / height
        w_bot = pw * (y + bh - top) / height
        fill = _tints(n, accent, 0.4)[n - 1 - i]
        x = left + (pw - w_bot) / 2
        out.append(_shape(x, y, w_bot, bh, fill, 'triangle' if i == 0 else 'trapezoid', (w_bot - w_top) / 2))
        tw = max(w_top, w_bot * 0.55)
        out.append(_text(left + (pw - tw) / 2, y + (bh * 0.25 if i == 0 else 0), tw, bh * (0.75 if i == 0 else 1),
                         label, 20 if i else 18, _ink(fill), True, 'center'))
        if desc:
            out.append(_box(left + pw + 24, y + bh / 2, 28, 1, '#C9D1DB'))
            out.append(_para(left + pw + 60, y + bh / 2 - 21, width - pw - 60, desc, 15, '#4E5968', 2, False, 'left'))
    return '\n'.join(out)


def matrix(items, left, top, width, height, accent, x_label='', y_label='', quadrants=''):
    rows = _items(items)
    side = min(height - 40, width * 0.62)
    ax, ay = left + 40, top
    half = side / 2
    quads = [q.strip() for q in quadrants.split(',')] if quadrants else ['', '', '', '']
    quads += [''] * (4 - len(quads))
    fills = ['#F3F5F8', _mix('#FFFFFF', accent, 0.18), '#F7F8FA', '#F3F5F8']  # top-left, top-right, bottom-left, bottom-right
    out = [f'<!-- 2x2 matrix, {len(rows)} items -->']
    for k, (qx, qy) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        out.append(_box(ax + qx * half + 2 * qx, ay + qy * half + 2 * qy, half - 2, half - 2, fills[k], 6))
        if quads[k]:
            out.append(_text(ax + qx * half + 14, ay + qy * half + 10, half - 28, 26, quads[k], 15,
                             accent if k == 1 else '#5B6570', True, 'right' if qx else 'left'))
    out.append(_box(ax, ay + side + 6, side, 2, '#9AA3AD'))
    out.append(_text(ax, ay + side + 12, side, 24, f'{x_label} →' if x_label else '', 14, '#4E5968', True, 'right'))
    out.append(_box(ax - 8, ay, 2, side, '#9AA3AD'))
    out.append(_para(left - 6, ay - 4, 44, f'↑ {y_label}' if y_label else '', 13, '#4E5968', 3, True, 'center'))
    for label, xs, ys in rows:
        try:
            px, py = float(xs) / 100, float(ys) / 100
        except ValueError:
            continue
        cx, cy = ax + px * side, ay + (1 - py) * side
        hot = px >= 0.5 and py >= 0.5
        out.append(_box(cx - 8, cy - 8, 16, 16, accent if hot else '#7A848E', 8))
        out.append(_text(cx + 12, cy - 13, 180, 26, label, 15, '#1B2430', hot))
    if len(rows):
        out.append('<!-- 항목은 "이름|가로 0-100|세로 0-100", 오른쪽 위 칸이 강조된다 -->')
    return '\n'.join(out)


def cycle(items, left, top, width, height, accent):
    rows = _items(items)
    n = len(rows)
    r = min(width * 0.32, height * 0.38)
    cx, cy = left + width / 2, top + height / 2
    out = [f'<!-- cycle {n} stages -->',
           f'<div data-pptx="shape" style="position:absolute;left:{cx - r:.0f}px;top:{cy - r:.0f}px;width:{2 * r:.0f}px;'
           f'height:{2 * r:.0f}px;background:transparent;border:3px solid {_mix("#FFFFFF", accent, 0.35)};border-radius:50%"></div>']
    d = 58
    for i, (label, desc, _) in enumerate(rows):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
        out.append(_box(x - d / 2, y - d / 2, d, d, accent, d / 2))
        out.append(_text(x - d / 2, y - d / 2, d, d, str(i + 1), 22, '#FFFFFF', True, 'center'))
        lw = 190
        # labels sit beside their node (never above the top one, where the slide title is)
        leftside = math.cos(ang) < -0.25
        lx = x - d / 2 - 12 - lw if leftside else x + d / 2 + 12
        ly = y - (28 if desc else 14)
        align = 'right' if leftside else 'left'
        out.append(_text(lx, ly, lw, 28, label, 18, '#1B2430', True, align))
        if desc:
            out.append(_para(lx, ly + 28, lw, desc, 14, '#5B6570', 2, False, align))
    return '\n'.join(out)


KINDS = {'process': process, 'funnel': funnel, 'timeline': timeline, 'pyramid': pyramid, 'matrix': matrix, 'cycle': cycle}


def diagram(kind, items, left=64, top=180, width=1152, height=440, accent='#1F3A68', **extra):
    if kind not in KINDS:
        raise ValueError(f'도식 종류는 {", ".join(KINDS)} 중 하나입니다.')
    if not items:
        raise ValueError('항목을 하나 이상 주세요: "라벨|설명" ...')
    if kind == 'matrix':
        return matrix(items, left, top, width, height, accent, **extra)
    return KINDS[kind](items, left, top, width, height, accent)
