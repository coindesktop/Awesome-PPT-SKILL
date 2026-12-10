"""Photos cut to a shape and photos toned to the deck: `pptkit html frame <shape> photo.jpg` and `pptkit html tone photo.jpg`.

frame prints `<img data-pptx="image" style="clip-path:path('…')">` with the outline drawn here for that box (arch,
circle, pill, squircle, blob, leaf, hexagon, diamond, slant, wave, notch, corner). The build cuts the PowerPoint
picture to the same outline, so it stays a picture: Change Picture keeps the shape, and crop still works.
--back draws the outline again a little behind the photo in a tint of the accent (an offset frame).

tone writes a copy of the photo in the deck's colours next to the deck (duotone: dark and light of the accent; mono:
grey with a touch of contrast; tint: the accent laid lightly over it), so photos from different places look like
one set. The original is not changed.
"""
import hashlib
import math
import shutil
from html import escape
from pathlib import Path

from .html_deco import _arc, _n, _poly, _pt, _rng, _smooth

SHAPES = {
    'arch': '위가 둥근 아치: 인물·공간 사진',
    'circle': '원(직사각형 상자면 타원): 인물·제품',
    'pill': '알약: 가로로 긴 풍경',
    'squircle': '부드러운 사각형: 앱·제품 사진',
    'blob': '유기적 덩어리: 가벼운 표지(--seed)',
    'leaf': '마주 보는 두 모서리만 둥근 잎 모양',
    'hexagon': '육각형: 기술·팀 소개',
    'diamond': '마름모: 강조 사진 하나',
    'slant': '기울어진 평행사변형: 역동적인 표지',
    'wave': '아래 가장자리가 물결',
    'notch': '네 모서리가 안으로 파인 티켓 모양',
    'corner': '한 모서리만 크게 둥근(--corner)',
}
MODES = ('duotone', 'mono', 'tint')


def _ellipse(cx, cy, rx, ry):
    k = 0.5523
    return (f'M{_pt((cx + rx, cy))}C{_pt((cx + rx, cy + ry * k))} {_pt((cx + rx * k, cy + ry))} {_pt((cx, cy + ry))}'
            f'C{_pt((cx - rx * k, cy + ry))} {_pt((cx - rx, cy + ry * k))} {_pt((cx - rx, cy))}'
            f'C{_pt((cx - rx, cy - ry * k))} {_pt((cx - rx * k, cy - ry))} {_pt((cx, cy - ry))}'
            f'C{_pt((cx + rx * k, cy - ry))} {_pt((cx + rx, cy - ry * k))} {_pt((cx + rx, cy))}Z')


def _round_rect(w, h, radii, smooth=0.5523):
    """Corners tl, tr, br, bl with their own radius; `smooth` the handle length (0.5523 a circle, higher softer)."""
    tl, tr, br, bl = radii
    k = 1 - smooth
    d = f'M{_pt((tl, 0))}L{_pt((w - tr, 0))}'
    if tr:
        d += f'C{_pt((w - tr * k, 0))} {_pt((w, tr * k))} {_pt((w, tr))}'
    d += f'L{_pt((w, h - br))}'
    if br:
        d += f'C{_pt((w, h - br * k))} {_pt((w - br * k, h))} {_pt((w - br, h))}'
    d += f'L{_pt((bl, h))}'
    if bl:
        d += f'C{_pt((bl * k, h))} {_pt((0, h - bl * k))} {_pt((0, h - bl))}'
    d += f'L{_pt((0, tl))}'
    if tl:
        d += f'C{_pt((0, tl * k))} {_pt((tl * k, 0))} {_pt((tl, 0))}'
    return d + 'Z'


def _fit(d, w, h):
    """The path scaled and moved so that every point (control points included) lies inside 0..w, 0..h."""
    from .icons import _path
    ops = _path(d)
    pts = [p for op in ops for p in zip(op[1::2], op[2::2])]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    fx = lambda x: (x - x0) / (x1 - x0) * w
    fy = lambda y: (y - y0) / (y1 - y0) * h
    out = []
    for op in ops:
        if op[0] == 'M':
            out.append(f'M{_pt((fx(op[1]), fy(op[2])))}')
        elif op[0] == 'L':
            out.append(f'L{_pt((fx(op[1]), fy(op[2])))}')
        elif op[0] == 'C':
            out.append('C' + ' '.join(_pt((fx(op[k]), fy(op[k + 1]))) for k in (1, 3, 5)))
        else:
            out.append('Z')
    return ''.join(out)


