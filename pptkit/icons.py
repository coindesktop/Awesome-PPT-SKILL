"""Lucide icons as native PowerPoint vector shapes.

The shapes live once, in html_runtime/system/icons.js (the browser draws them from there). Here they are read
back and turned into one DrawingML custom-geometry shape per icon: SVG arcs and curves become cubic Béziers, so
the icon stays smooth at any size and recolours like any other shape in PowerPoint.
"""
import json
import math
import re
from pathlib import Path

from lxml import etree

HERE = Path(__file__).parent
JS = HERE / 'html_runtime' / 'system' / 'icons.js'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
SCALE = 1000  # path units per SVG unit (24 x 24 viewBox -> 24000)
K = 0.5522847498  # circle quadrant control distance

_ICONS = _INDEX = None

# Korean words people use for the same thing -> icon names (the first is the best fit). Searched before tags.
KO = {
    '매출': 'trending-up banknote chart-column-increasing', '수익': 'banknote piggy-bank hand-coins', '이익': 'piggy-bank trending-up',
    '비용': 'receipt wallet calculator', '예산': 'calculator wallet piggy-bank', '돈': 'banknote coins wallet',
    '결제': 'credit-card wallet receipt', '투자': 'hand-coins chart-line trending-up', '가격': 'tag badge-percent',
    '할인': 'badge-percent tag', '성장': 'trending-up sprout chart-line', '감소': 'trending-down arrow-down-right',
    '증가': 'trending-up arrow-up-right', '목표': 'target goal flag', '성과': 'trophy award medal', '지표': 'gauge chart-column activity',
    '차트': 'chart-column chart-line chart-pie', '분석': 'chart-column-big search scan-search', '데이터': 'database table-2 chart-scatter',
    '보고': 'file-chart-column presentation clipboard-list', '보고서': 'file-text file-chart-column', '문서': 'file-text files folder-open',
    '계약': 'file-signature handshake pen-line', '서명': 'signature pen-line file-signature', '승인': 'circle-check badge-check stamp',
    '검토': 'search-check clipboard-check eye', '확인': 'circle-check check-check list-checks', '체크리스트': 'list-checks clipboard-check',
    '일정': 'calendar calendar-days clock', '마감': 'calendar-clock alarm-clock hourglass', '시간': 'clock timer hourglass',
    '회의': 'users presentation messages-square', '발표': 'presentation mic', '교육': 'graduation-cap book-open school',
    '강의': 'presentation graduation-cap', '학습': 'book-open brain notebook-pen', '책': 'book-open library book', '연구': 'microscope flask-conical search',
    '고객': 'users user-round heart-handshake', '사용자': 'user users circle-user', '직원': 'id-card user-round briefcase',
    '팀': 'users users-round', '조직': 'network building-2 users', '인력': 'users user-plus briefcase', '채용': 'user-plus briefcase',
    '리더': 'crown user-star', '협업': 'handshake users messages-square', '파트너': 'handshake', '소통': 'messages-square message-circle',
    '메일': 'mail send inbox', '전화': 'phone smartphone', '알림': 'bell megaphone', '공지': 'megaphone bell',
    '홍보': 'megaphone radio', '마케팅': 'megaphone target chart-line', '광고': 'megaphone monitor-play', '브랜드': 'badge sparkles',
    '제품': 'package box', '서비스': 'concierge-bell heart-handshake', '배송': 'truck package', '물류': 'truck warehouse forklift',
    '창고': 'warehouse package', '재고': 'boxes package-search', '제조': 'factory cog wrench', '공장': 'factory', '생산': 'factory cog',
    '품질': 'badge-check shield-check award', '안전': 'shield-check hard-hat siren', '보안': 'shield lock key-round', '개인정보': 'lock user-lock shield',
    '위험': 'triangle-alert shield-alert siren', '문제': 'circle-alert bug triangle-alert', '오류': 'circle-x bug octagon-alert', '경고': 'triangle-alert',
    '해결': 'lightbulb wrench circle-check', '아이디어': 'lightbulb sparkles', '혁신': 'rocket sparkles lightbulb', '전략': 'route compass map',
    '계획': 'map clipboard-list calendar-range', '방향': 'compass navigation signpost', '단계': 'list-ordered footprints chevrons-right', '절차': 'list-ordered workflow',
    '프로세스': 'workflow refresh-cw git-branch', '자동화': 'bot workflow zap', 'ai': 'sparkles bot brain', '인공지능': 'brain sparkles bot',
    '로봇': 'bot', '클라우드': 'cloud server', '서버': 'server database', '네트워크': 'network wifi globe', '인터넷': 'globe wifi',
    '웹': 'globe app-window', '앱': 'smartphone app-window layout-grid', '모바일': 'smartphone tablet', '컴퓨터': 'monitor laptop',
    '노트북': 'laptop', '코드': 'code terminal braces', '개발': 'code git-branch terminal', '설정': 'settings sliders-horizontal cog',
    '도구': 'wrench hammer', '검색': 'search', '필터': 'funnel', '다운로드': 'download', '업로드': 'upload', '공유': 'share-2',
    '링크': 'link', '저장': 'save', '삭제': 'trash-2', '편집': 'pencil square-pen', '추가': 'plus circle-plus', '복사': 'copy',
    '위치': 'map-pin navigation', '지도': 'map map-pinned', '지역': 'map-pin map', '해외': 'globe plane', '여행': 'plane luggage',
    '건물': 'building building-2', '회사': 'building-2 briefcase', '집': 'house', '주거': 'house house-plus', '병원': 'hospital stethoscope',
    '의료': 'stethoscope heart-pulse hospital', '건강': 'heart-pulse activity apple', '약': 'pill', '복지': 'heart-handshake hand-heart',
    '돌봄': 'hand-heart heart-handshake baby', '아이': 'baby', '노인': 'accessibility hand-heart', '장애': 'accessibility',
    '환경': 'leaf recycle sprout', '에너지': 'zap battery-charging sun', '탄소': 'leaf factory cloud', '재활용': 'recycle',
    '농업': 'sprout wheat tractor', '날씨': 'cloud-sun sun', '물': 'droplets waves', '식품': 'utensils apple', '음식': 'utensils chef-hat',
    '커피': 'coffee', '쇼핑': 'shopping-cart shopping-bag store', '매장': 'store', '판매': 'shopping-cart store tag', '주문': 'shopping-cart receipt',
    '공공': 'landmark building-2', '정부': 'landmark', '법': 'scale gavel', '규정': 'scale book-open-check', '정책': 'scroll-text landmark',
    '선거': 'vote', '투표': 'vote', '시민': 'users-round', '민원': 'message-square-warning inbox', '설문': 'clipboard-list list-checks',
    '피드백': 'message-square-heart star', '만족': 'smile star thumbs-up', '평가': 'star clipboard-check', '추천': 'thumbs-up star',
    '사진': 'image camera', '영상': 'video clapperboard', '음악': 'music', '이벤트': 'party-popper calendar-heart', '선물': 'gift',
    '시작': 'play rocket flag', '완료': 'circle-check flag', '진행': 'loader circle-dot-dashed', '대기': 'hourglass clock',
    '연결': 'link plug cable', '통합': 'merge combine blend', '변화': 'refresh-cw shuffle', '비교': 'git-compare scale columns-2',
    '질문': 'circle-question-mark message-circle-question', '정보': 'info', '도움': 'life-buoy circle-question-mark', '지원': 'life-buoy headset',
    '상담': 'headset messages-square', '콜센터': 'headset phone', '키': 'key-round', '열쇠': 'key-round', '잠금': 'lock',
}


