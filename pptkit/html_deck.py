"""HTML contract v1: Chromium layout -> native PowerPoint objects.

Only explicitly supported elements are exported. Unsupported visible content fails
before writing a PPTX; no full-slide screenshot fallback is used.
"""
import base64
from collections import Counter
from io import BytesIO
import json
import math
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
from urllib.request import url2pathname

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK, XL_LEGEND_POSITION, XL_AXIS_CROSSES
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

HERE = Path(__file__).parent / "html_runtime"
WIDTH, HEIGHT = 1280, 720


def _playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError as exc:
        raise RuntimeError('HTML 의존성이 없습니다. pptkit[html]을 설치하고 pptkit html setup을 실행하세요.') from exc


FIT_JS = r"""() => {
  // A text box whose words do not fit gets smaller type, a step at a time, down to 60% of its size and never
  // below 10px (type already under 12px may lose 15%): first the glyphs only (a one-line label stays centred in its
  // line), then the line height too.
  // Still too long: the box grows downward, up to three times its height (or 60px) and within the slide. Beyond
  // that it is put back as it was and the overflow is reported as an error. data-nofit opts out.
  const fitted = [];
  const slides = [...document.querySelectorAll('section.slide')];
  slides.forEach((slide, si) => {
    for (const el of slide.querySelectorAll('[data-pptx="text"]')) {
      if (el.hasAttribute('data-nofit')) continue;
      const over = () => el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 4;
      if (!over()) continue;
      const s = getComputedStyle(el);
      const size0 = parseFloat(s.fontSize), lh0 = s.lineHeight === 'normal' ? size0 * 1.2 : parseFloat(s.lineHeight);
      const keep = {font: el.style.fontSize, lh: el.style.lineHeight};
      const kids = [...el.querySelectorAll('*')].filter(k => k.style.fontSize).map(k => [k, parseFloat(getComputedStyle(k).fontSize), k.style.fontSize]);
      const floor = Math.max(Math.min(10, size0 * 0.85), size0 * 0.6);  // never below 10px, unless it was already small
      const apply = (size, lines) => {
        const r = size / size0;
        el.style.fontSize = size + 'px';
        el.style.lineHeight = (lines ? lh0 * r : lh0) + 'px';
        kids.forEach(([k, f]) => { k.style.fontSize = (f * r) + 'px'; });
      };
      let done = false;
      for (const lines of [false, true]) {
        for (let size = size0; size >= floor - 0.01; size -= Math.max(0.5, size0 * 0.04)) {
          apply(size, lines);
          if (!over()) { fitted.push({slide: si + 1, text: el.textContent.trim().replace(/\s+/g, ' ').slice(0, 18),
                                       from: size0, to: Math.round(size * 10) / 10}); done = true; break; }
        }
        if (done) break;
      }
      if (!done) {  // still too long at the floor: the box grows downward so every word shows, if the slide has room
        const h0 = el.getBoundingClientRect().height, room = slide.getBoundingClientRect().bottom - el.getBoundingClientRect().top;
        el.style.height = Math.ceil(el.scrollHeight) + 'px';
        const grown = el.getBoundingClientRect().height;  // a box many times too small is a mistake to fix, not to hide
        if (!over() && grown <= room && grown <= Math.max(3 * h0, h0 + 60)) {
          fitted.push({slide: si + 1, text: el.textContent.trim().replace(/\s+/g, ' ').slice(0, 18), from: size0,
                       to: Math.round(parseFloat(getComputedStyle(el).fontSize) * 10) / 10,
                       grow: Math.round(el.getBoundingClientRect().height - h0)});
        } else {
          el.style.height = ''; el.style.fontSize = keep.font; el.style.lineHeight = keep.lh;
          kids.forEach(([k, , orig]) => { k.style.fontSize = orig; });
        }
      }
    }
  });
  return fitted;
}"""


def fit_notes(data):
    """Text the measurement made smaller so it fits its box: worth a look, since smaller type was not the plan."""
    return [(f"S{f['slide']}: '{f['text']}' 글이 상자에 다 들어가지 않아 글자를 {f['from']:g}→{f['to']:g}px로 줄이고 상자를 "
             f"{f['grow']}px 늘렸습니다. 다른 요소와 겹치는지 보고 글을 줄이세요." if f.get('grow') else
             f"S{f['slide']}: '{f['text']}' 글자를 {f['from']:g}→{f['to']:g}px로 줄여 상자에 맞췄습니다. 글을 줄이거나 상자를 키우면 원래 크기로 돌아갑니다.")
            for f in data.get('fitted', [])]


def _measure(source, previews=None):
    source = Path(source).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    with _playwright()() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as exc:
            raise RuntimeError('Chromium 실행 실패. pptkit html setup을 실행하세요. ' + str(exc)[:200]) from exc
        try:
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            # Decks are local artifacts. External dependencies must be downloaded first.
            page.route('http://**/*', lambda route: route.abort())
            page.route('https://**/*', lambda route: route.abort())
            page.goto(source.as_uri(), wait_until="load")
            page.evaluate("async () => { await document.fonts.ready; if(window.pptkitReady) await window.pptkitReady; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); }")
            if page.evaluate("() => !!document.querySelector('[data-shape]')"):  # preset shapes look the same without system.css
                page.add_style_tag(content=SHAPES_CSS)
            split = page.evaluate((HERE / "split.js").read_text(encoding="utf-8"))  # long tables continue on new slides
            _draw_icons(page)  # decks that did not load icons.js still preview their icons
            _draw_qr(page)
            _draw_maps(page)
            _draw_connectors(page)
            fitted = page.evaluate(FIT_JS)  # text that overflows its box: smaller type instead of a stop, reported
            result = page.evaluate((HERE / "extract.js").read_text(encoding="utf-8"))
            result["fitted"] = fitted
            result["split"] = split
            if previews:
                previews = Path(previews)
                previews.mkdir(parents=True, exist_ok=True)
                paths=[]
                for i, locator in enumerate(page.locator("section.slide").all(), 1):
                    target=previews / f"slide-{i:02}.png"
                    locator.screenshot(path=str(target), animations="disabled")
                    paths.append(target)
                _contact_sheet(paths, previews / "contact-sheet.png")
            errors = result["errors"] + _chart_errors(result)
            if errors:
                raise ValueError("\n".join(errors))
            return result
        finally:
            browser.close()


def _draw_icons(page):
    from . import icons
    names = page.evaluate("""() => [...new Set([...document.querySelectorAll('[data-pptx="icon"]')]
        .map(e => (e.dataset.weight || '') + ':' + (e.dataset.icon || '')))]""")
    markup = {}
    for key in names:
        weight, name = key.split(':', 1)
        if not weight and icons.resolve(name):
            markup[key] = icons.svg(icons.resolve(name))
        elif weight in icons.WEIGHTS and icons.solid_resolve(name):
            markup[key] = icons.solid_svg(name, weight)
    if markup:
        page.evaluate("""(m) => document.querySelectorAll('[data-pptx="icon"]').forEach(e => {
            const k = (e.dataset.weight || '') + ':' + (e.dataset.icon || '');
            if (!e.querySelector('svg') && m[k]) e.insertAdjacentHTML('beforeend', m[k]); })""", markup)


def _draw_qr(page):
    """A hand-written <i data-pptx="qr" data-qr="..."> with no SVG inside still previews."""
    items = page.evaluate("""() => [...document.querySelectorAll('[data-pptx="qr"]')].filter(e => !e.querySelector('svg'))
        .map(e => [e.dataset.qr || '', e.dataset.error || 'm'])""")
    if not items:
        return
    from .html_parts import qr_svg
    markup = {f'{t}|{e}': qr_svg(t, e) for t, e in items if t}
    page.evaluate("""(m) => document.querySelectorAll('[data-pptx="qr"]').forEach(e => {
        const k = (e.dataset.qr || '') + '|' + (e.dataset.error || 'm');
        if (!e.querySelector('svg') && m[k]) e.insertAdjacentHTML('beforeend', m[k]); })""", markup)


def _draw_maps(page):
    """Maps need maps.js: load it for decks that did not, then (re)draw so every map carries its layout."""
    if not page.evaluate("() => !!document.querySelector('[data-pptx=\"map\"]')"):
        return
    if not page.evaluate("() => !!window.pptkitDrawMaps"):
        page.add_script_tag(path=str(HERE / 'system' / 'maps.js'))
    page.evaluate("() => window.pptkitDrawMaps()")


def _draw_connectors(page):
    """Connectors are routed by connectors.js after everything else is laid out (icons, maps, fonts)."""
    if not page.evaluate("() => !!document.querySelector('[data-pptx=\"connector\"]')"):
        return
    if not page.evaluate("() => !!window.pptkitDrawConnectors"):
        page.add_script_tag(path=str(HERE / 'system' / 'connectors.js'))
    page.evaluate("() => window.pptkitDrawConnectors()")


