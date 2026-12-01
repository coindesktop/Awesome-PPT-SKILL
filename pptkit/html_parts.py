"""Device frames for product and service decks: `pptkit html device phone|laptop|browser`.

Each frame is printed as plain contract HTML (shapes, a rounded screenshot, a text box), so it previews in the
browser and becomes editable PowerPoint shapes with the screenshot as a picture - no image of a device.
"""
import re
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


# ---------- colour emoji (Fluent Emoji Flat, MIT; Korean words from Unicode CLDR) ----------

_EMOJI = None


def emoji_set():
    global _EMOJI
    if _EMOJI is None:
        import gzip
        import json
        _EMOJI = json.loads(gzip.decompress((Path(__file__).parent / 'emoji' / 'fluent-flat.json.gz').read_bytes()))
    return _EMOJI


EMOJI_KO = {  # the emoji a business or school slide usually means by these words, ahead of every CLDR match
    '축하': 'party-popper confetti-ball wrapped-gift', '감사': 'folded-hands bouquet', '돈': 'money-bag dollar-banknote coin',
    '매출': 'money-bag chart-increasing', '수익': 'money-bag chart-increasing', '비용': 'money-with-wings receipt',
    '투자': 'money-bag chart-increasing', '성장': 'chart-increasing seedling rocket', '증가': 'chart-increasing',
    '감소': 'chart-decreasing', '하락': 'chart-decreasing', '목표': 'bullseye flag-in-hole', '1등': '1st-place-medal trophy',
    '우승': 'trophy 1st-place-medal', '성과': 'trophy sports-medal', '아이디어': 'light-bulb',
    '회의': 'busts-in-silhouette handshake spiral-calendar', '일정': 'spiral-calendar calendar tear-off-calendar',
    '시간': 'alarm-clock hourglass-done', '마감': 'alarm-clock hourglass-not-done', '경고': 'warning',
    '위험': 'warning police-car', '문제': 'red-exclamation-mark warning', '질문': 'red-question-mark',
    '확인': 'check-mark-button', '완료': 'check-mark-button', '정답': 'check-mark-button', '오답': 'cross-mark',
    '금지': 'prohibited cross-mark', '보안': 'locked shield', '열쇠': 'key', '문서': 'page-facing-up memo',
    '보고서': 'bar-chart clipboard', '메일': 'e-mail envelope', '전화': 'telephone-receiver mobile-phone',
    '고객': 'bust-in-silhouette busts-in-silhouette', '팀': 'busts-in-silhouette handshake', '협업': 'handshake',
    '학습': 'books open-book graduation-cap', '교육': 'graduation-cap school books',
    '연구': 'microscope magnifying-glass-tilted-left', '검색': 'magnifying-glass-tilted-left',
    '데이터': 'bar-chart chart-increasing', '출시': 'rocket', '시작': 'rocket chequered-flag', '건강': 'stethoscope red-heart',
    '병원': 'hospital', '환경': 'seedling recycling-symbol globe-showing-asia-australia', '에너지': 'high-voltage battery',
    '여행': 'airplane', '배송': 'delivery-truck package', '쇼핑': 'shopping-cart', '음식': 'bento-box', '커피': 'hot-beverage',
    '집': 'house', '회사': 'office-building', '공장': 'factory', '학교': 'school', '세계': 'globe-showing-asia-australia',
    '좋아요': 'thumbs-up', '최고': 'hundred-points thumbs-up', '사랑': 'red-heart', '웃음': 'grinning-face-with-big-eyes',
    '걱정': 'worried-face', '생각': 'thinking-face', '놀람': 'astonished-face', '환영': 'waving-hand clapping-hands',
    '박수': 'clapping-hands', '선물': 'wrapped-gift', '생일': 'birthday-cake', '공지': 'megaphone loudspeaker', '알림': 'bell',
    '설정': 'gear', '도구': 'hammer-and-wrench', '자동화': 'robot gear', 'ai': 'robot sparkles', '인공지능': 'robot',
    '반짝': 'sparkles', '별': 'star glowing-star', '인기': 'fire', '불': 'fire', '계약': 'handshake memo', '법': 'balance-scale',
    '정부': 'classical-building', '공공': 'classical-building', '농업': 'sheaf-of-rice tractor', '날씨': 'sun-behind-cloud',
    '휴가': 'beach-with-umbrella', '행사': 'party-popper calendar', '안전': 'safety-vest shield',
}


