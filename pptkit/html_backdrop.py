"""Generated slide backgrounds: `pptkit html backdrop mesh|spotlight|grain --deck deck.html`.

Soft colour fields that PowerPoint cannot draw as a shape (a mesh of glows, a lit centre, paper grain) are made here
as one PNG in the deck's colours and saved in <deck>.assets/backdrops/, then printed as a full-slide
`<img data-pptx="image" alt="">` to put first in the slide. A faint noise is mixed in so the gradients do not band
on a projector. Plain one- or two-colour gradients do not need this: a shape with linear-gradient stays editable.

mesh       four glows of the accent and its neighbours on a light (or --dark) ground: covers, dividers
spotlight  a lit centre falling off to the edges: a dark cover or a single big number
grain      paper with a fine grain, warm or tinted toward the accent: quiet text slides
"""
import colorsys
import hashlib
from pathlib import Path

KINDS = ('mesh', 'spotlight', 'grain')
W, H = 1280, 720


def _rgb(c):
    return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def _hue(c, turn, light=None, sat=None):
    h, l, s = colorsys.rgb_to_hls(*_rgb(c))
    return list(colorsys.hls_to_rgb((h + turn) % 1, l if light is None else light, s if sat is None else sat))


def render(kind, color, dark=False, seed=0, width=W, height=H):
    """The background as an RGB uint8 array."""
    import numpy as np
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:height, 0:width].astype('float32')
    u, v = xx / width, yy / height
    if kind == 'mesh':
        base = np.array([0.07, 0.08, 0.11] if dark else [0.97, 0.97, 0.98], 'float32')
        img = np.ones((height, width, 3), 'float32') * base
        light = 0.45 if dark else 0.72
        glows = [(_hue(color, 0, light), 0.18, 0.2), (_hue(color, 0.08, light + 0.04), 0.85, 0.3),
                 (_hue(color, -0.1, light), 0.7, 0.95), (_hue(color, 0.16, min(light + 0.1, 0.85), 0.5), 0.12, 0.92)]  # neighbours on the colour wheel, no complement
        for col, cx, cy in glows:
            cx, cy = cx + rng.uniform(-0.08, 0.08), cy + rng.uniform(-0.08, 0.08)
            r = rng.uniform(0.38, 0.55)
            d2 = ((u - cx) * width / height) ** 2 + (v - cy) ** 2
            a = np.exp(-d2 / (2 * (r * 0.55) ** 2))[..., None] * (0.9 if dark else 0.85)
            img = img * (1 - a) + np.array(col, 'float32') * a
    elif kind == 'spotlight':
        h, l, s = colorsys.rgb_to_hls(*_rgb(color))
        edge = np.array(colorsys.hls_to_rgb(h, 0.06 if dark else 0.9, min(s, 0.5)), 'float32')
        centre = np.array(colorsys.hls_to_rgb(h, 0.3 if dark else 0.99, min(s, 0.6)), 'float32')
        d = np.sqrt(((u - 0.5) * width / height) ** 2 + ((v - 0.45) * 1.15) ** 2)
        a = np.clip(1 - d / 0.95, 0, 1)[..., None] ** 1.6
        img = edge * (1 - a) + centre * a
    elif kind == 'grain':
        h, l, s = colorsys.rgb_to_hls(*_rgb(color))
        base = np.array(colorsys.hls_to_rgb(h, 0.12 if dark else 0.955, min(s, 0.18)), 'float32')
        img = np.ones((height, width, 3), 'float32') * base
        fibre = rng.normal(0, 1, (height // 2 + 1, width // 2 + 1)).astype('float32')
        fibre = np.kron(fibre, np.ones((2, 2), 'float32'))[:height, :width]
        img = img + (fibre * (0.018 if dark else 0.022))[..., None]
    else:
        raise ValueError(f'배경 종류는 {", ".join(KINDS)} 중 하나입니다.')
    img = img + rng.normal(0, 0.006, img.shape).astype('float32')  # dither against banding
    return (np.clip(img, 0, 1) * 255 + 0.5).astype('uint8')


def backdrop(kind, deck, color='#1F3A68', dark=False, seed=None, left=0, top=0, width=W, height=H):
    from PIL import Image
    deck = Path(deck)
    if not deck.suffix.lower() == '.html':
        raise ValueError('--deck에 덱 HTML 파일을 주세요(배경 그림을 그 옆 .assets/backdrops에 저장합니다).')
    if kind not in KINDS:
        raise ValueError(f'배경 종류는 {", ".join(KINDS)} 중 하나입니다.')
    seed = 0 if seed is None else seed
    key = hashlib.sha1(f'{kind}{color}{dark}{seed}{width}{height}'.encode()).hexdigest()[:8]
    folder = deck.with_name(deck.stem + '.assets') / 'backdrops'
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f'{kind}-{key}.png'
    if not out.is_file():
        Image.fromarray(render(kind, color.upper(), dark, seed, round(width), round(height))).save(out, optimize=True)
    with Image.open(out) as im:  # the colour text laid on it is judged against (contrast check)
        mean = im.convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
    ground = '#' + ''.join(f'{v:02X}' for v in mean)
    rel = out.relative_to(deck.parent).as_posix()
    kb = out.stat().st_size / 1024
    return (f'<!-- backdrop {kind}{" dark" if dark else ""} {width:.0f}x{height:.0f}px ({kb:.0f}KB): 장표 맨 앞에 두세요. '
            f'글 색은 배경에 맞춰 바꾸세요 -->\n'
            f'<img data-pptx="image" data-backdrop="{kind}" data-ground="{ground}" src="{rel}" alt="" style="position:absolute;left:{left:.0f}px;'
            f'top:{top:.0f}px;width:{width:.0f}px;height:{height:.0f}px;object-fit:cover">')
