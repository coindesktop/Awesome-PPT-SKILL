"""Choropleth maps (South Korea's 17 시도) as editable PowerPoint shapes.

The asset lives in html_runtime/system/maps.js (Natural Earth, public domain). The browser computes the layout once
(scale, colours, label boxes, legend, the 울릉도·독도 box) and the extractor hands it over, so the PPT map matches the
preview: one freeform per region, text boxes for labels and legend, all in one group named after the element.
"""
import json
import re
from pathlib import Path

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Pt

JS = Path(__file__).parent / 'html_runtime' / 'system' / 'maps.js'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
PX = 9525
_MAPS = None



def load():
    global _MAPS
    if _MAPS is None:
        for line in JS.read_text(encoding='utf-8').splitlines():
            if line.startswith('window.PPTKIT_MAPS='):
                _MAPS = json.loads(line[len('window.PPTKIT_MAPS='):].rstrip(';'))
    return _MAPS


def match(name, kind='korea-sido'):
    """Region code for a name as reports write it (서울, 서울특별시, 서울시, Seoul, KR-11 / 미국, US, USA), a group name
    of that map ('group'), or None."""
    name = str(name).strip()
    asset = load()[kind]
    if name in asset.get('groups', {}):
        return 'group'
    for r in asset['regions']:
        if name in r['aliases'] or name == r['code']:
            return r['code']
    return None


def city(name, kind):
    """[short name, aliases, lon, lat] of a city the map knows (천안, 평택시 / 호치민, LA), or None."""
    name = str(name).strip()
    for row in load()[kind].get('cities', []):
        if name in (row[0], *row[1]) or name.rstrip('시군') == row[0]:
            return row
    return None


def pick(names):
    """The map whose regions or cities the row labels name most often (시도 -> korea-sido, 자치구 -> seoul-gu,
    나라·해외 도시 -> world)."""
    names = [str(n) for n in names]
    def score(kind):
        regions = sum(match(n, kind) is not None for n in names)
        towns = sum(match(n, kind) is None and city(n, kind) is not None for n in names)
        return (regions + towns, kind == 'korea-sido')
    return max(load(), key=score)


def _rings(d):
    return [[tuple(map(float, p.split(','))) for p in sub.split('L')] for sub in re.findall(r'M([^Z]*)Z', d)]


def _emu(px):
    return Emu(round(px * PX))


def _rgb(hex_color):
    return RGBColor.from_string(hex_color.lstrip('#').upper())


def _freeform(shapes, rings, left, top, scale, fill, stroke, width):
    """One custom-geometry shape holding every ring of a region, sized to the region's own box."""
    xs = [x for r in rings for x, _ in r]
    ys = [y for r in rings for _, y in r]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    shape = shapes.add_shape(MSO_SHAPE.RECTANGLE, _emu(left + x0 * scale), _emu(top + y0 * scale),
                             _emu(max(w * scale, 1)), _emu(max(h * scale, 1)))
    sp = shape._element
    style = sp.find(f'{P}style')
    if style is not None:
        sp.remove(style)
    geom = sp.spPr.find(f'{A}prstGeom')
    cust = etree.Element(f'{A}custGeom')
    for tag in ('avLst', 'gdLst', 'ahLst', 'cxnLst'):
        etree.SubElement(cust, f'{A}{tag}')
    etree.SubElement(cust, f'{A}rect', l='l', t='t', r='r', b='b')
    paths = etree.SubElement(cust, f'{A}pathLst')
    k = 100
    for ring in rings:
        path = etree.SubElement(paths, f'{A}path', w=str(round(w * k)), h=str(round(h * k)))
        for i, (x, y) in enumerate(ring):
            step = etree.SubElement(path, f'{A}moveTo' if i == 0 else f'{A}lnTo')
            etree.SubElement(step, f'{A}pt', x=str(round((x - x0) * k)), y=str(round((y - y0) * k)))
        etree.SubElement(path, f'{A}close')
    geom.addprevious(cust)
    sp.spPr.remove(geom)
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill)
    shape.line.color.rgb = _rgb(stroke)
    shape.line.width = Pt(width * 0.75)
    ln = sp.spPr.find(f'{A}ln')
    etree.SubElement(ln, f'{A}round')
    return shape


def _text(shapes, x, y, w, h, lines, font, color, align=PP_ALIGN.CENTER):
    box = shapes.add_textbox(_emu(x), _emu(y), _emu(w), _emu(h))
    tf = box.text_frame
    tf.word_wrap, tf.auto_size = False, MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = Pt(line['size'] * 1.25 * 0.75)
        r = p.add_run()
        r.text = line['text']
        r.font.size, r.font.bold, r.font.name = Pt(line['size'] * 0.75), line.get('bold', False), font
        r.font.color.rgb = _rgb(color)
        ea = etree.SubElement(r.font._rPr, f'{A}ea')
        ea.set('typeface', font)
    return box


