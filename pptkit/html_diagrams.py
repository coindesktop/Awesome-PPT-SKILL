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
    'step': ['단계', '업무', '활동', '작업', '절차', 'step', 'task', 'activity'],
    'lane': ['담당', '담당자', '담당부서', '부서', '주체', '수행', '역할', 'lane', 'owner', 'actor'],
    'next': ['다음', '다음단계', '다음 단계', '연결', '이동', '후속', 'next', 'to'],
    'type': ['종류', '유형', '형태', 'type', 'kind', 'shape'],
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


def gantt(df, left=64, top=150, width=1152, height=None, unit=None, start=None, end=None, today=None, accent=None,
          holidays=False):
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
    # top row: years over months, or months over weeks, cut at the real calendar boundaries
    d, spans = t0, []
    while d <= t1:
        nxt = date(d.year + 1, 1, 1) if unit != 'week' else date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        spans.append((d, min(nxt, t1 + timedelta(days=1)), f'{d.year}년' if unit != 'week' else f'{d.year}.{d.month}'))
        d = nxt
    for a, b, label in spans:
        x0, x1 = x_of(a), x_of(b)
        if x1 - x0 >= 44:  # a sliver (the days of the previous month in the first week) gets no label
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
    if holidays:  # 공휴일 (and weekends in a weekly view) as pale bands behind the bars
        hol = kr_holidays()
        d = t0
        while d <= t1:
            if d in hol or (unit == 'week' and d.weekday() >= 5):
                out.append(_box(x_of(d), body_top + 1, max(1.5, tw / days), body_h, '#FBE3E0' if d in hol else '#F1F3F6'))
            d += timedelta(days=1)
        names = sorted({hol[d][0] for d in hol if t0 <= d <= t1 and '대체' not in hol[d][0]})
        if names:
            out.append(f'<!-- 공휴일 음영: {", ".join(names[:12])} -->')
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
        if r['mark'] and not t0 <= r['a'] <= t1:
            pass  # a milestone outside the shown period
        elif r['mark']:
            d = row_h * 0.42
            cx = x_of(r['a']) + tw / days / 2
            out.append(_shape(cx - d / 2 - 1, y + (row_h - d) / 2 - 1, d + 2, d + 2, c, 'diamond'))  # milestone
            label = f'{r["a"].month}.{r["a"].day}'
            lw = len(label) * (size - 3) * 0.62 + 8  # a white chip under the date: grid lines do not run through it
            if cx + d / 2 + 4 + 48 <= left + width:
                out.append(_box(cx + d / 2 + 2, y + row_h / 2 - size / 2 - 1, lw, size + 2, '#FFFFFF', 3))
                out.append(_text(cx + d / 2 + 4, y, 48, row_h, label, size - 3, '#5B6570'))
            else:  # no room at the right edge: the date goes left of the dot
                out.append(_box(cx - d / 2 - 4 - lw, y + row_h / 2 - size / 2 - 1, lw + 2, size + 2, '#FFFFFF', 3))
                out.append(_text(cx - d / 2 - 52, y, 48, row_h, label, size - 3, '#5B6570', False, 'right'))
        elif r['b'] >= t0 and r['a'] <= t1:  # bars are clipped to the shown period (--start/--end)
            x0, x1 = x_of(max(r['a'], t0)), x_of(min(r['b'], t1) + timedelta(days=1))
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
    if side < 320:  # quadrants too small for their names: draw it at a readable size, then shrink it whole
        s = min(width / (320 / 0.62), height / 360)
        frag = _scale(matrix(items, left, top, width / s, height / s, accent, x_label, y_label, quadrants), left, top, s)
        return re.sub(r' -->', f'; scaled {s:.0%} to fit {width:.0f}x{height:.0f} -->', frag, count=1)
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
    if x_label:
        out.append(_text(ax, ay + side + 12, side, 24, f'{x_label} →', 14, '#4E5968', True, 'right'))
    out.append(_box(ax - 8, ay, 2, side, '#9AA3AD'))
    if y_label:
        out.append(_para(left - 6, ay - 4, 44, f'↑ {y_label}', 13, '#4E5968', 3, True, 'center'))
    dots = []
    for label, xs, ys in rows:
        try:
            dots.append((label, float(xs) / 100, float(ys) / 100))
        except ValueError:
            continue
    taken = [(ax + px * side - 9, ay + (1 - py) * side - 9, 18, 18) for _, px, py in dots]
    hit = lambda a, b: a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    for label, px, py in dots:
        cx, cy = ax + px * side, ay + (1 - py) * side
        hot = px >= 0.5 and py >= 0.5
        out.append(_box(cx - 8, cy - 8, 16, 16, accent if hot else '#7A848E', 8))
        q0 = ax + (half + 2 if px >= 0.5 else 0)  # the dot's own quadrant
        q1, qt = q0 + half - 8, ay + (half + 2 if py < 0.5 else 0)
        qb = qt + half - 4
        mine = taken[[d[0] for d in dots].index(label)]
        free = lambda o: not any(hit(o[2:], t) for t in taken if t is not mine)
        within = lambda o, a, b, c, d: a <= o[2] and o[2] + o[4] <= b and c <= o[3] and o[3] + o[5] <= d
        tries = []
        for fs in (15, 13):  # the full size first, a smaller one before leaving the quadrant
            w = sum(fs if ord(c) > 127 else fs * 0.57 for c in label) + 6  # the name's width, roughly as Pretendard sets it
            bw_ = min(w, half - 16)
            lines_ = 1 if w <= bw_ else 2
            bx = min(max(cx - bw_ / 2, q0 + 6), q1 - bw_)
            tries += [('r', fs, cx + 12, cy - 13, w, 26), ('l', fs, cx - 12 - w, cy - 13, w, 26),
                      ('b', fs, bx, cy + 10, bw_, lines_ * 18), ('t', fs, bx, cy - 10 - lines_ * 18, bw_, lines_ * 18)]
        pick = (next((o for o in tries if within(o, q0 + 4, q1 + 8, qt + 2, qb) and free(o)), None)
                or next((o for o in tries if within(o, ax, ax + side, ay, ay + side) and free(o)), None)
                or next((o for o in tries if within(o, q0 + 4, q1 + 8, qt + 2, qb)), tries[0]))
        taken.append(pick[2:])  # later names keep off this one
        kind, fs, x, y, ww, hh = pick
        if kind in ('r', 'l'):
            out.append(_text(x, y, ww, hh, label, fs, '#1B2430', hot, 'right' if kind == 'l' else 'left'))
        else:
            out.append(_para(x, y, ww, label, min(fs, 13), '#1B2430', round(hh / 18), hot, 'center'))
    if len(rows):
        out.append('<!-- 항목은 "이름|가로 0-100|세로 0-100", 오른쪽 위 칸이 강조된다 -->')
    return '\n'.join(out)