def overlap_notes(data):
    """Elements that collide on the slide as the browser laid it out: a table, chart or image over a text box,
    or two text boxes partly over each other. Full containment (text on a card) is intended layering."""
    notes = []
    def inter(a, b):
        return (min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x']),
                min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']))
    def inside(a, b, tol=2):
        return (a['x'] >= b['x'] - tol and a['y'] >= b['y'] - tol and a['x'] + a['w'] <= b['x'] + b['w'] + tol
                and a['y'] + a['h'] <= b['y'] + b['h'] + tol)
    def label(e):
        if e['kind'] == 'text':
            return "'" + ''.join(r['text'] for r in e.get('runs', [])).strip().replace('\n', ' ')[:16] + "'"
        return {'table': '표', 'chart': '차트', 'image': '이미지'}[e['kind']]
    for n, slide in enumerate(data['slides'], 1):
        items = [e for e in slide['entries'] if e['kind'] in ('text', 'table', 'chart', 'image')]
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                if a['kind'] != 'text' and b['kind'] != 'text':
                    continue
                ra, rb = a.get('ink', a['box']), b.get('ink', b['box'])  # glyph extent for text, box otherwise
                if a['kind'] == 'text' and b['kind'] == 'text' and (inside(ra, rb) or inside(rb, ra)):
                    continue
                if a['kind'] == 'image' or b['kind'] == 'image':  # a caption laid wholly on a photo is a choice
                    if inside(ra if a['kind'] == 'text' else rb, rb if a['kind'] == 'text' else ra):
                        continue
                ix, iy = inter(ra, rb)
                if ix > 4 and iy > 4:
                    notes.append(f'S{n}: {label(a)}와 {label(b)}가 {round(iy)}px 겹칩니다. 위치를 옮기거나 영역을 줄이세요.')
    return notes


SOLID = {'image': '이미지', 'chart': '차트', 'table': '표', 'map': '지도', 'qr': 'QR', 'brand': '로고', 'icon': '아이콘'}


def detail_notes(data):
    """Breakage the eye finds late: pictures, charts or tables running into each other; text that a later picture
    or opaque shape covers (PowerPoint stacks in the same order); text spilling out of the card it sits on;
    content a few pixels from the slide edge; pictures blown up past their pixels, squashed (fill) or cropped
    to less than half. `data-overlap` on an element says its overlap is meant (a badge on a photo, a collage)."""
    notes = []
    def inter(a, b):
        return (min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x']),
                min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']))
    def inside(a, b, tol=2):
        return (a['x'] >= b['x'] - tol and a['y'] >= b['y'] - tol and a['x'] + a['w'] <= b['x'] + b['w'] + tol
                and a['y'] + a['h'] <= b['y'] + b['h'] + tol)
    def name(e):
        if e['kind'] == 'text':
            return "'" + ''.join(r['text'] for r in e.get('runs', [])).strip().replace('\n', ' ')[:14] + "'"
        if e['kind'] == 'image':
            return f"이미지({Path(str(e.get('src', ''))).name[:24] or e['name']})"
        return SOLID.get(e['kind'], e['kind'])
    def opaque(e):
        return (e['kind'] in ('image', 'chart', 'table', 'map')
                or (e['kind'] == 'shape' and not e.get('gradient') and (e.get('fill') or {}).get('alpha', 0) >= 0.95))
    for n, slide in enumerate(data['slides'], 1):
        es = slide['entries']
        # 1. solid parts running into each other (full containment in a photo or map is a choice: a badge on it)
        solid = [e for e in es if e['kind'] in SOLID and not e.get('overlapOk')]
        for i, a in enumerate(solid):
            for b in solid[i + 1:]:
                ix, iy = inter(a['box'], b['box'])
                if ix <= 4 or iy <= 4:
                    continue
                big, small = (a, b) if a['box']['w'] * a['box']['h'] >= b['box']['w'] * b['box']['h'] else (b, a)
                if big['kind'] in ('image', 'map') and inside(small['box'], big['box']):
                    continue
                notes.append(f'S{n}: {name(a)}와 {name(b)}가 가로 {round(ix)}px·세로 {round(iy)}px 겹칩니다. 한쪽을 옮기거나 줄이세요'
                             ' (일부러 겹친 것이면 data-overlap).')
        for i, t in enumerate(es):
            if t['kind'] != 'text' or t.get('into') or t.get('overlapOk') or not ''.join(r['text'] for r in t.get('runs', [])).strip():
                continue
            ink = t.get('ink', t['box'])
            area = max(ink['w'] * ink['h'], 1)
            # 2. text drawn first and covered by a later picture or opaque shape
            for e in es[i + 1:]:
                if e.get('overlapOk') or not opaque(e):
                    continue
                ix, iy = inter(ink, e['box'])
                if ix > 0 and iy > 0 and ix * iy >= 0.5 * area:
                    notes.append(f'S{n}: 글 {name(t)}가 뒤에 오는 {name(e) if e["kind"] != "shape" else "색 상자"}에 가려집니다. '
                                 'HTML에서 글을 그 요소 뒤에 쓰세요(PowerPoint도 같은 순서로 쌓습니다).')
                    break
            # 3. text spilling out of the card it sits on: the topmost shape under where the text starts
            under = [e for e in es[:i] if e['kind'] == 'shape' and e['box']['w'] >= 40 and e['box']['h'] >= 24
                     and (opaque(e) or any(sd['width'] for sd in e.get('sides', [])))
                     and e['box']['x'] <= ink['x'] + 2 <= e['box']['x'] + e['box']['w']
                     and e['box']['y'] <= ink['y'] + 2 <= e['box']['y'] + e['box']['h']]
            card = under[-1] if under else None
            if (card and not card.get('overlapOk') and not card.get('preset') and not card.get('ellipse')
                    and (card.get('radius') or 0) < 0.4 * min(card['box']['w'], card['box']['h'])  # a circle's box is not its edge
                    and card['box']['w'] * card['box']['h'] > 0.25 * area):
                c = card['box']
                spill = max(c['x'] - ink['x'], ink['x'] + ink['w'] - c['x'] - c['w'], c['y'] - ink['y'], ink['y'] + ink['h'] - c['y'] - c['h'])
                if spill > 3:
                    notes.append(f'S{n}: 글 {name(t)}가 놓인 상자 밖으로 {round(spill)}px 나갑니다. 글을 줄이거나 상자를 키우세요.')
            # 4. a line (axis, rule, connector leg) running through the words, unless the words have their own
            #    backing laid over the line (a chip, a badge)
            for j, e in enumerate(es):
                if e.get('overlapOk') or (j < i and any(opaque(k) and inside(ink, k['box'], 4) for k in es[j + 1:i])):
                    continue
                legs = []
                if e['kind'] == 'shape' and min(e['box']['w'], e['box']['h']) <= 3 and max(e['box']['w'], e['box']['h']) >= 20:
                    legs = [e['box']]
                elif e['kind'] == 'connector':
                    pts = (e.get('route') or {}).get('points') or []
                    legs = [{'x': min(a[0], b[0]) - 1, 'y': min(a[1], b[1]) - 1, 'w': abs(a[0] - b[0]) + 2, 'h': abs(a[1] - b[1]) + 2}
                            for a, b in zip(pts, pts[1:]) if a[0] == b[0] or a[1] == b[1]]
                def crosses(leg):  # through the glyphs, not along their edge
                    ix, iy = inter(ink, leg)
                    if ix <= 0 or iy <= 0:
                        return False
                    if leg['w'] <= 4:
                        return iy > 4 and ink['x'] + 3 < leg['x'] + leg['w'] / 2 < ink['x'] + ink['w'] - 3
                    return leg['h'] <= 4 and ix > 4 and ink['y'] + 3 < leg['y'] + leg['h'] / 2 < ink['y'] + ink['h'] - 3
                if any(crosses(leg) for leg in legs):
                    notes.append(f'S{n}: 글 {name(t)} 위로 {"연결선" if e["kind"] == "connector" else "선"}이 지나갑니다. 글이나 선을 옮기세요.')
                    break
        # 5. content a few pixels from the slide edge (full-bleed pictures and bands are meant)
        for e in es:
            if e['kind'] not in ('text', 'image', 'chart', 'table', 'map', 'qr', 'brand', 'icon') or e.get('overlapOk'):
                continue
            b = e.get('ink', e['box']) if e['kind'] == 'text' else e['box']
            gaps = {'왼쪽': b['x'], '오른쪽': WIDTH - b['x'] - b['w'], '위': b['y'], '아래': HEIGHT - b['y'] - b['h']}
            tight = [(side, g) for side, g in gaps.items() if 0.5 < g < 16]
            if tight and not (e['kind'] == 'image' and min(gaps.values()) <= 0.5):
                side, g = min(tight, key=lambda t: t[1])
                notes.append(f'S{n}: {name(e)}가 슬라이드 {side} 끝에서 {round(g)}px입니다. 바깥 여백(56~72px) 안으로 들이세요.')
        # 6. pictures: blown up, squashed, cropped to less than half
        for e in es:
            if e['kind'] != 'image' or not e.get('natural') or not e['natural'][0]:
                continue
            src = str(e.get('src', '')).lower()
            if src.endswith('.svg') or src.startswith('data:image/svg'):
                continue
            nw, nh = e['natural']
            w, h = e['box']['w'], e['box']['h']
            fit = e.get('fit', 'fill')
            scale = max(w / nw, h / nh) if fit == 'cover' else min(w / nw, h / nh) if fit == 'contain' else max(w / nw, h / nh)
            if scale > 1.25:
                notes.append(f'S{n}: {name(e)}가 원본({nw}×{nh}px)의 {scale:.1f}배로 늘어나 흐리게 보입니다. 더 큰 원본을 쓰거나 작게 놓으세요.')
            if fit == 'fill' and abs((w / h) / (nw / nh) - 1) > 0.03:
                notes.append(f'S{n}: {name(e)}의 가로세로 비율이 원본과 {abs((w / h) / (nw / nh) - 1):.0%} 달라 찌그러집니다. '
                             'object-fit: cover(잘라 채움)나 contain(전체 보임)을 쓰세요.')
            if fit == 'cover':
                shown = (w * h) / (nw * scale * nh * scale)
                if shown < 0.5:
                    notes.append(f'S{n}: {name(e)}의 {1 - shown:.0%}가 잘려 보이지 않습니다. 중요한 부분이 남는지 보고, 필요하면 원본을 미리 잘라 두세요.')
    return notes


def intent_notes(data, source=None):
    """A slide asked to carry too much: several frameworks, many large numbers or several charts and tables at
    once. One slide holds one claim and at most two supporting parts (references/multi-intent.md)."""
    notes = []
    sections = re.split(r'<section\b', Path(source).read_text(encoding='utf-8'))[1:] if source else []
    for n, slide in enumerate(data['slides'], 1):
        sec = sections[n - 1] if n <= len(sections) else ''
        frames = len(re.findall(r'<!-- framework ', sec))
        for kind, pct, size in re.findall(r'<!-- (?:framework )?(\S+?)[: ,][^>]*?scaled (\d+)% to fit (\d+x\d+)', sec):
            if int(pct) >= 85:
                continue  # a light squeeze reads the same
            notes.append(f'S{n}: {kind}를 {size} 칸에 넣으려고 {pct}%로 줄였습니다' + (' (글자가 너무 작아집니다)' if int(pct) < 70 else '')
                         + '. pptkit html panels의 fits 목록에 있는 틀을 쓰거나 더 넓은 칸에 두세요.')
        if frames >= 3:
            notes.append(f'S{n}: 프레임워크 {frames}개가 한 장에 있습니다(의도 {frames}개). 주인공 하나를 정해 '
                         'pptkit html panels main-side·stack으로 위계를 주거나 장을 나누세요.')
        elif frames == 2 and '<!-- panel ' not in sec:
            notes.append(f'S{n}: 프레임워크 2개는 pptkit html panels split·main-side로 격자·머리말·관계어를 맞추세요.')
        es = slide['entries']
        big = [e for e in es if e['kind'] == 'text' and not e.get('title') and max((r['size'] for r in e.get('runs', [])), default=0) >= 40]
        if len(big) >= 5:
            notes.append(f'S{n}: 큰 숫자·문장 {len(big)}개가 서로 경쟁합니다. 가장 중요한 하나만 크게, 나머지는 셋 이하로 줄이세요.')
        blocks = [e for e in es if e['kind'] in ('chart', 'table', 'map')]
        if len(blocks) >= 3:
            notes.append(f'S{n}: 차트·표·지도 {len(blocks)}개가 한 장에 있습니다. 결론에 가장 직접적인 하나를 주인공으로 두고 '
                         '나머지는 다음 장이나 부록으로 옮기세요.')
    return notes


def _luminance(hex_color):
    def channel(v):
        v = v / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _blend(top, under):
    """Colour of `top` (hex + alpha) laid over the opaque hex `under`."""
    a = top.get('alpha', 1)
    if a >= 1:
        return top['hex']
    mix = [round(int(top['hex'][i:i + 2], 16) * a + int(under[i:i + 2], 16) * (1 - a)) for i in (0, 2, 4)]
    return ''.join(f'{v:02x}' for v in mix)


def _ratio(fg, bg):
    la, lb = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def contrast_notes(data):
    """Text whose colour is too close to what is painted under it (WCAG AA: 4.5:1, large text 3:1). The background
    is the last filled shape drawn before the text that covers its centre, else the slide; text over a photo is
    not judged. Table cells use their own fill."""
    found = {}  # (text colour, background, required ratio) -> places: one line per colour pair
    def under(entries, upto, box, slide_bg):
        cx, cy = box['x'] + box['w'] / 2, box['y'] + box['h'] / 2
        for e in reversed(entries[:upto]):
            b = e['box']
            if not (b['x'] <= cx <= b['x'] + b['w'] and b['y'] <= cy <= b['y'] + b['h']):
                continue
            if e.get('ground'):  # a sticker, a blob or a generated backdrop says what colour lies under text on it
                hexa, _, alpha = e['ground'].lstrip('#').partition('/')
                return _blend({'hex': hexa.lower(), 'alpha': float(alpha or 1)}, under(entries, entries.index(e), box, slide_bg) or slide_bg)
            if e['kind'] == 'image':
                return None
            if e['kind'] == 'shape' and e['fill'].get('alpha', 0) > 0:
                return _blend(e['fill'], slide_bg)
        return slide_bg
    def check(n, label, styles, bg):
        worst = None
        for st in styles:
            fg = _blend(st['color'], bg)
            need = 3.0 if st['size'] >= 24 or (st['bold'] and st['size'] >= 18.66) else 4.5
            r = _ratio(fg, bg)
            if r < need and (worst is None or r / need < worst[0] / worst[1]):
                worst = (r, need, fg)
        if worst:
            found.setdefault((worst[2].upper(), bg.upper(), worst[1], round(worst[0], 1)), []).append(f'S{n} {label}')
    for n, slide in enumerate(data['slides'], 1):
        slide_bg = slide['background']['hex']
        entries = slide['entries']
        for i, e in enumerate(entries):
            if e['kind'] == 'text':
                bg = under(entries, i, e.get('ink', e['box']), slide_bg)
                text = ''.join(r['text'] for r in e['runs']).strip().replace('\n', ' ')
                if bg and text:
                    check(n, f"'{text[:16]}'", [r for r in e['runs'] if r['text'].strip()], bg)
            elif e['kind'] == 'icon':
                bg = under(entries, i, e['box'], slide_bg)
                if bg:
                    check(n, f"아이콘 {e['icon']}", [{'color': e['color'], 'size': 99, 'bold': True}], bg)
            elif e['kind'] == 'table':
                base = under(entries, i, e['box'], slide_bg)
                for cell in e['cells']:
                    bg = _blend(cell['fill'], base) if cell['fill'].get('alpha', 0) > 0 else base
                    if bg and cell['text'].strip():
                        check(n, f"표 '{cell['text'].strip()[:12]}'", [cell['style']], bg)
    return [f"색 #{fg} / 배경 #{bg} = {r:.1f}:1 (기준 {need:g}:1): " + ', '.join(places[:4])
            + (f' 외 {len(places) - 4}곳' if len(places) > 4 else '') + '. 색이나 배경을 바꾸세요.'
            for (fg, bg, need, r), places in found.items()]


def access_notes(data):
    """What PowerPoint's accessibility checker would flag: slides without a title, images without alt text."""
    untitled = [f'S{n}' for n, sl in enumerate(data['slides'], 1) if not any(e.get('title') for e in sl['entries'])]
    no_alt = [f"S{n} {e['name']}" for n, sl in enumerate(data['slides'], 1) for e in sl['entries']
              if e['kind'] == 'image' and e.get('alt') is None]
    notes = []
    if untitled:
        notes.append('제목 없는 장표 ' + ', '.join(untitled) + ': 장표 제목에 h1/h2를 쓰거나 data-title을 붙이세요.')
    if no_alt:
        notes.append('대체 텍스트 없는 이미지 ' + ', '.join(no_alt[:6]) + (f' 외 {len(no_alt) - 6}개' if len(no_alt) > 6 else '')
                     + ': alt="무엇을 보여 주는지"를 쓰고, 꾸밈용이면 alt=""로 두세요.')
    return notes


def consistency_notes(data):
    """Slide titles of the same style that sit or size apart from the rest: flipping through, a title that jumps
    a few pixels (6 to 40) reads as a mistake. Titles much larger or smaller than the usual one (a cover, a statement) are a
    different style and left alone; when half the titles move, the deck simply has two layouts."""
    titles = []
    for n, sl in enumerate(data['slides'], 1):
        t = next((e for e in sl['entries'] if e.get('title') and e['kind'] == 'text'), None)
        if t:
            titles.append((n, t['box']['x'], t['box']['y'], t['style']['size']))
    if len(titles) < 4:
        return []
    mid = lambda v: sorted(v)[len(v) // 2]
    size = mid([t[3] for t in titles])
    same = [t for t in titles if abs(t[3] - size) <= 0.15 * size]
    if len(same) < 4:
        return []
    x0, y0 = mid([t[1] for t in same]), mid([t[2] for t in same])
    notes = []
    # 6-40px: a slip (a far-off title is another composition: a divider, a photo essay)
    off = [(n, x - x0, y - y0) for n, x, y, _ in same if (abs(x - x0) > 6 or abs(y - y0) > 6) and max(abs(x - x0), abs(y - y0)) <= 40]
    if off and len(off) <= len(same) // 2:
        where = lambda dx, dy: ', '.join(p for p in ((f'{abs(dy):.0f}px {"아래" if dy > 0 else "위"}' if abs(dy) > 6 else ''),
                                                      (f'{abs(dx):.0f}px {"오른쪽" if dx > 0 else "왼쪽"}' if abs(dx) > 6 else '')) if p)
        notes.append('제목 위치 ' + ', '.join(f'S{n} {where(dx, dy)}' for n, dx, dy in off)
                     + f': 다른 장 제목(left {x0:.0f}, top {y0:.0f}px)과 어긋나 넘길 때 흔들려 보입니다. 같은 자리에 맞추세요(일부러 다른 구도면 그대로).')
    sized = [(n, s) for n, _, _, s in same if abs(s - size) > 1.5]
    if sized and len(sized) <= len(same) // 2:
        notes.append('제목 크기 ' + ', '.join(f'S{n} {s:g}px' for n, s in sized)
                     + f': 같은 단계의 다른 장 제목은 {size:g}px입니다. 같은 크기로 맞추세요.')
    return notes


def layout_notes(data):
    """Composition repetition the eye catches on a contact sheet: two neighbouring slides with the same large
    blocks in the same places, or three slides in a row carried by the same kind of evidence (all tables)."""
    area_total = WIDTH * HEIGHT
    def blocks(slide):
        out = set()
        for e in slide['entries']:
            b = e['box']; area = b['w'] * b['h']
            big_text = e['kind'] == 'text' and max((r['size'] for r in e.get('runs', [])), default=0) >= 44
            if e['kind'] in ('table', 'chart', 'image') or big_text or (e['kind'] == 'shape' and area >= 0.04 * area_total):
                label = 'big-text' if big_text else e['kind']
                out.add((label, round(b['x'] / 160), round(b['y'] / 120), round(b['w'] / 160), round(b['h'] / 120)))
        return out
    def lead(slide):
        best = max(((e['kind'], e['box']['w'] * e['box']['h']) for e in slide['entries']
                    if e['kind'] in ('table', 'chart', 'image')), key=lambda t: t[1], default=(None, 0))
        return best[0] if best[1] >= 0.2 * area_total else None
    notes, sets = [], [blocks(sl) for sl in data['slides']]
    for i in range(1, len(sets)):
        a, b = sets[i - 1], sets[i]
        if len(a) >= 2 and len(b) >= 2 and len(a & b) / len(a | b) >= 0.6:
            notes.append(f'S{i}·S{i + 1}: 큰 요소의 종류와 위치가 거의 같습니다. 한 장은 구도를 바꾸거나 두 장을 합치세요.')
    names = {'table': '표', 'chart': '차트', 'image': '이미지'}
    leads, start = [lead(sl) for sl in data['slides']], 0
    for i in range(1, len(leads) + 1):
        if i == len(leads) or leads[i] != leads[start]:
            if leads[start] and i - start >= 3:
                notes.append(f'S{start + 1}~S{i}: {i - start}장 연속 {names[leads[start]]} 중심입니다. '
                             '사이에 다른 근거(수치 강조, 사용물, 문장)를 넣으면 읽는 리듬이 생깁니다.')
            start = i
    return notes


def _contact_sheet(paths, out):
    from PIL import Image, ImageOps, ImageDraw
    if not paths:
        return
    thumb_w, thumb_h, gap, label = 640, 360, 16, 24
    cols = min(2, len(paths))
    canvas = Image.new('RGB', (cols*(thumb_w+gap)+gap, math.ceil(len(paths)/cols)*(thumb_h+label+gap)+gap), '#d8dce3')
    draw = ImageDraw.Draw(canvas)
    for n, path in enumerate(paths):
        with Image.open(path) as im:
            thumb = ImageOps.contain(im.convert('RGB'), (thumb_w, thumb_h))
            x, y = gap+(n%cols)*(thumb_w+gap), gap+(n//cols)*(thumb_h+label+gap)
            canvas.paste(thumb, (x,y))
            draw.text((x,y+thumb_h+5), f"{n+1:02}", fill='#172033')
    canvas.save(out)


def _fill(fill, color):
    if color['alpha'] == 0:
        fill.background()
        return
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(color['hex'])
    if color['alpha'] < 1:
        alpha = OxmlElement('a:alpha')
        alpha.set('val', str(round(color['alpha']*100000)))
        fill.fore_color._color._xClr.append(alpha)  # the srgbClr element under the fill


def _geometry(box):
    return [Inches(box[k]/96) for k in ('x','y','w','h')]


def _font(font, style):
    font.name = style['font']
    font.size = Pt(style['size']*0.75)
    font.bold, font.italic, font.underline = style['bold'], style['italic'], style['underline']
    if style.get('strike'):  # <s>, <del>, text-decoration: line-through
        font._rPr.set('strike','sngStrike')
    font._rPr.set('spc',str(round(style.get('tracking',0)*75)))
    _fill(font.fill, style['color'])
    # Explicit East Asian font avoids a different theme font for Korean characters: the first family in the CSS
    # stack that has Hangul ("Inter, Pretendard" sets Latin in Inter and Korean in Pretendard, as the browser did).
    from .glyphs import korean
    east = OxmlElement('a:ea')
    east.set('typeface', next((f for f in style.get('family', []) if korean(f)), style['font']))
    font._rPr.append(east)


def _text(slide, entry, holder=None):
    if holder is not None:
        return _text_inside(holder, entry)
    shape = slide.shapes.add_textbox(*_geometry(entry['box']))
    shape.name = entry['name']
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap, tf.auto_size = not entry['singleLine'], MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    top,right,bottom,left = entry['padding']
    tf.margin_top,tf.margin_right,tf.margin_bottom,tf.margin_left = [Inches(v/96) for v in (top,right,bottom,left)]
    _paragraph(tf, entry)
    if entry.get('field') == 'slide-number':
        _slide_number(tf)
    if entry.get('title'):
        _as_title(shape)
    return shape


def _slide_number(tf):
    """data-field="slide-number": the first number in the text becomes PowerPoint's slide-number field, so it follows
    the slide when slides are added or moved ("- 3 -" keeps its dashes around the field)."""
    import copy
    import uuid
    from lxml import etree
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    for p in tf.paragraphs:
        for r in p._p.findall(A + 'r'):
            t = r.find(A + 't')
            m = re.search(r'\d+', t.text or '')
            if not m:
                continue
            before, number, after = t.text[:m.start()], m.group(0), t.text[m.end():]
            rPr = r.find(A + 'rPr')
            fld = etree.Element(A + 'fld', id='{' + str(uuid.uuid4()).upper() + '}', type='slidenum')
            if rPr is not None:
                fld.append(copy.deepcopy(rPr))
            etree.SubElement(fld, A + 't').text = number
            r.addnext(fld)
            if after:
                tail = copy.deepcopy(r)
                tail.find(A + 't').text = after
                fld.addnext(tail)
            if before:
                t.text = before
            else:
                p._p.remove(r)
            return


def _text_inside(shape, entry):
    """data-in="<shape id>": the label lives in the shape's own text frame, so it moves and resizes with the box
    (flowchart steps). Centred vertically; the sides keep the gap the text box had inside the shape."""
    tf = shape.text_frame
    tf.clear()
    prst = shape._element.spPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}prstGeom')
    prst = prst.get('prst') if prst is not None else ''
    # PowerPoint writes text inside a diamond's inner half only; keep the lines the browser broke instead
    tf.word_wrap, tf.auto_size = (False if prst == 'diamond' else not entry['singleLine']), MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    sb, tb = (shape.left/9525, shape.top/9525, shape.width/9525, shape.height/9525), entry['box']
    inset = 0 if prst == 'diamond' else 0.29289 * shape.adjustments[0] * min(sb[2], sb[3]) if prst == 'roundRect' else 0
    left, right = max(0, tb['x'] - sb[0] - inset), max(0, sb[0] + sb[2] - tb['x'] - tb['w'] - inset)
    tf.margin_left, tf.margin_right = Inches(left/96), Inches(right/96)
    tf.margin_top = tf.margin_bottom = 0
    _paragraph(tf, entry)
    return shape


def _paragraph(tf, entry):
    p = tf.paragraphs[0]
    p.alignment = {'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT,'end':PP_ALIGN.RIGHT}.get(entry['style']['align'],PP_ALIGN.LEFT)
    p.line_spacing = Pt(entry['style']['lineHeight']*0.75)
    p.space_before = p.space_after = Pt(0)
    _keep_words(p, entry['style'])
    for record in entry['runs']:
        for index, text in enumerate(record['text'].split('\n')):
            if index:
                p.add_line_break()
            if text:
                r = p.add_run()
                r.text = text
                _font(r.font, record)
                if (record.get('href') or '').startswith('#'):
                    _JUMPS.append({'run': r, 'href': record['href']})  # the slide it lands on may not exist yet
                elif record.get('href'):
                    _link(r, record['href'])


_JUMPS = []  # #3 / #id links of the deck being assembled, resolved once every slide exists


def _link(run, href):
    """A run that opens href. hlinkClr="tx" (Office 2019+) keeps the run's own colour instead of the theme's
    hyperlink blue, so a styled link looks in PowerPoint as it does in the browser."""
    run.hyperlink.address = href
    _own_colour(run)


def _own_colour(run):
    from lxml import etree
    click = run._r.find('.//{http://schemas.openxmlformats.org/drawingml/2006/main}hlinkClick')
    if click is not None:
        ext = etree.SubElement(etree.SubElement(click, '{http://schemas.openxmlformats.org/drawingml/2006/main}extLst'),
                               '{http://schemas.openxmlformats.org/drawingml/2006/main}ext',
                               uri='{A12FA001-AC4F-418D-AE19-62706E023703}')
        etree.SubElement(ext, '{http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor}hlinkClr',
                         nsmap={'ahyp': 'http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor'}, val='tx')


def _keep_words(p, style):
    """word-break: keep-all → Korean wraps at spaces, not between syllables (eaLnBrk="0"), as in the browser."""
    if style.get('keepAll'):
        p._p.get_or_add_pPr().set('eaLnBrk', '0')


def _as_title(shape):
    """Make the text box the slide's title placeholder, so PowerPoint's outline, accessibility checker and PDF
    bookmarks see a title. Every text property is already explicit, so the master title style changes nothing."""
    nv = shape._element.nvSpPr
    nv.cNvSpPr.attrib.pop('txBox', None)
    ph = OxmlElement('p:ph')
    ph.set('type', 'title')
    nv.nvPr.insert(0, ph)


def _describe(shape, text):
    """Alternative text (cNvPr descr); an empty alt marks the picture as decorative."""
    c_nv = shape._element.xpath('./*[1]/p:cNvPr')[0]
    if text:
        c_nv.set('descr', text)
    else:
        ext_lst = OxmlElement('a:extLst')
        ext = OxmlElement('a:ext')
        ext.set('uri', '{C183D7F6-B498-43B3-948B-1728B52AA6E4}')
        from lxml import etree
        ns = 'http://schemas.microsoft.com/office/drawing/2017/decorative'
        etree.SubElement(ext, f'{{{ns}}}decorative', {'val': '1'}, nsmap={'adec': ns})
        ext_lst.append(ext)
        c_nv.append(ext_lst)


def _shadow(shape, shadow):
    """CSS `box-shadow: x y blur color` -> a:outerShdw (blur, distance, direction, colour with alpha)."""
    sp = shape._element.spPr
    for old in sp.findall('{http://schemas.openxmlformats.org/drawingml/2006/main}effectLst'):
        sp.remove(old)
    effects = OxmlElement('a:effectLst')
    outer = OxmlElement('a:outerShdw')
    emu = 9525  # one CSS px
    outer.set('blurRad', str(round(shadow['blur'] * emu)))
    outer.set('dist', str(round(math.hypot(shadow['x'], shadow['y']) * emu)))
    outer.set('dir', str(round((math.degrees(math.atan2(shadow['y'], shadow['x'])) % 360) * 60000)))
    outer.set('algn', 'ctr'); outer.set('rotWithShape', '0')
    color = OxmlElement('a:srgbClr'); color.set('val', shadow['color']['hex'])
    alpha = OxmlElement('a:alpha'); alpha.set('val', str(round(shadow['color']['alpha'] * 100000)))
    color.append(alpha); outer.append(color); effects.append(outer)
    # effectLst follows the fill and the line inside spPr
    line = sp.find('{http://schemas.openxmlformats.org/drawingml/2006/main}ln')
    (line.addnext if line is not None else sp.append)(effects)


def _unstyle(shape):
    """Drop the p:style theme references python-pptx adds. Its effectRef idx=2 is the theme's outer shadow:
    PowerPoint honours the empty effect list, LibreOffice draws the shadow anyway. Fill and line are explicit."""
    style = shape._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
    if style is not None:
        shape._element.remove(style)
    return shape


SHAPES_CSS = (HERE / 'system' / 'system.css').read_text(encoding='utf-8').split('/* data-shape:', 1)[-1].split('*/', 1)[-1]
PRESETS = {'chevron': MSO_SHAPE.CHEVRON, 'arrow': MSO_SHAPE.PENTAGON, 'arrow-right': MSO_SHAPE.RIGHT_ARROW,
           'arrow-down': MSO_SHAPE.DOWN_ARROW, 'diamond': MSO_SHAPE.DIAMOND, 'triangle': MSO_SHAPE.ISOSCELES_TRIANGLE,
           'trapezoid': MSO_SHAPE.TRAPEZOID, 'funnel': MSO_SHAPE.TRAPEZOID, 'hexagon': MSO_SHAPE.HEXAGON,
           'pie-25': MSO_SHAPE.PIE, 'pie-50': MSO_SHAPE.PIE, 'pie-75': MSO_SHAPE.PIE, 'star': MSO_SHAPE.STAR_5_POINT}
# the left half of PowerPoint's default star5 on a 24 x 24 box (no preset draws it)
STAR_HALF = 'M12 0L12 18.334L4.584 24L7.416 14.833L0 9.167L9.167 9.167Z'


def _preset(shape, entry):
    """Match the CSS clip-path: --tip px of point depth becomes the preset's adjustment (a share of the short side)."""
    box, kind = entry['box'], entry['preset']
    tip = min(1.0, entry.get('tip', 24) / max(1, min(box['w'], box['h'])))
    adj = shape.adjustments
    if kind in ('chevron', 'arrow', 'trapezoid', 'funnel', 'hexagon'):  # hexagon keeps vf 115470: edges on the box
        adj[0] = tip
    elif kind in ('arrow-right', 'arrow-down'):
        adj[0], adj[1] = 0.5, tip
    elif kind.startswith('pie-'):  # a wedge from 12 o'clock, clockwise; python-pptx reads 60000ths of a degree / 100000
        deg = lambda d: d * 60000 / 100000
        adj[0], adj[1] = deg(270), deg({'pie-25': 0, 'pie-50': 90, 'pie-75': 180}[kind])
    if kind == 'funnel':  # the preset is wide at the bottom; a funnel is wide at the top
        shape._element.spPr.get_or_add_xfrm().set('flipV', '1')


def _shape(slide, entry):
    box = entry['box']
    if entry.get('preset') == 'star-half':
        from . import icons
        size = min(box['w'], box['h'])
        return icons.add_path(slide, STAR_HALF, Inches(box['x'] / 96), Inches(box['y'] / 96), Inches(size / 96),
                              entry['fill']['hex'].upper(), entry['name'])
    kind = (PRESETS[entry['preset']] if entry.get('preset') else MSO_SHAPE.OVAL if entry['ellipse']
            else MSO_SHAPE.ROUNDED_RECTANGLE if entry['radius'] else MSO_SHAPE.RECTANGLE)
    shape = _unstyle(slide.shapes.add_shape(kind, *_geometry(box)))
    if entry.get('preset'):
        _preset(shape, entry)
    shape.name = entry['name']
    shape.shadow.inherit = False
    _fill(shape.fill, entry['fill'])
    if entry.get('gradient'):
        _gradient(shape, entry['gradient'], entry['fill'])
    shape.line.fill.background()
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shape.adjustments[0] = min(0.5, entry['radius']/min(box['w'],box['h']))
    if entry.get('shadow'):
        _shadow(shape, entry['shadow'])
    sides = entry['sides']
    if all(s == sides[0] for s in sides) and sides[0]['width']:
        _fill(shape.line.fill, sides[0]['color'])
        shape.line.width = Pt(sides[0]['width']*0.75)
    else:
        x,y,w,h = (box[k]/96 for k in ('x','y','w','h'))
        for border,coords in zip(sides, [(x,y,x+w,y),(x+w,y,x+w,y+h),(x,y+h,x+w,y+h),(x,y,x,y+h)]):
            if border['width']:
                line = _unstyle(slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*[Inches(n) for n in coords]))
                line.shadow.inherit = False
                _fill(line.line.fill,border['color'])
                line.line.width = Pt(border['width']*0.75)
    return shape



def _gradient(shape, grad, under):
    """CSS linear-gradient -> a:gradFill. CSS 0deg points up and turns clockwise; DrawingML 0 points right, so
    ang = CSS - 90. A background colour under a see-through gradient is blended into each stop (one fill per shape)."""
    from lxml import etree
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    sp = shape._element.spPr
    for old in sp.findall(A + 'solidFill') + sp.findall(A + 'noFill') + sp.findall(A + 'gradFill'):
        sp.remove(old)
    fill = etree.Element(A + 'gradFill', rotWithShape='1')
    stops = etree.SubElement(fill, A + 'gsLst')
    base = under if under and under['alpha'] > 0 else None
    for stop in grad['stops']:
        color, alpha = stop['color']['hex'], stop['color']['alpha']
        if base is not None and alpha < 1:  # over an opaque colour: the mix is what the browser shows
            mix = lambda a, b: round(int(a, 16) * alpha + int(b, 16) * (1 - alpha))
            color = ''.join(f'{mix(color[i:i + 2], base["hex"][i:i + 2]):02X}' for i in (0, 2, 4))
            alpha = base['alpha']
        gs = etree.SubElement(stops, A + 'gs', pos=str(round(min(max(stop['pos'], 0), 1) * 100000)))
        clr = etree.SubElement(gs, A + 'srgbClr', val=color.upper())
        if alpha < 1:
            etree.SubElement(clr, A + 'alpha', val=str(round(alpha * 100000)))
    etree.SubElement(fill, A + 'lin', ang=str(round(((grad['angle'] - 90) % 360) * 60000)), scaled='0')
    geom = sp.find(A + 'prstGeom') if sp.find(A + 'prstGeom') is not None else sp.find(A + 'custGeom')
    geom.addnext(fill)

GLUE ={'top': 0, 'left': 1, 'bottom': 2, 'right': 3}  # connection sites of rect, roundRect and diamond
GLUABLE = {'rect', 'roundRect', 'diamond'}


def _connector(slide, entry):
    """The browser's route as a PowerPoint connector: two points a straight one, three an elbow with one bend
    (bentConnector2), four an elbow with two (bentConnector3). A route whose first leg runs vertically is the
    same connector turned 90 degrees, so its local x axis points down and its local y axis points left."""
    from lxml import etree
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    pts = [(x * 9525, y * 9525) for x, y in entry['route']['points']]
    (x0, y0), (xe, ye), n = pts[0], pts[-1], len(pts)
    rot, adj = 0, None
    across = n == 2 or abs(pts[1][1] - y0) < 1  # first leg horizontal
    if across:
        w, h, flip_h, flip_v = abs(xe - x0), abs(ye - y0), xe < x0, ye < y0
    else:
        w, h, flip_h, flip_v, rot = abs(ye - y0), abs(xe - x0), ye < y0, xe > x0, 5400000
    prst = {2: 'straightConnector1', 3: 'bentConnector2', 4: 'bentConnector3'}[n]
    if n == 4:
        w = max(w, 12700)  # a U turn between two points level with each other still needs a box to scale against
        leg = (pts[1][0] - x0) if across else (pts[1][1] - y0)
        adj = round(leg * (-1 if flip_h else 1) / w * 100000)
    line = _unstyle(slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 1, 1))
    line.name = entry['name']
    sp = line._element
    xfrm = sp.spPr.find(A + 'xfrm')
    for key in ('rot', 'flipH', 'flipV'):
        xfrm.attrib.pop(key, None)
    if rot:
        xfrm.set('rot', str(rot))
    if flip_h:
        xfrm.set('flipH', '1')
    if flip_v:
        xfrm.set('flipV', '1')
    cx, cy = (x0 + xe) / 2, (y0 + ye) / 2
    xfrm.find(A + 'off').attrib.update({'x': str(round(cx - w / 2)), 'y': str(round(cy - h / 2))})
    xfrm.find(A + 'ext').attrib.update({'cx': str(round(w)), 'cy': str(round(h))})
    geom = sp.spPr.find(A + 'prstGeom')
    geom.set('prst', prst)
    av = geom.find(A + 'avLst')
    if av is None:
        av = etree.SubElement(geom, A + 'avLst')
    for gd in list(av):
        av.remove(gd)
    if adj is not None:
        etree.SubElement(av, A + 'gd', name='adj1', fmla=f'val {adj}')
    _fill(line.line.fill, entry['color'])
    line.line.width = Pt(entry['width'] * 0.75)
    if entry.get('dash'):
        from pptx.enum.dml import MSO_LINE
        line.line.dash_style = MSO_LINE.DASH
    ln = sp.spPr.find(A + 'ln')
    if entry['arrow'] == 'both':
        etree.SubElement(ln, A + 'headEnd', type='triangle', w='med', len='med')
    if entry['arrow'] in ('end', 'both'):
        etree.SubElement(ln, A + 'tailEnd', type='triangle', w='med', len='med')
    return line


def _glue(slide, pending):
    """stCxn/endCxn: tie each connector to the shapes it joins, so PowerPoint reroutes it when a box moves.
    Only shapes with the four side sites (rect, round rect, diamond) are glued; others keep a free connector."""
    from lxml import etree
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    named = {}
    for shape in slide.shapes:
        named.setdefault(shape.name, shape)
    for line, entry in pending:
        cnv = line._element.nvCxnSpPr.cNvCxnSpPr
        for tag, key, side in (('stCxn', 'from', entry['route']['sides'][0]), ('endCxn', 'to', entry['route']['sides'][1])):
            target = named.get(entry['route'][key])
            geom = target._element.find(f'.//{A}prstGeom') if target is not None else None
            if geom is not None and geom.get('prst') in GLUABLE:
                etree.SubElement(cnv, A + tag, id=str(target.shape_id), idx=str(GLUE[side]))


_SHRUNK = []  # (bytes before, bytes after) per picture this build made smaller


def _optimized(image, entry):
    """Keep about twice the pixels the slide shows (sharp on a 4K screen), in the same format: JPEG at quality 85,
    PNG optimised. EXIF rotation is applied to the pixels so PowerPoint and the browser agree on which way is up.
    Returns the original when there is little to gain or the format is not one Pillow reads."""
    from PIL import Image, ImageOps
    raw = image.getvalue() if isinstance(image, BytesIO) else Path(image).read_bytes()
    try:
        pic = Image.open(BytesIO(raw))
        pic.load()
    except Exception:
        return image
    if pic.format not in ('JPEG', 'PNG'):
        return image
    upright = ImageOps.exif_transpose(pic)
    turned = upright.size != pic.size or (pic.getexif().get(0x0112, 1) != 1)
    box = entry['box']
    need = 2 * max(box['w'] / upright.width, box['h'] / upright.height)
    if (need > 0.75 or entry.get('keep')) and not turned:
        return image
    if need < 0.75 and not entry.get('keep'):
        upright = upright.resize((max(1, round(upright.width * need)), max(1, round(upright.height * need))), Image.LANCZOS)
    out = BytesIO()
    if pic.format == 'JPEG':
        upright.convert('RGB').save(out, 'JPEG', quality=85, optimize=True, progressive=True)
    else:
        upright.save(out, 'PNG', optimize=True)
    if len(out.getvalue()) >= len(raw) and not turned:
        return image
    _SHRUNK.append((len(raw), len(out.getvalue())))
    out.seek(0)
    return out


MOVIES = {'.mp4': 'video/mp4', '.m4v': 'video/mp4', '.mov': 'video/quicktime', '.wmv': 'video/x-ms-wmv', '.avi': 'video/x-msvideo'}


def _local_file(src, what):
    parsed = urlparse(src or '')
    if parsed.scheme != 'file' or parsed.netloc not in ('', 'localhost'):
        raise ValueError(f'{what}은 덱 옆의 로컬 파일이어야 합니다: {src}')
    path = Path(url2pathname(parsed.path))
    if not path.is_file():
        raise ValueError(f'{what} 파일이 없습니다: {path}')
    return path


def _poster(video, box):
    """The picture a video shows before it plays: its frame at one second (ffmpeg), else a dark card with a play mark."""
    import shutil
    import subprocess
    if shutil.which('ffmpeg'):
        with tempfile.TemporaryDirectory() as td:
            frame = Path(td) / 'poster.png'
            for at in ('1', '0'):
                subprocess.run(['ffmpeg', '-v', 'quiet', '-y', '-ss', at, '-i', str(video), '-frames:v', '1', str(frame)],
                               capture_output=True, timeout=60)
                if frame.is_file() and frame.stat().st_size:
                    return BytesIO(frame.read_bytes())
    from PIL import Image, ImageDraw
    w, h = max(160, round(box['w'] * 2)), max(90, round(box['h'] * 2))
    im = Image.new('RGB', (w, h), (32, 34, 31))
    r = min(w, h) // 6
    cx, cy = w // 2, h // 2
    ImageDraw.Draw(im).polygon([(cx - r * 0.6, cy - r), (cx - r * 0.6, cy + r), (cx + r, cy)], fill=(255, 255, 255))
    out = BytesIO()
    im.save(out, 'PNG')
    out.seek(0)
    return out


def _video(slide, entry):
    """A movie that plays in the slide show (the file is embedded; PowerPoint plays MP4 with H.264 best)."""
    path = _local_file(entry['src'], '동영상')
    mime = MOVIES.get(path.suffix.lower())
    if not mime:
        raise ValueError(f'{path.name}: PowerPoint가 재생하는 MP4로 바꿔 쓰세요 '
                         f'(ffmpeg -i "{path.name}" -c:v libx264 -c:a aac "{path.stem}.mp4").')
    poster = _local_file(entry['poster'], '포스터 이미지') if entry.get('poster') else _poster(path, entry['box'])
    movie = slide.shapes.add_movie(str(path), *_geometry(entry['box']), poster_frame_image=poster if isinstance(poster, BytesIO) else str(poster),
                                   mime_type=mime)
    movie.name = entry['name']
    if entry.get('alt'):
        _describe(movie, entry['alt'].strip())
    return movie


def _motion_notes(data):
    from .html_motion_preview import deck_notes
    return deck_notes(data)


def _image(slide, entry):
    src = entry['src']
    if src.startswith('data:image/'):
        image = BytesIO(base64.b64decode(src.split(',',1)[1]))
    elif src.startswith('file:'):
        parsed = urlparse(src)
        if parsed.netloc not in ('','localhost'):
            raise ValueError('네트워크 이미지 경로 대신 로컬 이미지를 사용하세요.')
        image = str(Path(url2pathname(parsed.path)))
    else:
        raise ValueError('이미지는 로컬 파일 또는 base64 data URL이어야 합니다.')
    image = _optimized(image, entry)
    box = dict(entry['box'])
    if entry['fit'] == 'contain':
        iw,ih = entry['natural']
        scale = min(box['w']/iw,box['h']/ih)
        box['x'] += (box['w']-iw*scale)/2
        box['y'] += (box['h']-ih*scale)/2
        box['w'],box['h'] = iw*scale,ih*scale
    picture=slide.shapes.add_picture(image,*_geometry(box))
    picture.name = entry['name']
    picture._element.nvPicPr.cNvPr.attrib.pop('descr', None)  # python-pptx puts the file name there
    if entry.get('radius'):  # crop to the CSS shape: a rounded rectangle, or an ellipse for border-radius:50%
        geom = picture._element.spPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}prstGeom')
        if entry.get('round'):
            geom.set('prst', 'ellipse')
        else:
            geom.set('prst', 'roundRect')
            gd = OxmlElement('a:gd')
            gd.set('name', 'adj')
            gd.set('fmla', f"val {min(50000, round(entry['radius'] / min(box['w'], box['h']) * 100000))}")
            geom.find('{http://schemas.openxmlformats.org/drawingml/2006/main}avLst').append(gd)
    if entry.get('mask'):  # clip-path: path(): the picture keeps its pixels and is cut to the outline
        from . import icons
        icons.outline(picture._element.spPr, entry['mask'], (0, 0, entry['box']['w'], entry['box']['h']))
    if entry.get('alt') is not None:
        _describe(picture, entry['alt'].strip())
    if entry['fit']=='cover':
        iw,ih=entry['natural']
        ratio=(box['w']/box['h'])/(iw/ih)
        if ratio<1:
            picture.crop_left=picture.crop_right=(1-ratio)/2
        else:
            picture.crop_top=picture.crop_bottom=(1-1/ratio)/2
    return picture


def _icon(slide, entry):
    from . import icons
    box = entry['box']
    size = min(box['w'], box['h'])
    x, y = box['x'] + (box['w'] - size) / 2, box['y'] + (box['h'] - size) / 2
    if entry.get('weight'):  # Phosphor fill / duotone: filled freeforms
        shape = icons.add_solid(slide, entry['icon'], entry['weight'], Inches(x / 96), Inches(y / 96), Inches(size / 96),
                                entry['color']['hex'].upper(), entry['name'])
    else:
        shape = icons.add(slide, entry['icon'], Inches(x / 96), Inches(y / 96), Inches(size / 96),
                          entry['color']['hex'].upper(), entry.get('stroke', 2), label=entry['name'])
    _describe(shape, entry.get('alt', ''))  # usually beside a label: decorative unless aria-label says otherwise
    return shape


def _brand(slide, entry):
    from . import icons
    from .html_parts import brand_set
    b = brand_set()[entry['brand']]
    box = entry['box']
    size = min(box['w'], box['h'])
    shape = icons.add_path(slide, b['d'], Inches((box['x'] + (box['w'] - size) / 2) / 96),
                           Inches((box['y'] + (box['h'] - size) / 2) / 96), Inches(size / 96),
                           (entry.get('color') or b['hex']).upper(), f"logo:{entry['brand']}")
    _describe(shape, entry.get('alt') or f"{b['title']} 로고")  # a logo says who: it keeps its alt text
    return shape


def _vector(slide, entry):
    """data-pptx="vector": each SVG path a freeform in the box the browser drew it in (viewBox scaled to fit and
    centred, as preserveAspectRatio's default does); several paths are grouped under the element's name."""
    from . import icons
    vx, vy, vw, vh = entry['view']
    box = entry['box']
    k = min(box['w'] / vw, box['h'] / vh)
    x, y = box['x'] + (box['w'] - vw * k) / 2, box['y'] + (box['h'] - vh * k) / 2
    paths = [p for p in entry['paths'] if p['d'].strip() and (p['fill'] or (p['stroke'] and p['width']))]
    holder = slide.shapes.add_group_shape() if len(paths) > 1 else None
    made = []
    for i, p in enumerate(paths):
        shape = icons.add_vector(holder.shapes if holder is not None else slide.shapes, p['d'], Inches(x / 96), Inches(y / 96),
                                 Inches(vw * k / 96), Inches(vh * k / 96), entry['view'],
                                 f"{entry['name']}-{i + 1}" if holder else entry['name'],
                                 fill=p['fill']['hex'] if p['fill'] and p['fill']['alpha'] else None,
                                 fill_alpha=(p['fill'] or {}).get('alpha', 1) * p['fillOpacity'],
                                 stroke=p['stroke']['hex'] if p['stroke'] and p['stroke']['alpha'] else None,
                                 stroke_alpha=(p['stroke'] or {}).get('alpha', 1) * p['strokeOpacity'],
                                 weight=p['width'] * k * 9525, cap=p['cap'], join=p['join'], dash=p['dash'])
        made.append(shape)
    if holder is not None:
        holder.name = entry['name']
    target = holder if holder is not None else made[0] if made else None
    if target is not None:
        _describe(target, entry.get('alt', ''))  # marks and flourishes are decorative unless aria-label says otherwise
    return target


def _qr(slide, entry):
    from . import icons
    from .html_parts import qr_path
    d, n, _ = qr_path(entry['qr'], entry['error'])
    box = entry['box']
    size = min(box['w'], box['h'])
    shape = icons.add_path(slide, d, Inches((box['x'] + (box['w'] - size) / 2) / 96), Inches((box['y'] + (box['h'] - size) / 2) / 96),
                           Inches(size / 96), entry['color']['hex'].upper(), 'qr', box=n)
    _describe(shape, entry.get('alt') or f"QR 코드: {entry['qr']}")
    return shape


def _map(slide, entry):
    from . import maps
    return maps.draw(slide, entry)


def _cell_border(cell, side, border):
    """Only drawn edges are written. Neighbouring cells share an edge in PowerPoint, so a `noFill`
    top on the lower cell would erase the upper cell's bottom rule; the table has no style grid to hide."""
    line=OxmlElement(f'a:ln{side}')
    properties=cell._tc.get_or_add_tcPr()
    for previous in list(properties):
        if previous.tag == line.tag: properties.remove(previous)
    if not border['width'] or border['color'].get('alpha',1)==0:
        return
    line.set('w',str(round(border['width']*9525)))
    fill=OxmlElement('a:solidFill')
    color=OxmlElement('a:srgbClr'); color.set('val',border['color']['hex'])
    fill.append(color); line.append(fill)
    # a:lnL/R/T/B must come before the cell fill inside tcPr
    order=['lnL','lnR','lnT','lnB']
    pos=sum(1 for ch in properties if ch.tag.split('}')[-1] in order[:order.index(f'ln{side}')])
    properties.insert(pos,line)


def _table_grid(entry):
    """Old entries carry `rows` (one record per cell, no spans); new ones carry `cells` on a grid."""
    if 'cells' in entry:
        return entry['cells'],entry['nrows'],entry['ncols'],entry['colW'],entry['rowH']
    rows=entry['rows']
    if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):
        raise ValueError('표는 같은 열 개수의 비어 있지 않은 행이어야 합니다.')
    cells=[{**rec,'r':ri,'c':ci,'rs':1,'cs':1} for ri,row in enumerate(rows) for ci,rec in enumerate(row)]
    return cells,len(rows),len(rows[0]),[c['w'] for c in rows[0]],[max(c['h'] for c in r) for r in rows]


