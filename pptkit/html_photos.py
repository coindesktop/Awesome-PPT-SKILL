"""Photos for slides from Openverse (https://openverse.org, WordPress Foundation): openly licensed images, no API key.

`pptkit html photo 회의` searches CC0 and public-domain photos (no credit needed) and writes a numbered contact sheet of
thumbnails to look at; `--deck deck.html --pick 3` downloads that photo next to the deck, prints the img tag and records
the licence in photos/CREDITS.md. `--by` also allows CC BY photos and then adds the credit line they require.
NC, ND and SA licences are never offered: a deck is shared and edited, often at work.
"""
import json
import re
from html import escape
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = 'https://api.openverse.org/v1/images/'
UA = {'User-Agent': 'pptkit (slides)'}
KO = {  # Openverse is tagged in English: the words reports ask for
    '회의': 'meeting', '미팅': 'meeting', '사무실': 'office', '업무': 'office work', '팀': 'team', '협업': 'teamwork',
    '발표': 'presentation', '세미나': 'seminar', '행사': 'conference event', '악수': 'handshake', '계약': 'contract signing',
    '도시': 'city', '서울': 'seoul', '한국': 'korea', '부산': 'busan', '야경': 'city night', '건물': 'building',
    '공장': 'factory', '제조': 'manufacturing', '물류': 'warehouse logistics', '창고': 'warehouse', '배송': 'delivery truck',
    '항구': 'port container', '건설': 'construction', '에너지': 'energy', '태양광': 'solar panel', '풍력': 'wind turbine',
    '환경': 'nature green', '자연': 'nature', '숲': 'forest', '바다': 'sea', '산': 'mountain', '하늘': 'sky', '농업': 'agriculture farm',
    '교육': 'classroom', '학교': 'school', '학생': 'students', '도서관': 'library', '책': 'books', '공부': 'studying',
    '병원': 'hospital', '의료': 'medical', '건강': 'health', '운동': 'exercise', '어르신': 'elderly', '아이': 'children',
    '가족': 'family', '사람': 'people', '고객': 'customer', '상담': 'consultation', '매장': 'store', '쇼핑': 'shopping',
    '음식': 'food', '카페': 'cafe', '커피': 'coffee', '여행': 'travel', '비행기': 'airplane', '자동차': 'car', '도로': 'road',
    '기술': 'technology', '컴퓨터': 'computer', '노트북': 'laptop', '스마트폰': 'smartphone', '데이터': 'data server',
    '연구': 'laboratory research', '실험': 'laboratory', '돈': 'money', '금융': 'finance', '성장': 'growth plant',
    '봄': 'spring flowers', '여름': 'summer', '가을': 'autumn', '겨울': 'winter snow', '축하': 'celebration', '지역': 'town',
    '시장': 'market', '전통': 'traditional', '한옥': 'hanok', '공원': 'park', '길': 'street', '밤': 'night', '아침': 'morning',
}
LICENSES = {'cc0': 'CC0 1.0', 'pdm': '퍼블릭 도메인', 'by': 'CC BY'}


