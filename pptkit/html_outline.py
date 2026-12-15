"""`pptkit html outline deck.html`: what is in a deck, without reading the deck.

Decks pptkit writes keep several slides on one line, and inline SVG (decorations, sketches, logos, QR codes) is most of
the file. Reading the HTML to change one sentence costs the whole file. This prints a line per slide (title, parts,
bound data, motion, notes, size), one slide with the bulky parts left out (--slide), every slide's words (--text), or
where a phrase is (--find).
"""
import html as _html
import re
from collections import Counter
from pathlib import Path

SECTION = re.compile(r'<section\b[^>]*\bclass=["\'][^"\']*\bslide\b[^"\']*["\'][^>]*>.*?</section>', re.S)
SVG = re.compile(r'(<svg\b[^>]*>)(.*?)(</svg>)', re.S)
DATA_URI = re.compile(r'data:([\w/+.-]+);base64,[A-Za-z0-9+/=]{200,}')
NAMES = {'text': '글', 'shape': '도형', 'image': '그림', 'chart': '차트', 'table': '표', 'icon': '아이콘', 'vector': '벡터',
         'brand': '로고', 'qr': 'QR', 'video': '영상', 'line': '선', 'connector': '연결선', 'group': '묶음'}
MOTION = re.compile(r'\bdata-(anim|emph|path|exit|timer)\b')


def sections(page):
    """[(start, end, html)] of every slide in page order."""
    return [(m.start(), m.end(), m.group()) for m in SECTION.finditer(page)]


def _kb(n):
    return f'{n / 1024:.1f}KB'


def _text(fragment):
    fragment = re.sub(r'<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>', ' ', fragment, flags=re.S)
    fragment = re.sub(r'<br\s*/?>', ' ', fragment)
    return ' '.join(_html.unescape(re.sub(r'<[^>]+>', ' ', fragment)).split())


