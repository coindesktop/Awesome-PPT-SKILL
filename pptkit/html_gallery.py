"""`pptkit html gallery <photos…>`: two to six of the user's own photos on one slide, laid out by how many there are
and which way they face, as editable pictures.

1 fills the box; 2 side by side; 3 one large (the widest, sharpest) beside two stacked; 4 a 2x2 grid (a strip when
the box is very wide); 5 one large beside a 2x2; 6 a 3x2 grid. A photo far from its cell's shape is cropped once
into a copy beside it (the top of a tall screen, the middle of a wide photo), so none is cut by more than half; one
with fewer pixels than its cell is named in the first comment (it will look soft). Captions, when given, sit under
each photo. More than six belong on the next slide or in the appendix.
"""
import math
from html import escape
from pathlib import Path

from .html_frameworks import MUTED, _text


def _size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def _cells(n, aspects, left, top, width, height, gap):
    """(x, y, w, h) per photo, in the order given, and the layout's name."""
    if n == 1:
        return [(left, top, width, height)], 'one'
    if n == 2:
        if height > width * 0.9:  # a tall box: one above the other
            h = (height - gap) / 2
            return [(left, top, width, h), (left, top + h + gap, width, h)], 'stack'
        w = (width - gap) / 2
        return [(left, top, w, height), (left + w + gap, top, w, height)], 'pair'
    if n in (3, 5):
        hero = max(range(n), key=lambda i: aspects[i])  # the widest photo leads
        hw = (width - gap) * (0.62 if n == 3 else 0.5)
        rest = [i for i in range(n) if i != hero]
        rw = width - hw - gap
        out = {hero: (left, top, hw, height)}
        if n == 3:
            h = (height - gap) / 2
            for k, i in enumerate(rest):
                out[i] = (left + hw + gap, top + k * (h + gap), rw, h)
        else:
            w, h = (rw - gap) / 2, (height - gap) / 2
            for k, i in enumerate(rest):
                out[i] = (left + hw + gap + (k % 2) * (w + gap), top + (k // 2) * (h + gap), w, h)
        return [out[i] for i in range(n)], 'hero+' + str(n - 1)
    cols = 4 if n == 4 and width / height >= 2.6 else 2 if n == 4 else 3
    rows = math.ceil(n / cols)
    w, h = (width - gap * (cols - 1)) / cols, (height - gap * (rows - 1)) / rows
    return [(left + (k % cols) * (w + gap), top + (k // cols) * (h + gap), w, h) for k in range(n)], f'{cols}x{rows}'


def gallery(images, left=64, top=170, width=1152, height=480, captions=(), gap=12, radius=8):
    if not images:
        raise ValueError('사진을 하나 이상 주세요.')
    if len(images) > 6:
        raise ValueError(f'gallery는 6장까지입니다({len(images)}장). 이야기에 꼭 필요한 사진만 고르고 나머지는 다음 장이나 부록으로.')
    from .html_portfolio import _fitted
    sizes = [_size(p) for p in images]
    aspects = [(s[0] / s[1]) if s else 1.5 for s in sizes]
    cap = 26 if any(captions) else 0
    cells, name = _cells(len(images), aspects, left, top, width, height, gap)  # a caption takes the foot of its own cell
    soft, out = [], []
    for k, (src, (x, y, w, h)) in enumerate(zip(images, cells)):
        ih = h - cap
        fitted = _fitted(src, w / ih)
        size = sizes[k]
        if size and size[0] < w * 0.9:  # fewer pixels than the slide shows
            soft.append(f'{Path(src).name}({size[0]}px < 칸 {w:.0f}px)')
        caption = captions[k] if k < len(captions) else ''
        alt = caption or Path(src).stem.replace('_', ' ')
        out.append(f'<img data-pptx="image" src="{escape(fitted)}" alt="{escape(alt)}" style="position:absolute;left:{x:.0f}px;'
                   f'top:{y:.0f}px;width:{w:.0f}px;height:{ih:.0f}px;object-fit:cover;border-radius:{radius}px">')
        if caption:
            out.append(_text(x, y + ih + 4, w, 20, caption, 13, MUTED))
    head = f'<!-- gallery: {len(images)} photos, {name}' + (f'; check: 흐릿할 수 있음 {", ".join(soft)}' if soft else '') + ' -->'
    return '\n'.join([head] + out)
