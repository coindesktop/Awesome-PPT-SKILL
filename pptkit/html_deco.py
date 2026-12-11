"""Decorations and stickers in the deck's colours: `pptkit html deco <kind>` and `pptkit html sticker <kind> "글"`.

Every shape is drawn here as SVG paths and printed as `<i data-pptx="vector">`, so it previews in the browser and
becomes PowerPoint freeforms whose fill, line and transparency stay editable (no picture). The colour is --color,
else the deck's accent; extra layers are lighter tints of it, confetti adds three hues turned from it. A seed taken
from the box makes the same call print the same shape, so a rebuild does not redraw it; --seed gives another.
Every point stays inside the box asked for, so what the browser shows is what PowerPoint draws.

Stickers put an editable text box on such a shape (a starburst, a speech bubble, a ribbon, a stamp, a sticky note,
a pill); --tilt turns the whole sticker a few degrees (CSS rotate, which the build carries into PowerPoint).
"""
import colorsys
import math
import random
import zlib
from html import escape

from .html_diagrams import _ink, _mix

DECO = {
    'blob': '유기적 덩어리: 사진·큰 숫자 뒤에 까는 부드러운 면',
    'wave': '물결 띠: 장표 아래(또는 --flip 위) 가장자리',
    'dots': '점 격자: 빈 모서리·제목 옆 여백',
    'halftone': '크기가 줄어드는 점: 한쪽으로 사라지는 결(--to)',
    'grid': '모눈: 설계도·기획 느낌의 배경',
    'plus': '+ 무늬: 기술·데이터 장표 여백',
    'rings': '동심원: 숫자·아이콘 뒤 초점',
    'arc': '모서리 사분원: 표지·간지 모서리(--corner)',
    'squiggle': '구불구불한 선: 제목 밑·구역 구분',
    'stripes': '사선 무늬: 강조 띠·빈 칸 표시',
    'sparkle': '반짝이(✦): 새 기능·성과 옆',
    'confetti': '색종이: 축하·달성·수상',
    'corner': '네 모서리 꺾쇠: 사진·화면에 초점',
}
STICKERS = {
    'burst': '별 모양 딱지: NEW·BEST·D-7·무료',
    'bubble': '말풍선: 사람 옆 한마디(--tail 꼬리 방향)',
    'ribbon': '리본 띠: 수상·1위·추천',
    'stamp': '도장: 확인·승인·완료(기울여 찍기)',
    'note': '메모지: 손글씨 느낌 메모·질문',
    'pill': '알약 라벨: 상태·분류·태그',
}
CORNERS = ('tl', 'tr', 'bl', 'br')
TO = ('right', 'left', 'down', 'up', 'down-right', 'up-right')
TAILS = ('bl', 'br', 'tl', 'tr', 'left', 'right')


