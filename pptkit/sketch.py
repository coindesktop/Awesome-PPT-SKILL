"""Hand-drawn emphasis marks (circle, underline, box, arrow, check, cross, highlight) as `<i data-pptx="vector">`.

The strokes are made here, in the spirit of rough.js (MIT, https://roughjs.com): ends nudged, lines bowed, loops that
overshoot where they started. A seed taken from the mark's place makes the same call print the same marks, so a
rebuild does not redraw them. In PowerPoint each stroke is a freeform line whose colour and weight stay editable.
"""
import math
import random
import re
import zlib
from html import escape

KINDS = ('circle', 'underline', 'box', 'arrow', 'check', 'cross', 'highlight')
DIRECTIONS = {'right': ((0.02, 0.6), (0.98, 0.45)), 'left': ((0.98, 0.6), (0.02, 0.45)),
              'down': ((0.45, 0.02), (0.55, 0.98)), 'up': ((0.55, 0.98), (0.45, 0.02)),
              'up-right': ((0.04, 0.96), (0.96, 0.06)), 'down-right': ((0.04, 0.06), (0.96, 0.94)),
              'up-left': ((0.96, 0.96), (0.04, 0.06)), 'down-left': ((0.96, 0.06), (0.04, 0.94))}


def _n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def _curve(pts):
    """Catmull-Rom through the points as SVG cubic segments."""
    d = f'M{_n(pts[0][0])} {_n(pts[0][1])}'
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f'C{_n(c1[0])} {_n(c1[1])} {_n(c2[0])} {_n(c2[1])} {_n(p2[0])} {_n(p2[1])}'
    return d


def _line(rng, a, b, rough=1.0):
    """One hand-drawn line: both ends nudged, a gentle bow to one side."""
    (x1, y1), (x2, y2) = a, b
    length = math.hypot(x2 - x1, y2 - y1) or 1
    nudge = min(length * 0.04, 2.5) * rough
    bow = rng.uniform(-1, 1) * min(length * 0.025, 5) * rough
    nx, ny = -(y2 - y1) / length, (x2 - x1) / length
    j = lambda: rng.uniform(-nudge, nudge)
    p, q = (x1 + j(), y1 + j()), (x2 + j(), y2 + j())
    c1 = (x1 + (x2 - x1) * 0.35 + nx * bow, y1 + (y2 - y1) * 0.35 + ny * bow)
    c2 = (x1 + (x2 - x1) * 0.7 + nx * bow * 0.7, y1 + (y2 - y1) * 0.7 + ny * bow * 0.7)
    return (f'M{_n(p[0])} {_n(p[1])}C{_n(c1[0])} {_n(c1[1])} {_n(c2[0])} {_n(c2[1])} {_n(q[0])} {_n(q[1])}')


def circle(rng, w, h):
    """A loop drawn in one go: starts upper left, goes round once and a bit, drifting outward."""
    cx, cy, rx, ry = w / 2, h / 2, w / 2 * 1.08 + 4, h / 2 * 1.12 + 4  # around the box, not through it
    start, sweep, n = rng.uniform(-2.5, -2.0), 2 * math.pi + rng.uniform(0.45, 0.7), 22
    pts = []
    for t in range(n + 1):
        a = start + sweep * t / n
        f = 1 + rng.uniform(-0.025, 0.025) + 0.07 * t / n
        pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    return [_curve(pts)]


def underline(rng, w, h, double=False):
    """Along the bottom of the box (the words' text box), rising a touch to the right."""
    y = h + 2
    out = [_line(rng, (w * 0.01, y + rng.uniform(1, 3)), (w * 0.99, y - rng.uniform(0, 3)))]
    if double:
        out.append(_line(rng, (w * 0.08, y + 7), (w * 0.93, y + 4)))
    return out


def box(rng, w, h):
    over = lambda: rng.uniform(3, 7)
    return [_line(rng, (-over(), 0), (w + over(), 1)), _line(rng, (w, -over()), (w - 1, h + over())),
            _line(rng, (w + over(), h), (-over(), h - 1)), _line(rng, (0, h + over()), (1, -over()))]