def load():
    """name -> SVG child nodes [[tag, attrs], ...]."""
    global _ICONS
    if _ICONS is None:
        for line in JS.read_text(encoding='utf-8').splitlines():
            if line.startswith('window.PPTKIT_ICONS='):
                _ICONS = json.loads(line[len('window.PPTKIT_ICONS='):].rstrip(';'))
                break
    return _ICONS


def index():
    global _INDEX
    if _INDEX is None:
        _INDEX = json.loads((HERE / 'icon_index.json').read_text(encoding='utf-8'))
    return _INDEX


def resolve(name):
    """Current name for `name` (old Lucide names still work), or None."""
    name = str(name).strip()
    icons = load()
    if name in icons:
        return name
    alias = index()['aliases'].get(name)
    return alias if alias in icons else None


def suggest(name, n=3):
    import difflib
    return difflib.get_close_matches(str(name), list(load()), n=n) or search(name, n)


def search(query, n=24):
    """Icon names for a query in English or Korean ('매출', 'chart up', '보안')."""
    words = [w for w in re.split(r'[\s,]+', str(query).lower()) if w]
    icons, tags = load(), index()['tags']
    scored = {}
    for w in words:
        for rank, name in enumerate(KO.get(w, '').split()):
            name = resolve(name)
            if name:
                scored[name] = scored.get(name, 0) + 100 - rank
        for name in icons:
            s = 0
            if w == name:
                s = 60
            elif w in name.split('-'):
                s = 30
            elif w in name:
                s = 15
            elif w in tags.get(name, '').split():
                s = 10
            if s:
                scored[name] = scored.get(name, 0) + s
    return [k for k, _ in sorted(scored.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))][:n]


