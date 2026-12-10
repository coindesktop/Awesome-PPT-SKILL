"""`pptkit html selftest`: one deck with every native part pptkit makes, built and rendered on this PC.

LibreOffice redraws some objects its own way (glued connectors above all), so a part that looks right there may not
in PowerPoint. This deck is the check on the real thing: each slide names what to look at in its speaker notes and in
selftest-checklist.md, and on Windows the slides are rendered by PowerPoint itself.
"""
import json
import shutil
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).parent / 'html_runtime'


def _t(text, x, y, w, cls='body', style=''):
    return f'<p data-pptx="text" class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;{style}">{text}</p>'


def _head(n, label, title):
    return (_t(f'SELFTEST {n:02d} / {label}', 64, 38, 900, 'label')
            + f'<h2 data-pptx="text" class="title" style="left:64px;top:82px;width:1150px;">{escape(title)}</h2>')


def _chart(cid, x, y, w, h, spec):
    return (f'<div data-pptx="chart" data-source="{cid}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div>'
            f'<script type="application/json" id="{cid}">{json.dumps(spec, ensure_ascii=False)}</script>')


def _slides(deck):
    from . import html_diagrams as hd
    from .html_parts import brands, emoji, flags, people, qr
    from .sketch import mark
    acc = '#164F46'
    s = []

    # 1. fonts
    c = _head(1, 'FONT', '글꼴: 이 줄은 상자 안에서 한 줄로 끝나야 합니다')
    c += '<div data-pptx="shape" style="left:64px;top:236px;width:640px;height:64px;background:#FFFFFF;border:1.5px solid #164F46"></div>'
    c += _t('보고서 본문 글은 이 정도 길이에서 줄이 바뀌지 않아야 합니다', 80, 252, 610, 'body', 'font-size:22px;line-height:32px')
    c += _t('Pretendard 보통 400 · 가나다라 ABC 123', 64, 340, 640, 'body', 'font-size:24px')
    c += _t('Pretendard 굵게 700 · 가나다라 ABC 123', 64, 390, 640, 'body', 'font-size:24px;font-weight:700')
    c += _t('1,321억 원', 760, 230, 460, 'metric', 'color:#164F46')
    c += _t('글꼴이 없으면 위 상자 안 글이 두 줄이 되거나 폭이 달라집니다. pptkit html fonts로 확인하세요.', 64, 520, 1100, 'detail')
    s.append((c, '첫 상자의 글이 한 줄로 상자 안에 들어가는가. 보통과 굵게가 구분되는가. 숫자 1,321억 원이 크게 보이는가.'))

    # 2. flow chart with glued connectors
    rows = [('요청 시작', '신청자', '', '시작'), ('구매 요청서 작성', '신청자', '', ''), ('요청 검토', '팀장', '', ''),
            ('예산 범위 안인가?', '팀장', '예:구매 진행, 아니오:재무 검토', '판단'),
            ('재무 검토', '재무팀', '승인:구매 진행, 반려:구매 요청서 작성', '판단'), ('구매 진행', '구매팀', '', ''),
            ('완료', '구매팀', '', '끝')]
    c = _head(2, 'FLOW', '흐름도: 상자를 옮기면 화살표가 따라와야 합니다')
    c += hd.flow([dict(zip(('label', 'lane', 'next', 'kind'), r)) for r in rows], top=170, height=480, accent=acc)
    s.append((c, '편집 모드에서 "요청 검토" 상자를 아래로 끌어 보세요. 들어오고 나가는 화살표가 끝이 붙은 채 따라오는가. '
                 '반려 화살표가 위로 돌아가 "구매 요청서 작성" 아래에 닿는가. 마름모 안 글이 마름모 밖으로 크게 넘치지 않는가. '
                 '상자 안 글을 고치면 상자 안에서 줄이 바뀌는가.'))

    # 3. connector shapes
    box = lambda i, x, y, label: (f'<div data-pptx="shape" id="st-{i}" style="left:{x}px;top:{y}px;width:150px;height:60px;'
                                  f'background:#FFFFFF;border:1.5px solid #1F3A68;border-radius:6px"></div>'
                                  f'<p data-pptx="text" data-in="st-{i}" class="detail" style="left:{x + 4}px;top:{y + 18}px;'
                                  f'width:142px;text-align:center">{label}</p>')
    c = _head(3, 'CONNECTOR', '연결선: 직선 · 꺾임 · U자 · 세로 우선 · 양쪽 화살표 · 점선')
    c += box('a', 80, 190, 'A') + box('b', 360, 190, 'B') + box('c', 640, 330, 'C') + box('d', 980, 330, 'D')
    c += box('e', 980, 540, 'E') + box('f', 360, 540, 'F')
    for n, a, b, extra in (('ab', 'a', 'b', ''), ('bc', 'b', 'c', ''), ('cd', 'c', 'd', 'data-arrow="both"'),
                           ('de', 'd', 'e', 'data-from-side="bottom" data-to-side="top"'),
                           ('ef', 'e', 'f', 'data-from-side="bottom" data-to-side="bottom" data-dash'),
                           ('fc', 'f', 'c', 'data-from-side="top" data-to-side="left"'),
                           ('fa', 'f', 'a', 'data-from-side="left" data-to-side="left"')):
        c += f'<div data-pptx="connector" id="st-{n}" data-from="st-{a}" data-to="st-{b}" {extra} style="color:#5B6570"></div>'
    s.append((c, 'A→B 직선, B→C 두 번 꺾임, C↔D 양쪽 화살표, D→E 아래로, E→F 아래로 도는 점선 U자, F→C 위로 갔다 오른쪽, '
                 'F→A 왼쪽으로 도는 U자. 미리보기(html-preview)와 같은 길로 그려졌는가. 화살촉이 상자 테두리에 닿는가.'))

    # 4. preset shapes and infographic parts
    c = _head(4, 'SHAPES', '기본 도형과 인포그래픽')
    c += hd.diagram('process', ['조사|현황', '설계|대안', '구축|개발', '확산|적용'], top=170, height=120, width=700, accent=acc)
    c += hd.harvey([0, 25, 50, 75, 100], left=820, top=190, size=40, accent=acc)
    c += hd.rating(4.5, left=820, top=270, size=36)
    c += hd.pictogram('7/10', left=64, top=360, size=44, accent=acc, label='10명 중 7명')
    c += hd.progress(72, left=64, top=500, width=560, accent=acc, label='달성률')
    for i, k in enumerate(['chevron', 'arrow-right', 'diamond', 'triangle', 'funnel', 'hexagon']):
        c += hd._shape(700 + i * 85, 430, 70, 60, '#2F6F9F', k)
    s.append((c, '하비 볼이 0·25·50·75·100으로 12시부터 시계 방향으로 채워졌는가. 별 4.5개(마지막 반쪽). 사람 아이콘 7개 진하게. '
                 '아래 줄 도형: 갈매기·오른쪽 화살표·마름모·삼각형·깔때기·육각형.'))

    # 5. icons and logos
    from . import icons
    c = _head(5, 'ICON', '아이콘: 선(Lucide) · 채움 · 듀오톤(Phosphor) · 로고')
    for row, (weight, names) in enumerate((('', ['users', 'chart-column', 'shield-check', 'calendar', 'mail', 'rocket']),
                                           ('fill', ['users', 'chart-bar', 'shield-check', 'calendar', 'envelope', 'rocket-launch']),
                                           ('duotone', ['users', 'chart-bar', 'shield-check', 'calendar', 'envelope', 'currency-krw']))):
        c += _t(['선', '채움', '듀오톤'][row], 64, 200 + row * 90, 100, 'detail')
        for i, name in enumerate(names):
            svg = icons.solid_svg(name, weight) if weight else icons.svg(icons.resolve(name))
            w = f' data-weight="{weight}"' if weight else ''
            c += (f'<i data-pptx="icon" data-icon="{name}"{w} style="position:absolute;left:{180 + i * 90}px;top:{190 + row * 90}px;'
                  f'width:52px;height:52px;display:block;color:#1F3A68">{svg}</i>')
    c += brands(['카카오톡', '네이버', 'notion', 'slack', 'python'], left=180, top=480, size=52, gap=38)
    s.append((c, '선 아이콘은 선, 채움은 면, 듀오톤은 옅은 면 위에 진한 윤곽. 달력의 숫자 칸·방패의 체크처럼 뚫린 곳이 뚫려 있는가. '
                 '아이콘을 눌러 채우기·선 색을 바꿀 수 있는가. 로고 다섯 개가 브랜드 색으로 보이는가.'))

    # 6. marks and vectors
    c = _head(6, 'MARK', '손그림 표시와 자유형')
    c += mark('highlight', 60, 212, 380, 44)
    c += _t('형광펜이 이 글 뒤에 깔려야 합니다', 64, 214, 700, 'subhead')
    c += _t('37%', 96, 320, 260, 'metric', 'color:#164F46')
    c += mark('circle', 100, 345, 210, 90)
    c += mark('arrow', 420, 330, 220, 110, direction='up-right')
    c += mark('box', 700, 300, 480, 120, color='#1F3A68', stroke=2.5)
    c += _t('상자 표시', 740, 340, 400, 'body')
    c += _t('목표 초과 달성', 64, 520, 400, 'body')
    c += mark('underline', 64, 520, 170, 32, double=True)
    c += mark('check', 700, 520, 34, 34, color='#164F46') + mark('cross', 760, 520, 32, 32)
    s.append((c, '형광펜이 글 뒤에 반투명하게 깔렸는가(글이 가려지지 않는가). 동그라미·화살표·밑줄이 손으로 그린 선처럼 끊김 없이 이어지는가. '
                 '선을 눌러 색과 두께를 바꿀 수 있는가.'))

    # 7. QR
    c = _head(7, 'QR', 'QR 코드: 휴대폰 카메라로 읽혀야 합니다')
    c += '<div data-pptx="shape" style="left:640px;top:150px;width:640px;height:520px;background:#164F46"></div>'
    c += qr('https://example.com/pptkit-selftest', left=820, top=230, size=280, label='휴대폰으로 찍어 보세요')
    c += qr('안녕하세요 pptkit 점검용 QR', left=120, top=230, size=240, color='#1F3A68', plate=False)
    s.append((c, '화면에 띄운 채 휴대폰 카메라로 두 QR을 비춰 보세요. 오른쪽은 https://example.com/pptkit-selftest, '
                 '왼쪽은 "안녕하세요 pptkit 점검용 QR"이 나와야 합니다. 어두운 배경 위 흰 판에서도 읽혀야 합니다.'))

    # 8. charts and table
    c = _head(8, 'CHART', '차트와 표: PowerPoint 차트·표로 편집되어야 합니다')
    c += _chart('st-col', 48, 160, 560, 300, {'type': 'combo', 'categories': ['1분기', '2분기', '3분기', '4분기'],
                                              'series': [{'name': '매출', 'values': [120, 135, 150, 171], 'color': acc},
                                                         {'name': '성장률', 'values': [8.1, 12.5, 11.1, 14.0], 'as': 'line',
                                                          'axis': 'right', 'numberFormat': '0.0"%"', 'color': '#E64D2D'}],
                                              'font': 'Pretendard', 'fontSize': 14, 'source': '점검용 가상 값', 'legend': 'top'})
    c += _chart('st-donut', 660, 160, 300, 300, {'type': 'doughnut', 'categories': ['국내', '해외'],
                                                 'series': [{'name': '비중', 'values': [62, 38]}], 'font': 'Pretendard', 'fontSize': 14, 'source': '점검용 가상 값'})
    c += ('<table data-pptx="table" style="left:64px;top:500px;width:1150px;height:150px;font-size:16px">'
          '<tr><th rowspan="2" style="background:#E8EEEA;padding:6px">구분</th><th colspan="2" style="background:#E8EEEA;padding:6px">2026</th></tr>'
          '<tr><th style="background:#F3F6F4;padding:6px">상반기</th><th style="background:#F3F6F4;padding:6px">하반기</th></tr>'
          '<tr><td style="padding:6px">매출</td><td style="padding:6px;text-align:right">255억</td><td style="padding:6px;text-align:right">321억</td></tr></table>')
    s.append((c, '차트를 눌러 "데이터 편집"이 열리는가. 왼쪽은 막대(매출)와 빨간 꺾은선(성장률)이 함께 있고 성장률 눈금이 오른쪽 축(%)에 있는가. 꺾은선 숫자가 흰 상자 위에 읽히는가. 도넛 두 조각. 표의 "구분"은 두 행, "2026"은 두 열에 걸쳐 병합되었는가.'))

    # 9. map
    c = _head(9, 'MAP', '지도: 시도별 색칠과 지점 버블')
    spec = {'map': 'korea-sido', 'values': {'서울': 120, '경기': 98, '부산': 41, '대구': 30, '광주': 18, '제주': 9, '강원': 12},
            'unit': '억 원', 'source': '점검용 가상 값'}
    points = {'map': 'korea-sido', 'points': {'서울': 40, '부산': 22, '천안': 15, '평택': 9}, 'source': '점검용 가상 값'}
    c += (f'<div data-pptx="map" data-source="st-map" style="left:64px;top:150px;width:520px;height:520px"></div>'
          f'<script type="application/json" id="st-map">{json.dumps(spec, ensure_ascii=False)}</script>')
    c += (f'<div data-pptx="map" data-source="st-pts" style="left:660px;top:150px;width:520px;height:520px"></div>'
          f'<script type="application/json" id="st-pts">{json.dumps(points, ensure_ascii=False)}</script>')
    s.append((c, '지도는 그룹을 풀면 시도마다 도형이고 색을 바꿀 수 있는가. 울릉도·독도 상자, 범례, 오른쪽 지도의 버블 크기 순서(서울이 가장 큼).'))

    # 10. pictures
    c = _head(10, 'PICTURE', '그림: 사람 · 이모지 · 국기 (투명 배경 PNG)')
    c += people(['김민준', '이서연'], deck, left=64, top=190, size=150, gap=40, across=True, circle=True)
    c += people(['박지훈', '최유나'], deck, left=440, top=190, size=150, gap=40, across=True, circle=True, style='notionists')
    c += emoji(['축하', '성장', '아이디어', '목표'], deck, left=64, top=430, size=96, gap=40, across=True)
    c += flags(['한국', '미국', '일본', '베트남'], deck, left=640, top=450, size=64, across=True)
    s.append((c, '사람 그림이 원 안에 잘려 보이는가(네모 흰 배경이 없어야 함). 이모지·국기 배경이 투명한가. 그림을 눌러 대체 텍스트가 이름으로 들어 있는가.'))

    # 11-12. animation and morph
    c = _head(11, 'MOTION', '애니메이션: 클릭할 때마다 하나씩 나타나야 합니다')
    c += ('<div data-pptx="shape" id="st-morph" style="left:64px;top:200px;width:240px;height:140px;background:#164F46;'
          'border-radius:12px"></div>')
    for i, (anim, text) in enumerate((('fade', '1. 서서히 나타나기(fade)'), ('wipe', '2. 왼쪽부터 닦아 내기(wipe)'),
                                       ('rise', '3. 아래에서 떠오르기(rise)'))):
        c += _t(text, 380, 200 + i * 70, 700, 'subhead', '').replace('<p ', f'<p data-anim="{anim}" ', 1)
    c += (_t('4. 이 두 줄은 한 번에(appear)', 380, 420, 700, 'body').replace('<p ', '<p data-anim="appear" data-step="9" ', 1)
          + _t('   같은 클릭에 함께 나타납니다', 380, 460, 700, 'body').replace('<p ', '<p data-anim="appear" data-step="9" ', 1))
    s.append((c, '슬라이드 쇼에서 클릭할 때마다 1→2→3→4 순서로 나타나는가. 4의 두 줄은 한 번에. 장 전환은 서서히(fade).'))
    c = _head(12, 'MORPH', '모프: 앞 장의 초록 상자가 미끄러지듯 커져야 합니다')
    c += ('<div data-pptx="shape" id="st-morph" style="left:560px;top:180px;width:640px;height:420px;background:#164F46;'
          'border-radius:24px"></div>')
    s.append((c, '11장에서 12장으로 넘길 때 초록 상자가 움직이며 커지는가(모프, PowerPoint 2019·365). 이전 버전은 서서히 바뀌면 정상.'))

    # 13. characters PowerPoint must draw: symbols, 한자, emoji, Korean wrapping at spaces
    c = _head(13, 'GLYPH', '글자: 네모(□)나 물음표로 보이는 글자가 없어야 합니다')
    rows = [('기호', '⚠ 주의 · ✔ 완료 · ☐ 미완 · ※ 참고 · → ↑ ↓ · ① ② ③ · ★ ☆ · ● ○ ▶'),
            ('한자', '前年 對比 · 株式會社 · 營業利益'), ('이모지', '👍 🚀 🇰🇷 ✅ ❌'), ('숫자', '1,321억 원 · −12.5% · ±3%p · 2026.12.04')]
    for i, (k, v) in enumerate(rows):
        c += _t(k, 64, 190 + i * 64, 120, 'body', 'font-size:20px;font-weight:700;color:#164F46')
        c += _t(v, 190, 190 + i * 64, 1020, 'body', 'font-size:24px;line-height:34px')
    c += '<div data-pptx="shape" style="left:64px;top:470px;width:440px;height:150px;background:#FFFFFF;border:1.5px solid #164F46"></div>'
    c += _t('당일 수확한 제철 식재료를 소량으로 받아보는 정기 구독 서비스는 1인 가구에게 가장 반응이 좋았습니다', 84, 488, 400,
            'body', 'font-size:22px;line-height:32px')
    c += _t('왼쪽 상자의 줄은 띄어쓰기에서 바뀌어야 합니다(낱말 가운데에서 끊기지 않음).', 560, 500, 640, 'detail')
    s.append((c, '네 줄의 모든 글자가 네모(□)나 물음표 없이 보이는가(기호·한자·이모지는 Windows 글꼴로 지정됨). '
                 '아래 상자의 줄이 "식재/료"처럼 낱말 가운데가 아니라 띄어쓰기에서 바뀌는가. 한글에 빨간 맞춤법 밑줄이 없는가.'))

    # 14. links: a run inside text, a whole text box, a shape, a logo (portfolios, proposals handed in as PDF)
    c = _head(14, 'LINK', '링크: 슬라이드 쇼와 PDF에서 누르면 열려야 합니다')
    c += _t('글 안의 링크: <a href="https://example.com/portfolio" style="color:#164F46;font-weight:700">example.com/portfolio</a>'
            ' (초록 글자 그대로, 파랗게 바뀌지 않음)', 64, 200, 1150, 'body', 'font-size:24px;line-height:34px')
    c += _t('글 상자 전체: me@example.com', 64, 270, 700, 'body', 'font-size:24px').replace('<p ', '<p data-href="mailto:me@example.com" ', 1)
    c += ('<div data-pptx="shape" data-href="https://example.com/case" style="left:64px;top:350px;width:300px;height:120px;'
          'background:#164F46;border-radius:12px"></div>')
    c += _t('도형을 누르면 열림', 84, 394, 260, 'body', 'font-size:22px;color:#FFFFFF;font-weight:700')
    c += brands(['github'], 420, 370, 80).replace('data-pptx="brand"', 'data-pptx="brand" data-href="https://github.com"')
    s.append((c, '슬라이드 쇼에서 네 곳(글 안의 링크, 메일 주소, 초록 도형, GitHub 로고)을 누르면 브라우저·메일 프로그램이 열리는가. '
                 '글 안의 링크가 초록색 그대로인가(PowerPoint 2019·365, 그 이전 버전은 파랗게 보여도 정상). '
                 '파일 > 내보내기 > PDF로 저장한 뒤 PDF에서도 같은 네 곳이 열리는가.'))

    # 15. a video: the demo a talk plays instead of a live site (the clip is a 3-second generated test pattern)
    shutil.copyfile(HERE / 'selftest-clip.mp4', deck.with_name('selftest-clip.mp4'))
    c = _head(15, 'VIDEO', '동영상: 슬라이드 쇼에서 누르면 재생되어야 합니다')
    c += ('<video data-pptx="video" src="selftest-clip.mp4" aria-label="3초 점검 영상" '
          'style="left:64px;top:190px;width:640px;height:360px"></video>')
    c += _t('색 막대가 3초 동안 움직이면 정상입니다. 시연 영상을 이렇게 넣습니다.', 750, 200, 460, 'detail')
    s.append((c, '편집 화면에서 영상 자리에 그림(첫 장면이나 재생 표시)과 재생 막대가 보이는가. 슬라이드 쇼에서 영상을 누르면 '
                 '색 막대가 3초 동안 재생되는가. 파일 > 정보에 "미디어 호환성" 경고가 없는가.'))

    # 16. motion: entrances, a cascade, a typewriter, emphasis, a path and an exit, each on its click
    c = _head(16, 'MOTION', '모션: 클릭할 때마다 아래 번호 순서대로 움직여야 합니다')
    card = lambda i, x, y, label, attrs, bg='#164F46': (
        f'<div data-pptx="shape" id="mo-{i}" {attrs} style="left:{x}px;top:{y}px;width:220px;height:84px;background:{bg};border-radius:14px"></div>'
        + _t(label, x, y + 26, 220, 'body', f'font-size:20px;color:#FFFFFF;font-weight:700;text-align:center').replace('<p ', f'<p data-in="mo-{i}" {attrs} ', 1))
    c += card('fly', 64, 190, '① 왼쪽에서 날아옴', 'data-anim="fly" data-dir="left" data-step="1"')
    c += card('zoom', 314, 190, '② 확대되며 나타남', 'data-anim="zoom" data-step="2"')
    c += card('a', 564, 190, '③ 서서히', 'data-anim="fade" data-step="3"')
    c += card('b', 814, 190, '③ 0.2초 뒤 이어서', 'data-anim="fade" data-step="3+" data-delay="200"')
    c += _t('④ 한 글자씩 써지는 문장입니다', 64, 310, 900, 'body', 'font-size:26px;font-weight:700').replace('<p ', '<p data-anim="type" data-step="4" ', 1)
    c += card('pulse', 64, 380, '⑤ 한 번 반짝', 'data-emph="pulse" data-emph-step="5"', '#C93D1D')
    c += card('dim', 314, 380, '⑥ 흐려진 채로', 'data-emph="dim" data-emph-step="6"', '#C93D1D')
    c += card('exit', 564, 380, '⑧ 사라짐', 'data-exit="fade" data-exit-step="8"', '#C93D1D')
    c += ('<div data-pptx="shape" data-path="M0 0 C300 -90 700 -90 1000 0" data-path-step="7" '
          'style="left:64px;top:560px;width:56px;height:56px;background:#E64D2D;border-radius:28px"></div>')
    c += _t('⑦ 빨간 점이 곡선을 따라 오른쪽 끝까지', 140, 572, 700, 'body', 'font-size:20px')
    s.append((c, '슬라이드 쇼에서 클릭할 때마다 ①부터 ⑧까지 번호 순서대로 움직이는가(③은 클릭 한 번에 두 장이 차례로). '
                 '④는 한 글자씩 나타나는가. ⑦의 점이 곡선을 따라 오른쪽으로 가서 멈추는가. '
                 '애니메이션 창(애니메이션 > 애니메이션 창)의 효과 이름이 날아오기·확대/축소·밝기 변화·나타내기·펄스·투명·이동 경로·밝기 변화로 보이는가.'))
    # 17. drawn assets: turned stickers (shape and text about one centre), see-through decorations, an app screen
    from .html_deco import deco, sticker
    from .html_ui import ui
    c = _head(17, 'ASSETS', '기울인 스티커·투명한 장식·앱 화면')
    c += deco('blob', 560, 420, 300, 250, acc, layers=2).split('\n', 1)[1] + deco('dots', 64, 560, 300, 110, acc).split('\n', 1)[1]
    c += ''.join(p.split('\n', 1)[1] for p in (sticker('stamp', '승인', 120, 200, color='#D92D20'), sticker('burst', 'NEW', 330, 190, color=acc),
                                              sticker('note', '메모지 글은 종이와 함께 기울어집니다', 500, 190, width=240, tilt=-6),
                                              sticker('bubble', '말풍선 꼬리는 오른쪽 아래', 120, 400, color=acc, tail='br')))
    c += ui('chat', ['상담사: 신청이 접수됐어요. @오전 9:41', '나: 감사합니다!'], 900, 220, 320, 330, acc).split('\n', 1)[1]
    s.append((c, '도장(-12°)·별 딱지(-8°)·메모지(-6°)가 기울어 있고, 각 글이 도형 가운데에서 함께 기울었는가(도형을 돌리면 글은 따로 선택된다). '
                 '가운데 아래 덩어리 두 겹이 비쳐 보이고, 점 무늬가 둥근 점으로 보이는가. 대화 화면의 말풍선 안에 글이 한 줄로 들어가는가.'))
    # 18. pictures cut to an outline (still pictures), a toned copy, struck-through text
    from .html_frame import frame
    photo = deck.with_name(deck.stem + '.assets') / 'assets' / 'editorial-architecture.png'
    c = _head(18, 'PHOTO SHAPES', '모양으로 자른 사진·덱 색 사진·취소선')
    c += ''.join(frame(k, photo, deck, x, 190, 220, 300, back=14 if k == 'arch' else None, color=acc,
                       tone_mode='duotone' if k == 'circle' else None).split('\n', 1)[1]
                 for k, x in (('arch', 64), ('circle', 330), ('blob', 596)))
    c += ui('checklist', ['[x] 끝난 일에는 취소선', '[ ] 남은 일은 그대로'], 880, 200, 340, accent=acc, title='체크리스트').split('\n', 1)[1]
    s.append((c, '왼쪽부터 아치(뒤에 옅은 테두리)·원(초록 계열 두 색)·덩어리 모양으로 사진이 잘렸는가. 사진을 선택하고 '
                 '마우스 오른쪽 > 그림 바꾸기로 다른 사진을 넣어도 모양이 그대로인가. 체크리스트의 끝난 일에 취소선이 그어졌는가.'))
    # 19. charts placed by numbers: a scatter with quadrant axes, bubbles, a radar, a pie
    c = _head(19, 'CHARTS 2', '산점도·버블·방사형·원형 차트')
    c += _chart('st-scatter', 48, 160, 420, 300, {'type': 'scatter', 'source': '점검용', 'xLabel': '성장률(%)', 'yLabel': '점유율',
                                                   'cross': [10, 1.0], 'xFormat': '0"%"', 'yFormat': '0.0',
                                                   'series': [{'name': '사업', 'points': [[4, 1.6], [14, 1.4], [16, 0.5], [6, 0.4]],
                                                               'labels': ['가', '나', '다', '라']}]})
    c += _chart('st-bubble', 480, 160, 380, 300, {'type': 'bubble', 'source': '점검용', 'series': [{'name': '시장', 'points': [[12, 4.2, 320], [30, 2.1, 540], [22, 3.4, 150]],
                                                                                              'labels': ['A', 'B', 'C']}]})
    c += _chart('st-radar', 880, 150, 360, 320, {'type': 'radar', 'source': '점검용', 'categories': ['품질', '가격', '속도', '지원', '확장'], 'maxValue': 5,
                                                  'majorUnit': 1, 'fill': True, 'series': [{'name': '자사', 'values': [4.5, 3.2, 4.0, 3.8, 4.6]},
                                                                                           {'name': '경쟁', 'values': [3.6, 4.4, 3.1, 3.0, 3.5]}]})
    c += _chart('st-pie', 64, 480, 300, 200, {'type': 'pie', 'source': '점검용', 'categories': ['국내', '해외'], 'legend': 'right',
                                               'series': [{'name': '매출', 'values': [70, 30]}]})
    s.append((c, '산점도의 두 회색 축이 10%와 1.0에서 만나 네 칸으로 나뉘고 숫자는 왼쪽·아래 가장자리에 있는가. 점마다 가~라 이름이 붙었는가. '
                 '버블 크기가 C < A < B 순인가. 방사형 두 면이 비쳐 보이는가. 차트를 오른쪽 클릭 > 데이터 편집으로 값을 고칠 수 있는가.'))
    return s


