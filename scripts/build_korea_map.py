"""South Korea's 17 provinces (시도) as a slide-ready map asset, from Natural Earth (public domain).

    curl -o admin1.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson
    python scripts/build_korea_map.py admin1.geojson

Writes pptkit/html_runtime/system/maps.js (data line + scripts/map_renderer.js): SVG path data on a 1000-px-wide frame (equirectangular
around 36°N, simplified, specks of islands dropped), current official names (강원특별자치도 2023, 전북특별자치도 2024),
the short names reports use, and a label point per region. The browser preview and the PPT builder both read it.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pptkit' / 'html_runtime' / 'system' / 'maps.js'
RENDERER = ROOT / 'scripts' / 'map_renderer.js'
WIDTH = 1000
LAT0 = 36.0
NAMES = {  # ISO 3166-2 -> (official name, short name, other spellings)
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
FRAME = (125.95, 33.1, 129.62, 38.64)  # lon/lat window: the mainland and Jeju at slide scale
ULLEUNG = (130.6, 37.3, 131.1, 37.7)  # moved into a box at the top right, with 독도 as a dot (not in Natural Earth)
DOKDO = (131.87, 37.24)


def project(lon, lat):
    return lon * math.cos(math.radians(LAT0)), -lat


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


def main(src):
    data = json.loads(Path(src).read_text(encoding='utf-8'))
    feats = [f for f in data['features'] if f['properties'].get('adm0_a3') == 'KOR']
    (x0, y0), (x1, y1) = project(FRAME[0], FRAME[3]), project(FRAME[2], FRAME[1])
    k = WIDTH / (x1 - x0)
    height = round((y1 - y0) * k)
    to_px = lambda lon, lat: tuple((v - o) * k for v, o in zip(project(lon, lat), (x0, y0)))
    box = {'x': 812, 'y': 18, 'w': 170, 'h': 118, 'label': '울릉도·독도'}
    ux, uy = to_px(130.87, 37.50)  # Ulleungdo centre -> left part of the box
    shift = (box['x'] + 52 - ux, box['y'] + 62 - uy)
    regions, dropped = [], 0
    for f in feats:
        code = f['properties']['iso_3166_2']
        official, short, other = NAMES[code]
        g = f['geometry']
        parts = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        paths, best, total = [], None, 0.0
        for poly in parts:
            ring = poly[0]
            lons, lats = [p[0] for p in ring], [p[1] for p in ring]
            pts = [to_px(lon, lat) for lon, lat in ring]
            if pts[0] == pts[-1]:
                pts = pts[:-1]
            if ULLEUNG[0] < min(lons) and max(lons) < ULLEUNG[2] and ULLEUNG[1] < min(lats) and max(lats) < ULLEUNG[3]:
                pts = [(x + shift[0], y + shift[1]) for x, y in pts]
            elif code == 'KR-49':  # 제주 pulled up: the open sea above it only costs slide height
                pts = [(x, y - JEJU_UP) for x, y in pts]
            elif min(lons) < FRAME[0] or max(lons) > FRAME[2] or min(lats) < FRAME[1] or max(lats) > FRAME[3]:
                dropped += 1
                continue
            elif abs(area(pts)) < 12:  # specks of islands: invisible on a slide, noisy as shapes
                dropped += 1
                continue
            a = abs(area(pts))
            total += a
            pts = simplify(pts, 0.6)
            if best is None or a > best[0]:
                best = (a, pts)
            paths.append('M' + 'L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + 'Z')
        if code == 'KR-47':  # 독도: two islets drawn as dots right of 울릉도 in the box
            for dx, r in ((40, 3.2), (47, 2.4)):
                cx, cy = box['x'] + 52 + 60 + dx - 40, box['y'] + 70
                cx += dx - 40
                paths.append('M' + 'L'.join(f'{cx + r * math.cos(t / 8 * math.pi):.1f},{cy + r * math.sin(t / 8 * math.pi):.1f}'
                                            for t in range(16)) + 'Z')
        ring = best[1]
        a = area(ring)
        cx = sum((p + q) * (p * t - q * s) for (p, s), (q, t) in zip(ring, ring[1:] + ring[:1])) / (6 * a)
        cy = sum((s + t) * (p * t - q * s) for (p, s), (q, t) in zip(ring, ring[1:] + ring[:1])) / (6 * a)
        bx = [x for x, _ in ring]
        by = [y for _, y in ring]
        regions.append({'code': code, 'name': official, 'short': short, 'aliases': [official, short] + other,
                        'd': ' '.join(paths), 'label': [round(cx, 1), round(cy, 1)], 'area': round(total),
                        'box': [round(min(bx)), round(min(by)), round(max(bx) - min(bx)), round(max(by) - min(by))]})
    regions.sort(key=lambda r: -r['area'])  # provinces first, the cities inside them on top
    for r in regions:
        r['label'] = LABELS.get(r['code'], r['label'])
        del r['area']
    asset = {'name': 'korea-sido', 'width': WIDTH, 'height': height - JEJU_UP, 'boxes': [box],
                               'source': 'Natural Earth 1:10m admin-1 (public domain). 2026 시도 명칭. '
                                         '서해5도 등 먼 섬은 축척상 생략, 울릉도·독도는 오른쪽 위 상자, 제주는 위로 당겨 배치.',
             'regions': regions}
    OUT.write_text('/* South Korea 시도 map: Natural Earth (public domain). Built by scripts/build_korea_map.py. */\n'
                   'window.PPTKIT_MAPS=' + json.dumps({'korea-sido': asset}, ensure_ascii=False, separators=(',', ':'))
                   + ';\n' + RENDERER.read_text(encoding='utf-8'), encoding='utf-8')
    print(f'{len(regions)} regions, {WIDTH}x{height - JEJU_UP}, {OUT.stat().st_size // 1024} KB, dropped {dropped} islands')


LABELS = {'KR-41': [352, 505]}  # hand-placed label points (px) where the centroid sits on a city
JEJU_UP = 190


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'admin1.geojson')