def _table(slide, entry):
    cells,nrows,ncols,col_w,row_h=_table_grid(entry)
    if not nrows or not ncols:
        raise ValueError('표는 같은 열 개수의 비어 있지 않은 행이어야 합니다.')
    frame = slide.shapes.add_table(nrows,ncols,*_geometry(entry['box']))
    frame.name = entry.get('name','table')
    props = frame._element.graphic.graphicData.tbl.tblPr
    for flag in ('firstRow','bandRow'):
        props.set(flag,'0')
    style = props.find('{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId')
    if style is None:
        style = OxmlElement('a:tableStyleId'); props.append(style)
    style.text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'  # No Style, No Grid: only the HTML borders show
    table = frame.table
    for col,width in zip(table.columns,col_w):
        col.width = Inches(width/96)
    for row,height in zip(table.rows,row_h):
        row.height = Inches(height/96)
    for record in cells:
        cell = table.cell(record['r'],record['c'])
        cell.text = record['text']
        padding=record.get('padding',[8,12,8,12])
        cell.margin_top,cell.margin_right,cell.margin_bottom,cell.margin_left=[Inches(v/96) for v in padding]
        cell.vertical_anchor = {'top':MSO_ANCHOR.TOP,'bottom':MSO_ANCHOR.BOTTOM}.get(record.get('valign'),MSO_ANCHOR.MIDDLE)
        _fill(cell.fill,record['fill'])
        for p in cell.text_frame.paragraphs:
            p.space_after = Pt(0)
            if record['style'].get('lineHeight'):  # the CSS line height, so rows keep the browser's height
                p.line_spacing = Pt(record['style']['lineHeight']*0.75)
            p.alignment={'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT,'end':PP_ALIGN.RIGHT}.get(record['style']['align'],PP_ALIGN.LEFT)
            _keep_words(p, record['style'])
            for r in p.runs:
                _font(r.font,record['style'])
        borders=record.get('borders',[{'width':0}]*4)
        # A merged block keeps its outer borders on every grid cell it covers, so the edge survives the merge.
        for dr in range(record['rs']):
            for dc in range(record['cs']):
                part=table.cell(record['r']+dr,record['c']+dc)
                if dr or dc:
                    _fill(part.fill,record['fill'])
                for side,index,edge in [('L',3,dc==0),('R',1,dc==record['cs']-1),('T',0,dr==0),('B',2,dr==record['rs']-1)]:
                    _cell_border(part,side,borders[index] if edge else {'width':0})
    for record in cells:
        if record['rs']>1 or record['cs']>1:
            table.cell(record['r'],record['c']).merge(table.cell(record['r']+record['rs']-1,record['c']+record['cs']-1))
    return frame


CHART_TYPES = {
    'column':XL_CHART_TYPE.COLUMN_CLUSTERED, 'bar':XL_CHART_TYPE.BAR_CLUSTERED, 'line':XL_CHART_TYPE.LINE,
    'stacked-column':XL_CHART_TYPE.COLUMN_STACKED, 'stacked-bar':XL_CHART_TYPE.BAR_STACKED,
    'percent-column':XL_CHART_TYPE.COLUMN_STACKED_100, 'percent-bar':XL_CHART_TYPE.BAR_STACKED_100,
    'doughnut':XL_CHART_TYPE.DOUGHNUT, 'combo':XL_CHART_TYPE.COLUMN_CLUSTERED, 'area':XL_CHART_TYPE.AREA,
    'stacked-area':XL_CHART_TYPE.AREA_STACKED, 'waterfall':XL_CHART_TYPE.COLUMN_STACKED, 'pie':XL_CHART_TYPE.PIE,
    'scatter':XL_CHART_TYPE.XY_SCATTER, 'bubble':XL_CHART_TYPE.BUBBLE, 'radar':XL_CHART_TYPE.RADAR_MARKERS,
}
ROUND = ('doughnut', 'pie')  # charts of one series in slices: no axes, a colour per point
XY = ('scatter', 'bubble')   # points placed by two numbers (three for a bubble), no categories


CHART_NAMES = {'column':'세로 막대','bar':'가로 막대','line':'꺾은선','stacked-column':'누적 세로 막대',
               'stacked-bar':'누적 가로 막대','percent-column':'100% 누적 세로 막대','percent-bar':'100% 누적 가로 막대',
               'doughnut':'도넛','combo':'막대·꺾은선 혼합','area':'영역','stacked-area':'누적 영역','waterfall':'증감(폭포)',
               'pie':'원형','scatter':'산점도','bubble':'버블','radar':'방사형'}


def _chart_errors(result):
    """Chart specs and icon names the PPT side cannot build, caught at preview time."""
    from . import icons
    errors = []
    for n, slide in enumerate(result['slides'], 1):
        for e in slide['entries']:
            if e['kind'] == 'brand' and e['brand']:
                from .html_parts import brand_find, brand_set
                if e['brand'] not in brand_set():
                    near = brand_find(e['brand'], 3)
                    errors.append(f"S{n} {e['name']}: 로고 '{e['brand']}'이 없습니다." + (f" 비슷한 이름: {', '.join(near)}" if near else ''))
            if e['kind'] == 'icon' and e.get('weight'):
                if e['weight'] not in icons.WEIGHTS:
                    errors.append(f"S{n} {e['name']}: data-weight는 fill 또는 duotone입니다(선 아이콘은 생략).")
                elif e['icon'] and not icons.solid_resolve(e['icon']):
                    near = icons.solid_suggest(e['icon'])
                    errors.append(f"S{n} {e['name']}: {e['weight']} 아이콘 '{e['icon']}'이 없습니다(Phosphor)."
                                  + (f" 비슷한 이름: {', '.join(near)}" if near else ''))
            elif e['kind'] == 'icon' and e['icon'] and not icons.resolve(e['icon']):
                near = icons.suggest(e['icon'])
                errors.append(f"S{n} {e['name']}: 아이콘 '{e['icon']}'이 없습니다." + (f" 비슷한 이름: {', '.join(near)}" if near else ''))
            if e['kind'] != 'chart':
                continue
            spec = e['data']
            if spec.get('type') not in CHART_TYPES:
                errors.append(f"S{n} {e['name']}: 차트 type '{spec.get('type')}'은 지원하지 않습니다. "
                              + ', '.join(CHART_TYPES) + ' 중 하나를 쓰세요.')
            missing = [k for k in (('series', 'source') if spec.get('type') in XY else ('categories', 'series', 'source')) if not spec.get(k)]
            if missing:
                errors.append(f"S{n} {e['name']}: 차트에 {', '.join(missing)}가 필요합니다.")
    return errors


def _hex(value, default):
    return RGBColor.from_string(str(value or default).lstrip('#'))


def _ink_on(hex_color):
    """Label colour that stays readable on a filled segment."""
    r,g,b=(int(str(hex_color).lstrip('#')[k:k+2],16)/255 for k in (0,2,4))
    lum=0.2126*r+0.7152*g+0.0722*b
    return RGBColor.from_string('FFFFFF' if lum<0.6 else '1F2933')


_C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
_A = 'http://schemas.openxmlformats.org/drawingml/2006/main'


def _point_label(point, color, size, number_format=None, percent=None):
    """Style one data label. A per-point label is its own c:dLbl that ignores the series settings,
    so the number format and value/percent switches are written on it too."""
    label = point.data_label
    label.font.color.rgb, label.font.size = color, size
    el = label._dLbl
    if number_format:
        fmt = el.find(_C+'numFmt')
        if fmt is None:
            fmt = OxmlElement('c:numFmt'); el.find(_C+'spPr').addprevious(fmt)
        fmt.set('formatCode', number_format); fmt.set('sourceLinked', '0')
    if percent is not None:
        el.find(_C+'showVal').set('val', '0' if percent else '1')
        el.find(_C+'showPercent').set('val', '1' if percent else '0')


def _waterfall(spec):
    """waterfall -> four stacked column series: an invisible base, rises, falls and totals. The first bar and any
    index in "totals" are totals; a total left null is the running sum (the closing bar). charts.js does the same."""
    values = spec['series'][0]['values']
    totals = set(spec.get('totals', [0, len(values) - 1]))
    sign = spec.get('negativeSign', '-')
    base, up, down, total, running = [], [], [], [], 0
    for i, v in enumerate(values):
        if i in totals:
            t = running if v is None else v
            base.append(0); up.append(0); down.append(0); total.append(t); running = t
        else:
            if v is None:
                raise ValueError('waterfall의 증감 값은 비울 수 없습니다(합계 칸만 null).')
            low = running + min(v, 0)
            base.append(low); up.append(max(v, 0)); down.append(max(-v, 0)); total.append(0); running += v
        if min(base[-1], running) < 0:
            raise ValueError('waterfall 누계가 0 아래로 내려갑니다. 막대 차트로 증감을 보이세요.')
    fmt = spec.get('numberFormat', '#,##0')
    colors = {'up': '1E8E5A', 'down': 'D64545', 'total': '1F3A68', **{k: str(v).lstrip('#') for k, v in spec.get('colors', {}).items()}} \
        if isinstance(spec.get('colors'), dict) else {'up': '1E8E5A', 'down': 'D64545', 'total': '1F3A68'}
    cats = spec.get('categories') or []
    alt = spec.get('alt') or ('증감 차트: ' + ', '.join(f'{c} {v:g}' if v is not None else f'{c} {running:g}'
                                                    for c, v in zip(cats, values)) + f" · 자료 {spec.get('source')}")
    return {**spec, 'type': 'stacked-column', 'colors': None, 'legend': None, 'waterfall': True, 'alt': alt, 'series': [
        {'name': '_base', 'values': base, 'role': 'base'},
        {'name': '증가', 'values': up, 'color': colors['up'], 'labelFormat': f'"+"{fmt};;'},
        {'name': '감소', 'values': down, 'color': colors['down'], 'labelFormat': f'"{sign}"{fmt};;'},
        {'name': spec['series'][0].get('name', '합계'), 'values': total, 'color': colors['total'], 'labelFormat': f'{fmt};;'}]}


def _target(target, n):
    """"target": 100 or {"value":100,"label":"목표 100","color":"#…"} -> the goal line's series."""
    value = target.get('value') if isinstance(target, dict) else target
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('target은 숫자이거나 {"value": 숫자, "label": "목표 …"}입니다.')
    label = (target.get('label') if isinstance(target, dict) else None) or f'목표 {value:,g}'
    color = ((target.get('color') if isinstance(target, dict) else None) or '5B6573').lstrip('#')
    return {'name': label, 'values': [value] * n, 'as': 'line', 'role': 'target', 'color': color}


def _target_spot(series, n):
    """(index, 't'|'b') for the goal line's name: the first or the last category, whichever has its values furthest
    under the line, above the line there; under the line when both reach it. charts.js pptkitTargetSpot is the same."""
    target = next(s_ for s_ in series if s_.get('role') == 'target')['values'][0]
    peak = lambda i: max(s_['values'][i] for s_ in series if s_.get('role') != 'target')
    i = min((0, n - 1), key=peak)
    return i, 't' if peak(i) < target else 'b'


def _target_label(native, n, text, font_size, color, spot=None):
    """The goal line's name at one point only (inside that category's band); the others stay unlabelled."""
    from pptx.oxml import parse_xml
    ser = native._element
    old = ser.find(_C + 'dLbls')
    if old is not None:
        ser.remove(old)
    flags = ''.join(f'<c:{k} val="0"/>' for k in ('showLegendKey', 'showVal', 'showCatName', 'showSerName', 'showPercent', 'showBubbleSize'))
    hexa = str(color)
    dl = parse_xml(
        '<c:dLbls xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'<c:dLbl><c:idx val="{(spot or (n - 1, "t"))[0]}"/><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr sz="{int(font_size.pt * 100)}" b="1">'
        f'<a:solidFill><a:srgbClr val="{hexa}"/></a:solidFill></a:rPr><a:t>{_xml_text(text)}</a:t></a:r></a:p></c:rich></c:tx>'
        f'<c:dLblPos val="{(spot or (n - 1, "t"))[1]}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/>'
        f'<c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbl>{flags}</c:dLbls>')
    anchor = ser.find(_C + 'marker') if ser.find(_C + 'marker') is not None else ser.find(_C + 'spPr')
    (anchor if anchor is not None else ser.find(_C + 'tx')).addnext(dl)


def _xml_text(text):
    from html import escape
    return escape(str(text), quote=False)


def _as_line(record):
    return record.get('as') == 'line' or record.get('line') is True


def _combo(chart, series, spec):
    """combo: the series marked "as":"line" leave the clustered columns for a c:lineChart, on a second value axis at
    the right when any of them says "axis":"right" (a share or growth rate next to amounts). New elements come from
    python-pptx's parser so its formatting API works on them."""
    from pptx.chart.axis import ValueAxis
    from pptx.oxml import parse_xml
    C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
    ns = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
    area = chart._chartSpace.find(f'.//{C}plotArea')
    bars = area.find(C + 'barChart')
    lines = [ser for ser, rec in zip(bars.findall(C + 'ser'), series) if _as_line(rec)]
    right = any(rec.get('axis') in ('right', 'secondary') for rec in series if _as_line(rec))
    ids = ['50050', '50051'] if right else [a.get('val') for a in bars.findall(C + 'axId')]
    plot = parse_xml(f'<c:lineChart {ns}><c:grouping val="standard"/><c:varyColors val="0"/><c:marker val="1"/>'
                     + ''.join(f'<c:axId val="{i}"/>' for i in ids) + '</c:lineChart>')
    anchor = plot.find(C + 'varyColors')
    for ser in lines:
        bars.remove(ser)
        for tag in ('invertIfNegative', 'pictureOptions', 'shape'):
            for old in ser.findall(C + tag):
                ser.remove(old)
        marker = parse_xml(f'<c:marker {ns}><c:symbol val="circle"/><c:size val="7"/></c:marker>')
        (ser.find(C + 'spPr') if ser.find(C + 'spPr') is not None else ser.find(C + 'tx')).addnext(marker)
        ser.find(C + 'val').addnext(parse_xml(f'<c:smooth {ns} val="0"/>'))
        anchor.addnext(ser)
        anchor = ser
    bars.addnext(plot)
    if not right:
        return None
    cat = parse_xml(f'<c:catAx {ns}><c:axId val="{ids[0]}"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
                    f'<c:delete val="1"/><c:axPos val="b"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
                    f'<c:tickLblPos val="nextTo"/><c:crossAx val="{ids[1]}"/><c:crosses val="autoZero"/><c:auto val="1"/>'
                    f'<c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>')
    val = parse_xml(f'<c:valAx {ns}><c:axId val="{ids[1]}"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
                    f'<c:delete val="0"/><c:axPos val="r"/><c:numFmt formatCode="General" sourceLinked="0"/>'
                    f'<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
                    f'<c:crossAx val="{ids[0]}"/><c:crosses val="max"/><c:crossBetween val="between"/></c:valAx>')
    area.findall(C + 'valAx')[-1].addnext(cat)
    cat.addnext(val)
    return ValueAxis(val)


def _chart(slide, entry):
    spec = entry['data']
    if spec.get('type') in XY:
        return _xy_chart(slide, entry, spec)
    if spec.get('type') == 'radar':
        return _radar_chart(slide, entry, spec)
    if spec.get('type') == 'waterfall':
        if not spec.get('series') or len(spec['series']) != 1:
            raise ValueError('waterfall 차트는 계열 하나(증감 값)만 씁니다.')
        spec = _waterfall({**spec, 'source': spec.get('source')})
    kind = spec.get('type')
    if kind not in CHART_TYPES:
        raise ValueError('차트 type은 ' + ', '.join(CHART_TYPES) + ' 중 하나여야 합니다.')
    cats,series = spec.get('categories'),spec.get('series')
    if not cats or not series or not spec.get('source'):
        raise ValueError('차트에는 categories, series, source가 필요합니다.')
    if spec.get('highlight') is not None:  # one or two bars in the series colour, the rest a pale tint of it
        from .html_diagrams import _mix
        hl = spec['highlight'] if isinstance(spec['highlight'], list) else [spec['highlight']]
        hl = [str(h) for h in hl]
        if kind not in ('column','bar','combo'):
            raise ValueError('highlight는 column·bar·combo의 막대에 씁니다(꺾은선은 callouts로 짚으세요).')
        unknown = [h for h in hl if h not in [str(c) for c in cats]]
        if unknown:
            raise ValueError(f"highlight의 항목이 categories에 없습니다: {', '.join(unknown)}")
        base = spec.get('colors') or ['315EF5','F28C28','13A89E','8E5CD9','C9CED6']
        series = [s_ if s_.get('colors') or _as_line(s_) else
                  {**s_, 'colors': [('#' + str(s_.get('color', base[k % len(base)])).lstrip('#')) if str(c) in hl
                                    else _mix('#' + str(s_.get('color', base[k % len(base)])).lstrip('#'), '#FFFFFF', 0.62) for c in cats]}
                  for k, s_ in enumerate(series)]
    for cat in (spec.get('callouts') or {}):
        if str(cat) not in [str(c) for c in cats]:
            raise ValueError(f'callouts의 항목이 categories에 없습니다: {cat}')
    if spec.get('target') is not None:  # a dashed goal line: one more series, so Edit Data changes it too
        if kind not in ('column','line','combo'):
            raise ValueError('target(목표선)은 column·line·combo 차트에 씁니다.')
        series = series + [_target(spec['target'], len(cats))]
        if kind == 'column':
            kind = 'combo'
    if kind in ROUND and len(series)!=1:
        raise ValueError(f'{kind} 차트는 계열 하나만 사용합니다. 여러 구성은 percent-bar로 비교하세요.')
    if kind=='combo' and (all(_as_line(s_) for s_ in series) or not any(_as_line(s_) for s_ in series)):
        raise ValueError('combo 차트는 막대 계열과 "as":"line" 계열이 함께 있어야 합니다.')
    data = CategoryChartData()
    data.categories = cats
    if kind.startswith('percent'):  # the workbook holds shares, so labels and edits read as %
        totals=[sum(s_['values'][i] for s_ in series) or 1 for i in range(len(cats))]
        series=[{**s_,'values':[round(v/t*100,1) for v,t in zip(s_['values'],totals)]} for s_ in series]
    for s in series:
        if len(s['values']) != len(cats) or any(isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n) for n in s['values']):
            raise ValueError('차트 값은 category 수와 같은 유한한 숫자 배열이어야 합니다.')
        if s.get('colors') is not None and len(s['colors']) != len(cats):
            raise ValueError('series.colors는 category 수와 같은 색 배열이어야 합니다.')
        data.add_series(s['name'],s['values'])
    if kind in ROUND and any(v<0 for v in series[0]['values']):
        raise ValueError(f'{kind} 값은 0 이상이어야 합니다.')
    frame = slide.shapes.add_chart(CHART_TYPES[kind],*_geometry(entry['box']),data)
    frame.name = entry.get('name','chart')
    right_axis = None
    if kind=='combo':  # bars stay first, the lines follow: the order python-pptx lists the series in
        right_axis = _combo(frame.chart, series, spec)
        series = [s_ for s_ in series if not _as_line(s_)] + [s_ for s_ in series if _as_line(s_)]
    _describe(frame, spec.get('alt') or f"{CHART_NAMES[kind]} 차트: {', '.join(map(str, cats))} / "
              + ', '.join(str(s.get('name','')) for s in series) + f" · 자료 {spec['source']}")
    chart = frame.chart
    chart.has_title = False
    # PowerPoint otherwise invents a title from the single series name on open.
    auto_title = chart._chartSpace.chart.find('{http://schemas.openxmlformats.org/drawingml/2006/chart}autoTitleDeleted')
    if auto_title is None:
        auto_title = OxmlElement('c:autoTitleDeleted')
        chart._chartSpace.chart.insert(0, auto_title)
    auto_title.set('val', '1')
    shown = [s_ for s_ in series if s_.get('role') != 'target']
    chart.has_legend = (len(shown)>1 or kind in ROUND) and not spec.get('waterfall')
    font_name, font_size = spec.get('font','Pretendard'), Pt(spec.get('fontSize',16)*0.75)  # charts.js draws Pretendard too
    chart.font.name, chart.font.size = font_name, font_size
    label_color=_hex(spec.get('labelColor'),'64716B')
    chart.font.color.rgb=label_color
    stacked = kind.startswith(('stacked','percent'))
    number_format = spec.get('numberFormat','#,##0')
    label_format = spec.get('labelFormat') or ('0"%"' if kind.startswith('percent') else number_format)
    if spec.get('valueSuffix'):
        label_format += '"' + str(spec['valueSuffix']).replace('"','') + '"'
    if kind not in ROUND:
        for axis in [chart.category_axis,chart.value_axis]:
            axis.tick_labels.font.name=font_name
            axis.tick_labels.font.size=font_size
            axis.tick_labels.font.color.rgb=label_color
            axis.major_tick_mark=XL_TICK_MARK.NONE
            axis.minor_tick_mark=XL_TICK_MARK.NONE
            axis.format.line.fill.background()
        chart.category_axis.has_major_gridlines=False
        if kind.endswith('bar'):
            # Chart.js shows the first category at the top; PowerPoint defaults to bottom.
            # Keep the source/workbook order and move the horizontal axis below the bars.
            chart.category_axis.reverse_order=True
            # ValueAxis.crosses changes the *category* axis crossing (the bar baseline).
            # Set valAx's own crossing so labels remain below without moving zero.
            chart.value_axis._element.get_or_add_crosses().val=XL_AXIS_CROSSES.MAXIMUM
        chart.value_axis.has_major_gridlines=True
        chart.value_axis.major_gridlines.format.line.color.rgb=_hex(spec.get('gridColor'),'E1E5E0')
        chart.value_axis.major_gridlines.format.line.width=Pt(0.5)
        chart.value_axis.tick_labels.number_format=('0%' if kind.startswith('percent') else number_format)
        chart.value_axis.tick_labels.number_format_is_linked=False
        if right_axis is not None:
            right_fmt = next((s_.get('numberFormat') for s_ in series if _as_line(s_) and s_.get('numberFormat')), '#,##0.0')
            right_axis.tick_labels.font.name, right_axis.tick_labels.font.size = font_name, font_size
            right_axis.tick_labels.font.color.rgb = label_color
            right_axis.tick_labels.number_format, right_axis.tick_labels.number_format_is_linked = right_fmt, False
            right_axis.has_major_gridlines = False
            right_axis.format.line.fill.background()
            low = min(min(s_['values']) for s_ in series if _as_line(s_))
            right_axis.minimum_scale = min(0, low)
        if not kind.startswith('percent'):
            if spec.get('maxValue') is not None: chart.value_axis.maximum_scale=spec['maxValue']
            if spec.get('majorUnit') is not None: chart.value_axis.major_unit=spec['majorUnit']
            low = min(sum(v for v in col if v<0) if stacked else min(col) for col in zip(*[s['values'] for s in series]))
            chart.value_axis.minimum_scale = min(0, low)
        if stacked and not kind.endswith('area'):
            chart.plots[0].overlap = 100
            chart.plots[0].gap_width = spec.get('gapWidth', 60)
    elif kind=='doughnut':
        plot_el = chart.plots[0]._element
        hole = plot_el.find('{http://schemas.openxmlformats.org/drawingml/2006/chart}holeSize')
        if hole is None:
            hole = OxmlElement('c:holeSize'); plot_el.append(hole)
        hole.set('val', str(int(spec.get('hole', 60))))
    if chart.has_legend:
        chart.legend.position={'right':XL_LEGEND_POSITION.RIGHT,'top':XL_LEGEND_POSITION.TOP}.get(spec.get('legend'),XL_LEGEND_POSITION.BOTTOM)
        chart.legend.include_in_layout=False
        chart.legend.font.name, chart.legend.font.size = font_name, font_size
    palette = spec.get('colors') or ['315EF5','F28C28','13A89E','8E5CD9','C9CED6']
    if spec.get('waterfall'):  # the base carries the floating bars and is never seen or labelled
        from pptx.oxml import parse_xml
        native = chart.series[0]
        native.format.fill.background(); native.format.line.fill.background()
        holder = native._element.get_or_add_dLbls()
        for child in list(holder):
            holder.remove(child)
        holder.append(parse_xml('<c:delete xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" val="1"/>'))
    fills=[]
    for k,(native,record) in enumerate(zip(chart.series,series)):
        if record.get('role')=='base':
            fills.append(['FFFFFF']*len(cats))
            continue
        color = record.get('color', palette[k % len(palette)])
        if record.get('role')=='target':  # dashed, no markers, named at its end (below, after the labels)
            from pptx.enum.chart import XL_MARKER_STYLE
            from pptx.enum.dml import MSO_LINE_DASH_STYLE
            native.format.line.color.rgb = _hex(color,'5B6573')
            native.format.line.width = Pt(1.75)
            native.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            native.marker.style = XL_MARKER_STYLE.NONE
            fills.append([color]*len(cats))
            continue
        drawn_as_line = kind=='line' or (kind=='combo' and _as_line(record))
        if drawn_as_line:  # a line has no area: colour the stroke and the markers
            native.format.line.color.rgb = _hex(color,'315EF5')
            native.format.line.width = Pt(2.5)
            if kind=='combo':
                native.marker.format.fill.solid(); native.marker.format.fill.fore_color.rgb = _hex(color,'315EF5')
                native.marker.format.line.color.rgb = _hex(spec.get('surface'),'FFFFFF')
        else:
            native.format.fill.solid()
            native.format.fill.fore_color.rgb = _hex(color,'315EF5')
            native.format.line.color.rgb = _hex(color,'315EF5') if kind not in ROUND else _hex(spec.get('surface'),'FFFFFF')
        point_colors = record.get('colors') or (palette if kind in ROUND else None)
        if point_colors:  # one highlighted bar, or the slices of a doughnut
            for n,point in enumerate(native.points):
                c=point_colors[n % len(point_colors)]
                point.format.fill.solid(); point.format.fill.fore_color.rgb=_hex(c,'315EF5')
                if kind in ROUND:
                    point.format.line.color.rgb=_hex(spec.get('surface'),'FFFFFF'); point.format.line.width=Pt(1.5)
        fills.append(point_colors or [color]*len(cats))
    plot = chart.plots[0]
    plot.has_data_labels = spec.get('showValues',not kind.endswith('area'))  # areas read by shape, not numbers
    if plot.has_data_labels:
        labels = plot.data_labels
        labels.font.size=font_size
        labels.font.color.rgb=label_color
        labels.number_format, labels.number_format_is_linked = label_format, False
        if kind in ROUND:
            labels.show_value, labels.show_percentage = not spec.get('showPercent',True), spec.get('showPercent',True)
            labels.number_format = '0%' if spec.get('showPercent',True) else label_format
            labels.position = XL_LABEL_POSITION.OUTSIDE_END if spec.get('labelsOutside') else XL_LABEL_POSITION.CENTER
        elif kind in ('area','stacked-area'):
            pass  # area labels take no position in PowerPoint
        elif stacked:
            labels.position = XL_LABEL_POSITION.CENTER
        else:
            labels.position = XL_LABEL_POSITION.OUTSIDE_END if kind!='line' else XL_LABEL_POSITION.ABOVE
        if kind=='combo':  # the line plot: its own format (a rate), above its points
            line_plot = chart.plots[1]
            line_plot.has_data_labels = True
            line_labels = line_plot.data_labels
            line_labels.font.size, line_labels.font.color.rgb = font_size, label_color
            line_fmt = next((s_.get('labelFormat') or s_.get('numberFormat') for s_ in series
                             if _as_line(s_) and (s_.get('labelFormat') or s_.get('numberFormat'))), label_format)
            line_labels.number_format, line_labels.number_format_is_linked = line_fmt, False
            line_labels.position = XL_LABEL_POSITION.ABOVE
            from pptx.oxml import parse_xml  # a surface-coloured box: the line crosses the bars
            back = parse_xml('<c:spPr xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
                             'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:solidFill><a:srgbClr val="'
                             + str(_hex(spec.get('surface'), 'FFFFFF')) + '"/></a:solidFill></c:spPr>')
            line_labels._element.find(_C + 'txPr').addprevious(back)
        if kind in ROUND or (stacked and not kind.endswith('area')):  # labels on the fill: a readable ink per segment
            pct = spec.get('showPercent',True) if kind in ROUND else None
            for native,colors,record in zip(chart.series,fills,series):
                if record.get('role')=='base':
                    continue
                for n,point in enumerate(native.points):
                    _point_label(point,_ink_on(colors[n % len(colors)]),font_size,
                                 '0%' if pct else record.get('labelFormat') or label_format, pct)
    if spec.get('callouts'):  # a word on one point (최고, +27%): its data label, bold in the series' deeper colour
        k = next((j for j, r in enumerate(series) if r.get('role') != 'target' and not (kind == 'combo' and _as_line(r))), 0)
        native, record = list(chart.series)[k], series[k]
        from .html_diagrams import _mix
        deep = _hex(_mix('#' + str(record.get('color', palette[k % len(palette)])).lstrip('#'), '#000000', 0.25), '1F3A68')
        names = [str(c) for c in cats]
        for cat, text in spec['callouts'].items():
            dl = native.points[names.index(str(cat))].data_label
            tf = dl.text_frame
            tf.text = str(text)
            run = tf.paragraphs[0].runs[0]
            run.font.bold, run.font.size, run.font.color.rgb = True, font_size, deep
            dl.position = XL_LABEL_POSITION.ABOVE if kind in ('line',) else XL_LABEL_POSITION.OUTSIDE_END if not stacked else XL_LABEL_POSITION.CENTER
        # the series now has its own c:dLbls, which would hide the other points' values: give it the plot's settings
        import copy
        ser_labels = native._element.find(_C + 'dLbls')
        plot_labels = next((p_._element.find(_C + 'dLbls') for p_ in chart.plots if native._element in list(p_._element)), None)
        for child in [c for c in ser_labels if c.tag != _C + 'dLbl']:
            ser_labels.remove(child)
        source = [c for c in plot_labels if c.tag != _C + 'dLbl'] if plot_labels is not None else []
        if not source or plot_labels.find(_C + 'delete') is not None:
            from pptx.oxml import parse_xml
            source = [parse_xml(f'<c:{k} xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" val="0"/>')
                      for k in ('showLegendKey', 'showVal', 'showCatName', 'showSerName', 'showPercent', 'showBubbleSize')]
        for child in source:
            ser_labels.append(copy.deepcopy(child))
    for k,(native,record) in enumerate(zip(chart.series,series)):
        if record.get('role')=='target':
            _target_label(native, len(cats), record['name'], font_size, _hex(record.get('color'),'5B6573'), _target_spot(series, len(cats)))
            if chart.has_legend:  # the goal line is named on the chart, not in the legend
                from pptx.oxml import parse_xml
                legend = chart._chartSpace.find(f'.//{_C}legend')
                idx = native._element.find(_C + 'idx').get('val')
                legend.find(_C + 'legendPos').addnext(parse_xml(
                    f'<c:legendEntry xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:idx val="{idx}"/>'
                    '<c:delete val="1"/></c:legendEntry>'))
    _chart_korean(chart, font_name)
    return frame