def emoji_search(query, n=12):
    """Emoji names for a Korean or English word ('축하', '돈', 'rocket') or the emoji itself ('🎉')."""
    items = emoji_set()['emoji']
    q = str(query).strip()
    scored = {name: 200 - k for k, name in enumerate(EMOJI_KO.get(q.lower(), '').split()) if name in items}
    for name, e in items.items():
        words = e['words'].split()
        s = (100 if q in (name, e['char'], e['char'].replace('️', '')) else 90 if q == e['ko'] else
             70 if q in words else 50 if q in name.split('-') else 40 if q and q in e['ko'] else
             30 if any(q in w for w in words) else 20 if len(q) > 2 and q in name else 0)
        if s and name not in scored:
            scored[name] = s
    return sorted(scored, key=lambda k: (-scored[k], len(k)))[:n]


def _render_emoji(jobs, px):
    """[(name, target png)] rendered in one browser session, transparent background."""
    from playwright.sync_api import sync_playwright
    e = emoji_set()
    size = e['size']
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width': px, 'height': px})
        for name, target in jobs:
            page.set_content(f'<body style="margin:0;background:transparent"><svg xmlns="http://www.w3.org/2000/svg" '
                             f'viewBox="0 0 {size} {size}" width="{px}" height="{px}">{e["emoji"][name]["svg"]}</svg></body>')
            page.screenshot(path=str(target), omit_background=True)
        browser.close()


_EMOJI3D = None


def emoji3d_set():
    global _EMOJI3D
    if _EMOJI3D is None:
        import gzip
        import json
        _EMOJI3D = json.loads(gzip.decompress((Path(__file__).parent / 'emoji' / 'fluent-3d.json.gz').read_bytes()))
    return _EMOJI3D


def _fetch_emoji3d(jobs):
    """Download the 3D pictures (256 px PNG, Microsoft Fluent Emoji, MIT) from the pinned commit; GitHub first,
    then the jsDelivr mirror."""
    from urllib.parse import quote
    from urllib.request import Request, urlopen
    data = emoji3d_set()
    for name, target in jobs:
        path = quote(data['paths'][name])
        last = None
        for url in (f"https://raw.githubusercontent.com/microsoft/fluentui-emoji/{data['commit']}/{path}",
                    f"https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@{data['commit']}/{path}"):
            try:
                with urlopen(Request(url, headers={'User-Agent': 'pptkit'}), timeout=20) as r:
                    body = r.read()
                if body[:8] == b'\x89PNG\r\n\x1a\n':
                    target.write_bytes(body)
                    break
                last = 'PNG가 아닌 응답'
            except OSError as exc:
                last = exc
        else:
            raise RuntimeError(f'3D 이모지 {name}을 내려받지 못했습니다({last}). 인터넷 연결을 확인하거나 --style flat을 쓰세요.')