def _parts(sec):
    """The slide's visible words (per data-pptx text and table cell) and its notes."""
    body = re.sub(r'<aside data-notes>.*?</aside>', ' ', sec, flags=re.S)
    words = [_text(m.group(2)) for m in re.finditer(r'<(\w+)\b[^>]*data-pptx="text"[^>]*>(.*?)</\1>', body, re.S)]
    words += [_text(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', body, re.S)]
    notes = ' '.join(_text(n) for n in re.findall(r'<aside data-notes>(.*?)</aside>', sec, re.S))
    return [w for w in words if w], notes


def _title(sec, words):
    m = re.search(r'data-title="([^"]*)"', sec)
    if m:
        return _html.unescape(m.group(1))
    m = re.search(r'<(h1|h2)\b[^>]*>(.*?)</\1>', sec, re.S)
    if m:
        return _text(m.group(2))
    return words[0] if words else ''


def info(path):
    page = Path(path).read_text(encoding='utf-8')
    out = []
    for n, (start, end, sec) in enumerate(sections(page), 1):
        words, notes = _parts(sec)
        open_tag = sec[:sec.index('>') + 1]
        kinds = Counter(re.findall(r'data-pptx="([a-z-]+)"', sec))
        svg = sum(len(m.group(2).encode('utf-8')) for m in SVG.finditer(sec))
        out.append({'n': n, 'line': page.count('\n', 0, start) + 1, 'title': _title(sec, words), 'words': words, 'notes': notes,
                    'kinds': kinds, 'bytes': len(sec.encode('utf-8')), 'svg': svg,
                    'pivots': len(re.findall(r'\bdata-pivot="', sec)), 'motion': len(MOTION.findall(sec)),
                    'transition': re.search(r'data-transition="([^"]*)"', open_tag).group(1) if 'data-transition=' in open_tag else '',
                    'id': (re.search(r'\bid="([^"]*)"', open_tag) or [None, ''])[1],
                    'section': _html.unescape((re.search(r'data-section="([^"]*)"', open_tag) or [None, ''])[1]),
                    'no_alt': len(re.findall(r'<img\b(?![^>]*\balt=)[^>]*>', sec))})
    return page, out


def _clip(t, n=34):
    return t if len(t) <= n else t[:n - 1] + '…'


def summary(path):
    page, slides = info(path)
    if not slides:
        return f'{Path(path).name}: <section class="slide">가 없습니다.'
    total = len(page.encode('utf-8'))
    svg = sum(s['svg'] for s in slides)
    head = len(page[:SECTION.search(page).start()].encode('utf-8'))
    lines = [f'{Path(path).name} · {len(slides)}장 · {_kb(total)}' + (f' (그중 SVG 경로 {_kb(svg)})' if svg > 2048 else '')
             + f' · 머리(CSS) {_kb(head)}']
    section = None
    for s in slides:
        if s['section'] and s['section'] != section:
            section = s['section']
            lines.append(f'  [구역] {section}')
        parts = [f'{NAMES.get(k, k)} {v}' for k, v in sorted(s['kinds'].items(), key=lambda kv: -kv[1])]
        if s['pivots']:
            parts.append(f'자료 바인딩 {s["pivots"]}')
        if s['motion'] or s['transition']:
            parts.append('모션 ' + str(s['motion']) + (f'+전환 {s["transition"]}' if s['transition'] else ''))
        parts.append(f'노트 {len(s["notes"])}자' if s['notes'] else '노트 없음')
        if s['no_alt']:
            parts.append(f'alt 없는 그림 {s["no_alt"]}')
        size = _kb(s['bytes']) + (f'(SVG {_kb(s["svg"])})' if s['svg'] > 1024 else '')
        anchor = f' #{s["id"]}' if s['id'] else ''
        lines.append(f'S{s["n"]:<2} L{s["line"]:<4} "{_clip(s["title"])}"{anchor} · ' + ' · '.join(parts) + f' · {size}')
    lines.append('한 장만: --slide 3 (SVG 경로·data: 그림 생략) · 글만: --text · 문구 위치: --find "문구" · 장 순서: pptkit html slides')
    return '\n'.join(lines)


def _lean(sec):
    """The slide's HTML with the bulky parts left out and each element on its own line, for reading."""
    sec = SVG.sub(lambda m: f'{m.group(1)}<!-- SVG {_kb(len(m.group(2).encode("utf-8")))} 생략 -->{m.group(3)}'
                  if len(m.group(2)) > 300 else m.group(), sec)
    sec = DATA_URI.sub(lambda m: f'data:{m.group(1)};base64,…({_kb(len(m.group()))} 생략)', sec)
    return re.sub(r'(?<!^)(<(?:p|h1|h2|h3|div|i|img|table|aside|script|span|video|a)\b[^>]*data-pptx=|<aside data-notes>|'
                  r'<script\b|<table\b)', r'\n\1', sec)


def _pick(spec, count):
    picked = []
    for part in str(spec).split(','):
        part = part.strip()
        if not part:
            continue
        a, dash, b = part.partition('-')
        lo = int(a) if a else 1
        hi = (int(b) if b else count) if dash else lo
        picked += list(range(lo, hi + 1))
    bad = [k for k in picked if not 1 <= k <= count]
    if bad:
        raise ValueError(f'없는 장: {bad} (1~{count}장)')
    return picked


def show(path, spec):
    page, slides = info(path)
    secs = sections(page)
    out = []
    for k in _pick(spec, len(secs)):
        s = slides[k - 1]
        out.append(f'===== S{k} · L{s["line"]} · "{_clip(s["title"], 50)}" =====')
        out.append(_lean(secs[k - 1][2]))
    out.append('줄바꿈은 읽기 쉽게 넣은 것입니다. 고칠 때는 한 요소 안의 글·속성만 그대로 찾아 바꾸고, 생략한 SVG는 건드리지 마세요.')
    return '\n'.join(out)


def text(path):
    _, slides = info(path)
    out = []
    for s in slides:
        out.append(f'S{s["n"]} ' + ' / '.join(s['words']))
        if s['notes']:
            out.append(f'   노트: {s["notes"]}')
    return '\n'.join(out)


def find(path, phrase):
    _, slides = info(path)
    key = ' '.join(phrase.split())
    hits = []
    for s in slides:
        for where, txt in (('장', ' '.join(s['words'])), ('노트', s['notes'])):
            for m in re.finditer(re.escape(key), txt):
                hits.append(f'S{s["n"]} {where} (L{s["line"]}): …{txt[max(0, m.start() - 20):m.end() + 20]}…')
    return '\n'.join(hits) if hits else f'"{phrase}"이(가) 장표와 노트에 없습니다.'


def report(path, slide=None, show_text=False, phrase=None):
    if phrase:
        return find(path, phrase)
    if slide:
        return show(path, slide)
    if show_text:
        return text(path)
    return summary(path)