def arrow(rng, w, h, direction='right'):
    (ax, ay), (bx, by) = [(fx * w, fy * h) for fx, fy in DIRECTIONS[direction]]
    length = math.hypot(bx - ax, by - ay) or 1
    ux, uy = (bx - ax) / length, (by - ay) / length
    bow = length * 0.12 * (1 if rng.random() < 0.5 else -1)
    mid = ((ax + bx) / 2 - uy * bow, (ay + by) / 2 + ux * bow)
    shaft = _curve([(ax, ay), mid, (bx, by)])
    # the head follows the shaft's last direction, not the chord
    tx, ty = bx - (mid[0] + bx) / 2, by - (mid[1] + by) / 2
    tl = math.hypot(tx, ty) or 1
    tx, ty = tx / tl, ty / tl
    head = min(20, length * 0.22)
    out = [shaft]
    for turn in (0.5, -0.5):
        c, s = math.cos(math.pi - turn), math.sin(math.pi - turn)
        out.append(_line(rng, (bx, by), (bx + head * (tx * c - ty * s), by + head * (tx * s + ty * c)), 0.4))
    return out


def check(rng, w, h):
    return [_line(rng, (w * 0.06, h * 0.55), (w * 0.38, h * 0.92), 0.5), _line(rng, (w * 0.36, h * 0.92), (w * 0.96, h * 0.06), 0.6)]


def cross(rng, w, h):
    return [_line(rng, (w * 0.06, h * 0.06), (w * 0.94, h * 0.94), 0.6), _line(rng, (w * 0.94, h * 0.08), (w * 0.08, h * 0.92), 0.6)]


def highlight(rng, w, h):
    """A marker band: slightly uneven edges, ends a little past the text."""
    top = [(-4, h * rng.uniform(0.08, 0.16))] + [(w * t / 4, h * rng.uniform(0.02, 0.14)) for t in range(1, 4)] + [(w + 4, h * rng.uniform(0.0, 0.1))]
    bottom = [(w + 2, h * rng.uniform(0.88, 0.98))] + [(w * t / 4, h * rng.uniform(0.9, 1.0)) for t in range(3, 0, -1)] + [(-2, h * rng.uniform(0.92, 1.02))]
    return ['M' + 'L'.join(f'{_n(x)} {_n(y)}' for x, y in top + bottom) + 'Z']


def mark(kind, left, top, width, height, color=None, stroke=3.0, seed=None, direction='right', double=False, label=None):
    if kind not in KINDS:
        raise ValueError(f'표시 종류는 {", ".join(KINDS)} 중 하나입니다.')
    rng = random.Random(seed if seed is not None else zlib.crc32(f'{kind}{left:.0f}{top:.0f}{width:.0f}{height:.0f}'.encode()))
    w, h = float(width), float(height)
    if kind == 'arrow':
        paths = arrow(rng, w, h, direction)
    elif kind == 'underline':
        paths = underline(rng, w, h, double)
    else:
        paths = globals()[kind](rng, w, h)
    if kind == 'highlight':
        color = color or '#FFD43B'
        body = ''.join(f'<path d="{d}" fill="currentColor" fill-opacity="0.45"/>' for d in paths)
    else:
        color = color or '#E64D2D'
        body = ''.join(f'<path d="{d}" fill="none" stroke="currentColor" stroke-width="{stroke:g}" stroke-linecap="round" '
                       f'stroke-linejoin="round"/>' for d in paths)
    aria = f' aria-label="{escape(label, quote=True)}"' if label else ''
    tip = ' <!-- 형광펜은 글보다 앞(DOM 위쪽)에 두어 글 뒤에 깔리게 하세요. -->' if kind == 'highlight' else ''
    # the element covers the ink (control points included, plus half a stroke), so nothing is drawn outside its box
    nums = [float(v) for d in paths for v in re.findall(r'-?\d+(?:\.\d+)?', d)]
    xs, ys = nums[0::2], nums[1::2]
    pad = 0 if kind == 'highlight' else stroke / 2 + 1
    x0, y0, x1, y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
    return (f'<i data-pptx="vector" data-mark="{kind}"{aria} style="position:absolute;left:{left + x0:.1f}px;top:{top + y0:.1f}px;'
            f'width:{x1 - x0:.1f}px;height:{y1 - y0:.1f}px;display:block;color:{color}"><svg viewBox="{_n(x0)} {_n(y0)} '
            f'{_n(x1 - x0)} {_n(y1 - y0)}" width="100%" height="100%" style="display:block">{body}</svg></i>{tip}')