def cycle(items, left, top, width, height, accent):
    rows = _items(items)
    n = len(rows)
    r = min(width * 0.32, height * 0.38)
    room = width / 2 - r - 29 - 12 - 4  # beside a node at the side of the ring, up to the area's edge
    if room < 110:  # labels would leave the area: draw the cycle where they fit, then shrink it whole
        need = 2 * (r + 29 + 12 + 4 + 130)
        s = width / need
        frag = _scale(cycle(items, left, top, need, height / s, accent), left, top, s)
        return re.sub(r' -->', f'; scaled {s:.0%} to fit {width:.0f}x{height:.0f} -->', frag, count=1)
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
        lw = min(190, room)
        # labels sit beside their node (never above the top one, where the slide title is)
        leftside = math.cos(ang) < -0.25
        lx = x - d / 2 - 12 - lw if leftside else x + d / 2 + 12
        ly = y - (28 if desc else 14)
        align = 'right' if leftside else 'left'
        out.append(_text(lx, ly, lw, 28, label, 18, '#1B2430', True, align))
        if desc:
            out.append(_para(lx, ly + 28, lw, desc, 14, '#5B6570', 2, False, align))
    return '\n'.join(out)


def _scale(frag, left, top, s):
    """The whole fragment shrunk by s about (left, top): positions, sizes, type, padding, borders, shadows and
    connector legs, so the frame keeps its layout in a smaller area. Type shrinks 4% more than the boxes: small
    glyphs do not scale exactly, and a little slack keeps every line where it was."""
    def decl(d):
        prop, sep, val = d.partition(':')
        name = prop.strip()
        if not sep:
            return d
        if name in ('left', 'top'):
            o = left if name == 'left' else top
            return re.sub(r'(-?[\d.]+)px', lambda k: f'{o + (float(k.group(1)) - o) * s:.1f}px', d, count=1)
        f = s * 0.96 if name in ('font-size', 'line-height', 'letter-spacing') else s
        return prop + ':' + re.sub(r'(?<![\w.#])(-?[\d.]+)px', lambda k: f'{float(k.group(1)) * f:.2f}px', val)
    out = re.sub(r'style="([^"]*)"', lambda m: 'style="' + ';'.join(decl(d) for d in m.group(1).split(';')) + '"', frag)

    def roomier(m):  # a text box 6% (+2px) wider, about its alignment: small type rounds wider than it scales
        tag = m.group(0)
        w = re.search(r'(?<![\w-])width:([\d.]+)px', tag)
        x = re.search(r'(?<![\w-])left:(-?[\d.]+)px', tag)
        if not w or not x:
            return tag
        extra = float(w.group(1)) * 0.06 + 2
        align = re.search(r'text-align:(\w+)', tag)
        shift = extra / 2 if align and align.group(1) == 'center' else extra if align and align.group(1) == 'right' else 0
        tag = tag.replace(w.group(0), f'width:{float(w.group(1)) + extra:.2f}px', 1)
        return tag.replace(x.group(0), f'left:{float(x.group(1)) - shift:.1f}px', 1)
    out = re.sub(r'<p data-pptx="text"[^>]*>', roomier, out)
    out = re.sub(r'<div data-pptx="connector"[^>]*?data-mid="(-?[\d.]+)"[^>]*>', lambda m: _scale_mid(m, left, top, s), out)
    out = re.sub(r'data-gap="([\d.]+)"', lambda m: f'data-gap="{float(m.group(1)) * s:.1f}"', out)
    out = re.sub(r'free below from top (\d+)', lambda m: f'free below from top {top + (int(m.group(1)) - top) * s:.0f}', out)
    return out