def _n(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s


def _pt(p):
    return f'{_n(p[0])} {_n(p[1])}'


def _rng(kind, left, top, width, height, seed):
    return random.Random(seed if seed is not None else zlib.crc32(f'{kind}{left:.0f}{top:.0f}{width:.0f}{height:.0f}'.encode()))


def _arc(c, r, a0, a1):
    """Cubic segments of a circular arc from angle a0 to a1 (radians, y down), each at most a quarter turn."""
    n = max(1, math.ceil(abs(a1 - a0) / (math.pi / 2) - 1e-9))
    out, step = [], (a1 - a0) / n
    for i in range(n):
        s, e = a0 + i * step, a0 + (i + 1) * step
        k = 4 / 3 * math.tan((e - s) / 4) * r
        p0 = (c[0] + r * math.cos(s), c[1] + r * math.sin(s))
        p3 = (c[0] + r * math.cos(e), c[1] + r * math.sin(e))
        p1 = (p0[0] - k * math.sin(s), p0[1] + k * math.cos(s))
        p2 = (p3[0] + k * math.sin(e), p3[1] - k * math.cos(e))
        out.append(f'C{_pt(p1)} {_pt(p2)} {_pt(p3)}')
    return ''.join(out)


def _circle(cx, cy, r):
    return f'M{_pt((cx + r, cy))}' + _arc((cx, cy), r, 0, 2 * math.pi) + 'Z'


def _smooth(pts, closed=True):
    """A Catmull-Rom curve through the points as cubic segments."""
    n = len(pts)
    out = [f'M{_pt(pts[0])}']
    for i in range(n if closed else n - 1):
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append(f'C{_pt(c1)} {_pt(c2)} {_pt(p2)}')
    return ''.join(out) + ('Z' if closed else '')


def _poly(pts):
    return 'M' + 'L'.join(_pt(p) for p in pts) + 'Z'


def _hues(color, n=3):
    """`color` and n-1 companions: its hue turned by fixed steps, kept at a similar strength."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    out = [color.upper()]
    for turn in (0.13, 0.5, 0.87)[:n - 1]:
        rr, gg, bb = colorsys.hls_to_rgb((h + turn) % 1, min(max(l, 0.42), 0.6), max(s, 0.55))
        out.append('#' + ''.join(f'{round(v * 255):02X}' for v in (rr, gg, bb)))
    return out


def _fill(d, color, opacity=1.0):
    op = f' fill-opacity="{opacity:.2f}"' if opacity < 1 else ''
    return f'<path d="{d}" fill="{color}"{op}/>'


def _stroke(d, color, width, opacity=1.0, cap='round'):
    op = f' stroke-opacity="{opacity:.2f}"' if opacity < 1 else ''
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width:g}"{op} stroke-linecap="{cap}" '
            f'stroke-linejoin="round"/>')


def _vector(kind, left, top, w, h, paths, label=None, ground=None, tilt=0, tag='deco'):
    aria = f' aria-label="{escape(label, quote=True)}"' if label else ''
    grd = f' data-ground="{ground}"' if ground else ''
    rot = f';transform:rotate({tilt:g}deg)' if tilt else ''
    return (f'<i data-pptx="vector" data-{tag}="{kind}"{aria}{grd} style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;'
            f'width:{w:.0f}px;height:{h:.0f}px;display:block{rot}"><svg viewBox="0 0 {_n(w)} {_n(h)}" width="100%" height="100%" '
            f'style="display:block">{"".join(paths)}</svg></i>')


# ---------- decorations ----------

def _blob(rng, w, h, c, op, layers, **_):
    out = []
    for k in range(layers):  # the back layer larger and paler
        scale = 1.0 if k == 0 else 0.78
        n = rng.randint(7, 9)
        cx, cy = w / 2 + (rng.uniform(-0.05, 0.05) * w if k else 0), h / 2 + (rng.uniform(-0.05, 0.05) * h if k else 0)
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-0.18, 0.18)
            r = rng.uniform(0.7, 0.9) * scale
            pts.append((cx + w / 2 * r * math.cos(a), cy + h / 2 * r * math.sin(a)))
        out.append(_fill(_smooth(pts), c, op if layers == 1 else (op * 0.55 if k == 0 else op)))
    return out


def _wave(rng, w, h, c, op, layers, flip=False, **_):
    out, amp = [], h / (layers + 2) * 0.55
    for k in range(layers):
        base = amp * 1.15 + (h - amp * 2.3) * (k / layers) * 0.75
        phase, freq = rng.uniform(0, 2 * math.pi), rng.uniform(1.1, 1.8)
        pts = [(w * i / 8, base + amp * math.sin(2 * math.pi * freq * i / 8 + phase)) for i in range(9)]
        if flip:
            pts = [(x, h - y) for x, y in pts]
        edge = 0 if flip else h
        d = _smooth(pts, closed=False) + f'L{_pt((w, edge))}L{_pt((0, edge))}Z'
        out.append(_fill(d, c, op * (0.35 + 0.65 * (k + 1) / layers)))
    return out


def _grid_points(w, h, gap, pad):
    cols, rows = int((w - 2 * pad) // gap) + 1, int((h - 2 * pad) // gap) + 1
    if cols * rows > 1500:
        raise ValueError(f'점이 {cols * rows}개로 너무 많습니다. --gap을 키우거나 영역을 줄이세요.')
    ox, oy = (w - (cols - 1) * gap) / 2, (h - (rows - 1) * gap) / 2
    return [(ox + i * gap, oy + j * gap, i / max(cols - 1, 1), j / max(rows - 1, 1)) for j in range(rows) for i in range(cols)]


def _dots(rng, w, h, c, op, size, gap, **_):
    r = size / 2
    return [_fill(''.join(_circle(x, y, r) for x, y, _, _ in _grid_points(w, h, gap, r)), c, op)]


def _halftone(rng, w, h, c, op, size, gap, to='right', **_):
    rmax = max(size, gap * 0.42) / 2 if size else gap * 0.38
    t = {'right': lambda u, v: u, 'left': lambda u, v: 1 - u, 'down': lambda u, v: v, 'up': lambda u, v: 1 - v,
         'down-right': lambda u, v: (u + v) / 2, 'up-right': lambda u, v: (u + 1 - v) / 2}[to]
    d = ''.join(_circle(x, y, rmax * (1 - t(u, v)) ** 1.2) for x, y, u, v in _grid_points(w, h, gap, rmax)
                if rmax * (1 - t(u, v)) ** 1.2 >= 0.6)
    return [_fill(d, c, op)]


def _grid(rng, w, h, c, op, gap, stroke, **_):
    half = stroke / 2
    xs = [half + i * gap for i in range(int((w - stroke) // gap) + 1)]
    ys = [half + j * gap for j in range(int((h - stroke) // gap) + 1)]
    d = ''.join(f'M{_n(x)} {_n(half)}V{_n(h - half)}' for x in xs) + ''.join(f'M{_n(half)} {_n(y)}H{_n(w - half)}' for y in ys)
    return [_stroke(d, c, stroke, op, cap='butt')]


def _plus(rng, w, h, c, op, size, gap, stroke, **_):
    s = (size or 10) / 2
    d = ''.join(f'M{_n(x - s)} {_n(y)}H{_n(x + s)}M{_n(x)} {_n(y - s)}V{_n(y + s)}'
                for x, y, _, _ in _grid_points(w, h, gap, s + stroke))
    return [_stroke(d, c, stroke, op)]


def _rings(rng, w, h, c, op, count, stroke, **_):
    rmax = min(w, h) / 2 - stroke / 2
    d = ''.join(_circle(w / 2, h / 2, rmax * (i + 1) / count) for i in range(count))
    return [_stroke(d, c, stroke, op)]


def _arc_deco(rng, w, h, c, op, corner='tr', stroke=2, **_):
    big = min(w, h)
    cx, cy = (0 if corner[1] == 'l' else w), (0 if corner[0] == 't' else h)
    a0 = {'tl': 0, 'tr': math.pi / 2, 'br': math.pi, 'bl': 1.5 * math.pi}[corner]
    def quarter(r):
        start = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        return start, _arc((cx, cy), r, a0, a0 + math.pi / 2)
    r1 = big * 0.6
    s, seg = quarter(r1)
    out = [_fill(f'M{_pt((cx, cy))}L{_pt(s)}{seg}Z', c, op)]
    for f in (0.8, 1.0):
        s, seg = quarter(big * f - stroke / 2)
        out.append(_stroke(f'M{_pt(s)}{seg}', c, stroke, min(1, op * 2.2)))
    return out


def _squiggle(rng, w, h, c, op, count, stroke, **_):
    amp = h / 2 - stroke
    n = max(2, count) * 2
    pts = [(stroke + (w - 2 * stroke) * i / n, h / 2 + (amp if i % 2 else -amp)) for i in range(n + 1)]  # crests only: no overshoot
    return [_stroke(_smooth(pts, closed=False), c, stroke, op)]


def _stripes(rng, w, h, c, op, gap, stroke, to='up-right', **_):
    d, k = [], gap
    while k < w + h:
        if to == 'down-right':  # "\" lines: x - y = k - h
            a = (max(0, k - h), max(0, h - k))
            b = (min(w, k), min(h, w + h - k))
        else:  # "/" lines: x + y = k
            a = (max(0, k - h), min(h, k))
            b = (min(w, k), max(0, k - w))
        d.append(f'M{_pt(a)}L{_pt(b)}')
        k += gap
    return [_stroke(''.join(d), c, stroke, op, cap='butt')]


def _star4(cx, cy, r):
    q = r * 0.14
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    ctrl = [(cx + q, cy - q), (cx + q, cy + q), (cx - q, cy + q), (cx - q, cy - q)]
    return f'M{_pt(pts[0])}' + ''.join(f'Q{_pt(ctrl[i])} {_pt(pts[(i + 1) % 4])}' for i in range(4)) + 'Z'


def _sparkle(rng, w, h, c, op, count, **_):
    big = min(w, h) / 2
    spots, tries = [], 0
    sizes = [big * 0.95] + [big * rng.uniform(0.32, 0.5) for _ in range(count - 1)]
    for r in sizes:
        while tries < 400:
            tries += 1
            x, y = rng.uniform(r, w - r), rng.uniform(r, h - r)
            if all(math.hypot(x - a, y - b) > (r + q) * 0.9 for a, b, q in spots):
                spots.append((x, y, r))
                break
    return [_fill(''.join(_star4(x, y, r) for x, y, r in spots), c, op)]


def _confetti(rng, w, h, c, op, count, **_):
    colors = _hues(c, 4)
    m = max(8.0, min(22.0, min(w, h) * 0.09))
    fills, lines = {k: [] for k in colors}, {k: [] for k in colors}
    for _ in range(count):
        col = rng.choice(colors)
        x, y = rng.uniform(m, w - m), rng.uniform(m, h - m)
        s = rng.uniform(0.45, 1.0) * m
        kind = rng.choice(('rect', 'rect', 'circle', 'tri', 'curl'))
        a = rng.uniform(0, math.pi)
        if kind == 'rect':
            hw, hh = s * 0.5, s * 0.22
            corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
            fills[col].append(_poly([(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)) for px, py in corners]))
        elif kind == 'circle':
            fills[col].append(_circle(x, y, s * 0.24))
        elif kind == 'tri':
            fills[col].append(_poly([(x + s * 0.4 * math.cos(a + k * 2.094), y + s * 0.4 * math.sin(a + k * 2.094)) for k in range(3)]))
        else:
            pts = [(x - s * 0.5 + s * i / 4, y + (s * 0.18 if i % 2 else -s * 0.18)) for i in range(5)]
            lines[col].append(_smooth(pts, closed=False))
    out = [_fill(''.join(v), k, op) for k, v in fills.items() if v]
    out += [_stroke(''.join(v), k, max(1.5, m * 0.12), op) for k, v in lines.items() if v]
    return out


def _corner(rng, w, h, c, op, stroke, **_):
    s, L = stroke / 2, min(w, h) * 0.18
    d = (f'M{_n(s)} {_n(s + L)}V{_n(s)}H{_n(s + L)}M{_n(w - s - L)} {_n(s)}H{_n(w - s)}V{_n(s + L)}'
         f'M{_n(w - s)} {_n(h - s - L)}V{_n(h - s)}H{_n(w - s - L)}M{_n(s + L)} {_n(h - s)}H{_n(s)}V{_n(h - s - L)}')
    return [_stroke(d, c, stroke, op, cap='square')]


DEFAULT_OPACITY = {'blob': 0.18, 'wave': 0.3, 'dots': 0.35, 'halftone': 0.3, 'grid': 0.16, 'plus': 0.3, 'rings': 0.3,
                   'arc': 0.16, 'squiggle': 1.0, 'stripes': 0.22, 'sparkle': 1.0, 'confetti': 1.0, 'corner': 1.0}
DRAW = {'blob': _blob, 'wave': _wave, 'dots': _dots, 'halftone': _halftone, 'grid': _grid, 'plus': _plus, 'rings': _rings,
        'arc': _arc_deco, 'squiggle': _squiggle, 'stripes': _stripes, 'sparkle': _sparkle, 'confetti': _confetti,
        'corner': _corner}


def deco(kind, left=0, top=0, width=320, height=320, color='#1F3A68', opacity=None, seed=None, count=None, layers=None,
         gap=None, size=None, stroke=None, corner='tr', to=None, flip=False):
    if kind not in DRAW:
        raise ValueError(f'장식 종류는 {", ".join(DRAW)} 중 하나입니다.')
    if width < 8 or height < 8:
        raise ValueError('장식 영역은 가로·세로 8px 이상이어야 합니다.')
    if corner not in CORNERS:
        raise ValueError(f'--corner는 {", ".join(CORNERS)} 중 하나입니다.')
    rng = _rng(kind, left, top, width, height, seed)
    op = DEFAULT_OPACITY[kind] if opacity is None else max(0.02, min(1.0, opacity))
    defaults = {'layers': 3 if kind == 'wave' else 1, 'count': {'rings': 4, 'squiggle': 5, 'sparkle': 3, 'confetti': 28}.get(kind, 4),
                'gap': {'grid': 32, 'stripes': 14}.get(kind, 24), 'size': {'dots': 5, 'plus': 10}.get(kind, 0),
                'stroke': {'squiggle': 4, 'corner': 4, 'grid': 1, 'plus': 1.5}.get(kind, 2),
                'to': 'up-right' if kind == 'stripes' else 'right'}
    opts = dict(layers=layers or defaults['layers'], count=count or defaults['count'], gap=gap or defaults['gap'],
                size=defaults['size'] if size is None else size, stroke=stroke or defaults['stroke'], corner=corner,
                to=to or defaults['to'], flip=flip)
    paths = DRAW[kind](rng, float(width), float(height), color.upper(), op, **opts)
    under = kind in ('blob', 'wave', 'dots', 'halftone', 'grid', 'plus', 'rings', 'arc', 'stripes')
    ground = f'{color.upper()}/{op:.2f}' if kind == 'blob' else None
    tip = '글·사진보다 앞(DOM 위쪽)에 두어 뒤에 깔리게 하세요' if under else '강조할 요소 옆에 두세요'
    return (f'<!-- deco {kind} {width:.0f}x{height:.0f}px: {tip} -->\n'
            + _vector(kind, left, top, width, height, paths, ground=ground))


# ---------- stickers ----------

def _measure(text, size, bold=False):
    from .html_ui import text_width
    return max(text_width(line, size, bold) for line in str(text).split('\n'))


def _label(x, y, w, h, text, size, color, bold=True, align='center', tilt=0, lh=None):
    lh = lh or round(size * 1.3)
    rows = str(text).split('\n')
    th = lh * len(rows)
    body = '<br>'.join(escape(r) for r in rows)
    rot = f';transform:rotate({tilt:g}deg)' if tilt else ''
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y + (h - th) / 2:.0f}px;width:{w:.0f}px;'
            f'height:{th:.0f}px;font-size:{size:g}px;line-height:{lh}px;letter-spacing:0;color:{color};{"font-weight:700;" if bold else ""}'
            f'text-align:{align}{rot}">{body}</p>')


def _burst_path(w, h, points=16, depth=0.16):
    cx, cy, out = w / 2, h / 2, []
    for i in range(points * 2):
        a = math.pi * i / points - math.pi / 2
        r = 1 if i % 2 == 0 else 1 - depth
        out.append((cx + (w / 2 - 1) * r * math.cos(a), cy + (h / 2 - 1) * r * math.sin(a)))
    return _poly(out)


def _bubble_path(w, h, tail, r=None):
    """A rounded box with a tail; the box takes (w, h) less the tail's room on its side."""
    t = min(h * 0.32, 22)
    x0, y0, x1, y1 = 0.0, 0.0, w, h
    if tail in ('bl', 'br'):
        y1 = h - t
    elif tail in ('tl', 'tr'):
        y0 = t
    elif tail == 'left':
        x0 = t
    else:
        x1 = w - t
    r = min(r if r is not None else 18, (y1 - y0) / 2, (x1 - x0) / 2)
    k = r * (1 - 0.5523)
    tr = f'C{_pt((x1 - k, y0))} {_pt((x1, y0 + k))} {_pt((x1, y0 + r))}'
    br = f'C{_pt((x1, y1 - k))} {_pt((x1 - k, y1))} {_pt((x1 - r, y1))}'
    bl = f'C{_pt((x0 + k, y1))} {_pt((x0, y1 - k))} {_pt((x0, y1 - r))}'
    tl = f'C{_pt((x0, y0 + k))} {_pt((x0 + k, y0))} {_pt((x0 + r, y0))}'
    tw = min(t * 1.1, (x1 - x0) * 0.25)
    top_tail = bottom_tail = left_tail = right_tail = ''
    if tail == 'bl':
        bx = x0 + r + 10
        bottom_tail = f'L{_pt((bx + tw, y1))}L{_pt((x0 + r * 0.6, h))}L{_pt((bx, y1))}'
    elif tail == 'br':
        bx = x1 - r - 10
        bottom_tail = f'L{_pt((bx, y1))}L{_pt((x1 - r * 0.6, h))}L{_pt((bx - tw, y1))}'
    elif tail == 'tl':
        bx = x0 + r + 10
        top_tail = f'L{_pt((bx, y0))}L{_pt((x0 + r * 0.6, 0))}L{_pt((bx + tw, y0))}'
    elif tail == 'tr':
        bx = x1 - r - 10
        top_tail = f'L{_pt((bx - tw, y0))}L{_pt((x1 - r * 0.6, 0))}L{_pt((bx, y0))}'
    elif tail == 'left':
        by = (y0 + y1) / 2
        left_tail = f'L{_pt((x0, by + tw / 2))}L{_pt((0, by + tw * 0.2))}L{_pt((x0, by - tw / 2))}'
    else:
        by = (y0 + y1) / 2
        right_tail = f'L{_pt((x1, by - tw / 2))}L{_pt((w, by - tw * 0.2))}L{_pt((x1, by + tw / 2))}'
    return (f'M{_pt((x0 + r, y0))}{top_tail}L{_pt((x1 - r, y0))}{tr}{right_tail}L{_pt((x1, y1 - r))}{br}'
            f'{bottom_tail}L{_pt((x0 + r, y1))}{bl}{left_tail}L{_pt((x0, y0 + r))}{tl}Z'), (x0, y0, x1, y1)


def sticker(kind, text, left=0, top=0, width=None, height=None, color='#1F3A68', tilt=None, tail='bl', size=None,
            fill=None, seed=None):
    if kind not in STICKERS:
        raise ValueError(f'스티커 종류는 {", ".join(STICKERS)} 중 하나입니다.')
    if tail not in TAILS:
        raise ValueError(f'--tail은 {", ".join(TAILS)} 중 하나입니다.')
    text = str(text).replace('\\n', '\n').strip()
    if not text:
        raise ValueError('스티커에 넣을 글을 주세요.')
    color = color.upper()
    rng = _rng(kind, left, top, width or 0, height or 0, seed)
    if kind == 'burst':
        size = size or 22
        side = width or max(96, _measure(text, size, True) * 1.55 + 24)
        w = h = float(side)
        tilt = -8 if tilt is None else tilt
        bg = fill or color
        parts = [_vector(kind, left, top, w, h, [_fill(_burst_path(w, h), bg)], label=text, ground=bg, tilt=tilt, tag='sticker'),
                 _label(left + w * 0.16, top, w * 0.68, h, text, size, _ink(bg), tilt=tilt)]
    elif kind == 'bubble':
        size = size or 18
        from .html_ui import SLACK, wrap
        inner = min(width - 40 if width else 420, max(_measure(text, size) * SLACK + 6, 60))
        lines, _ = wrap(text, size, inner / SLACK)
        lh = round(size * 1.45)
        t = 20
        w = width or inner + 40 + (t if tail in ('left', 'right') else 0)
        h = height or len(lines) * lh + 32 + (t if tail in ('bl', 'br', 'tl', 'tr') else 0)
        d, (x0, y0, x1, y1) = _bubble_path(w, h, tail)
        bg = fill or '#FFFFFF'
        line = color if bg.upper() in ('#FFFFFF', '#FFF') else None
        paths = [_fill(d, bg)] + ([_stroke(d, line, 2)] if line else [])
        tilt = 0 if tilt is None else tilt
        parts = [_vector(kind, left, top, w, h, paths, label=None, ground=bg, tilt=tilt, tag='sticker'),
                 _label(left + x0 + 18, top + y0, x1 - x0 - 36, y1 - y0, '\n'.join(lines), size, _ink(bg), bold=False,
                        align='left', tilt=tilt, lh=lh)]
    elif kind == 'ribbon':
        size = size or 20
        w = width or _measure(text, size, True) + 140
        h = height or round(size * 2.4)
        fold, tailw = h * 0.28, h * 0.9
        band_x0, band_x1 = tailw * 0.55, w - tailw * 0.55
        dark = _mix(fill or color, '#000000', 0.28)
        back = _mix(fill or color, '#000000', 0.12)
        ty = fold
        left_tail = _poly([(0, ty), (tailw, ty), (tailw, h), (0, h), (tailw * 0.38, ty + (h - ty) / 2)])
        right_tail = _poly([(w, ty), (w - tailw, ty), (w - tailw, h), (w, h), (w - tailw * 0.38, ty + (h - ty) / 2)])
        folds = _poly([(band_x0, h - fold), (tailw, h), (tailw, h - fold)]) + _poly([(band_x1, h - fold), (w - tailw, h), (w - tailw, h - fold)])
        band = _poly([(band_x0, 0), (band_x1, 0), (band_x1, h - fold), (band_x0, h - fold)])
        bg = fill or color
        tilt = 0 if tilt is None else tilt
        parts = [_vector(kind, left, top, w, h, [_fill(left_tail + right_tail, back), _fill(folds, dark), _fill(band, bg)],
                         label=text, ground=bg, tilt=tilt, tag='sticker'),
                 _label(left + band_x0 + 8, top, band_x1 - band_x0 - 16, h - fold, text, size, _ink(bg), tilt=tilt)]
    elif kind == 'stamp':
        size = size or 22
        side = width or max(120, _measure(text, size, True) + 56)
        w = h = float(side)
        ink = fill or color
        tilt = -12 if tilt is None else tilt
        ring = _circle(w / 2, h / 2, w / 2 - 2) + _circle(w / 2, h / 2, w / 2 - 9)
        parts = [_vector(kind, left, top, w, h, [_stroke(ring, ink, 3, 0.9)], label=text, tilt=tilt, tag='sticker'),
                 _label(left + 14, top, w - 28, h, text, size, ink, tilt=tilt)]
    elif kind == 'note':
        size = size or 17
        w = width or 220
        from .html_ui import wrap
        lines, _ = wrap(text, size, w - 40)
        lh = round(size * 1.5)
        h = height or max(w * 0.8, len(lines) * lh + 48)
        bg = fill or '#FFF0A6'  # a sticky note is yellow whatever the deck colour; --fill for another
        tilt = (rng.choice((-3, -2, 2, 3)) if tilt is None else tilt)
        rot = f';transform:rotate({tilt:g}deg)' if tilt else ''
        parts = [f'<div data-pptx="shape" data-sticker="note" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;'
                 f'width:{w:.0f}px;height:{h:.0f}px;background:{bg};border-radius:4px;'
                 f'box-shadow:rgba(16,24,40,0.16) 0px 6px 14px{rot}"></div>',
                 # the text box is the note less its margin, so both turn about the same centre
                 _note_text(left + 20, top + 20, w - 40, h - 40, lines, size, _ink(bg), lh, tilt)]
    else:  # pill
        size = size or 15
        w = width or _measure(text, size, True) + size * 2
        h = height or round(size * 2)
        bg = fill or _mix(color, '#FFFFFF', 0.85)
        ink = color if fill is None else _ink(bg)
        if _contrast(ink, bg) < 4.5:
            ink = _ink(bg)
        tilt = 0 if tilt is None else tilt
        rot = f';transform:rotate({tilt:g}deg)' if tilt else ''
        parts = [f'<div data-pptx="shape" data-sticker="pill" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;'
                 f'width:{w:.0f}px;height:{h:.0f}px;background:{bg};border-radius:{h / 2:.0f}px{rot}"></div>',
                 _label(left, top, w, h, text, size, ink, tilt=tilt)]
    note = f' tilt {tilt:g}°' if tilt else ''
    return f'<!-- sticker {kind}{note}: 도형과 글 상자가 따로 편집됩니다 -->\n' + '\n'.join(parts)


def _note_text(x, y, w, h, lines, size, color, lh, tilt):
    rot = f';transform:rotate({tilt:g}deg)' if tilt else ''
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;'
            f'font-size:{size:g}px;line-height:{lh}px;letter-spacing:0;color:{color};text-align:left{rot}">'
            + '<br>'.join(escape(l) for l in lines) + '</p>')