def outline(shape, w, h, seed=None, corner='tl', key=''):
    """The SVG path (px, 0..w × 0..h) of a frame shape."""
    m = min(w, h)
    if shape == 'arch':
        if h < w / 2:  # too low for a half circle: round the two top corners as far as they go
            return _round_rect(w, h, (h, h, 0, 0))
        r = w / 2
        return f'M{_pt((0, h))}L{_pt((0, r))}' + _arc((r, r), r, math.pi, 2 * math.pi) + f'L{_pt((w, h))}Z'
    if shape == 'circle':
        return _ellipse(w / 2, h / 2, w / 2, h / 2)
    if shape == 'pill':
        return _round_rect(w, h, (m / 2,) * 4)
    if shape == 'squircle':
        return _round_rect(w, h, (m * 0.3,) * 4, smooth=0.82)
    if shape == 'leaf':
        return _round_rect(w, h, (m * 0.45, 0, m * 0.45, 0))
    if shape == 'corner':
        radii = [0, 0, 0, 0]
        radii[('tl', 'tr', 'br', 'bl').index(corner)] = m * 0.5
        return _round_rect(w, h, tuple(radii))
    if shape == 'hexagon':
        return _poly([(w * 0.25, 0), (w * 0.75, 0), (w, h / 2), (w * 0.75, h), (w * 0.25, h), (0, h / 2)])
    if shape == 'diamond':
        return _poly([(w / 2, 0), (w, h / 2), (w / 2, h), (0, h / 2)])
    if shape == 'slant':
        s = min(w * 0.12, h * 0.4)
        return _poly([(s, 0), (w, 0), (w - s, h), (0, h)])
    if shape == 'wave':
        amp = h * 0.04
        pts = [(w - w * i / 6, h - 2 * amp + (amp if i % 2 else -amp)) for i in range(7)]  # crests only: no overshoot
        seg = _smooth(pts, closed=False)
        return f'M{_pt((0, 0))}L{_pt((w, 0))}L{_pt(pts[0])}' + seg[seg.index('C'):] + 'Z'
    if shape == 'notch':
        r = m * 0.09
        return (f'M{_pt((r, 0))}L{_pt((w - r, 0))}' + _arc((w, 0), r, math.pi, math.pi / 2) + f'L{_pt((w, h - r))}'
                + _arc((w, h), r, 1.5 * math.pi, math.pi) + f'L{_pt((r, h))}' + _arc((0, h), r, 0, -math.pi / 2)
                + f'L{_pt((0, r))}' + _arc((0, 0), r, math.pi / 2, 0) + 'Z')
    if shape == 'blob':
        rng = _rng('frame' + key, 0, 0, w, h, seed)
        n = rng.randint(6, 8)
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-0.15, 0.15)
            r = rng.uniform(0.86, 1.0)
            pts.append((w / 2 + w / 2 * r * math.cos(a), h / 2 + h / 2 * r * math.sin(a)))
        return _fit(_smooth(pts), w, h)
    raise ValueError(f'사진 모양은 {", ".join(SHAPES)} 중 하나입니다.')


def _place(src, deck):
    """(path the HTML uses, file on disk): a photo outside the deck's folder is copied into <deck>.assets/photos."""
    src = Path(src)
    if deck is None:
        return src.as_posix(), src
    deck = Path(deck)
    if not src.is_absolute() and not src.is_file():
        src = deck.parent / src
    if not src.is_file():
        raise ValueError(f'사진이 없습니다: {src}')
    try:
        return src.resolve().relative_to(deck.parent.resolve()).as_posix(), src
    except ValueError:
        folder = deck.with_name(deck.stem + '.assets') / 'photos'
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / src.name
        if not target.is_file():
            shutil.copy2(src, target)
        return target.relative_to(deck.parent).as_posix(), target