def _scale_mid(m, left, top, s):
    tag = m.group(0)
    origin = left if re.search(r'data-from-side="(left|right)"', tag) else top
    return re.sub(r'data-mid="(-?[\d.]+)"', lambda k: f'data-mid="{origin + (float(k.group(1)) - origin) * s:.1f}"', tag)


KINDS = {'process': process, 'funnel': funnel, 'timeline': timeline, 'pyramid': pyramid, 'matrix': matrix, 'cycle': cycle}


def diagram(kind, items, left=64, top=180, width=1152, height=440, accent='#1F3A68', **extra):
    if kind not in KINDS:
        raise ValueError(f'도식 종류는 {", ".join(KINDS)} 중 하나입니다.')
    if not items:
        raise ValueError('항목을 하나 이상 주세요: "라벨|설명" ...')
    if kind == 'matrix':
        return matrix(items, left, top, width, height, accent, **extra)
    return KINDS[kind](items, left, top, width, height, accent)


# ---------- Korean public holidays, monthly calendar ----------

_HOLIDAYS = None


def kr_holidays():
    """{date: (name, kind)} for 2024-2035; kind 'election' or 'temporary' marks days that may still change."""
    global _HOLIDAYS
    if _HOLIDAYS is None:
        import json
        from pathlib import Path
        raw = json.loads((Path(__file__).parent / 'kr_holidays.json').read_text(encoding='utf-8'))['days']
        _HOLIDAYS = {date.fromisoformat(k): tuple(v) for k, v in raw.items()}
    return _HOLIDAYS


