"""Bring an existing design system to a deck: `pptkit html theme corp.pptx|https://brand.example.com|tokens.json --deck d.html`.

A company that already has a look (a PowerPoint theme, a web site, design tokens from Figma or a style dictionary)
should get decks in that look, not in Studio's. This reads the source's colours and typefaces, decides which is the
accent, the text, the background, the quiet text and the lines (by their names where the source names them, else by
lightness and saturation), fills what the source leaves out, and corrects what would not read: a small-text accent
that falls under 4.5:1 is deepened, a muted grey that is too pale is darkened. The result is <deck>.assets/brand.css,
linked after system.css, so every slide and every part that takes the deck's accent (html_accent) follows it.
Studio's layouts, type scale and spacing stay; only the meaning tokens change. --template still brings the
company's masters (logo, bands) to the .pptx.
"""
import colorsys
import json
import math
import re
from pathlib import Path

ROLES = {
    'accent': r'(primary|brand|accent(?!.*2)|main|key|point|theme|cta)',
    'ink': r'(^|[-_. ])(text|ink|foreground|fg|heading|body-?color|on-?surface|on-?background|gray-?900|grey-?900|neutral-?900|black)',
    'surface': r'(background|surface|(^|[-_. ])bg|canvas|paper|base|white)',
    'muted': r'(muted|secondary[-_. ]?text|text[-_. ]?(secondary|subtle|weak|tertiary)|subtle|caption|placeholder|gray-?(500|600)|grey-?(500|600)|neutral-?(500|600))',
    'line': r'(border|line|divider|stroke|outline|separator|gray-?(200|300)|grey-?(200|300)|neutral-?(200|300))',
    'accent2': r'(secondary(?!-?text)|accent-?2|highlight|sub)',
}
LATIN_ONLY = {'calibri', 'calibri light', 'arial', 'helvetica', 'helvetica neue', 'segoe ui', 'aptos', 'aptos display',
              'cambria', 'times new roman', 'georgia', 'verdana', 'tahoma', 'inter', 'roboto', 'open sans', 'lato',
              'montserrat', 'poppins', 'sf pro', 'sf pro display', 'avenir', 'futura', 'gill sans', 'source sans pro'}
HEX = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')


def _hex(v):
    v = str(v).strip()
    m = HEX.search(v)
    if m:
        h = m.group(1)
        return '#' + (''.join(c * 2 for c in h) if len(h) == 3 else h).upper()
    m = re.match(r'rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)', v)
    if m:
        return '#' + ''.join(f'{int(x):02X}' for x in m.groups())
    return None


def _rgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def _lum(h):
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in _rgb(h)]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def _show(r):
    return f'{math.floor(r * 10) / 10:.1f}'


