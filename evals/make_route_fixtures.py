"""Builds the inputs of evals 12-20 (the newer skill routes). Every name, number and answer here is made up (가상).

    python evals/make_route_fixtures.py

- data/survey/edu_survey.csv: a Google Forms export in Korean (timestamps like "2026. 11. 20 오후 4:12:33",
  an e-mail column that must never reach a slide), three sessions of a fictional workshop.
- data/brand/logo.png: a fictional company mark for the theme-from-logo route.
- data/review_v2.pptx: review.pptx after a fictional team lead edited it in PowerPoint and left comments.
"""
import csv
import random
import shutil
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation

DATA = Path(__file__).parent / 'data'

SESSIONS = [('2026-11-06', 11), ('2026-11-13', 12), ('2026-11-20', 13)]
TEAMS = ['영업', '마케팅', '운영', '재무', '개발']
HELPFUL = ['피벗 표 만들기', '조건부 서식', '함수 묶어 쓰기', '차트 고르기']
NEXT = ['파워 쿼리', '대시보드', '매크로 기초', '데이터 정리', '보고서 문장']
GOOD = ['실습 파일을 바로 써 볼 수 있어서 좋았습니다', '예제가 실제 업무와 비슷해서 이해가 잘 됐어요',
        '속도가 조금 빨랐지만 자료가 친절했습니다', '피벗을 처음 제대로 써 봤습니다', '질문할 시간이 더 있었으면 좋겠어요',
        '단축키 정리가 특히 도움이 됐습니다', '두 시간은 조금 짧았어요', '']


def survey():
    rnd = random.Random(22)
    head = ['타임스탬프', '이메일 주소', '소속 팀', '전반적인 만족도', '강사 설명은 이해하기 쉬웠나요?',
            '가장 도움이 된 세션', '다음에 듣고 싶은 주제 (복수 선택)', '좋았던 점이나 아쉬운 점을 자유롭게 적어 주세요']
    rows, k = [], 0
    for day, n in SESSIONS:
        y, m, d = (int(x) for x in day.split('-'))
        for _ in range(n):
            k += 1
            h, mi, s = rnd.randint(16, 18), rnd.randint(0, 59), rnd.randint(0, 59)
            stamp = f'{y}. {m}. {d} 오후 {h - 12}:{mi:02d}:{s:02d}'
            late = day == SESSIONS[-1][0]  # the last session ran better: the eval asks for it on its own slide
            rows.append([stamp, f'trainee{k:02d}@example.com', rnd.choice(TEAMS),
                         rnd.choice([4, 5, 5] if late else [3, 4, 4, 5]), rnd.choice([4, 5] if late else [3, 4, 5]),
                         rnd.choice(HELPFUL), ', '.join(rnd.sample(NEXT, rnd.randint(1, 3))), rnd.choice(GOOD)])
    out = DATA / 'survey' / 'edu_survey.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([head] + rows)
    return out


def logo():
    img = Image.new('RGB', (480, 160), '#FFFFFF')
    g = ImageDraw.Draw(img)
    g.ellipse((24, 24, 136, 136), fill='#1F5FAD')
    g.rectangle((70, 60, 90, 136), fill='#FFFFFF')
    g.rounded_rectangle((164, 52, 456, 76), 8, fill='#1F5FAD')
    g.rounded_rectangle((164, 92, 360, 112), 8, fill='#F2A33A')
    out = DATA / 'brand' / 'logo.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def _say(shape, old, new):
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            r.text = r.text.replace(old, new)


P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
M = 'http://schemas.microsoft.com/office/powerpoint/2018/8/main'