def draw(slide, entry):
    L, spec, box = entry['layout'], entry['data'], entry['box']
    asset = load()[L['map']]
    group = slide.shapes.add_group_shape()
    shapes = group.shapes
    left, top, s = box['x'] + L['ox'], box['y'] + L['oy'], L['s']
    for region, paint in zip(asset['regions'], L['regions']):
        shape = _freeform(shapes, _rings(region['d']), left, top, s, paint['fill'], L['stroke'], L['strokeWidth'])
        shape.name = f"map:{region['short']}"
    font = L['font']
    for b in L['boxes']:
        frame = shapes.add_shape(MSO_SHAPE.RECTANGLE, _emu(box['x'] + b['x']), _emu(box['y'] + b['y']), _emu(b['w']), _emu(b['h']))
        style = frame._element.find(f'{P}style')
        if style is not None:
            frame._element.remove(style)
        frame.fill.background()
        frame.line.color.rgb, frame.line.width = _rgb('#9AA3AD'), Pt(0.75)
        _text(shapes, box['x'] + b['x'] + 6, box['y'] + b['y'] + 2, b['w'] - 8, b['size'] * 1.6,
              [{'text': b['label'], 'size': b['size']}], font, '#5B6570', PP_ALIGN.LEFT)
    for point in L.get('points', []):
        dot = shapes.add_shape(MSO_SHAPE.OVAL, _emu(box['x'] + point['x'] - point['r']), _emu(box['y'] + point['y'] - point['r']),
                               _emu(2 * point['r']), _emu(2 * point['r']))
        style = dot._element.find(f'{P}style')
        if style is not None:
            dot._element.remove(style)
        dot.fill.solid()
        dot.fill.fore_color.rgb = _rgb(point['fill'])
        dot.line.color.rgb, dot.line.width = _rgb('#FFFFFF'), Pt(1.1)
        dot.name = f"point:{point['name']}"
    for label in L['labels']:
        if label['leader']:
            x1, y1, x2, y2 = label['leader']
            line = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, _emu(box['x'] + x1), _emu(box['y'] + y1),
                                        _emu(box['x'] + x2), _emu(box['y'] + y2))
            line.line.color.rgb, line.line.width = _rgb('#7A848E'), Pt(0.75)
        tb = _text(shapes, box['x'] + label['x'], box['y'] + label['y'], label['w'], label['h'], label['lines'], font, label['color'],
                   PP_ALIGN.LEFT if label.get('align') == 'left' else PP_ALIGN.CENTER)
        tb.name = f"label:{label['lines'][0]['text']}"
    for item in L['legend']:
        if item['kind'] == 'swatch':
            sw = shapes.add_shape(MSO_SHAPE.RECTANGLE, _emu(box['x'] + item['x']), _emu(box['y'] + item['y']),
                                  _emu(item['w']), _emu(item['h']))
            style = sw._element.find(f'{P}style')
            if style is not None:
                sw._element.remove(style)
            sw.fill.solid()
            sw.fill.fore_color.rgb = _rgb(item['fill'])
            sw.line.fill.background()
        else:
            _text(shapes, box['x'] + item['x'], box['y'] + item['y'], item['w'], item['h'],
                  [{'text': item['text'], 'size': item['size']}], font, item['color'], PP_ALIGN.LEFT)
    group.name = entry['name']
    valued = [f"{r['short']} {r['value']:g}" for r in L['regions'] if r.get('value') is not None]
    valued += [p['name'] + (f" {p['value']:g}" if p.get('value') is not None else '') for p in L.get('points', [])]
    group._element.nvGrpSpPr.cNvPr.set('descr', L.get('title', '지도') + (f" ({L['unit']})" if L['unit'] else '') + ': '
                                       + ', '.join(valued) + (f" · 자료 {L['source']}" if L['source'] else ''))
    return group


def spec_from_pivot(pv, attrs, source_name):
    """values {region: number} for `pivot --emit map`, plus row labels that are not regions."""
    from .html_bind import _body, _plain
    body = _body(pv)
    col = body.columns[-1]
    kind = pick(body.index)
    values, points, unknown = {}, {}, []
    for idx, v in body[col].items():
        if match(idx, kind):
            values[str(idx)] = _plain(v)
        elif city(idx, kind):
            points[str(idx)] = _plain(v)
        else:
            unknown.append(str(idx))
    spec = {'map': kind}
    if points:  # any row is a city (a branch, a plant, an office): bubbles, with regions at their centres
        spec['points'] = {**points, **values}
    else:
        spec['values'] = values
        unknown += list(points)
    spec['source'] = attrs.get('source') or source_name
    return spec, unknown
