"""Text PowerPoint can draw the way the browser did.

The browser falls back glyph by glyph: an emoji, a 한자 or a ✔ that Pretendard lacks is drawn from another font.
PowerPoint is less forgiving, so after a deck is built every run is checked against the font it names:
- characters that font does not have go to a run of their own in a Windows font that has them (emoji: Segoe UI
  Emoji, 한자: Malgun Gothic, other symbols: Segoe UI Symbol) instead of showing as boxes;
- runs with Hangul carry lang="ko-KR" (no English spell-check underlines, Korean font slot) and an East Asian
  typeface;
- an empty East Asian theme font becomes the deck's font, so text typed later in PowerPoint matches.

Coverage of the bundled fonts comes from html_runtime/system/fonts/coverage.json (scripts/build_font_coverage.py);
other fonts are assumed to have what Korean fonts have (the KS X 1001 repertoire, without 한자).
"""
import bisect
import copy
import json
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
COVERAGE = Path(__file__).parent / 'html_runtime' / 'system' / 'fonts' / 'coverage.json'
EMOJI, HANJA, SYMBOL = 'Segoe UI Emoji', 'Malgun Gothic', 'Segoe UI Symbol'
FALLBACKS = {EMOJI, HANJA, SYMBOL}  # Windows system fonts: never reported missing
KOREAN = {'pretendard', 'malgun gothic', '맑은 고딕', 'noto sans kr', 'noto serif kr', 'nanumgothic', 'nanum gothic',
          'nanummyeongjo', 'nanum myeongjo', 'apple sd gothic neo', 'spoqa han sans neo', 'suit', 'gulim', 'dotum',
          'batang', 'gungsuh', '굴림', '돋움', '바탕', '궁서', '나눔고딕', '나눔명조'}
JOINERS = {0x200D, 0xFE0E, 0xFE0F, 0x20E3} | set(range(0x1F3FB, 0x1F400)) | set(range(0xE0020, 0xE0080))
PRESENTATION = {0x231A, 0x231B, 0x23E9, 0x23EA, 0x23EB, 0x23EC, 0x23F0, 0x23F3, 0x25FD, 0x25FE, 0x2614, 0x2615,
                0x2648, 0x267F, 0x2693, 0x26A1, 0x26AA, 0x26AB, 0x26BD, 0x26BE, 0x26C4, 0x26C5, 0x26CE, 0x26D4,
                0x26EA, 0x26F2, 0x26F3, 0x26F5, 0x26FA, 0x26FD, 0x2705, 0x270A, 0x270B, 0x2728, 0x274C, 0x274E,
                0x2753, 0x2754, 0x2755, 0x2757, 0x2795, 0x2796, 0x2797, 0x27B0, 0x27BF, 0x2B1B, 0x2B1C, 0x2B50, 0x2B55}


@lru_cache(maxsize=None)
def _known():
    try:
        return {k.lower(): (sorted(r[0] for r in v), {r[0]: r[1] for r in v})
                for k, v in json.loads(COVERAGE.read_text(encoding='utf-8')).items()}
    except (OSError, ValueError):
        return {}


def korean(font):
    """Whether a typeface is one that has Hangul (the bundled and catalogue fonts, Windows/Mac Korean fonts)."""
    name = str(font or '').strip().lower()
    if name in KOREAN or name in _known():
        return True
    try:
        from .html_fonts import catalog, _key
        return any(_key(name) in (_key(k), _key(f['family']), _key(f['ko'])) for k, f in catalog()['fonts'].items())
    except Exception:
        return False


@lru_cache(maxsize=4096)
def has(font, ch):
    """Does `font` have this character? Exact for bundled fonts, the Korean repertoire for the rest."""
    cp = ord(ch)
    if cp < 0x80 or ch.isspace():
        return True
    known = _known().get(str(font or '').strip().lower())
    if known:
        starts, ends = known
        i = bisect.bisect_right(starts, cp) - 1
        return i >= 0 and cp <= ends[starts[i]]
    if _hanja(cp):
        return False  # many Korean fonts (Pretendard, display fonts) carry no 한자
    try:
        ch.encode('cp949')
        return cp not in PRESENTATION and cp < 0x1F000
    except UnicodeEncodeError:
        return False


def _hanja(cp):
    return 0x3400 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF or 0x20000 <= cp <= 0x3FFFF


def fallback(ch):
    """The Windows font that has a character the run's font lacks."""
    cp = ord(ch)
    if cp >= 0x1F000 or cp in PRESENTATION:
        return EMOJI
    if _hanja(cp):
        return HANJA
    return SYMBOL