def _chart_base(frame, spec, entry, alt):
    """What every native chart shares: name, alt text, no invented title, fonts, label colour."""
    frame.name = entry.get('name', 'chart')
    _describe(frame, spec.get('alt') or alt)
    chart = frame.chart
    chart.has_title = False
    auto_title = chart._chartSpace.chart.find(_C + 'autoTitleDeleted')
    if auto_title is None:
        auto_title = OxmlElement('c:autoTitleDeleted')
        chart._chartSpace.chart.insert(0, auto_title)
    auto_title.set('val', '1')
    font_name, font_size = spec.get('font', 'Pretendard'), Pt(spec.get('fontSize', 16) * 0.75)
    chart.font.name, chart.font.size = font_name, font_size
    label_color = _hex(spec.get('labelColor'), '64716B')
    chart.font.color.rgb = label_color
    return chart, font_name, font_size, label_color


def _alpha(fill_format, alpha):
    """A see-through solid fill (python-pptx has no transparency setter)."""
    clr = fill_format._xPr.find(f'.//{{{_A}}}srgbClr')
    if clr is not None and alpha < 1:
        a = OxmlElement('a:alpha'); a.set('val', str(round(alpha * 100000)))
        clr.append(a)


def _axis_style(axis, font_name, font_size, label_color, fmt=None, title=None, low=None, high=None, grid=None):
    axis.tick_labels.font.name, axis.tick_labels.font.size = font_name, font_size
    axis.tick_labels.font.color.rgb = label_color
    axis.major_tick_mark = axis.minor_tick_mark = XL_TICK_MARK.NONE
    axis.format.line.fill.background()
    if fmt:
        axis.tick_labels.number_format, axis.tick_labels.number_format_is_linked = fmt, False
    if low is not None:
        axis.minimum_scale = low
    if high is not None:
        axis.maximum_scale = high
    axis.has_major_gridlines = grid is not None
    if grid is not None:
        axis.major_gridlines.format.line.color.rgb = grid
        axis.major_gridlines.format.line.width = Pt(0.5)
    if title:
        axis.has_title = True
        tf = axis.axis_title.text_frame
        tf.text = str(title)
        run = tf.paragraphs[0].runs[0]
        run.font.name, run.font.size, run.font.bold = font_name, font_size, False
        run.font.color.rgb = label_color