def _event(text, year, month):
    """'3.15|착수 보고', '3.22-3.26|교육 주간', '2027-03-15|…' -> (start, end, label)."""
    when, _, label = str(text).partition('|')
    a, _, b = when.partition('~') if '~' in when else when.partition('-') if re.fullmatch(r'\d{1,2}\.\d{1,2}-\d{1,2}(\.\d{1,2})?', when.strip()) else (when, '', '')
    def day(s, ref=None):
        s = s.strip()
        if re.fullmatch(r'\d{4}[-.]\d{1,2}[-.]\d{1,2}', s):
            return _date(s)
        parts = [int(p) for p in re.split(r'[./]', s) if p]
        if len(parts) == 1:
            return date(year, ref.month if ref else month, parts[0])
        return date(year, parts[0], parts[1])
    start = day(a)
    end = day(b, start) if b else start
    return start, end, label.strip()


def calendar(month, events=(), left=64, top=170, width=1152, height=480, accent='#1F3A68', today=None):
    import calendar as cal
    y, m = (int(v) for v in re.split(r'[-.년\s]+', str(month).strip().rstrip('월'))[:2])
    hol = kr_holidays()
    first, ndays = date(y, m, 1), cal.monthrange(y, m)[1]
    offset = (first.weekday() + 1) % 7  # Sunday first, as Korean wall calendars
    weeks = math.ceil((offset + ndays) / 7)
    head = 34
    cw, ch = width / 7, (height - head) / weeks
    red, blue, ink = '#C0392B', '#2F5FB0', '#1B2430'
    now = date.fromisoformat(today) if today else date.today()
    out = [f'<!-- calendar {y}-{m:02d}: {weeks} weeks, {len(events)} events -->']
    for i, name in enumerate('일월화수목금토'):
        out.append(_text(left + i * cw, top, cw, head, name, 15, red if i == 0 else blue if i == 6 else '#5B6570', True, 'center'))
    out.append(_box(left, top + head - 1, width, 2, ink))
    for w in range(1, weeks + 1):
        out.append(_box(left, top + head + w * ch - 1, width, 1, '#DDE2E8'))
    for d in range(1, ndays + 1):
        day = date(y, m, d)
        k = offset + d - 1
        x, yy = left + (k % 7) * cw, top + head + (k // 7) * ch
        h = hol.get(day)
        colour = red if (k % 7 == 0 or h) else blue if k % 7 == 6 else ink
        if day == now:
            out.append(_box(x + 6, yy + 6, 30, 28, accent, 14))
            colour = '#FFFFFF'
        out.append(_text(x + 6, yy + 6, 30, 28, d, 16, colour, True, 'center'))
        if h:
            label = h[0] + (' (예정)' if h[1] in ('election', 'temporary') and day > now else '')
            out.append(_text(x + 40, yy + 9, cw - 46, 22, label, 11, red, False, 'left'))
    # events: bars per week row, stacked in lanes so they never overlap; rows with more lanes get thinner bars
    parsed = []
    for n, raw in enumerate(events):
        start, end, label = _event(raw, y, m)
        start, end = max(start, first), min(end, date(y, m, ndays))
        if start <= end:
            parsed.append((start, end, label, n))
    parsed.sort(key=lambda e: (e[0], -(e[1] - e[0]).days))  # long events take the upper lanes
    lanes, segs = {}, []
    for start, end, label, n in parsed:
        k0, k1 = offset + start.day - 1, offset + end.day - 1
        for row in range(k0 // 7, k1 // 7 + 1):
            c0, c1 = max(k0, row * 7) % 7, min(k1, row * 7 + 6) % 7
            lane = 0
            while any(lanes.get((row, c, lane)) for c in range(c0, c1 + 1)):
                lane += 1
            for c in range(c0, c1 + 1):
                lanes[(row, c, lane)] = True
            segs.append((row, c0, c1, lane, label, n))
    depth = {}
    for row, _, _, lane, _, _ in segs:
        depth[row] = max(depth.get(row, 0), lane + 1)
    tints = _tints(max(len(events), 1), accent, 0.55)
    for row, c0, c1, lane, label, n in segs:
        room = ch - 42
        bh = max(14, min(22, (room - 3 * (depth[row] - 1)) / depth[row]))
        by = top + head + row * ch + 38 + lane * (bh + 3)
        if by + bh > top + head + (row + 1) * ch - 1:
            out.append(f'<!-- {label}: 칸이 좁아 일부를 넣지 못함(--height를 늘리세요) -->')
            continue
        fill = tints[n % len(tints)]
        bx = left + c0 * cw + 4
        out.append(_box(bx, by, (c1 - c0 + 1) * cw - 8, bh, fill, 4))
        out.append(_text(bx + 6, by, (c1 - c0 + 1) * cw - 20, bh, label, 12 if bh >= 18 else 10, _ink(fill), True))
    return '\n'.join(out)


# ---------- small infographics: pictogram, Harvey balls, rating, progress ----------

def _icon(x, y, size, name, color, stroke=2.0):
    return (f'<i data-pptx="icon" data-icon="{name}" data-stroke="{stroke}" style="position:absolute;left:{x:.0f}px;'
            f'top:{y:.0f}px;width:{size:.0f}px;height:{size:.0f}px;color:{color};display:block"></i>')


def pictogram(spec, left=64, top=180, size=44, gap=10, cols=10, icon='person-standing', accent='#1F3A68', label=None):
    """'7/10' (or '72%' -> 7 of 10): k coloured icons out of n. Muted icons keep 3:1 against white."""
    s = str(spec).strip()
    if s.endswith('%'):
        k, n = round(float(s[:-1]) / 10), 10
    else:
        k, n = (int(v) for v in s.split('/'))
    if not 0 <= k <= n <= 200:
        raise ValueError('pictogram은 "7/10"처럼 쓰고 전체는 200개까지입니다.')
    out = [f'<!-- pictogram {k}/{n} -->']
    for i in range(n):
        x, y = left + (i % cols) * (size + gap), top + (i // cols) * (size + gap)
        out.append(_icon(x, y, size, icon, accent if i < k else '#8C96A1', 2.4))
    if label:
        rows = math.ceil(n / cols)
        out.append(_text(left, top + rows * (size + gap) + 6, cols * (size + gap), 30, label, 18, '#1B2430', True))
    return '\n'.join(out)


def harvey(values, left=64, top=180, size=28, gap=24, accent='#1F3A68', across=True):
    """Harvey balls for 0/25/50/75/100: a ring with a wedge from 12 o'clock (pie presets in PowerPoint)."""
    out = [f'<!-- harvey balls {len(values)} -->']
    for i, v in enumerate(values):
        q = min(4, max(0, round(float(str(v).rstrip('%')) / 25)))
        x, y = (left + i * (size + gap), top) if across else (left, top + i * (size + gap))
        if q == 4:
            out.append(_box(x, y, size, size, accent, size / 2))
            continue
        out.append(_box(x, y, size, size, '#FFFFFF', size / 2, f';border:2px solid {accent}'))
        if q:
            out.append(_shape(x, y, size, size, accent, f'pie-{q * 25}'))
    return '\n'.join(out)


def rating(value, of=5, left=64, top=180, size=32, gap=6, accent='#F2A900', show=True):
    """Stars: full ones in the accent, a half star when the value ends in .5 or so, the rest pale."""
    v = float(value)
    out = [f'<!-- rating {v:g}/{of} -->']
    for i in range(int(of)):
        x = left + i * (size + gap)
        out.append(_shape(x, top, size, size, '#DDE2E8', 'star'))
        if v >= i + 0.75:
            out.append(_shape(x, top, size, size, accent, 'star'))
        elif v >= i + 0.25:
            out.append(_shape(x, top, size, size, accent, 'star-half'))
    if show:
        out.append(_text(left + int(of) * (size + gap) + 8, top, 110, size, f'{v:g} / {of:g}', round(size * 0.55), '#1B2430', True))
    return '\n'.join(out)


def progress(value, left=64, top=180, width=420, height=18, accent='#1F3A68', label=None, goal=100):
    """A rounded track with the share filled, the percentage at the right and an optional label above."""
    v = float(str(value).rstrip('%'))
    share = max(0.0, min(1.0, v / float(goal)))
    out = [f'<!-- progress {v:g}/{goal:g} -->']
    if label:
        out.append(_text(left, top - 30, width - 80, 26, label, 16, '#1B2430', True))
    out.append(_box(left, top, width - 80, height, '#E3E8EE', height / 2))
    if share:
        out.append(_box(left, top, max(height, (width - 80) * share), height, accent, height / 2))
    out.append(_text(left + width - 72, top + height / 2 - 14, 72, 28, f'{v:g}%' if goal == 100 else f'{v:g}/{goal:g}',
                     18, accent, True, 'right'))
    return '\n'.join(out)


FLOW_KINDS = {'시작': 'start', 'start': 'start', '끝': 'end', '종료': 'end', '완료': 'end', 'end': 'end',
              '판단': 'decision', '결정': 'decision', '분기': 'decision', '조건': 'decision', 'decision': 'decision'}


def _flow_rows(df):
    st, la, nx, ty = _col(df, 'step'), _col(df, 'lane', False), _col(df, 'next', False), _col(df, 'type', False)
    cell = lambda r, c: '' if c is None or str(r[c]).strip() in ('', 'nan') else str(r[c]).strip()
    rows = [dict(label=cell(r, st), lane=cell(r, la), next=cell(r, nx), kind=cell(r, ty)) for _, r in df.iterrows()]
    return [r for r in rows if r['label']]


def _wrap(text, per_line):
    """Greedy line breaks at spaces (a word longer than a line keeps its own line)."""
    lines = []
    for word in str(text).split():
        if lines and len(lines[-1]) + 1 + len(word) <= per_line:
            lines[-1] += ' ' + word
        else:
            lines.append(word)
    return lines or ['']


def flow(rows, left=64, top=170, width=1152, height=470, accent='#1F3A68'):
    """Swimlane flowchart: one lane per 담당, steps left to right in the order of the list, 판단 as diamonds, and
    every arrow a connector glued to its boxes. 다음 names the following step(s): "승인", "예:결재, 아니오:보완";
    empty means the next row. A step that points back (보완 -> 신청) gets a return arrow below the boxes."""
    import zlib
    if hasattr(rows, 'iterrows'):
        rows = _flow_rows(rows)
    if not rows:
        raise ValueError('단계가 없습니다.')
    labels = [r['label'] for r in rows]
    if len(set(labels)) != len(labels):
        raise ValueError('단계 이름이 겹칩니다: ' + ', '.join(sorted({l for l in labels if labels.count(l) > 1})))
    index = {l: i for i, l in enumerate(labels)}
    steps = []
    for i, r in enumerate(rows):
        kind = FLOW_KINDS.get(r['kind'].lower(), 'task') if r['kind'] else ('decision' if r['label'].endswith('?') else 'task')
        exits = []
        for part in re.split(r'[,;\n]', r['next']):
            part = part.strip().replace('：', ':')
            if not part:
                continue
            cond, _, target = part.rpartition(':') if ':' in part else ('', '', part)
            exits.append((cond.strip(), target.strip()))
        if not exits and kind != 'end' and i + 1 < len(rows):
            exits = [('', labels[i + 1])]
        unknown = [t for _, t in exits if t not in index]
        if unknown:
            raise ValueError(f"'{r['label']}'의 다음 단계가 목록에 없습니다: {', '.join(unknown)}")
        steps.append(dict(label=r['label'], lane=r['lane'], kind=kind, exits=[(c, index[t]) for c, t in exits]))
    lanes = list(dict.fromkeys(s['lane'] for s in steps))
    for s in steps:
        s['row'] = lanes.index(s['lane'])
    # columns: one past the furthest step that leads here going forward; a lane holds one step per column
    taken = set()
    for i, s in enumerate(steps):
        preds = [steps[u]['col'] for u in range(i) for _, v in steps[u]['exits'] if v == i]
        col = max(preds) + 1 if preds else (steps[i - 1]['col'] + 1 if i else 0)
        while (s['row'], col) in taken:
            col += 1
        s['col'] = col
        taken.add((s['row'], col))
    ncol, nrow = max(s['col'] for s in steps) + 1, len(lanes)
    head = 104 if any(lanes) else 0
    colw, lh = (width - head) / ncol, height / nrow
    if colw < 96:  # too many step columns for this width: draw it as wide as it needs, then shrink it whole
        need = head + ncol * 96
        s = width / need
        frag = _scale(flow(rows, left, top, need, height / s, accent), left, top, s)
        return re.sub(r' -->', f'; scaled {s:.0%} to fit {width:.0f}x{height:.0f} -->', frag, count=1)
    size = 14 if colw >= 130 else 13
    bw, bh = min(160, colw - 34), min(52, lh - 34)
    dw, dh = min(150, colw - 26), min(84, lh - 22)
    tl = round(size * 1.35)
    prefix = f"flow{zlib.crc32('|'.join(labels).encode()) % 100000}"
    line, ink, soft = '#6B7682', '#1B2430', _mix('#FFFFFF', accent, 0.14)
    out = [f'<!-- flow: {len(steps)} steps, {nrow} lanes, {ncol} columns -->']
    # lanes: a tinted header cell, hairlines between lanes
    if head:
        for k, name in enumerate(lanes):
            y = top + k * lh
            out.append(_box(left, y, head, lh, soft))
            names = _wrap(name or '-', 6)
            hl = round(15 * 1.35)
            out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{left + 8:.0f}px;top:{y + (lh - hl * len(names)) / 2:.0f}px;'
                       f'width:{head - 16:.0f}px;height:{hl * len(names)}px;font-size:15px;line-height:{hl}px;color:{_mix(ink, accent, 0.5)};'
                       f'font-weight:700;text-align:center">{"<br>".join(escape(n) for n in names)}</p>')
        for k in range(nrow + 1):
            out.append(_box(left, top + k * lh - (1 if k == nrow else 0), width, 1, '#C9D1D9'))
        out.append(_box(left + head, top, 1, height, '#C9D1D9'))
    geo = []
    for i, s in enumerate(steps):
        cx, cy = left + head + colw * (s['col'] + 0.5), top + lh * (s['row'] + 0.5)
        w = dw if s['kind'] == 'decision' else bw
        per = max(3, int((w * 0.56 if s['kind'] == 'decision' else w - 14 - (10 if s['kind'] in ('start', 'end') else 0))
                         / (size * 0.98)))
        parts = _wrap(s['label'], per)
        h = dh if s['kind'] == 'decision' else min(max(bh, tl * len(parts) + 16), lh - 16)
        x, y = cx - w / 2, cy - h / 2
        sid = f'{prefix}-{i + 1}'
        geo.append(dict(x=x, y=y, w=w, h=h, cx=cx, cy=cy))
        if s['kind'] == 'decision':
            out.append(f'<div data-pptx="shape" data-shape="diamond" id="{sid}" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;'
                       f'width:{w:.0f}px;height:{h:.0f}px;background:{soft}"></div>')
            color, bold = ink, False
        elif s['kind'] in ('start', 'end'):
            out.append(_box(x, y, w, h, accent, h / 2).replace('<div ', f'<div id="{sid}" ', 1))
            color, bold = _ink(accent), True
        else:
            out.append(_box(x, y, w, h, '#FFFFFF', 6, f';border:1.5px solid {accent}').replace('<div ', f'<div id="{sid}" ', 1))
            color, bold = ink, False
        weight = 'font-weight:700;' if bold else ''
        out.append(f'<p data-pptx="text" data-in="{sid}" style="position:absolute;margin:0;left:{x + 4:.0f}px;'
                   f'top:{cy - tl * len(parts) / 2:.0f}px;width:{w - 8:.0f}px;height:{tl * len(parts)}px;font-size:{size}px;'
                   f'line-height:{tl}px;color:{color};{weight}text-align:center">{"<br>".join(escape(t) for t in parts)}</p>')
    # arrows
    def blocked(row, c0, c1):
        return any(t['row'] == row and c0 < t['col'] < c1 for t in steps)
    n = 0
    for u, s in enumerate(steps):
        g = geo[u]
        plans = []
        for k, (cond, v) in enumerate(s['exits']):
            t, gt = steps[v], geo[v]
            mid = None
            if t['col'] > s['col'] and t['row'] == s['row'] and not blocked(s['row'], s['col'], t['col']):
                sides = ('right', 'left')
            elif t['col'] > s['col'] and t['row'] != s['row']:
                sides = ('right', 'left')
                mid = g['cx'] + colw / 2  # the vertical leg runs in the gutter right after this step
            elif t['row'] == s['row']:  # back to an earlier step, or forward past a busy lane: a U under the boxes
                sides, mid = ('bottom', 'bottom'), top + lh * (s['row'] + 1) - min(16, (lh - max(g['h'], gt['h'])) / 4)
            elif t['row'] < s['row']:
                sides, mid = ('top', 'bottom'), gt['y'] + gt['h'] + (top + lh * (t['row'] + 1) - gt['y'] - gt['h']) / 2
            else:
                sides, mid = ('bottom', 'top'), gt['y'] - (gt['y'] - top - lh * t['row']) / 2
            plans.append([cond, v, sides, mid])
        # a decision leaves by one side per answer: the first forward answer keeps the right side
        if s['kind'] == 'decision':
            rights = [p for p in plans if p[2][0] == 'right']
            for p in rights[1:]:
                t, gt = steps[p[1]], geo[p[1]]
                down = t['row'] >= s['row']
                p[2], p[3] = ('bottom' if down else 'top', 'left'), None
                if t['row'] == s['row']:
                    p[2], p[3] = ('bottom', 'bottom'), top + lh * (s['row'] + 1) - min(16, (lh - max(g['h'], gt['h'])) / 4)
        for cond, v, (sa, sb), mid in plans:
            n += 1
            extra = f' data-mid="{mid:.1f}"' if mid is not None else ''
            out.append(f'<div data-pptx="connector" id="{prefix}-a{n}" data-from="{prefix}-{u + 1}" data-to="{prefix}-{v + 1}" '
                       f'data-from-side="{sa}" data-to-side="{sb}" data-width="1.5"{extra} style="color:{line}"></div>')
            if cond:
                ax = {'right': g['x'] + g['w'], 'left': g['x'] - 60, 'top': g['cx'], 'bottom': g['cx']}[sa]
                ay = {'right': g['cy'] - 22, 'left': g['cy'] - 22, 'top': g['y'] - 22, 'bottom': g['y'] + g['h'] + 2}[sa]
                dx = 6 if sa in ('right', 'top', 'bottom') else 0
                for yl in (top + k * lh for k in range(nrow + 1)):  # off the hairlines between lanes
                    if ay + 2 < yl < ay + 18:
                        ay = yl + 3 if yl - ay < 10 else yl - 21
                out.append(_text(ax + dx, ay, 56, 20, cond, 12, '#4E5968', True, 'right' if sa == 'left' else 'left'))
    return '\n'.join(out)
