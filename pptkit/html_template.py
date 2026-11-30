"""Company PowerPoint templates under HTML decks.

`pptkit html template corp.pptx` describes a template once: its layouts, theme colours and fonts, the areas its
masters already use (logos, bands) and a PNG of every layout for the HTML preview. `html build --template` then
draws the HTML slides on those layouts, so the master's background, logo and footer art stay the company's own.
"""
from pathlib import Path
import re
import shutil
import tempfile

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

WIDE = (12192000, 6858000)  # 13.333 x 7.5 in: the 1280 x 720 px HTML slide at 96 dpi
PX = 9525  # EMU per CSS px
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
BLANK = ('blank', '빈 화면', '빈화면', '공백', '제목 없음')
FRAME = (PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER)


def _scale(root, k):
    """Resize master/layout geometry and type by k (an older 10 x 5.625 in 16:9 template -> 13.333 x 7.5 in)."""
    for el in root.iter(A + 'off', A + 'chOff'):
        for key in ('x', 'y'):
            el.set(key, str(round(int(el.get(key)) * k)))
    for el in root.iter(A + 'ext', A + 'chExt'):
        if 'cx' in el.attrib:  # a:extLst/a:ext extension entries carry a uri, not a size
            for key in ('cx', 'cy'):
                el.set(key, str(round(int(el.get(key)) * k)))
    for el in root.iter(A + 'rPr', A + 'defRPr', A + 'endParaRPr'):
        if el.get('sz'):
            el.set('sz', str(round(int(el.get('sz')) * k)))


def layouts(prs):
    return [layout for master in prs.slide_masters for layout in master.slide_layouts]


def open_template(path):
    """The template with its sample slides removed, at the HTML slide size. Returns (presentation, notes)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    prs = Presentation(path)
    w, h = prs.slide_width, prs.slide_height
    if abs(w / h - 16 / 9) > 0.02:
        raise ValueError(f'템플릿 비율이 {w / h:.2f}:1입니다({w / 914400:.2f}×{h / 914400:.2f}in). HTML 장표는 16:9입니다. '
                         '회사 템플릿의 16:9 버전을 쓰거나 --template 없이 빌드하세요.')
    notes = []
    if abs(w - WIDE[0]) > 9525:
        k = WIDE[0] / w
        for master in prs.slide_masters:
            _scale(master._element, k)
            for layout in master.slide_layouts:
                _scale(layout._element, k)
        notes.append(f'템플릿 크기 {w / 914400:.2f}×{h / 914400:.2f}in → 13.33×7.5in로 맞춤(마스터 도형·글자 크기 x{k:.3g})')
    prs.slide_width, prs.slide_height = WIDE
    ids = prs.slides._sldIdLst
    for sid in list(ids):  # sample slides in the template are not part of the deck
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    return prs, notes


def _content(layout):
    return [ph for ph in layout.placeholders if ph.placeholder_format.type not in FRAME]


def pick(prs, name=None):
    """A layout by 1-based number or name; without a name the blank layout (or the one with fewest placeholders)."""
    items = layouts(prs)
    if name:
        name = str(name).strip()
        if name.isdigit() and 1 <= int(name) <= len(items):
            return items[int(name) - 1]
        for match in (lambda l: l.name == name, lambda l: name.lower() in l.name.lower()):
            found = [l for l in items if match(l)]
            if found:
                return found[0]
        raise ValueError(f"템플릿에 '{name}' 레이아웃이 없습니다. 있는 레이아웃: "
                         + ', '.join(f'{i} {l.name}' for i, l in enumerate(items, 1)))
    for layout in items:
        if layout.name.strip().lower() in BLANK:
            return layout
    return min(items, key=lambda l: len(_content(l)))


def clear(slide):
    """Placeholders copied from the layout would show 'Click to add title' boxes; the HTML draws its own text."""
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)


def decorations(layout):
    """Boxes (px on the 1280 x 720 slide) that the layout and its master draw: logos, bands, footer art.
    Full-bleed pictures count as background and are left out."""
    shapes = list(layout.shapes)
    if layout._element.get('showMasterSp') != '0':
        shapes = list(layout.slide_master.shapes) + shapes
    out = []
    for s in shapes:
        if s.is_placeholder or s.width is None or s.left is None:
            continue
        box = {'x': s.left / PX, 'y': s.top / PX, 'w': s.width / PX, 'h': s.height / PX}
        if box['w'] * box['h'] > 0.4 * 1280 * 720 or box['w'] < 2 and box['h'] < 2:
            continue
        out.append({'name': s.name, **{k: round(v) for k, v in box.items()}})
    return out


def theme(prs):
    """Theme colours (dk1, lt1, accent1..6) and fonts (major/minor latin and East Asian) of the first master."""
    try:
        root = etree.fromstring(prs.slide_master.part.part_related_by(RT.THEME).blob)
    except KeyError:
        return {}, {}
    colors = {}
    scheme = root.find(f'.//{A}clrScheme')
    for el in scheme if scheme is not None else []:
        tag = etree.QName(el).localname
        if len(el) and tag in ('dk1', 'lt1', 'dk2', 'lt2', 'accent1', 'accent2', 'accent3', 'accent4', 'accent5', 'accent6'):
            val = el[0].get('val') or ''
            colors[tag] = '#' + (val if re.fullmatch(r'[0-9A-Fa-f]{6}', val) else el[0].get('lastClr') or '000000').upper()
    fonts = {}
    for kind in ('major', 'minor'):
        node = root.find(f'.//{A}{kind}Font')
        if node is None:
            continue
        latin, ea = node.find(A + 'latin'), node.find(A + 'ea')
        fonts[kind] = [f.get('typeface') for f in (latin, ea) if f is not None and f.get('typeface')]
    return colors, fonts


def _luma(hex_color):
    r, g, b = (int(hex_color.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def template_notes(data, template):
    """Lines for preview/build: HTML text, tables, charts and images on the template's logo or band ('겹침'), and dark
    slide backgrounds that the template's layout background replaces ('템플릿')."""
    prs, _ = open_template(template)
    notes = []
    for n, record in enumerate(data['slides'], 1):
        layout = pick(prs, record.get('layout'))
        deco = decorations(layout)
        bg = record.get('background') or {}
        if bg.get('hex') and _luma(bg['hex']) < 0.5:  # dark designs lose their background on the template
            notes.append(f"템플릿 S{n}: 배경색 #{bg['hex']}은 템플릿에서 쓰이지 않고 '{layout.name}' 레이아웃 배경이 보입니다. "
                         '밝은 글자가 안 보일 수 있으니 어두운 레이아웃을 고르거나 전체 면 shape를 까세요.')
        for e in record['entries']:
            if e['kind'] not in ('text', 'table', 'chart', 'image'):
                continue
            r = e.get('ink', e['box'])
            for d in deco:
                ix = min(r['x'] + r['w'], d['x'] + d['w']) - max(r['x'], d['x'])
                iy = min(r['y'] + r['h'], d['y'] + d['h']) - max(r['y'], d['y'])
                if ix > 4 and iy > 4:
                    what = ("'" + ''.join(x['text'] for x in e.get('runs', [])).strip()[:16] + "'" if e['kind'] == 'text'
                            else {'table': '표', 'chart': '차트', 'image': '이미지'}[e['kind']])
                    notes.append(f"겹침 S{n}: {what}이 템플릿 '{layout.name}'의 {d['name']} 영역"
                                 f"({d['x']},{d['y']},{d['w']}×{d['h']}px)과 겹칩니다.")
    return notes