def _nice(lo, hi, pad=False):
    """(min, max, step) of an axis that holds lo..hi in 4 to 6 round steps, from 0 when the data sit well above it;
    `pad` adds a step each side (bubbles near the edge). charts.js pptkitNice is the same rule."""
    if lo >= 0 and lo < 0.4 * hi:
        lo = 0
    span = (hi - lo) or abs(hi) or 1
    step = 10 ** math.floor(math.log10(span / 5))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= 6:
            step *= m
            break
    low, high = math.floor(lo / step) * step, math.ceil(hi / step) * step
    if pad:
        low, high = (low - step if lo != 0 or low < 0 else low), high + step
    if high == low:
        high = low + step
    return round(low, 10), round(high, 10), step


def _xy_chart(slide, entry, spec):
    """scatter: "series":[{"name","points":[[x,y],…],"labels":[…]}]; bubble: points [x,y,size] (size by area).
    "cross":[x,y] draws the two axes through that point: a 2×2 positioning map with the numbers at the edges."""
    from pptx.chart.data import BubbleChartData, XyChartData
    from pptx.enum.chart import XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
    kind, series = spec['type'], spec.get('series') or []
    if not series or not spec.get('source'):
        raise ValueError(f'{kind} 차트에는 series와 source가 필요합니다.')
    need = 3 if kind == 'bubble' else 2
    data = BubbleChartData() if kind == 'bubble' else XyChartData()
    for s_ in series:
        pts = s_.get('points') or []
        ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        if not pts or any(not isinstance(p, (list, tuple)) or len(p) != need or not all(ok(v) for v in p) for p in pts):
            raise ValueError(f'{kind}의 points는 ' + ('[x, y, 크기]' if need == 3 else '[x, y]') + ' 숫자 묶음의 목록입니다.')
        if kind == 'bubble' and any(p[2] < 0 for p in pts):
            raise ValueError('bubble 크기는 0 이상이어야 합니다.')
        if s_.get('labels') is not None and len(s_['labels']) != len(pts):
            raise ValueError('series.labels는 points와 개수가 같아야 합니다.')
        native = data.add_series(str(s_.get('name', '')))
        for p in pts:
            native.add_data_point(*p)
    frame = slide.shapes.add_chart(CHART_TYPES[kind], *_geometry(entry['box']), data)
    names = [str(l) for s_ in series for l in (s_.get('labels') or [])]
    chart, font_name, font_size, label_color = _chart_base(
        frame, spec, entry, f"{CHART_NAMES[kind]} 차트: 가로 {spec.get('xLabel', 'x')}, 세로 {spec.get('yLabel', 'y')}"
        + (f" ({', '.join(names[:8])}{' 등' if len(names) > 8 else ''})" if names else '') + f" · 자료 {spec['source']}")
    chart.has_legend = len(series) > 1
    if chart.has_legend:
        chart.legend.position = {'right': XL_LEGEND_POSITION.RIGHT, 'top': XL_LEGEND_POSITION.TOP}.get(spec.get('legend'), XL_LEGEND_POSITION.BOTTOM)
        chart.legend.include_in_layout = False
        chart.legend.font.name, chart.legend.font.size = font_name, font_size
    grid = _hex(spec.get('gridColor'), 'E1E5E0')
    cross = spec.get('cross')
    if cross is not None and (not isinstance(cross, list) or len(cross) != 2
                              or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in cross)):
        raise ValueError('cross는 [x, y] 두 숫자입니다(두 축이 만나는 점).')
    x_axis, y_axis = chart.category_axis, chart.value_axis
    for axis, k, gridline in ((x_axis, 0, None), (y_axis, 1, None if cross else grid)):
        name = 'xy'[k]
        vals = [p[k] for s_ in series for p in s_['points']] + ([cross[k]] if cross else [])
        low, high, step = _nice(min(vals), max(vals), kind == 'bubble')  # the same bounds charts.js draws
        low = spec.get(f'{name}Min', low)
        high = spec.get(f'{name}Max', high)
        decimals = max(0, -math.floor(math.log10(step) + 1e-9)) if step < 1 else 0
        fmt = spec.get(f'{name}Format') or ('#,##0' + ('.' + '0' * decimals if decimals else ''))
        _axis_style(axis, font_name, font_size, label_color, fmt, spec.get(f'{name}Label'), low, high, gridline)
        axis.major_unit = spec.get(f'{name}Step', step)
    if cross:  # the axes through (x, y): four quadrants; the numbers stay at the low edges
        x_axis.crosses_at, y_axis.crosses_at = cross[0], cross[1]  # python-pptx: the perpendicular axis crosses here
        for axis in (x_axis, y_axis):
            axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
            axis.format.line.color.rgb = _hex(spec.get('crossColor'), '9AA5B1')
            axis.format.line.width = Pt(1)
    palette = spec.get('colors') or ['315EF5', 'F28C28', '13A89E', '8E5CD9', 'C9CED6']
    for k, (native, record) in enumerate(zip(chart.series, series)):
        color = _hex(record.get('color', palette[k % len(palette)]), '315EF5')
        if kind == 'bubble':
            native.format.fill.solid(); native.format.fill.fore_color.rgb = color
            _alpha(native.format.fill, spec.get('bubbleOpacity', 0.75))
            native.format.line.color.rgb = _hex(spec.get('surface'), 'FFFFFF')
        else:
            native.format.line.fill.background()  # points only
            native.marker.style = XL_MARKER_STYLE.CIRCLE
            native.marker.size = int(spec.get('markerSize', 10))
            native.marker.format.fill.solid(); native.marker.format.fill.fore_color.rgb = color
            native.marker.format.line.color.rgb = _hex(spec.get('surface'), 'FFFFFF')
        for n, label in enumerate(record.get('labels') or []):
            dl = native.points[n].data_label
            tf = dl.text_frame
            tf.text = str(label)
            run = tf.paragraphs[0].runs[0]
            run.font.name, run.font.size, run.font.color.rgb = font_name, font_size, label_color
            dl.position = XL_LABEL_POSITION.CENTER if kind == 'bubble' and spec.get('labelsInside') else XL_LABEL_POSITION.RIGHT
    if kind == 'bubble':
        plot = chart.plots[0]._element
        scale = plot.find(_C + 'bubbleScale')
        if scale is None:
            scale = OxmlElement('c:bubbleScale'); plot.find(_C + 'axId').addprevious(scale)
        scale.set('val', str(int(spec.get('bubbleScale', 100))))
    _chart_korean(chart, font_name)
    return frame


