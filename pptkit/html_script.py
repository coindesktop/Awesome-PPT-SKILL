"""`pptkit html script deck.html|deck.pptx [--minutes 25]`: the speaker notes as one script to rehearse, with time.

Each slide's notes (<aside data-notes> in the HTML, the notes page in a .pptx) become a section of 발표대본.md under the
slide's title, with how long it takes to say: a time written at the start of the notes wins ('(약 1분 30초)'), else
the script's length at a speaking pace (300 Korean syllables a minute, --rate). A [bracketed] stage direction is not
spoken; a video on the slide adds its length. The summary names the slides with no notes, the longest ones, and how far
the whole is from --minutes, so a talk is cut to its slot before the day, not on stage.
"""
import re
from pathlib import Path

RATE = 300  # 음절/분: a calm presentation pace (news reading runs about 350)
HINT = re.compile(r'^\s*[(\[]?\s*약?\s*(?:(?P<m>\d+)\s*분)?\s*(?:(?P<s>\d+)\s*초)?\s*[^)\]]*?[)\]]')


def spoken(text):
    """What is said aloud: the notes without a leading time hint, [stage directions], and the [Q]/[A]/[메모] lines
    (questions to expect and private reminders, see html_delivery)."""
    text = HINT.sub(lambda m: '' if (m.group('m') or m.group('s')) else m.group(0), text, count=1)
    text = '\n'.join(l for l in text.splitlines() if not re.match(r'^\s*\[(?:Q|A|메모)\]', l, re.I))
    return re.sub(r'\[[^\]]*\]', ' ', text).strip()


def syllables(text):
    """Roughly how many syllables reading the text takes: Hangul one each, a number's digits one each, Latin letters a
    syllable per two and a half ('Google Apps Script' is about seven)."""
    hangul = len(re.findall(r'[가-힣]', text))
    digits = len(re.findall(r'\d', text))
    latin = len(re.findall(r'[A-Za-z]', text))
    return hangul + digits + latin / 2.5


def written(notes):
    """The time written at the start of the notes ('(약 1분 30초) …'), in seconds, or None."""
    m = HINT.match(notes or '')
    return int(m.group('m') or 0) * 60 + int(m.group('s') or 0) if m and (m.group('m') or m.group('s')) else None


def seconds(notes, rate=RATE, video=0.0):
    """(seconds, how): a time written at the start of the notes, else the script read at `rate`, plus any video."""
    if written(notes) is not None:
        return written(notes), '지정'
    if not (notes or '').strip():
        return video, '영상' if video else '없음'
    return syllables(spoken(notes)) / rate * 60 + video, '추정'


def clock(sec):
    sec = int(round(sec))
    m, s = divmod(sec, 60)
    return f'{m}분 {s}초' if m and s else f'{m}분' if m else f'{s}초'


def _video_length(path):
    import json
    import shutil
    import subprocess
    if not shutil.which('ffprobe') or not Path(path).is_file():
        return 0.0
    try:
        out = subprocess.run(['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', str(path)],
                             capture_output=True, text=True, timeout=20).stdout
        return float(json.loads(out)['format']['duration'])
    except Exception:
        return 0.0


def slides_of(path):
    """[(title, notes, video seconds)] from a deck .html or .pptx."""
    path = Path(path)
    if path.suffix.lower() == '.pptx':
        from pptx import Presentation
        out = []
        for slide in Presentation(path).slides:
            title = slide.shapes.title.text_frame.text if slide.shapes.title is not None else ''
            notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ''
            out.append((re.sub(r'\s+', ' ', title).strip(), notes.strip(), 0.0))  # a video's length is not read from a .pptx
        return out
    from lxml import html as lhtml
    doc = lhtml.fromstring(path.read_text(encoding='utf-8'))
    out = []
    for br in doc.iter('br'):
        br.tail = ' ' + (br.tail or '')  # a line break in a title is a space, not nothing
    for sec in doc.xpath('//section[contains(concat(" ", normalize-space(@class), " "), " slide ")]'):
        head = sec.xpath('.//*[@data-title] | .//h1 | .//h2')
        title = head[0].get('data-title') or head[0].text_content() if head else ''
        note = sec.xpath('.//*[@data-notes]')
        video = sum(float(v.get('data-duration') or 0) or _video_length(path.parent / (v.get('src') or ''))
                    for v in sec.xpath('.//video[@data-pptx="video"]'))
        out.append((re.sub(r'\s+', ' ', title).strip(), note[0].text_content().strip() if note else '', video))
    return out


def summary(slides, rate=RATE):
    """(total seconds, per-slide [(n, title, seconds, how)], slides without notes)."""
    rows = [(n, t, *seconds(notes, rate, video)) for n, (t, notes, video) in enumerate(slides, 1)]
    return sum(r[2] for r in rows), rows, [n for n, (_, notes, video) in enumerate(slides, 1) if not notes.strip() and not video]


