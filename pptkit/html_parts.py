"""Device frames for product and service decks: `pptkit html device phone|laptop|browser`.

Each frame is printed as plain contract HTML (shapes, a rounded screenshot, a text box), so it previews in the
browser and becomes editable PowerPoint shapes with the screenshot as a picture - no image of a device.
"""
from html import escape
from pathlib import Path

FRAMES = ('phone', 'laptop', 'browser')


def _shape(x, y, w, h, color, radius=0, extra=''):
    return (f'<div data-pptx="shape" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;'
            f'height:{h:.0f}px;background:{color};border-radius:{radius:.0f}px{extra}"></div>')


def _screen(x, y, w, h, src, alt, radius, placeholder):
    if not src:
        return _shape(x, y, w, h, placeholder, radius)
    return (f'<img data-pptx="image" src="{escape(src)}" alt="{escape(alt)}" style="position:absolute;left:{x:.0f}px;'
            f'top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;object-fit:cover;border-radius:{radius:.0f}px">')


def phone(left, top, height, src=None, alt='앱 화면', body='#15171A'):
    w = height * 0.49
    radius, bezel = w * 0.16, w * 0.034
    sx, sy, sw, sh = left + bezel, top + bezel, w - 2 * bezel, height - 2 * bezel
    island_w, island_h = w * 0.3, height * 0.027
    return '\n'.join([
        f'<!-- phone {w:.0f}x{height:.0f}px: body, screen, camera island -->',
        _shape(left, top, w, height, body, radius),
        _screen(sx, sy, sw, sh, src, alt, radius - bezel, '#E9ECEF'),
        _shape(left + (w - island_w) / 2, sy + height * 0.016, island_w, island_h, '#050506', island_h / 2),
    ])


def laptop(left, top, width, src=None, alt='서비스 화면', body='#1D1F22'):
    lid_h = width * 0.63
    bezel, chin = width * 0.022, width * 0.03
    base_w, base_h = width * 1.16, width * 0.034
    base_x = left - (base_w - width) / 2
    return '\n'.join([
        f'<!-- laptop {base_w:.0f}x{lid_h + base_h:.0f}px: lid, screen, base, notch -->',
        _shape(left, top, width, lid_h, body, width * 0.025),
        _screen(left + bezel, top + bezel, width - 2 * bezel, lid_h - bezel - chin, src, alt, 2, '#E9ECEF'),
        _shape(base_x, top + lid_h - 1, base_w, base_h, '#C9CDD2', base_h / 2),
        _shape(left + width * 0.42, top + lid_h - 1, width * 0.16, base_h * 0.45, '#A9AEB4', base_h * 0.22),
    ])


def browser(left, top, width, height, src=None, alt='웹 화면', url='example.com'):
    bar, r = 40, 10
    dots = ''.join(_shape(left + 16 + i * 18, top + 15, 10, 10, c, 5) for i, c in enumerate(('#FF5F57', '#FEBC2E', '#28C840')))
    pill_w = min(width * 0.5, 420)
    pill_x = left + (width - pill_w) / 2
    return '\n'.join([
        f'<!-- browser {width:.0f}x{height:.0f}px: window, page, bar, dots, address -->',
        _shape(left, top, width, height, '#F1F3F5', r, ';box-shadow:rgba(16,24,40,0.12) 0px 12px 32px'),
        _screen(left, top + bar - r, width, height - bar + r, src, alt, r, '#FFFFFF'),
        _shape(left, top + r, width, bar - r, '#F1F3F5'),
        dots,
        _shape(pill_x, top + 8, pill_w, 24, '#FFFFFF', 12),
        f'<p data-pptx="text" style="position:absolute;left:{pill_x:.0f}px;top:{top + 8:.0f}px;width:{pill_w:.0f}px;'
        f'height:24px;margin:0;font-size:12px;line-height:24px;color:#5B6570;text-align:center">{escape(url)}</p>',
    ])


def frame(kind, left, top, size, src=None, alt=None, url=None, height=None):
    if kind == 'phone':
        return phone(left, top, size, src, alt or '앱 화면')
    if kind == 'laptop':
        return laptop(left, top, size, src, alt or '서비스 화면')
    if kind == 'browser':
        if not height:  # the page shows whole: window height follows the screenshot's proportions
            height = size * 0.62
            if src and Path(src).is_file():
                from PIL import Image
                with Image.open(src) as im:
                    height = size * im.height / im.width + 30
        return browser(left, top, size, height, src, alt or '웹 화면', url or 'example.com')
    raise ValueError(f'기기 종류는 {", ".join(FRAMES)} 중 하나입니다.')


FLAG_EXTRA = {'eu': ['EU', '유럽연합', 'European Union'], 'un': ['UN', '유엔', '국제연합'],
              'gb-eng': ['잉글랜드', 'England'], 'gb-sct': ['스코틀랜드', 'Scotland'], 'gb-wls': ['웨일스', 'Wales']}


def flag_code(name):
    """flag-icons code for a country name as reports write it (미국, US, USA, United States, 유럽연합 ...)."""
    import json
    name = str(name).strip()
    folder = Path(__file__).parent / 'flags'
    if (folder / '4x3' / f'{name.lower()}.png').is_file():
        return name.lower()
    for code, names in FLAG_EXTRA.items():
        if name in names:
            return code
    from . import maps
    code = maps.match(name, 'world')
    if code and code != 'group':
        region = next(r for r in maps.load()['world']['regions'] if r['code'] == code)
        iso2 = region.get('iso2', '').lower()
        if (folder / '4x3' / f'{iso2}.png').is_file():
            return iso2
    names = json.loads((folder / 'index.json').read_text(encoding='utf-8'))['names']
    for code, english in names.items():
        if english.lower() == name.lower():
            return code
    return None


def flags(names, deck, left=0, top=0, size=48, round_=False, gap=12, across=False):
    """Copy the flags a deck uses next to it and print their img tags (with a hairline frame so white flags keep
    their edge on a white slide). size = height px (4:3 width follows; round flags are size x size)."""
    deck = Path(deck)
    assets = deck.with_name(deck.stem + '.assets')
    folder = (assets if assets.is_dir() else deck.parent) / 'flags'
    ratio = '1x1' if round_ else '4x3'
    h = size
    w = size if round_ else round(size * 4 / 3)
    out, missing = [], []
    for i, name in enumerate(names):
        code = flag_code(name)
        if not code:
            missing.append(name)
            continue
        src = Path(__file__).parent / 'flags' / ratio / f'{code}.png'
        (folder / ratio).mkdir(parents=True, exist_ok=True)
        shutil_copy(src, folder / ratio / src.name)
        rel = (folder / ratio / src.name).relative_to(deck.parent).as_posix()
        x, y = (left + i * (w + gap), top) if across else (left, top + i * (h + gap))
        radius = '50%' if round_ else '2px'
        out.append(f'<div data-pptx="shape" style="position:absolute;left:{x - 1:.0f}px;top:{y - 1:.0f}px;width:{w + 2:.0f}px;'
                   f'height:{h + 2:.0f}px;background:#D5D9DF;border-radius:{radius}"></div>')
        out.append(f'<img data-pptx="image" src="{escape(rel)}" alt="{escape(str(name))} 국기" style="position:absolute;'
                   f'left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;object-fit:cover;border-radius:{radius}">')
    if missing:
        out.append(f'<!-- 국기를 찾지 못함: {", ".join(missing)} (나라 이름·ISO 코드로 다시) -->')
    return '\n'.join(out)


def shutil_copy(src, dst):
    import shutil
    if not dst.exists():
        shutil.copy(src, dst)