# ---------- SVG -> path segments ----------

def _scan(d):
    """Tokens of an SVG path: command letters, numbers, and single-digit arc flags handled by the reader."""
    return re.findall(r'[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?', d)


def _arc(x1, y1, rx, ry, phi, large, sweep, x2, y2):
    """SVG elliptical arc -> list of cubic Bézier segments (c1x, c1y, c2x, c2y, x, y)."""
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [(x1, y1, x2, y2, x2, y2)]
    rx, ry = abs(rx), abs(ry)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0, num / den)) * (-1 if large == sweep else 1)
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = cp * cxp - sp * cyp + (x1 + x2) / 2, sp * cxp + cp * cyp + (y1 + y2) / 2
    ang = lambda ux, uy, vx, vy: math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    parts = max(1, math.ceil(abs(dt) / (math.pi / 2) - 1e-9))
    step = dt / parts
    alpha = 4 / 3 * math.tan(step / 4)
    point = lambda t: (cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp, cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp)
    deriv = lambda t: (-rx * math.sin(t) * cp - ry * math.cos(t) * sp, -rx * math.sin(t) * sp + ry * math.cos(t) * cp)
    out, t = [], t1
    for _ in range(parts):
        (ax, ay), (bx, by) = point(t), point(t + step)
        (dax, day), (dbx, dby) = deriv(t), deriv(t + step)
        out.append((ax + alpha * dax, ay + alpha * day, bx - alpha * dbx, by - alpha * dby, bx, by))
        t += step
    return out


def _path(d):
    """Subpaths as ops: ('M', x, y) ('L', x, y) ('C', x1, y1, x2, y2, x, y) ('Z',)."""
    toks, i = _scan(d), 0
    ops, x, y, sx, sy = [], 0.0, 0.0, 0.0, 0.0
    cmd, last_c, last_q = None, None, None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v
    def flag():
        nonlocal i
        t = toks[i]
        if len(t) > 1 and t[0] in '01':  # compact flags: '01.5' -> 0, then '1.5'
            toks[i] = t[1:]
            return int(t[0])
        i += 1
        return int(float(t))
    while i < len(toks):
        if re.fullmatch(r'[A-Za-z]', toks[i]):
            cmd = toks[i]; i += 1
            if cmd in 'Zz':
                ops.append(('Z',)); x, y = sx, sy; last_c = last_q = None
                continue
        rel = cmd.islower()
        c = cmd.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if c == 'M':
            x, y = ox + num(), oy + num(); sx, sy = x, y
            ops.append(('M', x, y)); cmd = 'l' if rel else 'L'; last_c = last_q = None
        elif c == 'L':
            x, y = ox + num(), oy + num(); ops.append(('L', x, y)); last_c = last_q = None
        elif c == 'H':
            x = (x if rel else 0) + num(); ops.append(('L', x, y)); last_c = last_q = None
        elif c == 'V':
            y = (y if rel else 0) + num(); ops.append(('L', x, y)); last_c = last_q = None
        elif c in 'CS':
            if c == 'C':
                x1, y1 = ox + num(), oy + num()
            else:
                x1, y1 = (2 * x - last_c[0], 2 * y - last_c[1]) if last_c else (x, y)
            x2, y2 = ox + num(), oy + num()
            x, y = ox + num(), oy + num()
            ops.append(('C', x1, y1, x2, y2, x, y)); last_c, last_q = (x2, y2), None
        elif c in 'QT':
            if c == 'Q':
                qx, qy = ox + num(), oy + num()
            else:
                qx, qy = (2 * x - last_q[0], 2 * y - last_q[1]) if last_q else (x, y)
            ex, ey = ox + num(), oy + num()
            ops.append(('C', x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y), ex + 2 / 3 * (qx - ex), ey + 2 / 3 * (qy - ey), ex, ey))
            x, y = ex, ey; last_q, last_c = (qx, qy), None
        elif c == 'A':
            rx, ry, phi = num(), num(), num()
            large, sweep = flag(), flag()
            ex, ey = ox + num(), oy + num()
            ops += [('C',) + seg for seg in _arc(x, y, rx, ry, phi, large, sweep, ex, ey)]
            x, y = ex, ey; last_c = last_q = None
    return ops


