"""html outline · html slides · html learn: reading, reordering and learning from a deck without rebuilding it."""
import json
import re
import shutil
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / 'pptkit' / 'html_runtime' / 'system' / 'examples'


def test_outline_lists_slides_and_shows_one_without_its_svg_paths():
    from pptkit.html_outline import find, show, summary, text
    deck = EXAMPLES / 'lecture.html'
    head = summary(deck)
    assert 'lecture.html · 6장' in head and 'S4' in head and '모션 4' in head and 'QR 1' in head
    one = show(deck, '1')
    assert 'SVG 6.1KB 생략' in one and 'M10.5 12C' not in one and '진짜 문제 찾기' in one
    assert len(one) < len(deck.read_text(encoding='utf-8')) / 10
    assert find(deck, '과거형으로').startswith('S4 장')
    assert text(deck).splitlines()[0].startswith('S1 워크숍')
    with pytest.raises(ValueError, match='없는 장'):
        show(deck, '9')


def test_slides_reorder_drop_and_duplicate(tmp_path):
    from pptkit.html_outline import info
    from pptkit.html_slides import rearrange
    deck = tmp_path / 'deck.html'
    shutil.copy(EXAMPLES / 'lecture.html', deck)
    out = rearrange(deck, order='1,3,2,4-')
    assert '(원래 S3)' in out and (tmp_path / 'deck.html.bak').is_file()
    page = deck.read_text(encoding='utf-8')
    assert re.findall(r'data-field="slide-number"[^>]*>(\d+)<', page) == ['2', '3', '4', '5', '6']
    assert [s['title'] for s in info(deck)[1]][1] == '좋은 질문은 과거의 행동을 묻습니다'
    with pytest.raises(ValueError, match='빠진 장'):
        rearrange(deck, order='1,2')

    report = tmp_path / 'report.html'
    shutil.copy(EXAMPLES / 'report.html', report)
    rearrange(report, dup='4', drop='2', out=tmp_path / 'r2.html')
    page = (tmp_path / 'r2.html').read_text(encoding='utf-8')
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids)) and 'part-2-2' in ids  # the copy and its chart data have their own ids
    assert len(info(tmp_path / 'r2.html')[1]) == 6


def _slide(*items):
    return [dict(name=n, box=[0, 0, 100, 40], text=t, runs=[[t, size, False, None]]) for n, t, size in items]


def test_learn_keeps_edits_that_repeat():
    from pptkit.html_learn import habits, observe
    old = [_slide(('text-1', '분기 매출이 지난해보다 크게 늘었습니다', 30), ('text-2', '첫째 근거 문장입니다 길게', 14),
                  ('vector-3', None, None)),
           _slide(('text-1', '두 번째 장 제목입니다 꽤 깁니다', 30), ('text-2', '둘째 근거 문장입니다 길게', 14),
                  ('vector-3', None, None))]
    new = [_slide(('text-1', '분기 매출 증가', 26), ('text-2', '첫째 근거 문장입니다 길게', 16)),
           _slide(('text-1', '두 번째 장', 26), ('text-2', '둘째 근거 문장입니다 길게', 18))]
    for slide in old:
        slide[2].pop('text'), slide[2].pop('runs')
    found = {h['key']: h['value'] for h in habits(observe(old, new))}
    assert found == {'body_min_pt': 16, 'title_max_pt': 26, 'text_ratio': found['text_ratio'], 'avoid': 'vector'}
    assert found['text_ratio'] < 0.6


def test_learn_from_a_pptx_saves_habits_that_preview_and_profile_show(tmp_path):
    from pptx import Presentation
    from pptx.util import Pt
    from pptkit import html_learn, persona
    from pptkit.html_guard import digest, snapshot
    prs = Presentation()
    for _ in range(2):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        for k, size in ((1, 14), (2, 14)):
            box = s.shapes.add_textbox(0, 0, 100, 100)
            box.name = f'text-{k}'
            box.text_frame.text = '가상 본문 문장입니다'
            box.text_frame.paragraphs[0].runs[0].font.size = Pt(size)
    deck = tmp_path / 'deck.pptx'
    prs.save(deck)
    deck.with_suffix('.editable.json').write_text(json.dumps({'sha256': digest(deck), 'snapshot': snapshot(deck)}), encoding='utf-8')
    prs = Presentation(deck)
    for s in prs.slides:
        s.shapes[0].text_frame.paragraphs[0].runs[0].font.size = Pt(18)
    prs.save(deck)
    out = html_learn.report(deck, save=True)
    assert '본문 18pt 이상' in out and '저장했습니다' in out
    assert 'HABITS 본문 18pt 이상' in persona.profile_report()
    data = {'slides': [{'entries': [{'kind': 'text', 'runs': [{'size': 20}]}, {'kind': 'text', 'runs': [{'size': 14}]}]}]}
    assert html_learn.preview_notes(data) == ['S1 본문 1곳(15pt): 지난번에 본문을 18pt 이상으로 키웠습니다']
    assert html_learn.forget() == '기억한 습관을 지웠습니다.' and html_learn.preview_notes(data) == []
