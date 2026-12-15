"""The inputs of evals 12-19 (evals/make_route_fixtures.py, all made up) run through the commands those evals rely on."""
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'evals' / 'data'


def test_survey_reads_korean_google_forms_times_and_free_text():
    from pptkit.survey import read_survey, survey
    qs, info = read_survey(DATA / 'survey' / 'edu_survey.csv')
    assert info['rows'] == 36 and info['window'][0].strftime('%m-%d %H') == '11-06 16'
    assert info['pii'] == ['이메일 주소']
    assert [q['kind'] for q in qs] == ['single', 'scale', 'scale', 'single', 'multi', 'text']
    last, _ = read_survey(DATA / 'survey' / 'edu_survey.csv', since='2026-11-20')
    assert last[1]['n'] == 13  # "2026. 11. 20 오후 4:06:12" is a time pandas alone cannot read
    text = survey(DATA / 'survey' / 'edu_survey.csv', quotes=True)
    assert '@example.com' not in text and '(서술형 · 33명)' in text
    assert '“질문할 시간이 더 있었으면 좋겠어요” ×9' in text  # the same sentence once, with how many wrote it


def test_survey_says_when_it_cannot_read_the_submit_time(tmp_path):
    import pytest
    from pptkit.survey import read_survey
    f = tmp_path / 'r.csv'
    f.write_text('타임스탬프,만족도\n어제 저녁,5\n오늘 아침,4\n', encoding='utf-8')
    with pytest.raises(ValueError, match='날짜로 읽지 못해'):
        read_survey(f, since='2026-11-20')


def test_diff_and_comments_on_a_deck_edited_in_powerpoint(tmp_path):
    from pptkit.html_diff import diff
    from pptkit.pptx_comments import read
    out = tmp_path / '변경.md'
    diff(DATA / 'review.pptx', DATA / 'review_v2.pptx', out)
    md = out.read_text(encoding='utf-8')
    assert '(이전 S4) "분기 요약"' in md and '- 더함: "가격 정책 실험"' in md and '둘째·셋째 주' in md
    assert [(c['slide'], c['author']) for c in read(DATA / 'review_v2.pptx')] == [(3, '가상 팀장'), (4, '가상 팀장')]