def _ellipse(cx, cy, rx, ry):
    kx, ky = rx * K, ry * K
    return [('M', cx + rx, cy), ('C', cx + rx, cy + ky, cx + kx, cy + ry, cx, cy + ry),
            ('C', cx - kx, cy + ry, cx - rx, cy + ky, cx - rx, cy), ('C', cx - rx, cy - ky, cx - kx, cy - ry, cx, cy - ry),
            ('C', cx + kx, cy - ry, cx + rx, cy - ky, cx + rx, cy), ('Z',)]


def _rect(x, y, w, h, rx, ry):
    if not rx and not ry:
        return [('M', x, y), ('L', x + w, y), ('L', x + w, y + h), ('L', x, y + h), ('Z',)]
    rx, ry = min(rx or ry, w / 2), min(ry or rx, h / 2)
    kx, ky = rx * K, ry * K
    return [('M', x + rx, y), ('L', x + w - rx, y), ('C', x + w - rx + kx, y, x + w, y + ry - ky, x + w, y + ry),
            ('L', x + w, y + h - ry), ('C', x + w, y + h - ry + ky, x + w - rx + kx, y + h, x + w - rx, y + h),
            ('L', x + rx, y + h), ('C', x + rx - kx, y + h, x, y + h - ry + ky, x, y + h - ry),
            ('L', x, y + ry), ('C', x, y + ry - ky, x + rx - kx, y, x + rx, y), ('Z',)]


def geometry(name):
    """[(ops, filled)] for one icon."""
    out = []
    for tag, at in load()[name]:
        f = lambda k, d=0.0: float(at.get(k, d))
        if tag == 'path':
            ops = _path(at['d'])
        elif tag == 'circle':
            ops = _ellipse(f('cx'), f('cy'), f('r'), f('r'))
        elif tag == 'ellipse':
            ops = _ellipse(f('cx'), f('cy'), f('rx'), f('ry'))
        elif tag == 'rect':
            ops = _rect(f('x'), f('y'), f('width'), f('height'), f('rx'), f('ry'))
        elif tag == 'line':
            ops = [('M', f('x1'), f('y1')), ('L', f('x2'), f('y2'))]
        elif tag in ('polyline', 'polygon'):
            pts = [float(v) for v in re.split(r'[\s,]+', at['points'].strip())]
            ops = [('M', pts[0], pts[1])] + [('L', pts[k], pts[k + 1]) for k in range(2, len(pts), 2)]
            if tag == 'polygon':
                ops.append(('Z',))
        else:
            continue
        out.append((ops, at.get('fill', 'none') not in ('none', '')))
    return out


def svg(name, stroke=2):
    """Inline SVG markup (for previews that did not load icons.js)."""
    kids = ''.join(f'<{tag} ' + ' '.join(f'{k}="{v}"' for k, v in at.items()) + '/>' for tag, at in load()[name])
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
            f'stroke-linejoin="round" width="100%" height="100%" style="display:block">{kids}</svg>')


def _pt(parent, x, y):
    etree.SubElement(parent, f'{A}pt', x=str(round(x * SCALE)), y=str(round(y * SCALE)))