def selftest(out_dir='pptkit-selftest', render=True):
    from .html_deck import _assemble, _measure, render_pptx
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    deck, assets = out / 'selftest.html', out / 'selftest.assets'
    if not assets.exists():
        shutil.copytree(HERE / 'system', assets, ignore=shutil.ignore_patterns('examples', 'showcase', 'components'))
    deck.write_text('', encoding='utf-8')  # the picture helpers place their PNGs next to it
    slides = _slides(deck)
    a = 'selftest.assets/'
    moves = {10: 'fade', 11: 'morph'}  # slides 11 and 12 (0-based index)
    body = ''.join(f'<section class="slide strategy"' + (f' data-transition="{moves[i]}"' if i in moves else '')
                   + f'>{c}<aside data-notes>확인할 것: {escape(n)}</aside></section>' for i, (c, n) in enumerate(slides))
    deck.write_text(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>pptkit 점검</title>'
                    f'<link rel="stylesheet" href="{a}tokens.css"><link rel="stylesheet" href="{a}system.css"></head><body>{body}'
                    f'<script src="{a}chart.umd.js"></script><script src="{a}charts.js"></script><script src="{a}icons.js"></script>'
                    f'<script src="{a}maps.js"></script><script src="{a}connectors.js"></script></body></html>', encoding='utf-8')
    data = _measure(deck, out / 'html-preview')
    pptx = out / 'selftest.pptx'
    report = _assemble(data, pptx)
    lines = ['# pptkit 점검 목록', '',
             'selftest.pptx를 PowerPoint로 열고 장마다 아래를 확인합니다. 이상한 장은 번호와 함께 화면을 캡처해 알려 주세요.', '']
    lines += [f'{i}. {n}' for i, (_, n) in enumerate(slides, 1)]
    (out / 'selftest-checklist.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    msg = [f'점검용 덱 {report["slides"]}장 → {pptx}', f'HTML 미리보기 → {out / "html-preview" / "contact-sheet.png"}',
           f'확인 목록 → {out / "selftest-checklist.md"}']
    if render:
        engine = 'powerpoint' if sys.platform == 'win32' else 'libreoffice'
        try:
            render_pptx(pptx, out / engine)
            msg.append(f'{"PowerPoint" if engine == "powerpoint" else "LibreOffice(참고용, PowerPoint 아님)"} 렌더 → '
                       f'{out / engine / "contact-sheet.png"}')
        except Exception as exc:  # the deck is still worth opening by hand
            msg.append(f'렌더하지 못했습니다({str(exc)[:160]}). selftest.pptx를 직접 열어 확인하세요.')
    from .html_fonts import status
    msg.append(status(pptx))
    msg.append('PowerPoint에서 2장 상자를 끌어 화살표가 따라오는지, 7장 QR이 휴대폰으로 읽히는지, 13장 글자가 네모로 '
               '깨지지 않는지, 14장 링크가 열리는지, 15장 영상이 재생되는지, 16장 모션이 순서대로 움직이는지, '
               '17장 스티커가 글과 함께 기울었는지, 18장 사진 모양이 그림 바꾸기 뒤에도 남는지, 19장 산점도 축이 사분면으로 만나는지는 '
               '직접 확인해야 합니다.')
    return '\n'.join(msg)