def _contrast(a, b):
    def lum(c):
        vals = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        vals = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------- activity timer ----------

def timer(minutes, left=64, top=600, width=1152, height=14, color='#1F3A68', label=None, start='click', done='시간이 끝났습니다'):
    """A bar that runs out in `minutes` during the slide show: PowerPoint's Wipe exit from the right, as long as the
    activity. It starts on the first click (or as the slide opens, start="open"); when it is gone, `done` fades in."""
    if not 0 < float(minutes) <= 60:
        raise ValueError('타이머는 0분보다 길고 60분 이하입니다.')
    step = '0' if start == 'open' else '1'
    ms = round(float(minutes) * 60000)
    label = label or f'활동 {float(minutes):g}분'
    track = _mix(color, '#FFFFFF', 0.85)
    r = height / 2
    lh = 24
    return '\n'.join([
        f'<!-- timer {float(minutes):g}분: {"장이 열리면" if step == "0" else "첫 클릭에"} 막대가 줄기 시작하고, 끝나면 "{done}" -->',
        f'<p data-pptx="text" style="position:absolute;margin:0;left:{left:.0f}px;top:{top - lh - 8:.0f}px;width:{width / 2:.0f}px;'
        f'height:{lh}px;font-size:17px;line-height:{lh}px;letter-spacing:0;color:#1B2430;font-weight:700">{escape(label)}</p>',
        f'<div data-pptx="shape" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;width:{width:.0f}px;height:{height:.0f}px;'
        f'background:{track};border-radius:{r:.0f}px"></div>',
        f'<div data-pptx="shape" data-timer data-exit="wipe" data-dir="right" data-exit-step="{step}" data-dur="{ms}" '
        f'style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;width:{width:.0f}px;height:{height:.0f}px;background:{color};'
        f'border-radius:{r:.0f}px"></div>',
        f'<p data-pptx="text" data-anim="fade" data-step="{step}+" style="position:absolute;margin:0;left:{left + width / 2:.0f}px;'
        f'top:{top - lh - 8:.0f}px;width:{width / 2:.0f}px;height:{lh}px;font-size:17px;line-height:{lh}px;letter-spacing:0;'
        f'color:{_on_white(color)};font-weight:700;text-align:right">{escape(done)}</p>',
    ])


def _on_white(color):
    for t in (0, 0.15, 0.3, 0.45):
        c = _mix(color, '#000000', t)
        if _contrast(c, '#FFFFFF') >= 4.5:
            return c
    return '#1B2430'