def describe(path, out=None, render=True):
    prs, notes = open_template(path)
    items = layouts(prs)
    path = Path(path)
    out = Path(out or path.with_suffix('.template'))
    colors, fonts = theme(prs)
    lines = [f'{path.name}: 16:9, 레이아웃 {len(items)}개'] + notes
    if colors:
        lines.append('색: ' + ' · '.join(f'{k} {v}' for k, v in colors.items()) + '  (HTML CSS 변수에 그대로 쓰세요)')
    if fonts:
        lines.append('서체: ' + ' · '.join(f"{k} {'/'.join(v)}" for k, v in fonts.items()))
    default = pick(prs)
    lines.append('레이아웃: ' + ' · '.join(f"{i} {l.name}{'(기본)' if l is default else ''}"
                                         for i, l in enumerate(items, 1)))
    groups = {}  # layouts that share the same master art are listed once
    for i, layout in enumerate(items, 1):
        area = ', '.join(f"{d['name']} ({d['x']},{d['y']},{d['w']}×{d['h']})" for d in decorations(layout)) or '없음'
        groups.setdefault(area, []).append(i)
    lines.append('비워 둘 영역 (x,y,w×h px, 1280×720 기준):')
    lines += [f'  {_span(nums)}: {area}' for area, nums in groups.items()]
    if render:
        lines.append(_render(prs, items, out))
    rel = out.name
    lines.append(f'HTML: <section class="slide" data-layout="{items[0].name}" '
                 f'style="background:#fff url({rel}/layout-01.png) center/cover"> … 배경 그림은 미리보기용이며 '
                 f'PPT에서는 템플릿 레이아웃이 배경이 됩니다. 빌드: pptkit html build deck.html --template {path.name}')
    return '\n'.join(lines)


def _span(nums):
    """1,2,3,5 -> '1-3,5'"""
    parts, start = [], nums[0]
    for a, b in zip(nums, nums[1:] + [None]):
        if b != a + 1:
            parts.append(f'{start}-{a}' if a != start else str(a))
            start = b
    return ','.join(parts)


def _render(prs, items, out):
    from .html_deck import render_pptx
    for layout in items:
        clear(prs.slides.add_slide(layout))
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        deck = Path(td) / 'layouts.pptx'
        prs.save(deck)
        try:
            render_pptx(deck, Path(td) / 'png')
        except RuntimeError as exc:
            return f'레이아웃 그림 생략: {exc}'
        for i in range(1, len(items) + 1):
            shutil.copy(Path(td) / 'png' / f'slide-{i:02}.png', out / f'layout-{i:02}.png')
        shutil.copy(Path(td) / 'png' / 'contact-sheet.png', out / 'layouts.png')
    return f'레이아웃 그림 → {out}/layout-NN.png (한눈에 보기: {out}/layouts.png)'