def _get(url, timeout=30):
    with urlopen(Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def query(words):
    """Korean words go through KO; English passes as it is. Returns (English query, words not understood)."""
    out, unknown = [], []
    for w in str(words).split():
        if re.fullmatch(r'[A-Za-z0-9 \-]+', w):
            out.append(w)
        elif w in KO:
            out.append(KO[w])
        else:
            unknown.append(w)
    return ' '.join(out), unknown


def search(words, n=12, shape=None, allow_by=False):
    q, unknown = query(words)
    if not q:
        raise ValueError(f'"{words}"를 영어 검색어로 바꾸지 못했습니다. 영어로 적어 주세요(예: pptkit html photo "office meeting").')
    params = {'q': q, 'license': 'cc0,pdm' + (',by' if allow_by else ''), 'page_size': n, 'size': 'large', 'mature': 'false'}
    if shape:
        params['aspect_ratio'] = shape
    data = json.loads(_get(API + '?' + urlencode(params)))
    rows = [r for r in data.get('results', []) if r.get('license') in LICENSES and r.get('url')]
    return q, unknown, rows


def credit(r):
    who = r.get('creator') or r.get('source') or ''
    return (f"{r.get('title') or '사진'}{' / ' + who if who else ''}, {LICENSES[r['license']]}"
            f"{' ' + r['license_version'] if r['license'] == 'by' and r.get('license_version') else ''}"
            f" ({r.get('foreign_landing_url') or r.get('url')})")


def sheet(rows, target):
    """Numbered thumbnails, four across, to choose from."""
    from PIL import Image, ImageDraw
    cells = []
    for r in rows:
        try:
            cells.append(Image.open(BytesIO(_get(API + quote(r['id']) + '/thumb/', 20))).convert('RGB'))
        except Exception:
            cells.append(Image.new('RGB', (300, 200), (220, 224, 228)))
    w, h, cols = 300, 200, 4
    out = Image.new('RGB', (cols * (w + 12) + 12, ((len(cells) + cols - 1) // cols) * (h + 12) + 12), 'white')
    draw = ImageDraw.Draw(out)
    for i, im in enumerate(cells):
        im.thumbnail((w, h))
        x, y = 12 + (i % cols) * (w + 12), 12 + (i // cols) * (h + 12)
        out.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
        draw.rectangle([x, y, x + 34, y + 26], fill=(20, 33, 45))
        draw.text((x + 8, y + 6), str(i + 1), fill='white')
    out.save(target)
    return target


def photos(words, deck=None, pick=None, n=12, shape=None, allow_by=False, left=0, top=0, width=640, height=360, sheet_to=None):
    q, unknown, rows = search(words, n, shape, allow_by)
    note = f' (번역하지 못한 말: {", ".join(unknown)})' if unknown else ''
    if not rows:
        return f'"{q}" 검색 결과가 없습니다{note}. 다른 말로 찾아보세요.'
    if pick is None:
        target = Path(sheet_to or (Path(deck).with_name('photo-candidates.png') if deck else 'photo-candidates.png'))
        sheet(rows, target)
        lines = [f'"{q}" 사진 {len(rows)}장{note} → 후보 이미지 {target.resolve()}']
        lines += [f"{i}. {r.get('width')}x{r.get('height')} {LICENSES[r['license']]} · {(r.get('title') or '')[:50]} · {r.get('source')}"
                  for i, r in enumerate(rows, 1)]
        lines.append('고른 번호로 넣기: pptkit html photo ' + words + ' --deck deck.html --pick 번호 [--left --top --width --height]')
        return '\n'.join(lines)
    if not deck:
        raise ValueError('--pick은 --deck과 함께 씁니다(사진을 덱 옆에 저장합니다).')
    if not 1 <= pick <= len(rows):
        raise ValueError(f'--pick은 1~{len(rows)} 중 하나입니다.')
    r = rows[pick - 1]
    deck = Path(deck)
    assets = deck.with_name(deck.stem + '.assets')
    folder = (assets if assets.is_dir() else deck.parent) / 'photos'
    folder.mkdir(parents=True, exist_ok=True)
    body = _get(r['url'], 60)
    ext = '.png' if body[:8] == b'\x89PNG\r\n\x1a\n' else '.jpg' if body[:3] == b'\xff\xd8\xff' else None
    if ext is None:  # hosts often serve WebP whatever the URL says; PowerPoint takes JPEG
        from PIL import Image
        try:
            pic = Image.open(BytesIO(body))
            buf = BytesIO()
            pic.convert('RGB').save(buf, 'JPEG', quality=90)
            body, ext = buf.getvalue(), '.jpg'
        except Exception as exc:
            raise RuntimeError('내려받은 파일을 그림으로 읽지 못했습니다. 다른 번호를 고르세요.') from exc
    target = folder / f"{re.sub(r'[^A-Za-z0-9-]', '', r['id'])[:36]}{ext}"
    target.write_bytes(body)
    line = credit(r)
    log = folder / 'CREDITS.md'
    old = log.read_text(encoding='utf-8') if log.exists() else '# 사진 출처\n\n'
    if target.name not in old:
        log.write_text(old + f'- {target.name}: {line}\n', encoding='utf-8')
    rel = target.relative_to(deck.parent).as_posix()
    alt = f"{' '.join(str(words).split())} 사진"
    out = [f'<img data-pptx="image" src="{escape(rel)}" alt="{escape(alt)}" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;'
           f'width:{width:.0f}px;height:{height:.0f}px;object-fit:cover">']
    if r['license'] == 'by':  # CC BY: the credit has to be on the slide
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{left + 8:.0f}px;top:{top + height - 22:.0f}px;'
                   f'width:{width - 16:.0f}px;height:18px;font-size:11px;line-height:18px;color:#FFFFFF;text-align:right">'
                   f'{escape(line[:110])}</p>')
    out.append(f'<!-- 사진: {escape(line)} → {folder / "CREDITS.md"} -->')
    return '\n'.join(out)