def add(slide, name, left, top, size, color, weight=2.0, label=None):
    """One custom-geometry shape for the icon. left/top/size in EMU, colour 'RRGGBB'. Returns the shape."""
    from pptx.enum.shapes import MSO_SHAPE
    real = resolve(name)
    if real is None:
        raise KeyError(name)
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(left), int(top), int(size), int(size))
    sp = shape._element
    style = sp.find(f'{P}style')
    if style is not None:
        sp.remove(style)
    spPr = sp.spPr
    geom = spPr.find(f'{A}prstGeom')
    cust = etree.Element(f'{A}custGeom')
    for tag in ('avLst', 'gdLst', 'ahLst', 'cxnLst'):
        etree.SubElement(cust, f'{A}{tag}')
    etree.SubElement(cust, f'{A}rect', l='l', t='t', r='r', b='b')
    paths = etree.SubElement(cust, f'{A}pathLst')
    any_fill = False
    for ops, filled in geometry(real):
        path = etree.SubElement(paths, f'{A}path', w=str(24 * SCALE), h=str(24 * SCALE))
        if not filled:
            path.set('fill', 'none')
        any_fill |= filled
        for op in ops:
            if op[0] == 'M':
                _pt(etree.SubElement(path, f'{A}moveTo'), op[1], op[2])
            elif op[0] == 'L':
                _pt(etree.SubElement(path, f'{A}lnTo'), op[1], op[2])
            elif op[0] == 'C':
                bez = etree.SubElement(path, f'{A}cubicBezTo')
                for k in (1, 3, 5):
                    _pt(bez, op[k], op[k + 1])
            else:
                etree.SubElement(path, f'{A}close')
    geom.addprevious(cust)
    spPr.remove(geom)
    for old in spPr.findall(f'{A}solidFill') + spPr.findall(f'{A}noFill') + spPr.findall(f'{A}ln'):
        spPr.remove(old)
    fill = etree.SubElement(spPr, f'{A}solidFill' if any_fill else f'{A}noFill')
    if any_fill:
        etree.SubElement(fill, f'{A}srgbClr', val=color)
    ln = etree.SubElement(spPr, f'{A}ln', w=str(max(9525, round(size * weight / 24))), cap='rnd')
    etree.SubElement(etree.SubElement(ln, f'{A}solidFill'), f'{A}srgbClr', val=color)
    etree.SubElement(ln, f'{A}round')
    shape.name = label or f'icon:{real}'
    return shape


def add_path(slide, d, left, top, size, color, label, box=24):
    """A filled SVG path (one brand logo) as one custom-geometry shape. Every subpath goes into the same
    <a:path>, so the holes in letters and rings stay holes."""
    from pptx.enum.shapes import MSO_SHAPE
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(left), int(top), int(size), int(size))
    sp = shape._element
    style = sp.find(f'{P}style')
    if style is not None:
        sp.remove(style)
    spPr = sp.spPr
    geom = spPr.find(f'{A}prstGeom')
    cust = etree.Element(f'{A}custGeom')
    for tag in ('avLst', 'gdLst', 'ahLst', 'cxnLst'):
        etree.SubElement(cust, f'{A}{tag}')
    etree.SubElement(cust, f'{A}rect', l='l', t='t', r='r', b='b')
    path = etree.SubElement(etree.SubElement(cust, f'{A}pathLst'), f'{A}path', w=str(box * SCALE), h=str(box * SCALE))
    for op in _path(d):
        if op[0] == 'M':
            _pt(etree.SubElement(path, f'{A}moveTo'), op[1], op[2])
        elif op[0] == 'L':
            _pt(etree.SubElement(path, f'{A}lnTo'), op[1], op[2])
        elif op[0] == 'C':
            bez = etree.SubElement(path, f'{A}cubicBezTo')
            for k in (1, 3, 5):
                _pt(bez, op[k], op[k + 1])
        else:
            etree.SubElement(path, f'{A}close')
    geom.addprevious(cust)
    spPr.remove(geom)
    for old in spPr.findall(f'{A}solidFill') + spPr.findall(f'{A}noFill') + spPr.findall(f'{A}ln'):
        spPr.remove(old)
    etree.SubElement(etree.SubElement(spPr, f'{A}solidFill'), f'{A}srgbClr', val=color)
    etree.SubElement(etree.SubElement(spPr, f'{A}ln'), f'{A}noFill')
    shape.name = label
    return shape