def _radar_chart(slide, entry, spec):
    """radar: "categories" are the spokes, each series a closed line with markers; "fill":true shades each area."""
    from pptx.enum.chart import XL_MARKER_STYLE
    cats, series = spec.get('categories'), spec.get('series')
    if not cats or not series or not spec.get('source'):
        raise ValueError('radar 차트에는 categories, series, source가 필요합니다.')
    if len(cats) < 3:
        raise ValueError('radar 차트는 축(categories)이 3개 이상이어야 합니다.')
    data = CategoryChartData()
    data.categories = cats
    for s_ in series:
        if len(s_['values']) != len(cats) or any(isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n) for n in s_['values']):
            raise ValueError('차트 값은 category 수와 같은 유한한 숫자 배열이어야 합니다.')
        data.add_series(s_['name'], s_['values'])
    kind = XL_CHART_TYPE.RADAR_FILLED if spec.get('fill') else XL_CHART_TYPE.RADAR_MARKERS
    frame = slide.shapes.add_chart(kind, *_geometry(entry['box']), data)
    for smooth in frame.chart._chartSpace.findall(f'.//{_C}radarChart/{_C}ser/{_C}smooth'):
        smooth.getparent().remove(smooth)  # python-pptx writes c:smooth, which a radar series may not have (ISO 29500)
    chart, font_name, font_size, label_color = _chart_base(
        frame, spec, entry, f"방사형 차트: {', '.join(map(str, cats))} / " + ', '.join(str(s_.get('name', '')) for s_ in series)
        + f" · 자료 {spec['source']}")
    chart.has_legend = len(series) > 1
    if chart.has_legend:
        chart.legend.position = {'right': XL_LEGEND_POSITION.RIGHT, 'top': XL_LEGEND_POSITION.TOP}.get(spec.get('legend'), XL_LEGEND_POSITION.BOTTOM)
        chart.legend.include_in_layout = False
        chart.legend.font.name, chart.legend.font.size = font_name, font_size
    grid = _hex(spec.get('gridColor'), 'E1E5E0')
    _axis_style(chart.value_axis, font_name, font_size, label_color, spec.get('numberFormat', '#,##0'), None,
                spec.get('minValue', 0), spec.get('maxValue'), grid)
    if spec.get('majorUnit') is not None:
        chart.value_axis.major_unit = spec['majorUnit']
    cat = chart.category_axis
    cat.tick_labels.font.name, cat.tick_labels.font.size, cat.tick_labels.font.color.rgb = font_name, font_size, label_color
    cat.format.line.color.rgb = grid  # the spokes
    palette = spec.get('colors') or ['315EF5', 'F28C28', '13A89E', '8E5CD9', 'C9CED6']
    for k, (native, record) in enumerate(zip(chart.series, series)):
        color = _hex(record.get('color', palette[k % len(palette)]), '315EF5')
        native.format.line.color.rgb = color
        native.format.line.width = Pt(2.25)
        if spec.get('fill'):
            native.format.fill.solid(); native.format.fill.fore_color.rgb = color
            _alpha(native.format.fill, spec.get('fillOpacity', 0.22))
        else:
            native.marker.style = XL_MARKER_STYLE.CIRCLE
            native.marker.size = 7
            native.marker.format.fill.solid(); native.marker.format.fill.fore_color.rgb = color
            native.marker.format.line.color.rgb = _hex(spec.get('surface'), 'FFFFFF')
    plot = chart.plots[0]
    plot.has_data_labels = bool(spec.get('showValues', False))
    if plot.has_data_labels:
        plot.data_labels.font.size, plot.data_labels.font.color.rgb = font_size, label_color
        plot.data_labels.number_format = spec.get('labelFormat') or spec.get('numberFormat', '#,##0')
        plot.data_labels.number_format_is_linked = False
    _chart_korean(chart, font_name)
    return frame


def _chart_korean(chart, font_name):
    """Korean category names and legends: every chart font also as the East Asian font, and the chart's language
    Korean, so PowerPoint does not draw Hangul in the theme's fallback."""
    from .glyphs import korean
    space = chart._chartSpace
    east = font_name if korean(font_name) else 'Pretendard'
    for latin in list(space.iter(f'{{{_A}}}latin')):
        if latin.getnext() is None or latin.getnext().tag != f'{{{_A}}}ea':
            ea = OxmlElement('a:ea'); ea.set('typeface', east)
            latin.addnext(ea)
    lang = space.find(_C + 'lang')
    if lang is None:
        lang = OxmlElement('c:lang')
        space.insert(1 if space.find(_C + 'date1904') is not None else 0, lang)
    lang.set('val', 'ko-KR')


def _notes(slide, notes):
    """The speaker notes as PowerPoint's presenter view shows them: a paragraph a line, 14pt; [핵심] bold, [전환] blue,
    [Q]/[A]/[메모] small and grey (prepared, not said). The text stays what was written, cues included."""
    tf = slide.notes_slide.notes_text_frame
    tf.text = ''
    lines = [l.strip() for l in (notes or '').splitlines() if l.strip()]
    for k, line in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        cue = re.match(r'^\[([^\]]+)\]', line)
        cue = cue.group(1).strip() if cue else ''
        r.font.size = Pt(11 if cue in ('Q', 'A', '메모') else 14)
        if cue == '핵심':
            r.font.bold = True
        elif cue == '전환':
            r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x9C)
        elif cue in ('Q', 'A', '메모'):
            r.font.color.rgb = RGBColor(0x5B, 0x65, 0x73)
        p.space_after = Pt(4)


def _jumps(slides, records):
    """#3 / #id links: PowerPoint's jump-to-slide action on the shape or the run (the slide show and the PDF follow it)."""
    ids = {r.get('id'): i for i, r in enumerate(records) if r.get('id')}
    for jump in _JUMPS:
        key = jump['href'][1:]
        i = int(key) - 1 if key.isdigit() else ids.get(key)
        if i is None or not 0 <= i < len(slides):
            raise ValueError(f"장 이동 {jump['href']}의 장이 없습니다.")
        if 'shape' in jump:
            jump['shape'].click_action.target_slide = slides[i]
            continue
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
        r_id = jump['slide'].part.relate_to(slides[i].part, RT.SLIDE)
        click = jump['run']._r.get_or_add_rPr().add_hlinkClick(r_id)
        click.set('action', 'ppaction://hlinksldjump')
        _own_colour(jump['run'])