def split(text, font):
    """[(piece, None or fallback typeface)]: the text cut where characters need another font. Spaces, joiners and
    combining marks stay with the piece before them, so an emoji sequence or a 한자 word is one run."""
    out = []
    for ch in text:
        cp = ord(ch)
        if out and (cp in JOINERS or unicodedata.category(ch) in ('Mn', 'Me') or ch.isspace()
                    or (out[-1][1] == EMOJI and 0x1F1E6 <= cp <= 0x1F1FF)):
            out[-1][0] += ch
            continue
        face = None if has(font, ch) else fallback(ch)
        if out and out[-1][1] == face:
            out[-1][0] += ch
        else:
            out.append([ch, face])
    return [(t, f) for t, f in out]


def hangul(text):
    return any(0xAC00 <= ord(c) <= 0xD7A3 or 0x1100 <= ord(c) <= 0x11FF or 0x3130 <= ord(c) <= 0x318F for c in text)


def _face(rpr, theme):
    """The typeface a run asks for: its East Asian, else Latin font, else the theme's."""
    if rpr is not None:
        for tag in ('ea', 'latin'):
            el = rpr.find(A + tag)
            if el is not None and el.get('typeface') and not el.get('typeface').startswith('+'):
                return el.get('typeface')
    return theme


ORDER = ['ln', 'noFill', 'solidFill', 'gradFill', 'blipFill', 'pattFill', 'grpFill', 'effectLst', 'effectDag',
         'highlight', 'uLnTx', 'uLn', 'uFillTx', 'uFill', 'latin', 'ea', 'cs', 'sym', 'hlinkClick', 'hlinkMouseOver',
         'rtl', 'extLst']  # the schema's order of children inside a:rPr


def _set_face(rpr, face):
    for tag in ('latin', 'ea', 'cs'):
        el = rpr.find(A + tag)
        if el is None:
            el = rpr.makeelement(A + tag, {})
            later = [rpr.find(A + t) for t in ORDER[ORDER.index(tag) + 1:]]
            anchor = next((x for x in later if x is not None), None)
            anchor.addprevious(el) if anchor is not None else rpr.append(el)
        el.set('typeface', face)


def fix_runs(root, theme='Pretendard', used=None):
    """Split and mark every a:r under an XML element (a slide, a notes page). `used` collects fallback typeface ->
    characters for the build report. Returns the number of runs that got another font."""
    moved = 0
    for r in list(root.iter(A + 'r')):
        t = r.find(A + 't')
        if t is None or not t.text:
            continue
        rpr = r.find(A + 'rPr')
        if rpr is None:
            rpr = r.makeelement(A + 'rPr', {})
            r.insert(0, rpr)
        if hangul(t.text) and not rpr.get('lang'):
            rpr.set('lang', 'ko-KR')
            rpr.set('altLang', 'en-US')
        pieces = split(t.text, _face(rpr, theme))
        if len(pieces) == 1 and pieces[0][1] is None:
            continue
        for piece, face in pieces:
            new = copy.deepcopy(r)
            new.find(A + 't').text = piece
            nrpr = new.find(A + 'rPr')
            if face:
                _set_face(nrpr, face)
                if face == HANJA:  # Korean 한자 forms, not Japanese or Chinese ones
                    nrpr.set('lang', 'ko-KR')
                    nrpr.set('altLang', 'en-US')
                elif not hangul(piece):
                    nrpr.attrib.pop('lang', None)
                    nrpr.attrib.pop('altLang', None)
                moved += 1
                if used is not None:
                    used.setdefault(face, []).extend(c for c in piece if not c.isspace())
            r.addprevious(new)
        r.getparent().remove(r)
    return moved


def fix(prs):
    """The whole deck: slides, notes, the theme's East Asian font. Returns {fallback typeface: characters}."""
    used = {}
    faces = Counter()
    for slide in prs.slides:
        for el in slide._element.iter(A + 'ea'):
            if el.get('typeface') and not el.get('typeface').startswith('+'):
                faces[el.get('typeface')] += 1
    main = next((f for f, _ in faces.most_common() if f not in FALLBACKS), 'Pretendard')
    for slide in prs.slides:
        fix_runs(slide._element, main, used)
        if slide.has_notes_slide:
            fix_runs(slide.notes_slide._element, main, used)
    theme_ea(prs, main)
    return {face: ''.join(dict.fromkeys(chars)) for face, chars in used.items()}


def theme_ea(prs, face):
    """Fill an empty East Asian theme font (python-pptx's default theme has none) so new text is Korean-ready."""
    if not korean(face):
        return
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    for master in prs.slide_masters:
        theme = master.part.part_related_by(RT.THEME)
        from lxml import etree
        root = etree.fromstring(theme.blob)
        changed = False
        for kind in ('majorFont', 'minorFont'):
            ea = root.find(f'.//{A}fontScheme/{A}{kind}/{A}ea')
            if ea is not None and not ea.get('typeface'):
                ea.set('typeface', face)
                changed = True
        if changed:
            theme._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
