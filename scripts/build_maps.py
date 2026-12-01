"""Slide-ready map assets from Natural Earth (public domain): South Korea's 17 시도 and the world's countries.

    NE=https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson
    curl -o admin1.geojson $NE/ne_10m_admin_1_states_provinces.geojson
    curl -o admin0.geojson $NE/ne_50m_admin_0_countries.geojson
    python scripts/build_maps.py admin1.geojson admin0.geojson

Writes pptkit/html_runtime/system/maps.js: one data line (`window.PPTKIT_MAPS`, SVG path data on a 1000-px-wide
frame, names and aliases, label points, region groups) followed by scripts/map_renderer.js. The browser preview and
the PPT builder both read it.

korea-sido: equirectangular around 36°N, 2026 names (강원특별자치도, 전북특별자치도), far islands dropped, 울릉도·독도 in a
box, 제주 pulled up. world: Equal Earth projection, Antarctica left out, short Korean names (중국, 대만, 북한 ...).
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'html_runtime' / 'system' / 'maps.js'
RENDERER = ROOT / 'scripts' / 'map_renderer.js'
WIDTH = 1000


def area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2


def simplify(ring, tol):
    """Douglas-Peucker on a closed ring."""
    if len(ring) < 5:
        return ring
    def dp(pts):
        (ax, ay), (bx, by) = pts[0], pts[-1]
        best, idx = 0.0, 0
        for i, (px, py) in enumerate(pts[1:-1], 1):
            dx, dy = bx - ax, by - ay
            d = abs(dy * px - dx * py + bx * ay - by * ax) / (math.hypot(dx, dy) or 1)
            if d > best:
                best, idx = d, i
        if best <= tol:
            return [pts[0], pts[-1]]
        return dp(pts[:idx + 1])[:-1] + dp(pts[idx:])
    half = len(ring) // 2
    out = dp(ring[:half + 1])[:-1] + dp(ring[half:] + [ring[0]])[:-1]
    return out if len(out) >= 3 else ring


def path(pts):
    return 'M' + 'L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + 'Z'


def centroid(ring):
    a = area(ring) or 1e-9
    cx = sum((p + q) * (p * t - q * s) for (p, s), (q, t) in zip(ring, ring[1:] + ring[:1])) / (6 * a)
    cy = sum((s + t) * (p * t - q * s) for (p, s), (q, t) in zip(ring, ring[1:] + ring[:1])) / (6 * a)
    return [round(cx, 1), round(cy, 1)]


def bbox(ring):
    xs, ys = [x for x, _ in ring], [y for _, y in ring]
    return [round(min(xs), 1), round(min(ys), 1), round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)]


# ---------- South Korea ----------

KR_NAMES = {  # ISO 3166-2 -> (official name, short name, other spellings)
    'KR-11': ('서울특별시', '서울', ['서울시', 'Seoul']), 'KR-26': ('부산광역시', '부산', ['부산시', 'Busan']),
    'KR-27': ('대구광역시', '대구', ['대구시', 'Daegu']), 'KR-28': ('인천광역시', '인천', ['인천시', 'Incheon']),
    'KR-29': ('광주광역시', '광주', ['광주시', 'Gwangju']), 'KR-30': ('대전광역시', '대전', ['대전시', 'Daejeon']),
    'KR-31': ('울산광역시', '울산', ['울산시', 'Ulsan']), 'KR-50': ('세종특별자치시', '세종', ['세종시', 'Sejong']),
    'KR-41': ('경기도', '경기', ['Gyeonggi']), 'KR-42': ('강원특별자치도', '강원', ['강원도', 'Gangwon']),
    'KR-43': ('충청북도', '충북', ['North Chungcheong']), 'KR-44': ('충청남도', '충남', ['South Chungcheong']),
    'KR-45': ('전북특별자치도', '전북', ['전라북도', 'North Jeolla']), 'KR-46': ('전라남도', '전남', ['South Jeolla']),
    'KR-47': ('경상북도', '경북', ['North Gyeongsang']), 'KR-48': ('경상남도', '경남', ['South Gyeongsang']),
    'KR-49': ('제주특별자치도', '제주', ['제주도', 'Jeju']),
}
KR_GROUPS = {
    '수도권': ['서울', '인천', '경기'], '충청권': ['대전', '세종', '충북', '충남'], '충청': ['대전', '세종', '충북', '충남'],
    '호남권': ['광주', '전북', '전남'], '호남': ['광주', '전북', '전남'], '영남권': ['부산', '대구', '울산', '경북', '경남'],
    '영남': ['부산', '대구', '울산', '경북', '경남'], '동남권': ['부산', '울산', '경남'], '대경권': ['대구', '경북'],
    '강원권': ['강원'], '제주권': ['제주'],
    '비수도권': ['부산', '대구', '광주', '대전', '울산', '세종', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주'],
}
KR_FRAME = (125.95, 33.1, 129.62, 38.64)  # lon/lat window: the mainland and Jeju at slide scale
ULLEUNG = (130.6, 37.3, 131.1, 37.7)  # moved into a box at the top right, with 독도 as a dot (not in Natural Earth)
JEJU_UP = 190
KR_LABELS = {'KR-41': [352, 505]}  # hand-placed where the centroid sits on a city


def korea(src):
    data = json.loads(Path(src).read_text(encoding='utf-8'))
    feats = [f for f in data['features'] if f['properties'].get('adm0_a3') == 'KOR']
    project = lambda lon, lat: (lon * math.cos(math.radians(36.0)), -lat)
    (x0, y0), (x1, y1) = project(KR_FRAME[0], KR_FRAME[3]), project(KR_FRAME[2], KR_FRAME[1])
    k = WIDTH / (x1 - x0)
    height = round((y1 - y0) * k)
    to_px = lambda lon, lat: tuple((v - o) * k for v, o in zip(project(lon, lat), (x0, y0)))
    box = {'x': 812, 'y': 18, 'w': 170, 'h': 118, 'label': '울릉도·독도'}
    ux, uy = to_px(130.87, 37.50)
    shift = (box['x'] + 52 - ux, box['y'] + 62 - uy)
    regions = []
    for f in feats:
        code = f['properties']['iso_3166_2']
        official, short, other = KR_NAMES[code]
        g = f['geometry']
        parts = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        paths, best, total = [], None, 0.0
        for poly in parts:
            ring = poly[0]
            lons, lats = [p[0] for p in ring], [p[1] for p in ring]
            pts = [to_px(lon, lat) for lon, lat in ring][:-1]
            if ULLEUNG[0] < min(lons) and max(lons) < ULLEUNG[2] and ULLEUNG[1] < min(lats) and max(lats) < ULLEUNG[3]:
                pts = [(x + shift[0], y + shift[1]) for x, y in pts]
            elif code == 'KR-49':  # 제주 pulled up: the open sea above it only costs slide height
                pts = [(x, y - JEJU_UP) for x, y in pts]
            elif min(lons) < KR_FRAME[0] or max(lons) > KR_FRAME[2] or min(lats) < KR_FRAME[1] or max(lats) > KR_FRAME[3]:
                continue
            elif abs(area(pts)) < 12:  # specks of islands: invisible on a slide, noisy as shapes
                continue
            a = abs(area(pts))
            total += a
            pts = simplify(pts, 0.6)
            if best is None or a > best[0]:
                best = (a, pts)
            paths.append(path(pts))
        if code == 'KR-47':  # 독도: two islets drawn as dots right of 울릉도 in the box
            for dx, r in ((40, 3.2), (47, 2.4)):
                cx, cy = box['x'] + 52 + 60 + 2 * (dx - 40), box['y'] + 70
                paths.append(path([(cx + r * math.cos(t / 8 * math.pi), cy + r * math.sin(t / 8 * math.pi)) for t in range(16)]))
        regions.append({'code': code, 'name': official, 'short': short, 'aliases': [official, short] + other,
                        'd': ' '.join(paths), 'label': KR_LABELS.get(code, centroid(best[1])), 'box': bbox(best[1]),
                        'area': round(total)})
    regions.sort(key=lambda r: -r['area'])  # provinces first, the cities inside them on top
    for r in regions:
        del r['area']
    return {'name': 'korea-sido', 'title': '대한민국 시도 지도', 'width': WIDTH, 'height': height - JEJU_UP,
            'boxes': [box], 'groups': KR_GROUPS, 'labelAll': True, 'legend': 'right',
            'source': 'Natural Earth 1:10m admin-1 (public domain). 2026 시도 명칭. '
                      '서해5도 등 먼 섬은 축척상 생략, 울릉도·독도는 오른쪽 위 상자, 제주는 위로 당겨 배치.',
            'regions': regions}


# ---------- World ----------

SHORT = {  # Natural Earth NAME_KO is often the formal name; reports use these
    'CHN': '중국', 'TWN': '대만', 'PRK': '북한', 'KOR': '한국', 'USA': '미국', 'GBR': '영국', 'RUS': '러시아',
    'ARE': 'UAE', 'SAU': '사우디', 'CZE': '체코', 'DOM': '도미니카공화국', 'COD': '콩고민주공화국', 'COG': '콩고',
    'CAF': '중앙아프리카', 'LAO': '라오스', 'MMR': '미얀마', 'NLD': '네덜란드', 'NZL': '뉴질랜드', 'ZAF': '남아공',
    'BIH': '보스니아', 'MKD': '북마케도니아', 'PNG': '파푸아뉴기니', 'TLS': '동티모르', 'VNM': '베트남', 'HKG': '홍콩',
    'MAC': '마카오', 'IRN': '이란', 'SYR': '시리아', 'TUR': '튀르키예', 'CIV': '코트디부아르', 'SWZ': '에스와티니',
    'AUS': '호주',
}
EXTRA = {'KOR': ['대한민국', '남한', 'Korea', 'ROK'], 'USA': ['미합중국', 'US', 'U.S.', 'America'],
         'GBR': ['UK', '잉글랜드', 'Britain'], 'TUR': ['터키'], 'CHN': ['PRC', '중국 본토'], 'TWN': ['타이완', '중화민국'],
         'ARE': ['아랍에미리트'], 'SAU': ['사우디아라비아'], 'NLD': ['Holland', '홀란드'], 'CZE': ['체코공화국'],
         'VNM': ['Viet Nam'], 'RUS': ['러시아연방'], 'ZAF': ['남아프리카공화국'], 'AUS': ['오스트레일리아']}
ASEAN = ['BRN', 'KHM', 'IDN', 'LAO', 'MYS', 'MMR', 'PHL', 'SGP', 'THA', 'VNM']
EU = ['AUT', 'BEL', 'BGR', 'HRV', 'CYP', 'CZE', 'DNK', 'EST', 'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'IRL', 'ITA', 'LVA',
      'LTU', 'LUX', 'MLT', 'NLD', 'POL', 'PRT', 'ROU', 'SVK', 'SVN', 'ESP', 'SWE']
MIDEAST = ['ARE', 'SAU', 'QAT', 'KWT', 'OMN', 'BHR', 'IRN', 'IRQ', 'ISR', 'JOR', 'LBN', 'SYR', 'YEM', 'PSE', 'TUR']
G7 = ['USA', 'JPN', 'DEU', 'GBR', 'FRA', 'ITA', 'CAN']


def equal_earth(lon, lat):
    a1, a2, a3, a4 = 1.340264, -0.081106, 0.000893, 0.003796
    t = math.asin(math.sqrt(3) / 2 * math.sin(math.radians(lat)))
    t2, t6 = t * t, t ** 6
    x = 2 * math.sqrt(3) * math.radians(lon) * math.cos(t) / (3 * (a1 + 3 * a2 * t2 + t6 * (7 * a3 + 9 * a4 * t2)))
    y = t * (a1 + a2 * t2 + t6 * (a3 + a4 * t2))
    return x, -y


def world(src):
    data = json.loads(Path(src).read_text(encoding='utf-8'))
    feats = [f for f in data['features'] if f['properties']['ADM0_A3'] != 'ATA']
    (x0, y0), (x1, y1) = equal_earth(-180, 84), equal_earth(180, -57)
    x0 = -x1
    k = WIDTH / (x1 - x0)
    to_px = lambda lon, lat: tuple((v - o) * k for v, o in zip(equal_earth(lon, max(-57, min(84, lat))), (x0, y0)))
    regions, groups = [], {}
    for f in feats:
        p, g = f['properties'], f['geometry']
        code = p['ADM0_A3']
        parts = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        rings = [[to_px(lon, lat) for lon, lat in poly[0]][:-1] for poly in parts]
        largest = max(rings, key=lambda r: abs(area(r)))
        paths, total = [], 0.0
        for ring in rings:
            a = abs(area(ring))
            if ring is not largest and a < 1.5:  # keep every country's main body, drop island specks
                continue
            total += a
            paths.append(path(simplify(ring, 0.35)))
        iso2 = p['ISO_A2'] if p['ISO_A2'] not in ('-99', None) and '-' not in p['ISO_A2'] else p['ISO_A2_EH']  # CN-TW -> TW
        short = SHORT.get(code, p['NAME_KO'] or p['NAME'])
        aliases = [short, p['NAME_KO'], p['NAME'], p['NAME_LONG'], p['ISO_A3'], iso2] + EXTRA.get(code, [])
        regions.append({'code': code, 'iso2': iso2 if iso2 and iso2 != '-99' else '', 'name': p['NAME_KO'] or p['NAME'],
                        'short': short, 'aliases': sorted({a for a in aliases if a and a != '-99'}),
                        'd': ' '.join(paths), 'label': [round(v, 1) for v in to_px(p['LABEL_X'], p['LABEL_Y'])],
                        'box': bbox(largest), 'area': round(total, 1)})
        cont = {'Asia': '아시아', 'Europe': '유럽', 'Africa': '아프리카', 'Oceania': '오세아니아',
                'South America': '중남미', 'North America': None}.get(p['CONTINENT'])
        if p['CONTINENT'] == 'North America':
            cont = '북미' if p['SUBREGION'] == 'Northern America' else '중남미'
        if cont:
            groups.setdefault(cont, []).append(short)
    by_code = {r['code']: r['short'] for r in regions}
    for name, codes in (('아세안', ASEAN), ('ASEAN', ASEAN), ('동남아', ASEAN), ('EU', EU), ('유럽연합', EU),
                        ('중동', MIDEAST), ('G7', G7), ('중화권', ['CHN', 'HKG', 'TWN', 'MAC'])):
        groups[name] = [by_code[c] for c in codes if c in by_code]
    regions.sort(key=lambda r: -r['area'])
    for r in regions:
        del r['area']
    return {'name': 'world', 'title': '세계 지도', 'width': WIDTH, 'height': round((y1 - y0) * k), 'boxes': [],
            'groups': groups, 'labelAll': False, 'legend': 'left',
            'source': 'Natural Earth 1:50m admin-0 (public domain), Equal Earth 투영, 남극 제외.', 'regions': regions}


def main(admin1, admin0):
    maps = {'korea-sido': korea(admin1), 'world': world(admin0)}
    OUT.write_text('/* Maps: Natural Earth (public domain). Built by scripts/build_maps.py. */\n'
                   'window.PPTKIT_MAPS=' + json.dumps(maps, ensure_ascii=False, separators=(',', ':'))
                   + ';\n' + RENDERER.read_text(encoding='utf-8'), encoding='utf-8')
    for name, m in maps.items():
        print(f"{name}: {len(m['regions'])} regions, {m['width']}x{m['height']}, groups {len(m['groups'])}")
    print(f'{OUT.name}: {OUT.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'admin1.geojson', sys.argv[2] if len(sys.argv) > 2 else 'admin0.geojson')