def _sections(prs, records):
    """<section data-section="Ⅰ. 추진 배경">: PowerPoint sections (slide sorter, navigation), each running to the next."""
    marks = [(i, r['section']) for i, r in enumerate(records) if r.get('section')]
    if not marks:
        return
    import uuid
    from lxml import etree
    P, P14 = '{http://schemas.openxmlformats.org/presentationml/2006/main}', 'http://schemas.microsoft.com/office/powerpoint/2010/main'
    URI = '{521415D9-36F7-43E2-AB2F-B90AF26B5E84}'
    if marks[0][0] != 0:
        marks.insert(0, (0, '기본 구역'))
    ids = [s.get('id') for s in prs.slides._sldIdLst]
    pres = prs.part._element
    ext_lst = pres.find(P + 'extLst')
    if ext_lst is None:
        ext_lst = etree.SubElement(pres, P + 'extLst')
    for old in ext_lst.findall(P + 'ext'):
        if old.get('uri') == URI:  # a template's own sections describe its sample slides, not this deck
            ext_lst.remove(old)
    ext = etree.Element(P + 'ext', uri=URI)
    ext_lst.insert(0, ext)
    lst = etree.SubElement(ext, f'{{{P14}}}sectionLst', nsmap={'p14': P14})
    for k, (start, name) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(ids)
        sec = etree.SubElement(lst, f'{{{P14}}}section', name=name, id='{' + str(uuid.uuid4()).upper() + '}')
        sl = etree.SubElement(sec, f'{{{P14}}}sldIdLst')
        for sid in ids[start:end]:
            etree.SubElement(sl, f'{{{P14}}}sldId', id=sid)


def _assemble(data, output, template=None):
    if template:  # the company's masters: their background, logo and bands stay as they are
        from .html_template import clear, open_template, pick
        prs, _ = open_template(template)
    else:
        prs = Presentation()
        prs.slide_width,prs.slide_height = Inches(WIDTH/96),Inches(HEIGHT/96)
    expected_texts,clicks=[],0
    _SHRUNK.clear()
    _JUMPS.clear()
    made_slides = []
    for record in data['slides']:
        if template:
            slide = prs.slides.add_slide(pick(prs, record.get('layout')))
            clear(slide)
        else:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            _fill(slide.background.fill,record['background'])
        named, pending, moving = {}, [], []
        for entry in record['entries']:
            if entry['kind']=='text':
                made = _text(slide, entry, named.get(entry.get('into')))
            else:
                made = {'shape':_shape,'image':_image,'table':_table,'chart':_chart,'icon':_icon,'map':_map,
                        'brand':_brand,'connector':_connector,'qr':_qr,'vector':_vector,'video':_video}[entry['kind']](slide,entry)
            if entry['kind']=='shape': named[entry['name']] = made
            if entry.get('rotate') and made is not None and not (entry['kind']=='text' and entry.get('into')):
                made.rotation = entry['rotate'] % 360  # CSS rotate(): clockwise degrees about the centre, as PowerPoint
            if (entry.get('href') or '').startswith('#') and made is not None:  # a jump to another slide of the deck
                _JUMPS.append({'shape': made, 'href': entry['href']})
            elif entry.get('href') and made is not None:  # data-href: clicking the shape opens the link
                made.click_action.hyperlink.address = entry['href']
            if entry['kind']=='connector': pending.append((made, entry))
            if entry.get('motion') and made is not None:
                from .html_motion import moves_of
                for mv in moves_of(entry, made):  # text inside a shape: one effect of a kind for both
                    if all(m['shape'].shape_id != made.shape_id or m['cls'] != mv['cls'] for m in moving):
                        moving.append(mv)
            if entry.get('morph') and made is not None:
                made.name = '!!' + entry['morph']  # PowerPoint's Morph pairs the shapes named !!… on the two slides
            if entry['kind']=='text': expected_texts.append(''.join(r['text'] for r in entry['runs']))
        _glue(slide, pending)
        from . import html_motion
        html_motion.transition(slide, record.get('transition'), record.get('transitionDir'), record.get('advance'))
        clicks += html_motion.timing(slide, moving)
        _notes(slide, record['notes'])
        for jump in _JUMPS:
            jump.setdefault('slide', slide)
        made_slides.append(slide)
    _jumps(made_slides, data['slides'])
    _sections(prs, data['slides'])
    from .glyphs import fix
    fallback = fix(prs)  # emoji, 한자, ✔: a font that has them; lang ko-KR; the theme's East Asian font
    output=Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    # Validate saved objects before replacing any existing result.
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        draft=Path(td)/'deck.pptx'
        prs.save(draft)
        saved=Presentation(draft)
        normal=lambda t:' '.join(t.split())
        texts=Counter(normal(s.text) for sl in saved.slides for s in sl.shapes if s.has_text_frame and s.text.strip())
        needed=Counter(normal(t) for t in expected_texts if normal(t))
        if needed-texts:
            raise RuntimeError('저장된 PPT에서 일부 편집형 텍스트를 찾지 못했습니다.')
        counts=Counter(e['kind'] for sl in data['slides'] for e in sl['entries'])
        report={'slides':len(saved.slides),'native_text':counts['text'],
                'native_shapes':counts['shape']+counts['icon']+counts['brand']+counts['connector']+counts['qr']+counts['vector'],
                'native_tables':counts['table'],'native_charts':counts['chart'],'images':counts['image'],
                **({'native_maps':counts['map']} if counts['map'] else {}),
                **({'videos':counts['video']} if counts['video'] else {}),
                **({'animation_clicks':clicks} if clicks else {}),
                **({'images_shrunk':[len(_SHRUNK),sum(a for a,_ in _SHRUNK),sum(b for _,b in _SHRUNK)]} if _SHRUNK else {}),
                'text_preservation':'passed','visual_review':'pending'}
        if template: report['template']=Path(template).name
        if fallback: report['glyph_fallback']=fallback
        draft.replace(output)
    from .html_guard import save
    save(output,report)  # report + hash and snapshot, so later PowerPoint edits are noticed before a rebuild
    return report


_RENDER_PS = r'''
param([string]$inputFile,[string]$outputDir,[string]$pdfFile='')
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$ErrorActionPreference='Stop'
$app=New-Object -ComObject PowerPoint.Application
$deck=$null
try {
  $deck=$app.Presentations.Open($inputFile,-1,0,0)
  foreach ($slide in $deck.Slides) {
    $name='slide-{0:D2}.png' -f [int]$slide.SlideIndex
    $slide.Export((Join-Path $outputDir $name),'PNG',1280,720)
  }
  if ($pdfFile) { $deck.SaveAs($pdfFile,32) }  # ppSaveAsPDF
} finally {
  if ($null -ne $deck) { $deck.Close() }
  if ($app.Presentations.Count -eq 0) { $app.Quit() }
}
'''


def _deck_fonts(source):
    """Typefaces the deck asks for (latin and East Asian runs)."""
    import re
    from zipfile import ZipFile
    names=set()
    with ZipFile(source) as z:
        for n in z.namelist():
            if n.startswith(('ppt/slides/slide','ppt/charts/chart')) and n.endswith('.xml'):
                names|=set(re.findall(r'<a:(?:latin|ea) typeface="([^"+][^"]*)"',z.read(n).decode('utf-8','ignore')))
    return sorted(names)


def _font_dirs(source, extra=None):
    """Bundled font folders next to the deck: <name>.assets/fonts (from `pptkit html init`) and an explicit one."""
    dirs=[Path(extra)] if extra else []
    dirs+=sorted(source.parent.glob('*.assets/fonts'))
    return [d.resolve() for d in dirs if d.is_dir()]


def _missing_fonts(names, env):
    if not shutil.which('fc-list'):
        return []
    found=subprocess.run(['fc-list',':','family'],capture_output=True,text=True,encoding='utf-8',errors='replace',env=env).stdout.lower()
    return [n for n in names if n.lower() not in found]


def _console(raw):
    """PowerShell's error text: UTF-8 when it says so, else the Korean Windows code page (cp949), never mojibake."""
    for enc in ('utf-8','cp949'):
        try: return raw.decode(enc)
        except UnicodeDecodeError: pass
    return raw.decode('utf-8',errors='replace')


def _no_autospace(src,dst):
    """An ODP copy whose paragraphs do not add LibreOffice's space between Asian and Western text."""
    import zipfile
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst,'w') as zout:
        for item in zin.infolist():
            data=zin.read(item.filename)
            if item.filename in ('content.xml','styles.xml'):
                x=data.decode('utf-8').replace('style:text-autospace="ideograph-alpha"','style:text-autospace="none"')
                x=re.sub(r'<style:paragraph-properties(?![^>]*text-autospace)','<style:paragraph-properties style:text-autospace="none"',x)
                data=x.encode('utf-8')
            zout.writestr(item,data,compress_type=zipfile.ZIP_STORED if item.filename=='mimetype' else zipfile.ZIP_DEFLATED)


def render_pptx(source,out,fonts=None,pdf=None):
    """PNG per slide + contact sheet; with `pdf`, also the deck as a PDF for handing out (same renderer)."""
    source,out=Path(source).resolve(),Path(out).resolve()
    pdf=Path(pdf).resolve() if pdf else None
    if not source.is_file(): raise FileNotFoundError(source)
    out.mkdir(parents=True,exist_ok=True)
    notes=[]
    with tempfile.TemporaryDirectory() as td:
        if sys.platform=='win32':
            script=Path(td)/'render.ps1'
            script.write_text(_RENDER_PS,encoding='utf-8-sig')
            result=subprocess.run(['powershell','-NoProfile','-File',str(script),str(source),str(out)]+([str(pdf)] if pdf else []),
                                  capture_output=True,timeout=180)
            if result.returncode: raise RuntimeError('PowerPoint 렌더 실패: '+_console(result.stderr)[-500:])
        else:
            soffice=shutil.which('soffice')
            if not soffice: raise RuntimeError('PPT 시각 검수에는 Windows PowerPoint 또는 LibreOffice가 필요합니다. 시각 검수 미완료로 보고하세요.')
            import os
            env=dict(os.environ)
            dirs=_font_dirs(source,fonts)
            if dirs:  # the deck's bundled fonts, for this render only; the system is not changed
                conf=Path(td)/'fonts.conf'
                conf.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                                '<include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
                                + ''.join(f'<dir>{d}</dir>' for d in dirs)
                                + f'<cachedir>{Path(td)/"fc-cache"}</cachedir></fontconfig>',encoding='utf-8')
                env['FONTCONFIG_FILE']=str(conf)
            from .glyphs import FALLBACKS  # a few emoji/한자/symbol glyphs: not worth a warning about the whole render
            missing=_missing_fonts([f for f in _deck_fonts(source) if f not in FALLBACKS],env)
            if missing:
                notes.append('서체 없음: '+', '.join(missing)+' → 이 렌더는 대체 서체로 그려져 줄바꿈·폭이 실제와 다를 수 있습니다. '
                             '서체 파일 폴더를 --fonts로 주거나 설치하세요.')
            run=lambda fmt,path: subprocess.run([soffice,f'-env:UserInstallation={Path(td).as_uri()}/profile','--headless','--convert-to',fmt,
                                                  '--outdir',td,str(path)],capture_output=True,timeout=180,env=env)
            # LibreOffice spaces Hangul apart from Latin letters and punctuation ("AI 가", "합니다 ."); PowerPoint does not.
            # Render a copy with that spacing off, so line breaks and widths in the picture are the slide's own.
            made=Path(td)/f'{source.stem}.pdf'
            result=run('odp',source)
            odp=Path(td)/f'{source.stem}.odp'
            if not result.returncode and odp.exists():
                plain=Path(td)/'render'/f'{source.stem}.odp'
                plain.parent.mkdir()
                _no_autospace(odp,plain)
                result=run('pdf',plain)
            else:
                result=run('pdf',source)
            if result.returncode or not made.exists(): raise RuntimeError('LibreOffice PDF 변환에 실패했습니다.')
            import pymupdf
            with pymupdf.open(made) as doc:
                for i,page in enumerate(doc,1):
                    page.get_pixmap(matrix=pymupdf.Matrix(WIDTH/page.rect.width,HEIGHT/page.rect.height)).save(out/f'slide-{i:02}.png')
            if pdf:
                pdf.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy(made,pdf)
    count=len(Presentation(source).slides)
    _contact_sheet([out/f'slide-{i:02}.png' for i in range(1,count+1)],out/'contact-sheet.png')
    if pdf and sys.platform!='win32':
        notes.append(f'PDF → {pdf} (LibreOffice로 만든 PDF입니다. 받는 사람에게는 PowerPoint에서 내보낸 PDF가 더 정확합니다)')
    elif pdf:
        notes.append(f'PDF → {pdf}')
    if pdf and Path(pdf).is_file():
        notes += pdf_notes(pdf)
    return (f'PPT 렌더 완료 → {out}\n' + ''.join(f'{n}\n' for n in notes)
            + '이미지를 열어 HTML과 비교하세요. 렌더 성공은 디자인 검수 통과를 의미하지 않습니다.')


PDF_LIMIT_MB = 20  # attachment limits on job sites and application forms are commonly 10-20MB


def pdf_notes(pdf):
    """Size and clickable links of a PDF made for handing in (a portfolio, a proposal)."""
    mb = Path(pdf).stat().st_size / 1e6
    try:
        import pymupdf
        with pymupdf.open(pdf) as doc:
            links = sum(1 for page in doc for link in page.get_links() if link.get('uri'))
    except Exception:
        links = None
    line = f'PDF 크기 {mb:.1f}MB' + (f', 누르면 열리는 링크 {links}개' if links is not None else '')
    if mb > PDF_LIMIT_MB:
        line += (f'. 지원서·제출 양식의 첨부 한도(보통 10–{PDF_LIMIT_MB}MB)를 넘을 수 있습니다. 큰 사진을 줄이거나 '
                 '장수를 나누세요(빌드는 화면 크기에 맞춰 사진을 이미 줄입니다. 남는 크기는 장수와 사진 수에서 옵니다)')
    return [line]


def _runtime_notes(source):
    """A deck whose copied runtime (<deck>.assets) is older than this CLI: new layout rules do not reach it."""
    from .html_migrate import outdated
    old = outdated(source)
    if not old:
        return []
    from . import __version__
    return [f'갱신 {source.with_name(source.stem + ".assets").name}의 런타임 파일 {len(old)}개({", ".join(old[:3])}'
            f'{" 등" if len(old) > 3 else ""})가 지금 CLI(pptkit {__version__})의 것과 다릅니다. '
            f'pptkit html migrate {source.name} 로 갱신하세요.']


def _template_notes(data, template):
    if not template:
        return []
    from .html_template import template_notes
    return template_notes(data, template)


COLOURED = {'framework': 'accent', 'panels': 'accent', 'facts': 'accent', 'portfolio': 'accent', 'flow': 'accent', 'diagram': 'accent',
            'org': 'accent', 'calendar': 'accent', 'icon': 'color', 'deco': 'color', 'sticker': 'color', 'ui': 'accent',
            'backdrop': 'color', 'assets': 'accent', 'frame': 'color', 'tone': 'color', 'bullets': 'accent', 'timer': 'color'}


def run(args):
    """One `pptkit html` command. A part given no colour takes the deck's accent (html_accent), and its first
    comment says which colour and from where, so a deck's fragments match without passing --accent each time."""
    key = COLOURED.get(args.html_action)
    origin = None
    if key and getattr(args, key, None) is None:
        from .html_accent import accent
        value, origin = accent(None, getattr(args, 'deck', None))
        setattr(args, key, value)
    out = _run(args)
    if origin and isinstance(out, str) and out.startswith('<!--'):
        out = out.replace(' -->', f'; accent {getattr(args, key)} ({origin}) -->', 1)
    return out


def _habit_notes(data):
    from .html_learn import preview_notes
    return preview_notes(data)


