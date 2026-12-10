"""What there is to put on a slide: `pptkit html assets [--sheet folder]`.

Without --sheet, one screen of text: every part by what it is for, with its kinds and the command, so choosing a
part costs one call instead of reading the references. With --sheet, a sample deck of the drawn parts (decorations,
stickers, app screens, backdrops, marks) in the deck's accent, previewed to PNG and a contact sheet, so the user
can point at what they want. Everything in it is generated here: no network, no photo, no brand.
"""
from pathlib import Path


def catalog():
    from . import sketch
    from .html_backdrop import KINDS as BACKDROPS
    from .html_deco import DECO, STICKERS
    from .html_diagrams import KINDS as DIAGRAMS
    from .html_frameworks import KINDS as FRAMEWORKS
    from .html_panels import PATTERNS
    from .html_parts import FRAMES, brand_set, emoji_set
    from .html_portfolio import KINDS as PORTFOLIO
    from .html_ui import KINDS as SCREENS
    flags = len(list((Path(__file__).parent / 'flags' / '4x3').glob('*.png')))
    rows = [
        ('기호', [('icon', 'Lucide 선 2,151 + Phosphor 면 1,512', 'pptkit icons 검색어'),
                ('emoji', f'Fluent 이모지 {len(emoji_set()["emoji"]):,}(평면·3D)', 'pptkit html emoji 축하 --deck d.html'),
                ('flag', f'국기 {flags}', 'pptkit html flag 미국 --deck d.html'),
                ('brand', f'로고 {len(brand_set()):,}', 'pptkit html brand 노션')]),
        ('사람', [('person', 'Open Peeps · notionists · lorelei', 'pptkit html person 김민준 --deck d.html')]),
        ('장식', [('deco', ' '.join(DECO), 'pptkit html deco blob --width 400 --height 400')]),
        ('스티커', [('sticker', ' '.join(STICKERS), 'pptkit html sticker burst "NEW"')]),
        ('강조', [('mark', ' '.join(sketch.KINDS), 'pptkit html mark circle')]),
        ('화면', [('ui', ' '.join(SCREENS), 'pptkit html ui chat "나: 안녕하세요" "상담사: 네!"'),
                ('device', ' '.join(FRAMES), 'pptkit html device phone --screen 화면.png'),
                ('shot', '웹 페이지 캡처', 'pptkit html shot https://…')]),
        ('배경', [('backdrop', ' '.join(BACKDROPS), 'pptkit html backdrop mesh --deck d.html'),
                ('photo', 'CC0 사진 검색', 'pptkit html photo 회의 --deck d.html')]),
        ('도식', [('diagram', ' '.join(DIAGRAMS), 'pptkit html diagram process "조사|현황" "설계|안"'),
                ('flow·gantt·org·calendar', '업무 흐름·일정·조직·월간', 'pptkit html gantt 일정.csv'),
                ('infographic', 'pictogram harvey rating progress', 'pptkit html infographic pictogram 7/10'),
                ('framework', f'{len(FRAMEWORKS)}종(SWOT·3C·BMC·OKR …)', 'pptkit html frameworks 우선순위'),
                ('panels·facts', ' '.join(PATTERNS), 'pptkit html panels')]),
        ('포트폴리오', [('portfolio', ' '.join(PORTFOLIO), 'pptkit html portfolio')]),
        ('자료', [('pivot --emit', 'chart table cell map', 'pptkit pivot 매출.xlsx --rows 지역 --emit chart'),
                ('qr', 'QR 코드', 'pptkit html qr https://…'),
                ('video', '시연 영상', '<video data-pptx="video" src="demo.mp4">')]),
    ]
    out = ['pptkit html 부품: 모두 PowerPoint에서 편집되는 도형·글·그림이 됩니다. 색을 안 주면 덱의 강조색을 씁니다.']
    for group, parts in rows:
        out.append(f'[{group}] ' + ' / '.join(f'{name}: {kinds} ⇒ {example}' for name, kinds, example in parts))
    out.append('견본 장표로 보기: pptkit html assets --sheet 폴더 (장식·스티커·화면·배경을 덱 색으로 그려 PNG로)')
    return '\n'.join(out)


def _label(x, y, w, text, size=13, color='#4E5968', bold=True):
    return (f'<p data-pptx="text" style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;font-size:{size}px;line-height:1.3;'
            f'letter-spacing:0;color:{color};{"font-weight:700;" if bold else ""}">{text}</p>')


def _title(text, note):
    return (f'<h2 data-pptx="text" style="left:64px;top:34px;width:900px;font-size:28px;line-height:1.25;font-weight:700">{text}</h2>'
            + _label(64, 76, 1100, note, 14, '#4E5968', False))