def outline(spPr, d, view, filled=True):
    """Replace the shape's preset geometry with the SVG path `d`, `view` (x, y, w, h) mapping onto its box. A picture
    given an outline is cropped to it and stays a picture (Change Picture keeps the shape)."""
    geom = spPr.find(f'{A}prstGeom')
    cust = etree.Element(f'{A}custGeom')
    for tag in ('avLst', 'gdLst', 'ahLst', 'cxnLst'):
        etree.SubElement(cust, f'{A}{tag}')
    etree.SubElement(cust, f'{A}rect', l='l', t='t', r='r', b='b')
    vx, vy, vw, vh = view
    path = etree.SubElement(etree.SubElement(cust, f'{A}pathLst'), f'{A}path', w=str(round(vw * SCALE)), h=str(round(vh * SCALE)))
    if not filled:
        path.set('fill', 'none')
    for op in _path(d):
        if op[0] == 'M':
            _pt(etree.SubElement(path, f'{A}moveTo'), op[1] - vx, op[2] - vy)
        elif op[0] == 'L':
            _pt(etree.SubElement(path, f'{A}lnTo'), op[1] - vx, op[2] - vy)
        elif op[0] == 'C':
            bez = etree.SubElement(path, f'{A}cubicBezTo')
            for k in (1, 3, 5):
                _pt(bez, op[k] - vx, op[k + 1] - vy)
        else:
            etree.SubElement(path, f'{A}close')
    geom.addprevious(cust)
    spPr.remove(geom)
    return cust


def add_vector(shapes, d, left, top, width, height, view, label, fill=None, fill_alpha=1.0, stroke=None, stroke_alpha=1.0,
               weight=0.0, cap='round', join='round', dash=False):
    """One SVG path as a freeform: `view` is the viewBox (x, y, w, h) that maps onto the shape's box, `weight` the
    stroke width in EMU. Open strokes keep no fill (fill="none" on the path), closed areas fill."""
    from pptx.enum.shapes import MSO_SHAPE
    shape = shapes.add_shape(MSO_SHAPE.RECTANGLE, int(left), int(top), max(int(width), 1), max(int(height), 1))
    sp = shape._element
    style = sp.find(f'{P}style')
    if style is not None:
        sp.remove(style)
    spPr = sp.spPr
    outline(spPr, d, view, filled=fill is not None)
    for old in spPr.findall(f'{A}solidFill') + spPr.findall(f'{A}noFill') + spPr.findall(f'{A}ln'):
        spPr.remove(old)
    def colour(parent, hex_, alpha):
        clr = etree.SubElement(etree.SubElement(parent, f'{A}solidFill'), f'{A}srgbClr', val=hex_.upper())
        if alpha < 1:
            etree.SubElement(clr, f'{A}alpha', val=str(round(alpha * 100000)))
    if fill:
        colour(spPr, fill, fill_alpha)
    else:
        etree.SubElement(spPr, f'{A}noFill')
    if stroke and weight > 0:
        ln = etree.SubElement(spPr, f'{A}ln', w=str(round(weight)), cap={'round': 'rnd', 'square': 'sq'}.get(cap, 'flat'))
        colour(ln, stroke, stroke_alpha)
        if dash:
            etree.SubElement(ln, f'{A}prstDash', val='dash')
        etree.SubElement(ln, f'{A}round' if join == 'round' else f'{A}miter' if join == 'miter' else f'{A}bevel')
    else:
        etree.SubElement(etree.SubElement(spPr, f'{A}ln'), f'{A}noFill')
    shape.name = label
    return shape


# ---------- solid icons: Phosphor (MIT), fill and duotone ----------

WEIGHTS = ('fill', 'duotone')
_SOLID = None
SOLID_ALIASES = {  # Lucide names reports already use -> the Phosphor name
    'trending-up': 'trend-up', 'trending-down': 'trend-down', 'chart-column': 'chart-bar', 'badge-check': 'seal-check',
    'circle-check': 'check-circle', 'circle-alert': 'warning-circle', 'triangle-alert': 'warning', 'mail': 'envelope',
    'settings': 'gear', 'search': 'magnifying-glass', 'home': 'house', 'house': 'house', 'building-2': 'buildings',
    'dollar-sign': 'currency-dollar', 'won': 'currency-krw', 'badge-korean-won': 'currency-krw', 'phone': 'phone',
    'message-circle': 'chat-circle', 'calendar-days': 'calendar-dots', 'lightbulb': 'lightbulb', 'rocket': 'rocket-launch',
    'target': 'target', 'shield-check': 'shield-check', 'clock': 'clock', 'map-pin': 'map-pin', 'zap': 'lightning',
}