def ratio(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _sat(h):
    return colorsys.rgb_to_hls(*_rgb(h))[2]


def mix(a, b, t):
    return '#' + ''.join(f'{round(x * 255 + (y * 255 - x * 255) * t):02X}' for x, y in zip(_rgb(a), _rgb(b)))


def _readable(color, ground, need=4.5, toward=None):
    """`color` moved toward black on a light ground (white on a dark one) until it reads on `ground` (one colour or
    several: the slide and the panels on it)."""
    grounds = [ground] if isinstance(ground, str) else list(ground)
    toward = toward or ('#FFFFFF' if _lum(grounds[0]) < 0.18 else '#000000')
    for t in [i / 40 for i in range(41)]:
        c = mix(color, toward, t)
        if min(ratio(c, g) for g in grounds) >= need:
            return c
    return toward


# ---------- sources ----------

def from_pptx(path):
    from pptx import Presentation
    from .html_template import theme
    colors, fonts = theme(Presentation(path))
    named = {}
    if colors:
        accents = [colors[k] for k in ('accent1', 'accent2', 'accent3', 'accent4', 'accent5', 'accent6') if k in colors]
        lively = [c for c in accents if _sat(c) > 0.25 and 0.05 < _lum(c) < 0.6] or accents
        named = {'surface': colors.get('lt1'), 'ink': colors.get('dk1'), 'accent': lively[0] if lively else None,
                 'accent2': lively[1] if len(lively) > 1 else None}
        if named['ink'] == '#000000' and colors.get('dk2'):  # pure black text, softened toward the theme's dark colour
            named['ink'] = mix('#000000', colors['dk2'], 0.25)
    face = None
    for kind in ('minor', 'major'):
        for f in fonts.get(kind, [])[::-1]:  # the East Asian face first: Korean text uses it
            if f and not f.startswith('+'):
                face = face or f
    title = next((f for f in fonts.get('major', [])[::-1] if f and not f.startswith('+')), None)
    return {k: v for k, v in named.items() if v}, face, title, {'colours': colors, 'fonts': fonts}


def _flatten(obj, prefix=''):
    if isinstance(obj, dict):
        if '$value' in obj or 'value' in obj:
            yield prefix, obj.get('$value', obj.get('value'))
            return
        for k, v in obj.items():
            yield from _flatten(v, f'{prefix}.{k}' if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _flatten(v, f'{prefix}.{i}')
    else:
        yield prefix, obj


def from_tokens(path):
    pairs = list(_flatten(json.loads(Path(path).read_text(encoding='utf-8'))))
    colours = {k: _hex(v) for k, v in pairs if isinstance(v, str) and _hex(v)}
    fonts = [(k, v) for k, v in pairs if isinstance(v, str) and re.search(r'font|typeface|family', k, re.I) and not _hex(v)]
    face = _face(next((v for k, v in fonts if re.search(r'body|base|sans|default|text', k, re.I)), fonts[0][1] if fonts else None))
    title = _face(next((v for k, v in fonts if re.search(r'head|display|title', k, re.I)), None))
    return _by_name(colours), face, title, {'colours': colours}


def from_css(text):
    props = dict(re.findall(r'(--[\w-]+)\s*:\s*([^;}{]+)', text))
    colours = {k.lstrip('-'): _hex(v) for k, v in props.items() if _hex(v)}
    fams = re.findall(r'font-family\s*:\s*([^;}{]+)', text) + [v for k, v in props.items() if re.search(r'font', k)]
    face = _face(fams[0]) if fams else None
    return _by_name(colours), face, None, {'colours': colours}


def from_page(url):
    """A live page or a local .html: its CSS custom properties, then what the page actually paints."""
    from .html_deck import _playwright
    with _playwright()() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={'width': 1280, 'height': 900})
            page.goto(url if re.match(r'https?://', url) else Path(url).resolve().as_uri(), wait_until='load', timeout=30000)
            got = page.evaluate("""() => {
              const vars = {};
              for (const sheet of document.styleSheets) { let rules; try { rules = sheet.cssRules; } catch (e) { continue; }
                for (const r of rules || []) if (r.style && /(:root|html|body)/.test(r.selectorText || ''))
                  for (const p of r.style) if (p.startsWith('--')) vars[p] = r.style.getPropertyValue(p).trim(); }
              const cs = el => el ? getComputedStyle(el) : null, body = cs(document.body), h = cs(document.querySelector('h1,h2'));
              const paint = {};
              for (const el of document.querySelectorAll('a, button, [class*=btn], [class*=button]')) {
                const s = getComputedStyle(el);
                for (const c of [s.backgroundColor, s.color]) if (!/rgba\\(0, 0, 0, 0\\)/.test(c)) paint[c] = (paint[c] || 0) + 1; }
              return {vars, bg: body.backgroundColor, ink: body.color, font: body.fontFamily, title: h ? h.fontFamily : null, paint};
            }""")
        finally:
            browser.close()
    colours = {k.lstrip('-'): _hex(v) for k, v in got['vars'].items() if _hex(v)}
    named = _by_name(colours)
    bg, ink = _hex(got['bg']), _hex(got['ink'])
    if bg and bg != '#000000' or (bg == '#000000' and 'rgba(0, 0, 0, 0)' not in got['bg']):
        named.setdefault('surface', bg)
    if ink:
        named.setdefault('ink', ink)
    if 'accent' not in named:
        lively = sorted(((n, _hex(c)) for c, n in got['paint'].items() if _hex(c) and _sat(_hex(c)) > 0.3), reverse=True)
        if lively:
            named['accent'] = lively[0][1]
    return named, _face(got['font']), _face(got['title']), {'colours': colours}


def from_image(path):
    """A logo or brand image: its most present lively colour is the accent, a second one of another hue accent2.
    A black or grey logo gives no accent: the deck keeps its own and the logo's dark colour becomes the text colour."""
    import colorsys
    text = None
    if str(path).lower().endswith('.svg'):
        text = Path(path).read_text(encoding='utf-8', errors='replace')
        found = [_hex(c) for c in re.findall(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)', text)]
        counts = {}
        for c in filter(None, found):
            counts[c] = counts.get(c, 0) + 1
        colours = sorted(((n, c) for c, n in counts.items()), reverse=True)
    else:
        from PIL import Image
        im = Image.open(path).convert('RGBA')
        im.thumbnail((240, 240))
        raw = im.tobytes()  # RGBA bytes: works on every Pillow (getdata is going away)
        px = [tuple(raw[i:i + 3]) for i in range(0, len(raw), 4) if raw[i + 3] > 200]
        if not px:
            raise ValueError(f'{Path(path).name}: 보이는 픽셀이 없습니다.')
        flat = Image.new('RGB', (len(px), 1))
        flat.putdata(px)
        q = flat.quantize(colors=10, method=Image.Quantize.MEDIANCUT)
        pal = q.getpalette()
        colours = sorted(((n, '#' + ''.join(f'{v:02X}' for v in pal[i * 3:i * 3 + 3])) for n, i in q.getcolors()), reverse=True)
    lively = [(n * (0.3 + _sat(c)), c) for n, c in colours if _sat(c) > 0.25 and 0.03 < _lum(c) < 0.8]
    named = {}
    if lively:
        lively.sort(reverse=True)
        named['accent'] = lively[0][1]
        hue = lambda c: colorsys.rgb_to_hls(*_rgb(c))[0]
        other = [c for _, c in lively[1:] if min(abs(hue(c) - hue(named['accent'])), 1 - abs(hue(c) - hue(named['accent']))) > 0.08]
        if other:
            named['accent2'] = other[0]
    dark = [c for _, c in colours if _lum(c) < 0.06]  # the logo's own dark (a navy wordmark) reads as text
    if dark:
        named['ink'] = dark[0]
    return named, None, None, {'colours': {c: n for n, c in colours}}


def _face(stack):
    if not stack:
        return None
    first = [f.strip().strip('"\'') for f in str(stack).split(',') if f.strip()]
    generic = {'sans-serif', 'serif', 'system-ui', '-apple-system', 'blinkmacsystemfont', 'monospace', 'inherit', 'var(--font)'}
    return next((f for f in first if f.lower() not in generic and not f.startswith('var(')), None)


def _by_name(colours):
    """Roles from token names. The narrow roles go first and keep their tokens (text.secondary is the quiet text,
    not the second accent); among several hits the shortest name is the base token (primary before primary-hover)."""
    named, used = {}, set()
    for role in ('muted', 'line', 'surface', 'accent', 'ink', 'accent2'):
        hits = [(k, v) for k, v in colours.items() if k not in used and re.search(ROLES[role], k, re.I)]
        if role == 'accent2':
            hits = [kv for kv in hits if _sat(kv[1]) > 0.2]
        if hits:
            key, value = sorted(hits, key=lambda kv: (len(kv[0]), kv[0]))[0]
            named[role] = value
            used.add(key)
    if colours and 'accent' not in named:
        lively = [v for v in colours.values() if _sat(v) > 0.3 and 0.05 < _lum(v) < 0.6]
        if lively:
            named['accent'] = lively[0]
    return named


# ---------- the deck ----------

STUDIO_ACCENTS = {'#E64D2D', '#FF653B', '#B9361A', '#C93D1D', '#164F46', '#1F4E9C', '#0F7B6C', '#0B6A5C'}
CHART = re.compile(r'(<script[^>]*type="application/json"[^>]*>)(.*?)(</script>)', re.S)


def recolour(html, old, toks, face=None):
    """The deck follows the new tokens. Chart specs: a series in the old accent takes the new one, labels the quiet
    text, the grid the line colour, the font the brand face. Elsewhere a colour a part wrote with the old accent
    (a bullet number, a blob, a ground) takes the new accent, or its readable shade when it colours text.
    (html, charts changed, other places changed)."""
    old = {c.upper() for c in old if c}
    changed = 0

    def walk(node):
        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                if k == 'labelColor' and isinstance(v, str):
                    v = toks['muted']
                elif k == 'gridColor' and isinstance(v, str):
                    v = toks['line']
                elif k == 'font' and isinstance(v, str) and face and face.lower() not in LATIN_ONLY:
                    v = face
                elif k in ('color', 'targetColor') and isinstance(v, str) and (_hex(v) or '').upper() in old:
                    v = toks['accent'] if v.startswith('#') else toks['accent'][1:]
                elif k == 'colors' and isinstance(v, list):
                    v = [(toks['accent'] if str(c).startswith('#') else toks['accent'][1:])
                         if isinstance(c, str) and (_hex(c if c.startswith('#') else '#' + c) or '').upper() in old else c for c in v]
                out[k] = walk(v)
            return out
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    def swap(m):
        nonlocal changed
        try:
            spec = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if not isinstance(spec, dict) or not ({'series', 'type', 'categories'} & set(spec)):
            return m.group(0)
        new = walk(spec)
        if new == spec:
            return m.group(0)
        changed += 1
        return m.group(1) + json.dumps(new, ensure_ascii=False) + m.group(3)

    parts, last, inline = [], 0, 0
    pat = '|'.join(sorted(old))
    for m in CHART.finditer(html):  # outside the chart specs: colours the parts wrote with the old accent
        seg = html[last:m.start()]
        seg, a = re.subn(rf'(?<![-\w])(color\s*:\s*)({pat})\b', lambda x: x.group(1) + toks['accent-ink'], seg, flags=re.I)
        seg, b = re.subn(rf'({pat})\b', toks['accent'], seg, flags=re.I)
        parts += [seg, swap(m)]
        inline += a + b
        last = m.end()
    seg = html[last:]
    seg, a = re.subn(rf'(?<![-\w])(color\s*:\s*)({pat})\b', lambda x: x.group(1) + toks['accent-ink'], seg, flags=re.I)
    seg, b = re.subn(rf'({pat})\b', toks['accent'], seg, flags=re.I)
    parts.append(seg)
    return ''.join(parts), changed, inline + a + b


# ---------- tokens ----------

def tokens(named, face=None, title=None):
    """The deck's meaning tokens from what the source named, filled and made readable. (tokens, notes)."""
    notes = []
    surface = named.get('surface') or '#FFFFFF'
    dark = _lum(surface) < 0.18
    ink = named.get('ink') or ('#F3F5F7' if dark else '#1B2430')
    if ratio(ink, surface) < 7:
        fixed = _readable(ink, surface, 7)
        notes.append(f'본문 색 {ink}이 배경 {surface}에서 {_show(ratio(ink, surface))}:1 → {fixed}로 진하게(7:1)')
        ink = fixed
    accent = named.get('accent') or '#1F3A68'
    panel = mix(accent, surface, 0.93)
    accent_ink = _readable(accent, (surface, panel))
    if accent_ink != accent:
        size = '큰 글자에도' if ratio(accent, surface) < 3 else '작은 글자에'
        notes.append(f'강조색 {accent}은 {size} {_show(ratio(accent, surface))}:1 → 강조 글자는 {accent_ink}, 면·막대는 원래 색')
    if ratio('#FFFFFF', accent) >= 4.5 or (_lum(accent) > 0.4 and ratio(accent, ink) >= 4.5):
        bright = accent  # white text on it, or (a yellow, a lime) the brand's own dark ink
        if ratio('#FFFFFF', accent) < 4.5:
            notes.append(f'강조 장표(bright)는 {accent} 바탕에 본문 색 글자로')
    else:
        bright = _readable(accent, '#FFFFFF', 4.5, '#000000')
        notes.append(f'강조 장표 배경(--bright)은 흰 글자가 읽히도록 {bright}')
    muted = named.get('muted') or mix(ink, surface, 0.38)
    if min(ratio(muted, surface), ratio(muted, panel)) < 4.5:
        fixed = _readable(muted, (surface, panel))
        notes.append(f'보조 글자색 {muted}이 {_show(ratio(muted, surface))}:1 → {fixed}')
        muted = fixed
    line = named.get('line') or mix(ink, surface, 0.84)
    out = {'surface': surface, 'ink': ink, 'muted': muted, 'accent': accent, 'accent-ink': accent_ink, 'bright': bright,
           'line': line, 'panel': panel}
    if face:
        out['font'] = f"'{face}', 'Pretendard', sans-serif"
    return out, notes


def variants(t):
    """The inverse, bright and paper slides in the brand's colours (Studio's own use its primitives)."""
    on_inverse = _readable(t['accent'], t['ink'])
    inv_muted = _readable(mix(t['surface'], t['ink'], 0.3), t['ink'])
    bink = '#FFFFFF' if ratio('#FFFFFF', t['bright']) >= 4.5 else t['ink']
    paper = mix(t['surface'], t['ink'], 0.045)
    return {
        'inverse': {'surface': t['ink'], 'ink': t['surface'], 'muted': inv_muted, 'accent-ink': on_inverse,
                    'line': mix(t['ink'], t['surface'], 0.28), 'panel': mix(t['ink'], t['surface'], 0.1)},
        'bright': {'surface': t['bright'], 'ink': bink, 'muted': _readable(mix(bink, t['bright'], 0.12), t['bright']),
                   'accent-ink': bink, 'line': mix(t['bright'], bink, 0.45), 'panel': mix(t['bright'], '#000000', 0.22)},
        'paper': {'surface': paper, 'accent': t['accent'], 'accent-ink': _readable(t['accent-ink'], paper),
                  'muted': _readable(t['muted'], paper), 'panel': mix(t['accent'], paper, 0.9)},
    }


def stylesheet(t, label=''):
    """brand.css: the base tokens on every slide, then the variant slides. `section.slide` outranks the Studio mode
    (.editorial…); `section.slide.inverse` outranks both, so a dark slide stays dark in the brand's own ink."""
    def block(sel, props):
        return sel + '{' + ''.join(f'--{k}:{v};' for k, v in props.items()) + '}\n'
    out = f'/* pptkit html theme{": " + label if label else ""}. Studio layouts and sizes stay; these are the meaning tokens. */\n'
    out += block('section.slide', t)
    if 'font' in t:
        out += 'section.slide{font-family:var(--font)}\n'
    if ratio(t['accent'], t['surface']) < 3:  # too pale even for big type: accent text takes the readable shade
        out += 'section.slide .accent{color:var(--accent-ink)}\n'
    if ratio('#FFFFFF', t['accent']) < 4.5 and t['bright'] != t['accent']:  # white words on an accent panel
        out += 'section.slide .accent-panel{background:var(--bright)}\n'
    for name, props in variants(t).items():
        out += block(f'section.slide.{name},section.slide .{name}', props)
    return out


def theme(source, deck=None, colors=None, font=None, dry_run=False, save=False):
    from .html_accent import find_deck
    src = str(source) if source else ''
    lines_extra = ''
    if colors:
        given = [_hex(c) for c in re.split(r'[,\s]+', colors) if _hex(c)]
        named, face, title, raw = {'accent': given[0]} if given else {}, None, None, {'colours': {f'given{i}': c for i, c in enumerate(given)}}
        if len(given) > 1:
            named['accent2'] = given[1]
        kind = '직접 지정'
    elif re.match(r'https?://', src) or src.lower().endswith(('.html', '.htm')):
        named, face, title, raw = from_page(src)
        kind = '웹 페이지'
    elif src.lower().endswith(('.pptx', '.potx', '.thmx')):
        named, face, title, raw = from_pptx(src)
        kind = 'PowerPoint 테마'
    elif src.lower().endswith('.json'):
        named, face, title, raw = from_tokens(src)
        kind = '디자인 토큰'
    elif src.lower().endswith(('.css', '.scss')):
        named, face, title, raw = from_css(Path(src).read_text(encoding='utf-8'))
        kind = 'CSS'
    elif src.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg')):
        named, face, title, raw = from_image(src)
        kind = '로고·이미지'
        if 'accent' not in named:
            lines_extra = '로고에 채도 있는 색이 없습니다(흑백 로고). 강조색은 --colors로 주거나 덱의 색을 그대로 씁니다.'
    else:
        raise ValueError('원본은 .pptx/.potx, 웹 주소·.html, 토큰 .json, .css, 로고 이미지(.png/.jpg/.svg) 중 하나이거나 '
                         '--colors "#0055A4,#FF6B00"입니다.')
    face = font or face
    toks, notes = tokens(named, face, title)
    lines = [f'디자인 시스템 가져오기 · {kind}: {Path(src).name if src and not src.startswith("http") else src or "--colors"}']
    for role in ('accent', 'ink', 'surface', 'muted', 'line'):
        lines.append(f'  {role:<8} {toks[role if role != "accent" else "accent"]}' + ('  ← 원본' if named.get(role) else '  ← 계산'))
    if named.get('accent2'):
        lines.append(f'  accent2  {named["accent2"]}  ← 원본 (차트 두 번째 색으로: "colors": ["{toks["accent"][1:]}", "{named["accent2"][1:]}"])')
    lines.append(f'  font     {face or "Pretendard (원본에 서체 없음)"}' + (f' · 제목 {title}' if title and title != face else ''))
    lines += [f'  보정: {n}' for n in notes]
    if lines_extra:
        lines.append('  ' + lines_extra)
    if face and face.lower() in LATIN_ONLY:
        lines.append(f'  서체: {face}에는 한글이 없어 한글은 Pretendard로 보입니다(PPT도 같음). 회사 한글 서체가 있으면 --font로 지정하세요.')
    elif face:
        from .html_fonts import find, missing
        if find(face):
            lines.append(f'  서체: {face}는 pptkit html fonts --add {face} --deck 덱 으로 덱에 넣을 수 있습니다(OFL).')
        elif missing([face]):
            lines.append(f'  서체: {face}가 이 PC에 없습니다. 미리보기와 PPT가 다른 글꼴로 보일 수 있으니 회사 글꼴 파일을 설치하세요.')
    css = stylesheet(toks, kind + (f' ({Path(src).name})' if src and not src.startswith('http') else f' ({src})' if src else ''))
    label = kind + (f' ({Path(src).name})' if src and not src.startswith('http') else f' ({src})' if src else '')
    if save and not dry_run:
        from .persona import load_profile, save_profile
        prof = load_profile()
        prof['theme'] = {'source': label, 'tokens': toks, 'font': face}
        prof['brand'] = toks['accent']
        save_profile(prof)
        lines.append(f'  저장: 이 브랜드를 프로필에 저장했습니다. 이제 html init·story로 만드는 새 덱에 자동으로 입힙니다(끄기: --no-brand, 지우기: theme --forget).')
    path = find_deck(deck)
    if dry_run or path is None:
        if not save:
            lines.append('덱에 쓰려면 --deck deck.html' if path is None else '(--dry-run: 쓰지 않음)')
        return '\n'.join(lines + ['', css.strip()] if dry_run or not save else lines)
    if not path.is_file():
        raise FileNotFoundError(path)
    return '\n'.join(lines + apply(path, toks, label, face))


def apply(path, toks, label, face=None):
    """Write <deck>.assets/brand.css from the tokens, link it after system.css and restyle the deck. Report lines."""
    from .html_accent import deck_var
    lines = []
    css = stylesheet(toks, label)
    before = {deck_var(path, f'--{n}')[0] for n in ('accent', 'accent-ink', 'bright')}
    assets = path.with_name(path.stem + '.assets')
    assets.mkdir(exist_ok=True)
    (assets / 'brand.css').write_text(css, encoding='utf-8')
    html = path.read_text(encoding='utf-8')
    link = f'<link rel="stylesheet" href="{assets.name}/brand.css">'
    if link not in html:
        m = re.search(r'<link[^>]*system\.css[^>]*>', html)
        html = html[:m.end()] + link + html[m.end():] if m else html.replace('</head>', link + '</head>', 1)
    html, charts, left = recolour(html, before | STUDIO_ACCENTS, toks, face)
    if ratio('#FFFFFF', toks['accent']) < 4.5 and toks['bright'] != toks['accent']:
        # boxes filled with the accent carry white words in the Studio layouts: they take the readable shade
        html, n = re.subn(r'background(-color)?\s*:\s*var\(--accent\)', 'background:var(--bright)', html)
        if n:
            lines.append(f'  강조색 면 {n}곳은 흰 글자가 읽히도록 --bright({toks["bright"]})로')
    path.write_text(html, encoding='utf-8')
    lines.append(f'→ {assets.name}/brand.css (덱에 연결됨). 부품의 기본 색도 이 강조색을 따릅니다. 회사 마스터는 build --template.')
    if charts:
        lines.append(f'  차트 {charts}개: 계열 강조색·눈금 글자·격자를 새 색으로 바꿈')
    if left:
        lines.append(f'  부품이 이전 강조색으로 직접 적은 곳 {left}곳도 새 강조색으로 바꿈')
    if ratio('#FFFFFF', toks['bright']) < 4.5:
        lines.append(f'  강조색 바탕에 흰 글자는 읽히지 않습니다({_show(ratio("#FFFFFF", toks["accent"]))}:1). 그 위 글자는 본문 색(class="ink")으로.')
    return lines


def saved():
    """(tokens, label, font) of the brand `theme --save` stored, or None."""
    from .persona import load_profile
    t = load_profile().get('theme')
    if isinstance(t, dict) and isinstance(t.get('tokens'), dict) and t['tokens'].get('accent'):
        return t['tokens'], t.get('source') or '저장된 브랜드', t.get('font')
    return None


def forget():
    from .persona import load_profile, save_profile
    prof = load_profile()
    had = prof.pop('theme', None)
    if had and prof.get('brand') == (had.get('tokens') or {}).get('accent'):
        prof.pop('brand', None)
    save_profile(prof)
    return '저장된 브랜드를 지웠습니다. 새 덱은 Studio 색으로 시작합니다.' if had else '저장된 브랜드가 없습니다.'


def apply_saved(path):
    """For html init: the saved brand on a new deck. A line for the report, or '' when nothing is saved."""
    got = saved()
    if not got:
        return ''
    toks, label, face = got
    apply(Path(path), toks, label, face)
    return f'저장된 브랜드 적용: {label} · 강조 {toks["accent"]} (끄기: --no-brand, 지우기: pptkit html theme --forget)'