def emoji(words, deck=None, left=0, top=0, size=64, gap=16, across=False, style='flat'):
    """Without a deck: the candidates for each word. With --deck: the best match of each word as a PNG next to the
    deck and img tags (alt = the Korean name). flat: rendered from the bundled SVG at 3x the display size;
    3d: Fluent Emoji 3D, downloaded once per emoji (256 px)."""
    if style not in ('flat', '3d'):
        raise ValueError('이모지 스타일은 flat 또는 3d입니다.')
    items = emoji_set()['emoji']
    if deck is None:
        lines = []
        for w in words:
            found = emoji_search(w)
            lines.append(f'{w}: ' + (' · '.join(f"{n} {items[n]['char']} {items[n]['ko']}" for n in found) or '없음'))
        return '\n'.join(lines)
    deck = Path(deck)
    assets = deck.with_name(deck.stem + '.assets')
    folder = (assets if assets.is_dir() else deck.parent) / 'emoji'
    folder.mkdir(parents=True, exist_ok=True)
    out, missing, picks = [], [], []
    for w in words:
        found = emoji_search(w, 1)
        (picks.append((w, found[0])) if found else missing.append(w))
    file = (lambda name: folder / f'{name}-3d.png') if style == '3d' else (lambda name: folder / f'{name}.png')
    jobs = [(name, file(name)) for _, name in picks if not file(name).exists()]
    if jobs:
        (_fetch_emoji3d if style == '3d' else lambda j: _render_emoji(j, int(size * 3)))(list(dict(jobs).items()))
    for i, (w, name) in enumerate(picks):
        target = file(name)
        rel = target.relative_to(deck.parent).as_posix()
        x, y = (left + i * (size + gap), top) if across else (left, top + i * (size + gap))
        alt = items[name]['ko'] or name
        out.append(f'<img data-pptx="image" src="{escape(rel)}" alt="{escape(alt)}" style="position:absolute;left:{x:.0f}px;'
                   f'top:{y:.0f}px;width:{size:.0f}px;height:{size:.0f}px;object-fit:contain">')
    if missing:
        out.append(f'<!-- 이모지를 찾지 못함: {", ".join(missing)} (pptkit html emoji 단어 로 후보 확인) -->')
    return '\n'.join(out)


# ---------- people (Open Peeps by Pablo Stanley, CC0) ----------

_PEEPS = None
HEADS = ['bangs', 'bangs2', 'bun', 'bun2', 'long', 'longBangs', 'medium1', 'medium2', 'medium3', 'mediumBangs',
         'mediumBangs2', 'mediumBangs3', 'mediumStraight', 'short1', 'short2', 'short3', 'short4', 'short5', 'pomp',
         'flatTop', 'noHair1', 'grayShort', 'grayMedium', 'grayBun']  # office-everyday hairstyles for the default pick
FACES = {'웃음': 'smile', '활짝': 'smileBig', '차분': 'calm', '설명': 'explaining', '고민': 'concerned', '걱정': 'concerned',
         '피곤': 'tired', '진지': 'serious', '놀람': 'awe', '단호': 'driven', '만족': 'cute', '당황': 'hectic', '의심': 'suspicious'}
SKINS = ['FFDBB4', 'EDB98A', 'D08B5B', 'AE5D29', '694D3D']
HAIRS = ['1E1E1E', '2C1B18', '4A312C', '724133', 'A55728', 'B58143', 'D6B370', 'E8E1E1']
CLOTHES = ['1F3A68', '164F46', 'E64D2D', '5B4B8A', '2F6F9F', '8A5A00', '3C4F5C', 'C0485F']


def peeps():
    global _PEEPS
    if _PEEPS is None:
        import gzip
        import json
        _PEEPS = json.loads(gzip.decompress((Path(__file__).parent / 'people' / 'open-peeps.json.gz').read_bytes()))
    return _PEEPS


def person_svg(name, face='smile', head=None, skin=None, hair=None, clothing=None, glasses=None, beard=None):
    """An Open Peeps bust for `name`: the same name always draws the same person; any part can be fixed."""
    import hashlib
    p = peeps()
    h = hashlib.sha256(str(name).encode('utf-8')).digest()
    pick = lambda options, k: options[h[k] % len(options)]
    head = head or pick(HEADS, 0)
    face = FACES.get(face, face)
    skin = (SKINS[int(skin) - 1] if str(skin).isdigit() and 1 <= int(skin) <= 5 else str(skin).lstrip('#')) if skin else pick(SKINS[:2], 1)
    hair = str(hair).lstrip('#') if hair else ('9AA0A6' if head.startswith('gray') else pick(HAIRS[:3], 2))
    clothing = str(clothing).lstrip('#') if clothing else pick(CLOTHES, 3)
    if glasses is None:
        glasses = pick(['glasses', 'glasses2', 'glasses3', 'glasses4', 'glasses5'], 4) if h[5] % 10 < 3 else ''
    if beard is None:
        beard = pick(['moustache1', 'moustache2', 'goatee1', 'chin'], 6) if h[7] % 10 == 0 else ''
    for group, part in (('head', head), ('face', face), ('facialHair', beard), ('accessories', glasses)):
        if part and part not in p['parts'][group]:
            raise ValueError(f"{group} '{part}'이 없습니다. 있는 것: {', '.join(p['parts'][group])}")
    body = p['template']
    body = body.replace('{{head}}', p['parts']['head'][head]).replace('{{face}}', p['parts']['face'][face])
    body = body.replace('{{facialHair}}', p['parts']['facialHair'].get(beard, '') if beard else '')
    body = body.replace('{{accessories}}', p['parts']['accessories'].get(glasses, '') if glasses else '').replace('{{mask}}', '')
    for placeholder, colour in (('010203', skin), ('040506', clothing), ('070809', hair)):
        body = body.replace(f'#{placeholder}', f'#{colour}')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{p["viewBox"]}" fill="none">{body}</svg>'