KO_SOLID = {  # Korean words whose Lucide icons Phosphor lacks or names differently (searched first)
    '원화': 'currency-krw', '원': 'currency-krw', '매출': 'chart-line-up trend-up currency-krw money',
    '돈': 'money coins wallet', '비용': 'receipt wallet calculator', '브랜드': 'tag seal-check', '서비스': 'storefront handshake',
    '재고': 'package archive', '계획': 'clipboard-text calendar-check', '절차': 'list-checks path', '로봇': 'robot',
    '모바일': 'device-mobile', '공유': 'share-network', '저장': 'floppy-disk', '삭제': 'trash', '지도': 'map-trifold',
    '여행': 'airplane-tilt suitcase-rolling', '건강': 'heartbeat', '장애': 'wheelchair', '식품': 'fork-knife',
    '매장': 'storefront', '정부': 'bank', '규정': 'scales gavel', '정책': 'scales', '선거': 'check-square',
    '투표': 'check-square', '시민': 'users-three', '민원': 'megaphone chats', '음악': 'music-notes', '진행': 'spinner',
    '통합': 'puzzle-piece', '비교': 'arrows-left-right scales', '질문': 'question', '도움': 'lifebuoy question',
    '키': 'key', '열쇠': 'key', '전략': 'strategy target', '목표': 'target flag', '성과': 'trophy medal',
}


def solid():
    global _SOLID
    if _SOLID is None:
        import gzip
        _SOLID = json.loads(gzip.decompress((HERE / 'phosphor' / 'phosphor.json.gz').read_bytes()))
    return _SOLID


def solid_resolve(name):
    name = str(name).strip()
    icons = solid()['icons']
    if name in icons:
        return name
    alias = SOLID_ALIASES.get(name) or SOLID_ALIASES.get(resolve(name) or '')
    return alias if alias in icons else None


def solid_search(query, n=24):
    """Phosphor names for a query in English or Korean: Korean words go through the Lucide list (KO), whose names
    are mostly Phosphor names too, then names and tags are matched."""
    words = [w for w in re.split(r'[\s,]+', str(query).lower()) if w]
    icons, tags = solid()['icons'], solid()['tags']
    scored = {}
    for w in words:
        terms = ([(w, 1.0)] + [(t, 1.0 - rank * 0.05) for rank, t in enumerate(KO_SOLID.get(w, '').split())]
                 + [(t, 0.9 - rank * 0.05) for rank, t in enumerate(KO.get(w, '').split())])
        for term, weight in terms:
            exact = solid_resolve(term)
            if exact and term != w:
                scored[exact] = scored.get(exact, 0) + 100 * weight
            for name in icons:
                s = 60 if term == name else 30 if term in name.split('-') else 15 if term in name else \
                    10 if term in tags.get(name, '').split() else 0
                if s:
                    scored[name] = scored.get(name, 0) + s * weight
    return [k for k, _ in sorted(scored.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))][:n]


def solid_suggest(name, n=3):
    import difflib
    return difflib.get_close_matches(str(name), list(solid()['icons']), n=n) or solid_search(name, n)


def solid_svg(name, weight='fill'):
    paths = solid()['icons'][solid_resolve(name)][weight]
    body = ''.join(f'<path d="{d}"' + (f' opacity="{o:g}"' if o < 1 else '') + '/>' for d, o in paths)
    return f'<svg viewBox="0 0 256 256" fill="currentColor" width="100%" height="100%" style="display:block">{body}</svg>'


def add_solid(slide, name, weight, left, top, size, color, label):
    """A Phosphor icon as filled freeforms: fill is one shape (all subpaths in one path, holes kept); duotone groups
    the 20 % tint under the outline."""
    real = solid_resolve(name)
    paths = solid()['icons'][real][weight]
    if weight == 'fill' or len(paths) == 1:
        d = ' '.join(p[0] for p in paths)
        shape = add_vector(slide.shapes, d, left, top, size, size, (0, 0, 256, 256), label, fill=color)
        return shape
    group = slide.shapes.add_group_shape()
    for i, (d, opacity) in enumerate(paths):
        add_vector(group.shapes, d, left, top, size, size, (0, 0, 256, 256), f'{label}-{i + 1}', fill=color, fill_alpha=opacity)
    group.name = label
    return group