def review_v2():
    """The team lead's copy: two words changed, one slide dropped, one line added, two comments."""
    prs = Presentation(DATA / 'review.pptx')
    s = list(prs.slides)
    _say(s[0].shapes[1], '2026년 10월', '2026년 11월')
    _say(s[2].shapes[2], '9월 둘째 주', '9월 둘째·셋째 주')
    tf = s[5].shapes[1].text_frame
    tf.add_paragraph().text = '가격 정책 실험'
    ids = prs.slides._sldIdLst
    drop = ids[3]  # 분기 요약
    prs.part.drop_rel(drop.rId)
    ids.remove(drop)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / 'v2.pptx'
        prs.save(tmp)
        issues, mau = (str(sl.part.partname).lstrip('/').replace('slides/', 'slides/_rels/') + '.rels'
                       for sl in list(prs.slides)[2:4])  # python-pptx keeps the old part names
        parts = {
            'ppt/commentAuthors.xml': f'<p:cmAuthorLst xmlns:p="{P}"><p:cmAuthor id="0" name="가상 팀장" initials="팀" lastIdx="1" clrIdx="0"/></p:cmAuthorLst>',
            'ppt/comments/comment1.xml': (f'<p:cmLst xmlns:p="{P}"><p:cm authorId="0" dt="2026-11-02T09:30:00.000" idx="1">'
                                          '<p:pos x="10" y="10"/><p:text>상자 세 개가 겹쳐 보여요. 정리해 주세요</p:text></p:cm></p:cmLst>'),
            'ppt/authors.xml': f'<p188:authorLst xmlns:p188="{M}"><p188:author id="{{A1}}" name="가상 팀장" initials="팀" userId="x" providerId="None"/></p188:authorLst>',
            'ppt/comments/modernComment_104_0.xml': (
                f'<p188:cmLst xmlns:p188="{M}" xmlns:a="{A}"><p188:cm id="{{C1}}" authorId="{{A1}}" created="2026-11-02T09:40:00.000">'
                '<p188:txBody><a:bodyPr/><a:p><a:r><a:t>최신 분기(kpi_quarterly.csv) 숫자로 바꿔 주세요</a:t></a:r></a:p></p188:txBody></p188:cm></p188:cmLst>'),
        }
        rels = {'ppt/_rels/presentation.xml.rels': [('http://schemas.openxmlformats.org/officeDocument/2006/relationships/commentAuthors', 'commentAuthors.xml'),
                                                     ('http://schemas.microsoft.com/office/2018/10/relationships/authors', 'authors.xml')],
                issues: [('http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments', '../comments/comment1.xml')],
                mau: [('http://schemas.microsoft.com/office/2018/10/relationships/comments', '../comments/modernComment_104_0.xml')]}
        types = {'/ppt/commentAuthors.xml': 'application/vnd.openxmlformats-officedocument.presentationml.commentAuthors+xml',
                 '/ppt/comments/comment1.xml': 'application/vnd.openxmlformats-officedocument.presentationml.comments+xml',
                 '/ppt/authors.xml': 'application/vnd.ms-powerpoint.authors+xml',
                 '/ppt/comments/modernComment_104_0.xml': 'application/vnd.ms-powerpoint.comments+xml'}
        out = DATA / 'review_v2.pptx'
        with zipfile.ZipFile(tmp) as z, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as w:
            for item in z.infolist():
                data = z.read(item.filename)
                if item.filename in rels or item.filename == '[Content_Types].xml':
                    data = data.decode('utf-8')
                    for k, (kind, target) in enumerate(rels.get(item.filename, [])):
                        data = data.replace('</Relationships>', f'<Relationship Id="rIdC{k}" Type="{kind}" Target="{target}"/></Relationships>')
                    if item.filename == '[Content_Types].xml':
                        data = data.replace('</Types>', ''.join(f'<Override PartName="{n}" ContentType="{t}"/>' for n, t in types.items()) + '</Types>')
                w.writestr(item, data)
            for name, xml in parts.items():
                w.writestr(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + xml)
    return out


if __name__ == '__main__':
    for path in (survey(), logo(), review_v2()):
        print(path.relative_to(DATA.parent.parent))