STYLES = {'peeps': 'peeps', 'open-peeps': 'peeps', '피프스': 'peeps', 'notionists': 'notionists', 'notion': 'notionists',
          '노션': 'notionists', 'lorelei': 'lorelei', '로렐라이': 'lorelei'}
QUIET = {'notionists': {'bodyIcon': 0, 'gesture': 0}}  # no shirt symbols or waving hands on a business slide
CALM = {  # mouths that suit a work slide (no tongues, grimaces, pouts or sad faces); --face any lifts it
    'notionists': {'lips': ['variant03', 'variant04', 'variant13', 'variant14', 'variant17', 'variant18', 'variant19',
                            'variant20', 'variant21', 'variant22', 'variant23', 'variant25']},
    'lorelei': {'mouth': ['happy01', 'happy02', 'happy03', 'happy04', 'happy05', 'happy06', 'happy10', 'happy13', 'happy14']},
}
_AVATARS = {}


def avatar_style(style):
    if style not in _AVATARS:
        import gzip
        import json
        _AVATARS[style] = json.loads(gzip.decompress((Path(__file__).parent / 'people' / f'{style}.json.gz').read_bytes()))
    return _AVATARS[style]


def avatar_svg(style, name, glasses=None, beard=None, hair=None, face='calm'):
    """A line-art avatar (notionists, lorelei) for `name`: parts picked by a hash of the name, so the same name is the
    same face; glasses/beard: a part name or '' for none; hair: #hex (lorelei); face 'any' allows every mouth."""
    import hashlib
    import random
    st = avatar_style(style)
    rng = random.Random(hashlib.sha256(f'{style}:{name}'.encode('utf-8')).hexdigest())
    chosen = {}
    for group, values in st['defaults'].items():
        if face != 'any':
            values = CALM.get(style, {}).get(group, values)
        chance = QUIET.get(style, {}).get(group, st['probability'].get(group))
        roll, pick = rng.random() * 100, rng.choice(values)  # always draw both, so fixing one part keeps the rest
        chosen[group] = pick if chance is None or roll < chance else ''
    for group, part in (('glasses', glasses), ('beard', beard)):
        if part is not None:
            if part and part not in st['parts'].get(group, {}):
                raise ValueError(f"{group} '{part}'이 없습니다. 있는 것: {', '.join(st['parts'].get(group, {}))}")
            chosen[group] = part
    def fill(svg):
        return re.sub(r'\{\{(\w+)\}\}', lambda m: fill(st['parts'][m[1]].get(chosen.get(m[1]) or '', '')), svg)
    body = fill(st['template'])
    for key, c in st['colors'].items():
        colour = str(hair).lstrip('#') if key == 'hair' and hair else c['default'][0]
        body = body.replace(c['placeholder'], f'#{colour}')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{st["viewBox"]}" fill="none">{body}</svg>'