def _run(args):
    action=args.html_action
    if action=='designs':
        return ('editorial  편집 디자인: 사진·비대칭 구도·큰 문장\n'
                'product    제품 발표: 브랜드 비주얼·사용 화면·행동\n'
                'strategy   전략 보고: 지표·차트·표·의사결정\n'
                'report     개조식 보고서: 거버닝 메시지·□○- 문단·표·건의 사항 (공공·기업 내부 보고)\n'
                'lecture    교육·워크숍: 학습 목표·개념 대비·활동과 타이머·클릭 퀴즈·정리 (노트는 교육 톤 예시)\n'
                'pitch      투자 피칭: 문제·해결·시장(TAM/SAM/SOM)·수익 구조·트랙션·경쟁·팀·로드맵·요청 10장 (노트는 피칭 톤 예시)\n'
                'portfolio  포트폴리오: 표지·소개·경력·역량·프로젝트·사례·연락 (editorial 기반)\n'
                '시작: pptkit html init deck.html --design <name>')
    if action=='setup':
        _playwright()
        subprocess.run([sys.executable,'-m','playwright','install','chromium'],check=True)
        return 'Chromium 설치 완료'
    if action=='init':
        out=Path(args.out)
        assets=out.with_name(out.stem+'.assets')
        if out.exists() or assets.exists(): raise ValueError(f'{out} 또는 {assets}이 이미 있습니다. 다른 파일명을 사용하세요.')
        design=getattr(args,'design','editorial')
        source=HERE/'system'/'examples'/f'{design}.html'
        if not source.is_file(): raise ValueError(f'지원하지 않는 디자인: {design}')
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(HERE/'system',assets,ignore=shutil.ignore_patterns('examples'))
        from .html_migrate import stamp
        stamp(assets)  # which pptkit made these copies: pptkit html migrate starts from here
        from html import escape
        from urllib.parse import quote
        prefix=escape(quote(assets.name)+'/')
        out.write_text(source.read_text(encoding='utf-8').replace('../',prefix),encoding='utf-8')
        branded=''
        if not getattr(args,'no_brand',False):
            from .html_theme import apply_saved
            branded=apply_saved(out)
        from .html_learn import line as habit_line
        if habit_line():
            branded=(branded+'\n' if branded else '')+habit_line()
        return ((branded+'\n' if branded else '')+f'Studio {design} 시작 파일 → {out}\n토큰·서체·에셋 → {assets}\n'
                f'편집형 안내지·검토지·조건표 예제 → {assets / "components" / "working-artifacts.html"}\n'
                '견본의 문구·이미지·가상 데이터를 실제 자료에 맞게 바꾸세요. PPT PC에는 Pretendard 설치가 필요합니다.')
    if action=='device':
        from .html_parts import frame
        return frame(args.kind,args.left,args.top,args.size,args.screen,args.alt,args.url,args.height)
    if action=='brand':
        from .html_parts import brand_find, brand_set, brands
        if args.find:
            return '\n'.join(f"{w}: " + (' · '.join(f"{s} ({brand_set()[s]['title']} #{brand_set()[s]['hex']})" for s in brand_find(w)) or '없음')
                             for w in args.names)
        return brands(args.names,args.left,args.top,args.size,args.gap,not args.down,args.mono)
    if action=='person':
        from .html_parts import people
        fixed={k:getattr(args,k) for k in ('head','skin','hair','clothing') if getattr(args,k)}
        for k in ('glasses','beard'):
            if getattr(args,k,None): fixed[k]='' if getattr(args,k)=='none' else getattr(args,k)
        return people(args.names,args.deck,args.left,args.top,args.size,args.gap,args.across,args.circle,args.face,
                      args.style,**fixed)
    if action=='emoji':
        from .html_parts import emoji
        return emoji(args.words,args.deck,args.left,args.top,args.size,args.gap,args.across,args.style)
    if action=='flag':
        from .html_parts import flags
        return flags(args.names,args.deck,args.left,args.top,args.size,args.round,args.gap,args.across)
    if action=='infographic':
        from . import html_diagrams as hd
        acc=args.accent
        if args.kind=='pictogram':
            return hd.pictogram(args.values[0],args.left,args.top,args.size or 44,10,args.cols,args.icon,acc or '#1F3A68',args.label)
        if args.kind=='harvey':
            return hd.harvey(args.values,args.left,args.top,args.size or 28,24,acc or '#1F3A68')
        if args.kind=='rating':
            return hd.rating(args.values[0],args.of,args.left,args.top,args.size or 32,6,acc or '#F2A900')
        return hd.progress(args.values[0],args.left,args.top,args.width,18,acc or '#1F3A68',args.label,
                           100 if args.of==5 else args.of)
    if action=='calendar':
        from .html_diagrams import calendar
        return calendar(args.month,args.events,args.left,args.top,args.width,args.height,args.accent,args.today)
    if action=='diagram':
        from .html_diagrams import diagram
        extra=dict(x_label=args.x_label,y_label=args.y_label,quadrants=args.quadrants) if args.kind=='matrix' else {}
        return diagram(args.kind,args.items,args.left,args.top,args.width,args.height,args.accent,**extra)
    if action=='selftest':
        from .html_selftest import selftest
        return selftest(args.out,not args.no_render)
    if action=='spark':
        from .html_spark import spark
        from .html_accent import accent
        band=tuple(float(x) for x in args.band.split(',')) if args.band else None
        return spark(args.values,args.left,args.top,args.width,args.height,accent(args.color,args.deck)[0],args.kind,args.dot,band)
    if action=='stat':
        from .html_spark import stat
        return stat(args.items,args.data,args.val,args.time,args.left,args.top,args.width,args.height,args.color,args.deck,args.down_good)
    if action=='comments':
        from .pptx_comments import report, strip
        return strip(args.input,args.out) if args.strip else report(args.input,args.out,args.all)
    if action=='pack':
        from .html_pack import pack
        return pack(args.input,args.out,args.minutes,not args.no_zip,not args.no_pdf)
    if action=='diff':
        from .html_diff import diff
        return diff(args.input,args.new,args.out,args.images)
    if action=='plain':
        from .html_plain import apply, report
        return apply(args.input,args.apply,args.out) if args.apply else report(args.input,args.level,args.out)
    if action=='outline':
        from .html_outline import report
        return report(args.input,args.slide,args.text,args.find)
    if action=='slides':
        from .html_slides import rearrange
        return rearrange(args.input,args.out,args.order,args.drop,args.dup,args.move)
    if action=='learn':
        from .html_learn import forget, report
        if args.forget:
            return forget()
        if not args.input:
            raise ValueError('고친 .pptx를 주세요: pptkit html learn deck.pptx [--save]')
        return report(args.input,args.save)
    if action=='still':
        from .html_still import still
        return still(args.input,args.out)
    if action=='story':
        from .html_story import story
        return story(args.source,args.deck,args.out,args.pick,args.val,args.time,args.design,args.count)
    if action=='theme':
        from .html_theme import forget, theme
        if args.forget:
            return forget()
        return theme(args.source,args.deck,args.colors,args.font,args.dry_run,args.save)
    if action=='fonts':
        from .html_fonts import report
        return report(args.input,args.install,args.add,args.list,args.deck)
    if action=='icon':
        from . import icons
        from html import escape
        out,missing=[],[]
        for i,name in enumerate(args.names):
            solid=args.weight!='line'
            real=(icons.solid_resolve(name) or (icons.solid_search(name,1) or [None])[0]) if solid else \
                 (icons.resolve(name) or (icons.search(name,1) or [None])[0])
            if not real:
                missing.append(name); continue
            x,y=(args.left,args.top+i*(args.size+args.gap)) if args.down else (args.left+i*(args.size+args.gap),args.top)
            svg=icons.solid_svg(real,args.weight) if solid else icons.svg(real)
            weight=f' data-weight="{args.weight}"' if solid else ''
            out.append(f'<i data-pptx="icon" data-icon="{real}"{weight} style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;'
                       f'width:{args.size:.0f}px;height:{args.size:.0f}px;display:block;color:{escape(args.color)}">{svg}</i>'
                       +(f' <!-- {escape(name)} -> {real} -->' if real!=name else ''))
        if missing: out.append(f'<!-- 아이콘을 찾지 못함: {", ".join(missing)} -->')
        return '\n'.join(out)
    if action=='framework':
        from .html_frameworks import framework
        from .html_frameworks import items_from_file
        items=items_from_file(args.items[0],args.kind) if len(args.items)==1 and Path(args.items[0]).suffix.lower() in ('.csv','.xlsx','.xls') else args.items
        return framework(args.kind,items,args.left,args.top,args.width,args.height,args.accent,args.notes,args.plain,
                         args.fourc,args.takeaway,args.source,args.reveal)
    if action=='frameworks':
        from .html_frameworks import guide
        return guide(args.words)
    if action=='migrate':
        from .html_migrate import migrate
        return migrate(args.input,args.dry_run,args.tokens)
    if action=='panels':
        from .html_panels import panels, guide
        if not args.pattern:
            return guide()
        return panels(args.pattern,args.heads,args.kpi,args.relation,args.left,args.top,args.width,args.height,args.accent)
    if action=='motion':
        from .html_motion_preview import motion_preview
        only={int(x) for x in args.slides.split(',')} if args.slides else None
        return motion_preview(args.input,args.out,args.fps,only)
    if action=='script':
        from .html_script import script
        return script(args.input,args.out,args.minutes,args.rate)
    if action=='gallery':
        from .html_gallery import gallery
        return gallery(args.images,args.left,args.top,args.width,args.height,args.captions,args.gap)
    if action=='shot':
        from .html_shot import shot
        return shot(args.url,args.out,args.device,args.name,args.dismiss,args.full)
    if action=='portfolio':
        from .html_portfolio import guide, items_from_file, portfolio
        if not args.kind:
            return guide()
        items=items_from_file(args.items[0]) if len(args.items)==1 and Path(args.items[0]).suffix.lower() in ('.txt','.md') else args.items
        background=getattr(args,'background',None)
        if background is None:  # the deck's own ground: product decks are dark
            from .html_accent import deck_dark, find_deck
            path=find_deck(getattr(args,'deck',None))
            background='dark' if path and deck_dark(path) else 'light'
        return portfolio(args.kind,items,args.left,args.top,args.width,args.height,args.accent,getattr(args,'frame','none'),background)
    if action=='facts':
        from .html_panels import facts
        return facts(args.items,args.left,args.top,args.width,args.height,args.accent)
    if action=='photo':
        from .html_photos import photos
        return photos(args.words,args.deck,args.pick,args.n,args.shape,args.by,args.left,args.top,args.width,args.height)
    if action=='mark':
        from .sketch import mark
        return mark(args.kind,args.left,args.top,args.width,args.height,args.color,args.stroke,args.seed,args.to,args.double)
    if action=='assets':
        from .html_catalog import catalog, sheet
        if not args.sheet:
            return catalog()
        return f'견본 장표 → {sheet(args.sheet, args.accent)}\n장식·스티커·화면·배경을 열어 보고 필요한 명령을 고르세요(pptkit html assets).'
    if action=='timer':
        from .html_deco import timer
        return timer(args.minutes,args.left,args.top,args.width,args.height,args.color,args.label,args.start,args.done)
    if action=='delivery':
        from .html_delivery import delivery
        return delivery(args.input,args.tone,args.minutes,args.out,args.guide)
    if action=='prompter':
        from .html_delivery import prompter
        return prompter(args.input,args.out,args.pdf,args.tone)
    if action=='bullets':
        from .html_bullets import bullets
        items=args.items
        if len(items)==1 and Path(items[0]).suffix.lower() in ('.txt','.md') and Path(items[0]).is_file():
            from .textio import read
            items=read(items[0]).splitlines()
        return bullets(items,args.left,args.top,args.width,args.height,args.size,args.accent)
    if action=='deco':
        from .html_deco import deco
        return deco(args.kind,args.left,args.top,args.width,args.height,args.color,args.opacity,args.seed,args.count,
                    args.layers,args.gap,args.size,args.stroke,args.corner,args.to,args.flip)
    if action=='sticker':
        from .html_deco import sticker
        return sticker(args.kind,args.text,args.left,args.top,args.width,args.height,args.color,args.tilt,args.tail,
                       args.size,args.fill,args.seed)
    if action=='ui':
        from .html_ui import ui
        opts={k:getattr(args,k) for k in ('title','bare','subject','sender','to','date','author','handle','time','image',
                                          'likes','comments','query','icon','code','label','place','people')}
        return ui(args.kind,args.items,args.left,args.top,args.width,args.height,args.accent,**opts)
    if action=='frame':
        from .html_frame import frame
        return frame(args.shape,args.src,args.deck,args.left,args.top,args.width,args.height,args.alt,args.seed,args.corner,
                     args.back,args.color,args.tone)
    if action=='tone':
        from .html_frame import tone
        return tone(args.src,args.deck,args.mode,args.color,args.strength,args.left,args.top,args.width,args.height,args.alt)
    if action=='backdrop':
        from .html_backdrop import backdrop
        return backdrop(args.kind,args.deck,args.color,args.dark,args.seed,args.left,args.top,args.width,args.height)
    if action=='qr':
        from .html_parts import qr
        return qr(args.text,args.left,args.top,args.size,args.color,args.label,args.error,not args.no_plate)
    if action=='flow':
        from .html_diagrams import flow
        if len(args.items)==1 and Path(args.items[0]).is_file():
            from . import data
            rows=data.load(args.items[0])
        else:
            keys=('label','lane','next','kind')
            rows=[dict(zip(keys,[p.strip() for p in item.split('|')]+['']*4)) for item in args.items]
        return flow(rows,args.left,args.top,args.width,args.height,args.accent)
    if action in ('gantt','org'):
        from . import data, html_diagrams
        df=data.load(args.input)
        if action=='gantt':
            return html_diagrams.gantt(df,args.left,args.top,args.width,args.height,args.unit,args.start,args.end,args.today,
                                       args.accent,args.holidays)
        return html_diagrams.org(df,args.left,args.top,args.width,args.height,args.accent)
    if action=='refresh':
        from .html_bind import refresh
        swaps=[tuple(x.split('=',1)) for x in args.data]
        if any(len(x)!=2 for x in swaps): raise ValueError('--data는 OLD=NEW 형식입니다.')
        return refresh(args.input,swaps,args.dry_run)
    if action=='changes':
        from .html_guard import changes
        status,found=changes(args.input)
        lines=[c['line'] for c in found]
        return {'none':'빌드 이후 바뀐 내용이 없습니다.',
                'saved':'PowerPoint에서 다시 저장됐지만 글·숫자·위치·글자 서식·채우기 변경은 없습니다.',
                'untracked':'비교할 빌드 기록이 없습니다(pptkit html build로 만든 파일이 아니거나 이전 버전).',
                'missing':f'{args.input}이 없습니다.'}.get(status) or (
            f'빌드 이후 PowerPoint에서 바뀐 내용 {len(lines)}건:\n' + '\n'.join(lines)
            + '\nHTML에 같은 내용을 반영한 뒤 다시 빌드하세요.')
    if action=='template':
        from .html_template import describe
        return describe(args.input,args.out,render=not args.no_render)
    source=Path(args.input)
    template=getattr(args,'template',None)
    if action=='render':
        pdf=getattr(args,'pdf',None)
        pdf=source.with_suffix('.pdf') if pdf is True else pdf
        return render_pptx(source,args.out or source.with_suffix('.ppt-preview'),getattr(args,'fonts',None),pdf)
    if action=='preview':
        out=Path(args.out or source.with_suffix('.html-preview'))
        data=_measure(source,out)
        notes=layout_notes(data)
        return (f'HTML 구조 검사 통과: {len(data["slides"])}장 → {out}\n'
                + ''.join(f'표 나눔 {n}\n' for n in data.get('split', []))
                + ''.join(f'겹침 {n}\n' for n in overlap_notes(data))
                + ''.join(f'배치 {n}\n' for n in detail_notes(data))
                + ''.join(f'자동 맞춤 {n}\n' for n in fit_notes(data))
                + ''.join(f'{n}\n' for n in _template_notes(data,template))
                + ''.join(f'{n}\n' for n in _runtime_notes(source))
                + ''.join(f'대비 {n}\n' for n in contrast_notes(data))
                + ''.join(f'접근성 {n}\n' for n in access_notes(data))
                + ''.join(f'구도 점검 {n}\n' for n in notes)
                + ''.join(f'일관성 {n}\n' for n in consistency_notes(data))
                + ''.join(f'의도 {n}\n' for n in intent_notes(data,source))
                + ''.join(f'모션 점검 {n}\n' for n in _motion_notes(data))
                + ''.join(f'습관 {n}\n' for n in _habit_notes(data))
                + 'contact-sheet.png와 개별 장표를 열어 디자인을 검수하세요.')
    out=Path(args.out or source.with_suffix('.pptx'))
    from .html_guard import guard, settle
    force=getattr(args,'force',False)
    state=guard(out,force)  # PowerPoint edits since the last build, checked against the new result below
    data=_measure(source)
    if getattr(args,'no_motion',False):  # a still deck from the same HTML
        from .html_still import still_data
        still_data(data)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        draft=Path(td)/out.name
        report=_assemble(data,draft,template)
        kept=settle(out,draft,state,force)  # stops here if an edit made in PowerPoint is not in the HTML yet
        draft.replace(out)
        draft.with_suffix('.editable.json').replace(out.with_suffix('.editable.json'))
    overlaps=(''.join(f'표 나눔 {n}\n' for n in data.get('split', []))+''.join(f'겹침 {n}\n' for n in overlap_notes(data))+''.join(f'배치 {n}\n' for n in detail_notes(data))
              +''.join(f'의도 {n}\n' for n in intent_notes(data,source))+''.join(f'자동 맞춤 {n}\n' for n in fit_notes(data))
              +''.join(f'모션 점검 {n}\n' for n in _motion_notes(data))
              +''.join(f'일관성 {n}\n' for n in consistency_notes(data))
              +''.join(f'{n}\n' for n in _template_notes(data,template))+''.join(f'{n}\n' for n in _runtime_notes(source))
              +''.join(f'대비 {n}\n' for n in contrast_notes(data)))
    from .html_fonts import missing
    from .html_script import brief
    lost=missing(_deck_fonts(out))
    if lost:  # the browser had the bundled font; this PC's PowerPoint would substitute another one
        overlaps+=f'글꼴 없음: {", ".join(lost)} → 이 PC의 PowerPoint는 다른 글꼴로 그립니다. pptkit html fonts --install\n'
    return (kept + overlaps + f'HTML → PPT 변환 완료: {report["slides"]}장, 텍스트 {report["native_text"]}, '
            f'도형 {report["native_shapes"]}, 표 {report["native_tables"]}, 차트 {report["native_charts"]}, '
            + (f'지도 {report["native_maps"]}, ' if report.get("native_maps") else '')
            + (f'애니메이션 클릭 {report["animation_clicks"]}번, ' if report.get("animation_clicks") else '')
            + (f'동영상 {report["videos"]}(슬라이드 쇼에서 클릭하면 재생), ' if report.get("videos") else '') +
            f'이미지 {report["images"]} → {out}\n'
            + (f'사진 {report["images_shrunk"][0]}장을 화면 크기의 2배 해상도로 줄임: {report["images_shrunk"][1]/1e6:.1f}MB → '
               f'{report["images_shrunk"][2]/1e6:.1f}MB (원본 그대로 두려면 img에 data-keep)\n' if report.get('images_shrunk') else '')
            + ''.join(f'글꼴에 없는 글자 → {face}: {chars}\n' for face, chars in report.get('glyph_fallback', {}).items())
            + brief(data["slides"])
            + '편집형 텍스트 보존 검사 통과. PPT 시각 검수는 별도로 필요합니다.')