def script(path, out=None, minutes=None, rate=RATE):
    path = Path(path)
    slides = slides_of(path)
    if not slides:
        raise ValueError('장표를 찾지 못했습니다(section.slide 또는 .pptx).')
    total, rows, empty = summary(slides, rate)
    out = Path(out) if out else path.with_name('발표대본.md')
    minutes = (int(minutes) if minutes and float(minutes).is_integer() else minutes) or None
    deck = re.sub(r'\s+', ' ', slides[0][0]) or path.stem
    lines = [f'# 발표 대본 · {deck}', '',
             f'장 {len(slides)}개 · 말하는 시간 약 {clock(total)}' + (f' (목표 {minutes}분)' if minutes else '') +
             f'. 시간은 장마다 적어 둔 시간, 없으면 대본 길이를 분당 {rate}음절로 읽은 추정입니다.', '',
             '| 장 | 제목 | 시간 | 누적 |', '|---|---|---|---|']
    run = 0
    for n, title, sec, how in rows:
        run += sec
        lines.append(f'| {n} | {title[:40]} | {clock(sec) if sec else "-"}{"" if how in ("지정", "없음") else " (추정)"} | {clock(run)} |')
    for (n, title, sec, how), (_, notes, video) in zip(rows, slides):
        lines += ['', f'## {n:02d}. {title or "(제목 없음)"}' + (f' · {clock(sec)}' if sec else ''), '']
        lines.append(notes.strip() or '(노트 없음: 이 장에서 할 말을 노트에 적어 두세요)')
        if video:
            lines.append(f'(영상 {clock(video)} 포함)')
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    report = [f'발표 대본 → {out}', f'- 장 {len(slides)}개 · 말하는 시간 약 {clock(total)} (분당 {rate}음절 기준, 장에 적은 시간 우선)']
    if minutes:
        gap = total - minutes * 60
        if abs(gap) > max(60, minutes * 6):  # more than a minute and 10% off
            longest = sorted(rows, key=lambda r: -r[2])[:3]
            report.append(f'- 목표 {minutes}분보다 {clock(abs(gap))} {"깁니다" if gap > 0 else "짧습니다"}.' +
                          (' 가장 긴 장: ' + ', '.join(f'{n}({clock(s)})' for n, _, s, _ in longest) + ' → 줄이거나 합치세요'
                           if gap > 0 else ' 사례·질문을 더하거나 장을 나누세요'))
        else:
            report.append(f'- 목표 {minutes}분에 맞습니다.')
    if empty:
        report.append(f'- 노트 없는 장: {", ".join(map(str, empty))} → 그 장에서 할 말을 <aside data-notes>에 적으세요')
    said = [(n, syllables(spoken(notes)) / rate * 60 + video, written(notes)) for n, (_, notes, video) in enumerate(slides, 1)]
    if any(w is not None for _, _, w in said):
        report.append(f'- 대본만 읽으면 약 {clock(sum(s for _, s, _ in said))}입니다(장에 적은 시간과 따로 잰 값).')
        short = [f'{n}({clock(s)}/{clock(w)})' for n, s, w in said if w and w - s > 20 and w > s * 1.6]
        short = short[:8] + ([f'외 {len(short) - 8}장'] if len(short) > 8 else [])
        over = [f'{n}({clock(s)}/{clock(w)})' for n, s, w in said if w and s - w > 15 and s > w * 1.3]
        if short:
            report.append(f'- 적은 시간보다 대본이 짧은 장(대본/적은 시간): {", ".join(short)} → 할 말을 더 준비하거나 적은 시간을 줄이세요')
        if over:
            report.append(f'- 적은 시간보다 대본이 긴 장(대본/적은 시간): {", ".join(over)} → 대본을 줄이거나 시간을 늘리세요')
    long = [f'{n}({clock(s)})' for n, _, s, how in rows if s > 150 and how == '추정']
    if long:
        report.append(f'- 대본이 2분 30초를 넘는 장: {", ".join(long)} → 한 장에 할 말이 많습니다. 나누거나 줄이세요')
    unknown = [n for n, (_, notes, video) in enumerate(slides, 1)
               if re.search(r'\[[^\]]*(?:영상|동영상|시연|video)[^\]]*\]', notes, re.I) and not video
               and seconds(notes, rate)[1] == '추정']
    if unknown:
        report.append(f'- 영상·시연이 있는 장 {", ".join(map(str, unknown))}: 영상 길이는 빠져 있습니다. 노트 앞에 (약 2분)처럼 적거나 '
                      '<video data-pptx="video">로 넣으세요')
    return '\n'.join(report)


def brief(records, rate=RATE):
    """One line for `build`: how much of the deck has notes and how long they take to say."""
    notes = [r.get('notes', '') for r in records]
    if not any(n.strip() for n in notes):
        return ''
    total = sum(seconds(n, rate)[0] for n in notes)
    have = sum(1 for n in notes if n.strip())
    return f'발표 노트 {have}/{len(notes)}장 · 말하는 시간 약 {clock(total)} (대본·시간표: pptkit html script)\n'