def _render_svgs(jobs, px):
    """[(svg markup, target png)] in one browser session, transparent background."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width': px, 'height': px})
        for svg, target in jobs:
            page.set_content('<body style="margin:0;background:transparent">'
                             + svg.replace('<svg ', f'<svg width="{px}" height="{px}" ', 1) + '</body>')
            page.screenshot(path=str(target), omit_background=True)
        browser.close()


def people(names, deck, left=0, top=0, size=160, gap=24, across=False, circle=False, face='smile', style='peeps', **fixed):
    """Render one person per name next to the deck and print img tags (on a tinted circle with --circle). style: peeps
    (Open Peeps, colour bust), notionists or lorelei (black line art, Notion-like)."""
    import hashlib
    style = STYLES.get(str(style).lower())
    if style is None:
        raise ValueError('스타일은 peeps, notionists(노션), lorelei 중 하나입니다.')
    if style != 'peeps':
        unknown = set(fixed) - {'glasses', 'beard', 'hair'}
        if unknown:
            raise ValueError(f"{', '.join(sorted(unknown))}은 peeps 스타일에서만 씁니다.")
    deck = Path(deck)
    assets = deck.with_name(deck.stem + '.assets')
    folder = (assets if assets.is_dir() else deck.parent) / 'people'
    folder.mkdir(parents=True, exist_ok=True)
    jobs, out = [], []
    for i, name in enumerate(names):
        svg = (person_svg(name, face, **fixed) if style == 'peeps'
               else avatar_svg(style, name, face='any' if face == 'any' else 'calm', **fixed))
        target = folder / f"{hashlib.sha1(svg.encode('utf-8')).hexdigest()[:12]}.png"
        if not target.exists():
            jobs.append((svg, target))
        x, y = (left + i * (size + gap), top) if across else (left, top + i * (size + gap))
        rel = target.relative_to(deck.parent).as_posix()
        if circle:
            out.append(f'<div data-pptx="shape" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{size:.0f}px;'
                       f'height:{size:.0f}px;background:#E9EEF4;border-radius:50%"></div>')
        crop = 'border-radius:50%' if circle else 'border-radius:0'
        out.append(f'<img data-pptx="image" src="{escape(rel)}" alt="{escape(str(name))} 일러스트" style="position:absolute;'
                   f'left:{x:.0f}px;top:{y:.0f}px;width:{size:.0f}px;height:{size:.0f}px;object-fit:contain;{crop}">')
    if jobs:
        _render_svgs(jobs, int(size * 3))
    return '\n'.join(out)


# ---------- brand logos (Simple Icons; trademarks of their owners) ----------

_BRANDS = None


def brand_set():
    global _BRANDS
    if _BRANDS is None:
        import gzip
        import json
        _BRANDS = json.loads(gzip.decompress((Path(__file__).parent / 'brands' / 'simple-icons.json.gz').read_bytes()))['brands']
    return _BRANDS


def brand_find(query, n=8):
    """Brand slugs for a name as people write it (카카오톡, Notion, google cloud, kakaotalk)."""
    q = str(query).strip()
    key = lambda s: re.sub(r'[^0-9a-z가-힣]', '', s.lower())
    k = key(q)
    scored = {}
    for slug, b in brand_set().items():
        names = [slug, b['title']] + b['aliases']
        keys = [key(x) for x in names]
        s = 100 if k in keys else 60 if any(x.startswith(k) for x in keys) else 30 if len(k) > 2 and any(k in x for x in keys) else 0
        if s:
            scored[slug] = s
    return sorted(scored, key=lambda s: (-scored[s], len(s)))[:n]


def brand_svg(slug, color=None):
    b = brand_set()[slug]
    return (f'<svg viewBox="0 0 24 24" width="100%" height="100%" style="display:block"><path fill="#{(color or b["hex"]).lstrip("#")}" '
            f'd="{b["d"]}"/></svg>')


def brands(names, left=0, top=0, size=48, gap=24, across=True, mono=None):
    """img-free logo snippets: <i data-pptx="brand"> with the SVG inside, so the deck previews with no script."""
    out, missing, notes = [], [], []
    for i, name in enumerate(names):
        found = brand_find(name, 1)
        if not found:
            missing.append(name)
            continue
        slug = found[0]
        b = brand_set()[slug]
        colour = (mono or b['hex']).lstrip('#')
        x, y = (left + i * (size + gap), top) if across else (left, top + i * (size + gap))
        out.append(f'<i data-pptx="brand" data-brand="{slug}" data-color="#{colour}" title="{escape(b["title"])}" '
                   f'style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{size:.0f}px;height:{size:.0f}px;display:block">'
                   f'{brand_svg(slug, colour)}</i>')
        if b['license'] not in ('', 'CC0-1.0'):
            notes.append(f"{b['title']}: {b['license']}")
    out.append('<!-- 로고는 각 회사의 상표입니다. 연동·도입 사실 표시처럼 사실을 밝히는 데만 쓰고 브랜드 가이드를 따르세요. -->')
    if notes:
        out.append(f'<!-- 그림 라이선스 확인: {"; ".join(notes)} -->')
    if missing:
        out.append(f'<!-- 로고를 찾지 못함: {", ".join(missing)} (Simple Icons에 없거나 회사 요청으로 빠진 로고) -->')
    return '\n'.join(out)


def qr_path(text, error='m'):
    """A QR code (never Micro QR: phone cameras skip those) as one SVG path of filled rectangles, runs of dark
    modules merged along rows and then down columns. Returns (path, modules per side, matrix)."""
    try:
        import segno
    except ImportError as exc:
        raise RuntimeError('QR 코드에는 segno가 필요합니다: pip install segno') from exc
    rows = [[bool(v) for v in r] for r in segno.make_qr(str(text), error=error).matrix_iter(scale=1, border=0)]
    n = len(rows)
    rects, open_runs = [], {}
    for y, row in enumerate(rows + [[False] * n]):
        runs, x = set(), 0
        while x < n:
            if row[x]:
                x0 = x
                while x < n and row[x]:
                    x += 1
                runs.add((x0, x))
            else:
                x += 1
        for key in [k for k in open_runs if k not in runs]:
            rects.append((key[0], open_runs.pop(key), key[1], y))
        for key in runs:
            open_runs.setdefault(key, y)
    d = ''.join(f'M{a} {b}L{c} {b}L{c} {e}L{a} {e}Z' for a, b, c, e in sorted(rects))
    return d, n, rows


def qr_svg(text, error='m'):
    d, n, _ = qr_path(text, error)
    return (f'<svg viewBox="0 0 {n} {n}" width="100%" height="100%" style="display:block" shape-rendering="crispEdges">'
            f'<path fill="currentColor" d="{d}"/></svg>')


def qr(text, left=0, top=0, size=140, color='#1B2430', label=None, error='m', plate=True):
    """A scannable QR code as one vector shape (`<i data-pptx="qr">`). `size` is the whole footprint: with the
    white plate the code sits inside a two-module quiet zone, so it scans on a coloured or dark slide too."""
    d, n, _ = qr_path(text, error)
    module = size / (n + 4) if plate else size / n
    inner, pad = n * module, (2 * module if plate else 0)
    caption = 30 if label else 0
    out = [f'<!-- QR {n}x{n} modules, error {error.upper()}: {escape(str(text))} -->']
    if plate:  # the caption sits on the plate too, so it reads on any background
        out.append(f'<div data-pptx="shape" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;width:{size:.0f}px;'
                   f'height:{size + caption:.0f}px;background:#FFFFFF;border-radius:{max(module, 4):.0f}px"></div>')
    out.append(f'<i data-pptx="qr" data-qr="{escape(str(text), quote=True)}" data-error="{error}" '
               f'aria-label="QR 코드: {escape(str(text), quote=True)}" style="position:absolute;left:{left + pad:.2f}px;'
               f'top:{top + pad:.2f}px;width:{inner:.2f}px;height:{inner:.2f}px;display:block;color:{color}">{qr_svg(text, error)}</i>')
    if label:
        y = top + size + 2 if plate else top + size + 8  # below the quiet zone, which stays clear
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{left + 4:.0f}px;top:{y:.0f}px;'
                   f'width:{size - 8:.0f}px;height:20px;font-size:14px;line-height:20px;color:#3D4752;font-weight:700;'
                   f'text-align:center">{escape(label)}</p>')
    if module < 2.5:
        out.append(f'<!-- 모듈 한 칸이 {module:.1f}px라 화면·인쇄에서 읽기 어려울 수 있습니다. --size를 키우거나 주소를 줄이세요. -->')
    return '\n'.join(out)