def _rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def toned(src, out_dir, mode='duotone', color='#1F3A68', strength=None):
    """Write the toned copy into out_dir; return its path."""
    from PIL import Image, ImageOps
    import numpy as np
    if mode not in MODES:
        raise ValueError(f'--mode는 {", ".join(MODES)} 중 하나입니다.')
    src = Path(src)
    data = src.read_bytes()
    key = hashlib.sha1(data + f'{mode}{color}{strength}'.encode()).hexdigest()[:8]
    out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        alpha = im.getchannel('A') if im.mode in ('RGBA', 'LA') else None
        rgb = np.asarray(im.convert('RGB'), 'float32') / 255
    grey = (rgb @ np.array([0.2126, 0.7152, 0.0722], 'float32'))[..., None]
    c = np.array(_rgb(color), 'float32') / 255
    if mode == 'duotone':
        dark, light = c * 0.35, c * 0.12 + 0.88  # the accent deepened, and a near-white with its hue
        g = np.clip((grey - 0.04) / 0.92, 0, 1)
        img = dark * (1 - g) + light * g
    elif mode == 'mono':
        g = np.clip((grey - 0.5) * 1.12 + 0.5, 0, 1)
        img = np.repeat(g, 3, axis=2)
    else:
        s = 0.28 if strength is None else max(0.0, min(1.0, strength))
        img = rgb * (1 - s) + (grey * c * 1.6).clip(0, 1) * s
    if mode != 'tint' and strength is not None:  # 0 keeps the photo, 1 the full tone
        s = max(0.0, min(1.0, strength))
        img = rgb * (1 - s) + img * s
    pic = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype('uint8'))
    if alpha is not None:
        pic.putalpha(alpha)
        out = out_dir / f'{src.stem}-{mode}-{key}.png'
        pic.save(out, optimize=True)
    else:
        out = out_dir / f'{src.stem}-{mode}-{key}.jpg'
        pic.save(out, quality=90, optimize=True)
    return out


def _size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def tone(src, deck, mode='duotone', color='#1F3A68', strength=None, left=64, top=160, width=480, height=None, alt=''):
    if not deck:
        raise ValueError('--deck에 덱 HTML을 주세요(색을 맞춘 사본을 그 옆 .assets/photos에 저장합니다).')
    _, path = _place(src, deck)
    out = toned(path, Path(deck).with_name(Path(deck).stem + '.assets') / 'photos', mode, color.upper(), strength)
    rel = out.relative_to(Path(deck).parent).as_posix()
    size = _size(out)
    height = height or (round(width * size[1] / size[0]) if size else round(width * 0.66))
    return (f'<!-- tone {mode} {color.upper()}: {Path(src).name} → {rel} (원본은 그대로) -->\n'
            f'<img data-pptx="image" src="{escape(rel)}" alt="{escape(alt, quote=True)}" style="position:absolute;left:{left:.0f}px;'
            f'top:{top:.0f}px;width:{width:.0f}px;height:{height:.0f}px;object-fit:cover">')


def frame(shape, src, deck=None, left=64, top=160, width=360, height=None, alt='', seed=None, corner='tl', back=None,
          color='#1F3A68', tone_mode=None):
    if shape not in SHAPES:
        raise ValueError(f'사진 모양은 {", ".join(SHAPES)} 중 하나입니다.')
    if corner not in ('tl', 'tr', 'br', 'bl'):
        raise ValueError('--corner는 tl, tr, br, bl 중 하나입니다.')
    rel, path = _place(src, deck)
    if tone_mode:
        if not deck:
            raise ValueError('--tone은 --deck이 있어야 합니다(색을 맞춘 사본을 덱 옆에 저장합니다).')
        path = toned(path, Path(deck).with_name(Path(deck).stem + '.assets') / 'photos', tone_mode, color.upper())
        rel = path.relative_to(Path(deck).parent).as_posix()
    if height is None:
        height = {'circle': width, 'squircle': width, 'hexagon': width * 0.87, 'diamond': width, 'blob': width,
                  'arch': width * 1.3, 'leaf': width}.get(shape) or width * 0.66
    w, h = float(width), float(height)
    d = outline(shape, w, h, seed, corner, key=Path(src).name)
    parts = [f'<!-- frame {shape} {w:.0f}x{h:.0f}px: PowerPoint에서도 이 모양으로 잘린 그림(그림 바꾸기 가능) -->']
    if back:
        from .html_deco import _fill, _vector
        from .html_diagrams import _mix
        off = float(back)
        parts.append(_vector('frame-back', left + off, top + off, w, h, [_fill(d, _mix(color, '#FFFFFF', 0.72))]))
    size = _size(path)
    if size and (size[0] < w * 1.2 or size[1] < h * 1.2):
        parts[0] = parts[0][:-4] + f'; 사진 {size[0]}x{size[1]}px는 이 크기에서 흐릴 수 있습니다 -->'
    parts.append(f'<img data-pptx="image" data-mask="{shape}" src="{escape(rel)}" alt="{escape(alt, quote=True)}" '
                 f'style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;width:{w:.0f}px;height:{h:.0f}px;'
                 f"object-fit:cover;clip-path:path('{d}')\">")
    return '\n'.join(parts)
