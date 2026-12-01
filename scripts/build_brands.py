"""Brand logos for pptkit from the simple-icons npm package (CC0-1.0 collection; per-icon licence data kept).

    npm pack simple-icons && tar -xzf simple-icons-*.tgz
    python scripts/build_brands.py package/

Writes pptkit/brands/simple-icons.json.gz (slug -> title, brand hex, one SVG path on a 24x24 box, licence, aliases)
and pptkit/brands/LICENSE. Logos are trademarks of their owners: the licence of the drawing is not permission to use
the mark; the skill says to use them only to state facts (integrations, clients with consent, tech stack).
"""
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'brands'
KO = {  # Korean names people type for brands in the set
    'kakao': ['카카오'], 'kakaotalk': ['카카오톡', '카톡'], 'naver': ['네이버'], 'line': ['라인'], 'samsung': ['삼성', '삼성전자'],
    'lg': ['엘지', 'LG전자'], 'hyundai': ['현대', '현대자동차'], 'kia': ['기아'], 'notion': ['노션'], 'zoom': ['줌'],
    'python': ['파이썬'], 'react': ['리액트'], 'figma': ['피그마'], 'google': ['구글'], 'youtube': ['유튜브'],
    'instagram': ['인스타그램', '인스타'], 'facebook': ['페이스북'], 'jira': ['지라'], 'confluence': ['컨플루언스'],
    'wechat': ['위챗'], 'github': ['깃허브'], 'apple': ['애플'], 'android': ['안드로이드'], 'googlechrome': ['크롬'],
    'docker': ['도커'], 'kubernetes': ['쿠버네티스'], 'anthropic': ['앤트로픽'], 'claude': ['클로드'],
    'tiktok': ['틱톡'], 'netflix': ['넷플릭스'], 'spotify': ['스포티파이'], 'tesla': ['테슬라'], 'nvidia': ['엔비디아'],
    'intel': ['인텔'], 'sap': ['에스에이피'], 'googledrive': ['구글 드라이브'], 'gmail': ['지메일'], 'airbnb': ['에어비앤비'],
    'uber': ['우버'], 'visa': ['비자'], 'mastercard': ['마스터카드'], 'paypal': ['페이팔'], 'shopify': ['쇼피파이'],
    'wordpress': ['워드프레스'], 'discord': ['디스코드'], 'telegram': ['텔레그램'], 'whatsapp': ['왓츠앱'],
    'x': ['엑스', '트위터'], 'threads': ['스레드'], 'googlemaps': ['구글 지도'], 'nike': ['나이키'], 'adidas': ['아디다스'],
}


def main(package):
    package = Path(package)
    data = json.loads((package / 'data' / 'simple-icons.json').read_text(encoding='utf-8'))
    version = json.loads((package / 'package.json').read_text())['version']
    out = {}
    for item in data:
        svg = (package / 'icons' / f"{item['slug']}.svg").read_text(encoding='utf-8')
        path = re.search(r' d="([^"]+)"', svg).group(1)
        aka = item.get('aliases', {})
        aliases = list(aka.get('aka', [])) + [v for v in aka.get('loc', {}).values()] + KO.get(item['slug'], [])
        out[item['slug']] = {'title': item['title'], 'hex': item['hex'], 'd': path,
                             'license': item.get('license', {}).get('type', ''), 'aliases': aliases}
    missing = [k for k in KO if k not in out]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'simple-icons.json.gz').write_bytes(gzip.compress(
        json.dumps({'version': version, 'brands': out}, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 9))
    (OUT / 'LICENSE').write_text(
        f'Simple Icons {version} (https://simpleicons.org): the collection is CC0 1.0; some icons carry their own licence '
        '(kept per icon). All logos are trademarks of their respective owners and are included for nominative use only.\n',
        encoding='utf-8')
    print(f"{len(out)} brands, {(OUT / 'simple-icons.json.gz').stat().st_size // 1024} KB (simple-icons {version})"
          + (f'; Korean names for missing slugs: {missing}' if missing else ''))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'package')