def _slides(deck, accent):
    from .html_backdrop import backdrop
    from .html_deco import DECO, deco, sticker
    from .html_ui import ui
    from .sketch import mark
    slides = []
    cells = []
    for i, kind in enumerate(DECO):
        x, y = 64 + (i % 5) * 232, 116 + (i // 5) * 196
        h = 40 if kind == 'squiggle' else 140
        cells.append(deco(kind, x, y + (50 if kind == 'squiggle' else 0), 200, h, accent).split('\n', 1)[1]
                     + _label(x, y + 148, 200, kind))
    slides.append(_title('장식 deco', '덱 색으로 그리는 편집형 자유형 도형: 사진·숫자 뒤에 깔거나 빈 여백에') + ''.join(cells))
    st = [sticker('burst', 'NEW', 80, 140, color=accent), sticker('burst', 'D-7', 230, 150, color='#E64D2D', size=26),
          sticker('bubble', '이거 다음 주에 되나요?', 420, 140, color=accent),
          sticker('bubble', '네, 금요일에 열립니다', 760, 170, color=accent, tail='br', fill=accent),
          sticker('ribbon', 'BEST 2026', 90, 380, color='#E6A100'), sticker('stamp', '승인', 470, 340, color='#D92D20'),
          sticker('note', '질문은 마지막에 받습니다', 700, 340), sticker('pill', '진행 중', 1010, 370, color=accent),
          sticker('pill', '완료', 1010, 420, color='#12B76A', fill='#12B76A')]
    slides.append(_title('스티커 sticker', '글이 그대로 편집되는 딱지·말풍선·리본·도장·메모지·라벨, --tilt로 기울이기')
                  + ''.join(s.split('\n', 1)[1] for s in st))
    slides.append(
        ui('chat', ['-- 오늘 --', '상담사: 안녕하세요! 신청이 접수됐어요. @오전 9:41', '상담사: 확인까지 하루 정도 걸립니다.',
                    '나: 마감이 언제인가요? @오전 9:42', '상담사: 이번 주 금요일 오후 6시까지예요.', '나: 감사합니다!'], 64, 110, 360, 560, accent)
        + ui('notify', ['예약 알림|내일 오전 10시 상담|준비물: 신분증, 신청서 사본. 늦으면 대기 순서가 바뀔 수 있어요.|지금|calendar',
                        '배송|주문하신 상품이 출발했어요|오늘 도착 예정|10분 전|truck'], 460, 110, 380, accent=accent)
        + ui('dialog', ['정말 삭제할까요?', '삭제한 기록은 되돌릴 수 없어요.', '[취소]', '[삭제]'], 880, 120, 340, accent='#D92D20', icon='triangle-alert')
        + _title('화면 ui (1)', 'chat · notify · dialog: 받는 사람이 실제로 보는 것'))
    slides.append(
        ui('mail', ['안녕하세요, 신청해 주셔서 감사합니다.', '첫 모임은 3월 4일(화) 오후 7시에 열립니다. 아래 버튼으로 참석 여부를 알려 주세요.',
                    '[참석 여부 알리기]'], 64, 120, 640, accent=accent, subject='[안내] 첫 모임 일정', sender='운영팀', to='참가자', date='3월 2일')
        + ui('form', ['이름|홍길동', '이메일|~example@mail.com', '휴대폰|010-12|!번호를 끝까지 입력해 주세요', '[x] 개인정보 수집·이용 동의(필수)',
                      '[신청하기]'], 760, 120, 420, accent=accent, title='참가 신청')
        + _title('화면 ui (2)', 'mail · form'))
    slides.append(
        ui('post', ['오늘 첫 시범 운영을 마쳤습니다. 참여해 주신 분들께 감사드려요!', '다음 모집은 4월에 열립니다.'], 64, 120, 420, accent=accent,
           author='스튜디오', handle='@studio', time='2시간 전', likes='1,204', comments='88')
        + ui('search', ['서비스 비교 2026|example.com/review|기록 시간을 줄이는 서비스 다섯 가지를 실제로 써 보고 비교했습니다.',
                        '이렇게 바꿨더니 하루 40분 줄었다|blog.example.org/post/12|음성으로 기록하고 팀이 함께 확인하는 방식으로 바꾼 뒤의 변화',
                        '이용 안내(PDF)|example.org/guide|기록 항목과 작성 예시'], 540, 120, 660, accent=accent, query='기록 서비스')
        + _title('화면 ui (3)', 'post · search'))
    thumbs = []
    for i, (kind, dark) in enumerate((('mesh', False), ('spotlight', True), ('grain', False))):
        x = 64 + i * 392
        tag = backdrop(kind, deck, accent, dark, left=x, top=150, width=368, height=207).split('\n', 1)[1]
        thumbs.append(tag + _label(x, 368, 368, f'{kind}{" --dark" if dark else ""}'))
    marks = [mark('circle', 90, 470, 180, 70), _label(110, 492, 140, '핵심 숫자', 22, '#191F28'),
             mark('highlight', 330, 490, 200, 34), _label(340, 492, 200, '형광펜 문장', 22, '#191F28'),
             mark('arrow', 600, 460, 160, 90, direction='up-right'), mark('check', 830, 470, 70, 70), mark('cross', 940, 470, 70, 70),
             mark('underline', 1060, 520, 150, 20)]
    slides.append(_title('배경 backdrop · 강조 mark', '배경은 덱 색 PNG(장표 맨 앞), 강조 표시는 손으로 그린 듯한 자유형 선')
                  + ''.join(thumbs) + ''.join(marks))
    return slides


def sheet(folder, accent='#1F3A68'):
    """A sample deck of the drawn parts in `folder`, previewed; returns the contact sheet's path."""
    from types import SimpleNamespace
    from . import html_deck
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    deck = folder / 'assets.html'
    if not deck.is_file():
        html_deck.run(SimpleNamespace(html_action='init', out=deck, design='strategy'))
    text = deck.read_text(encoding='utf-8')
    head = text[:text.index('<section')]
    slides = _slides(deck, accent)
    deck.write_text(head + ''.join(f'<section class="slide strategy">{s}</section>' for s in slides) + '</body></html>',
                    encoding='utf-8')
    out = folder / 'assets.html-preview'
    html_deck._measure(deck, out)
    return out / 'contact-sheet.png'
