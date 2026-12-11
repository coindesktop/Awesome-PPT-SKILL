"""Delivery coaching: what the presenter says, not what the slide shows. `pptkit html delivery deck.html --tone talk`.

The speaker notes (<aside data-notes>, the notes page of a .pptx) are what PowerPoint's presenter view and a prompter
show. A tone preset says how they should sound for the room (a report for sign-off, a talk, a lesson, a pitch, a
review panel, a team meeting): the endings, how long a sentence may be for one breath, the pace, how long a slide
may run, what to avoid, how to open and how to close. The check reads every slide's notes against it and against
the slide itself, and says what to change, slide by slide. Writing the new lines is the author's job (Claude follows
references/delivery.md); this module only measures, so the same notes always get the same answer.

Notes may carry cues, one per line or inline:
  [핵심] the one sentence the room must keep      [전환] the bridge to the next slide
  [쉼] pause   [강조] stress the next words   [클릭] advance an animation   [질문] ask the room   [시연] a demo
  [Q] … / [A] …  a question to expect and its answer (not said, not timed)      [메모] a private reminder (not said)
"""
import re
from html import escape
from pathlib import Path

from .html_script import RATE, clock, syllables, written

TONES = {
    'report': {'name': '보고·결재', 'voice': 'formal', 'sentence': 45, 'rate': 300, 'slide': (30, 90), 'numbers': 4,
               'open': 'ask', 'close': 'ask',
               'rules': ['결론과 요청을 첫 두 문장 안에 말한다("결론부터 말씀드리면 …")',
                         '합니다체로 단정한다. 추측(~것 같습니다)과 감탄을 빼고 근거와 숫자로 말한다',
                         '장마다 그 장의 판단 한 문장([핵심]) → 근거 둘 → 다음 장으로 잇는 문장([전환])',
                         '마지막 장에서 결정해 달라는 것(금액·인원·날짜)을 다시 말한다']},
    'talk': {'name': '강연·특강', 'voice': 'any', 'sentence': 35, 'rate': 280, 'slide': (40, 150), 'numbers': 2,
             'open': 'hook', 'close': 'message',
             'rules': ['첫 30초는 질문·장면·숫자 하나로 연다. "오늘 ~에 대해 말씀드리겠습니다"로 시작하지 않는다',
                       '경험은 장면(언제·어디서·누가)으로 말하고, 그 뒤에 의미를 한 문장으로 정리한다',
                       '문장은 짧게, [쉼]을 자주 둔다. 청중에게 질문([질문])을 던진다',
                       '마지막은 감사 인사가 아니라 청중이 가져갈 한 문장으로 끝낸다']},
    'lecture': {'name': '교육·강의', 'voice': 'any', 'sentence': 40, 'rate': 280, 'slide': (45, 180), 'numbers': 3,
                'open': 'goal', 'close': 'recap',
                'rules': ['처음에 오늘 끝나면 할 수 있게 될 것(학습 목표)을 말한다',
                          '개념 → 예시 → 확인 질문("여기까지 괜찮으세요?") 순서로 말한다',
                          '활동은 무엇을·몇 분 동안·무엇을 남기는지 한 번에 지시한다',
                          '마지막에 핵심 두세 가지를 다시 말하고 다음 시간과 잇는다']},
    'pitch': {'name': '피칭·제안 발표', 'voice': 'formal', 'sentence': 40, 'rate': 320, 'slide': (20, 75), 'numbers': 3,
              'open': 'hook', 'close': 'ask',
              'rules': ['문제 → 해결 → 증거 → 요청 순서. 첫 장에서 누구의 어떤 문제인지 숫자 하나로 보인다',
                        '능동형 강한 동사로 말한다("줄였습니다", "늘었습니다"). 겸양·추측 표현을 뺀다',
                        '증거는 장마다 숫자 하나를 비교와 함께("3.2일에서 1.5일로")',
                        '마지막에 원하는 것(투자·승인·도입)과 다음 단계를 분명히 말한다']},
    'review': {'name': '심사·면접 발표', 'voice': 'formal', 'sentence': 40, 'rate': 290, 'slide': (30, 100), 'numbers': 3,
               'open': 'ask', 'close': 'message',
               'rules': ['"제가 한 일"을 1인칭으로 분명히 구분한다(팀 성과와 내 기여를 나눈다)',
                         '주장마다 근거(숫자·결과물)를 붙이고 과장하지 않는다',
                         '예상 질문과 답을 [Q]/[A]로 장마다 하나 이상 준비한다',
                         '마지막에 배운 것과 다음에 할 것을 한 문장씩 말한다']},
    'meeting': {'name': '회의·주간 공유', 'voice': 'any', 'sentence': 40, 'rate': 300, 'slide': (15, 60), 'numbers': 4,
                'open': 'ask', 'close': 'ask',
                'rules': ['바뀐 것 → 막힌 것 → 도움이 필요한 것 순서로 짧게',
                          '지난번과 비교해 무엇이 달라졌는지만 말한다(화면의 표를 읽지 않는다)',
                          '도움 요청은 누구에게·언제까지를 넣는다']},
}
DESIGN_TONE = {'report': 'report', 'strategy': 'report', 'product': 'pitch', 'editorial': 'talk', 'portfolio': 'review', 'lecture': 'lecture', 'pitch': 'pitch'}
CUES = ('핵심', '전환', '쉼', '강조', '클릭', '질문', '시연', 'Q', 'A', '메모')
UNSPOKEN = re.compile(r'^\s*\[(?:Q|A|메모)\]', re.I)
HEDGES = [(r'것\s*같습니다', '추측: 단정하거나 근거를 붙이세요'), (r'(?:^|\s)(?:일단|그냥|뭔가|약간|좀)(?=\s)', '군말'),
          (r'하도록\s*하겠습니다', '"~하겠습니다"로 짧게'), (r'에\s*대해(?:서)?\s*(?:말씀드리|설명드리|발표하)', '예고 대신 바로 내용으로'),
          (r'라고\s*생각(?:이\s*)?됩니다', '"~입니다"로 단정'), (r'어떻게\s*보면', '군말')]
ASK = re.compile(r'요청|승인|결정|부탁|지원|협조|검토해\s*주|도와\s*주|투자|도입|다음\s*단계|함께\s*해')
OPEN_META = re.compile(r'^(?:안녕하(?:십니까|세요)[^.?!]*[.?!]?\s*)?(?:[^.?!]{0,30}(?:입니다|이에요)[.?!]\s*)?'
                       r'(?:오늘(?:은)?\s*)?[^.?!]{0,40}(?:에\s*대해|발표하|말씀드리)')
KNOWN = {'AI', 'PPT', 'PDF', 'IT', 'CEO', 'TV', 'SNS', 'PC', 'OK', 'Q', 'A', 'QR', 'URL', 'UI', 'UX', 'KPI'}


def _lines(notes):
    """Lines of the notes without the time hint, each (cue or '', text)."""
    out = []
    for line in (notes or '').splitlines():
        s = line.strip()
        if not s:
            continue
        m = re.match(r'^\[([^\]]+)\]\s*(.*)$', s)
        out.append((m.group(1).strip(), m.group(2).strip()) if m and m.group(1).strip() in CUES else ('', s))
    return out


def spoken_sentences(notes):
    """The sentences said aloud: no time hint, no [Q]/[A]/[메모] lines, cues removed."""
    from .html_script import HINT
    text = HINT.sub(lambda m: '' if (m.group('m') or m.group('s')) else m.group(0), notes or '', count=1)
    keep = [re.sub(r'\[[^\]]*\]', ' ', l) for l in text.splitlines() if l.strip() and not UNSPOKEN.match(l)]
    out = []
    for l in keep:
        l = re.sub(r'^\s*(?:[-•·▪○□●]|\d+[.)])\s+', '', l)  # a bullet in the notes: still one sentence
        out += [s.strip() for s in re.split(r'(?<=[.?!])\s+', l) if len(s.strip()) > 1]
    return out


def _ending(sentence):
    s = re.sub(r'["\')\]」』]+$', '', sentence.strip()).rstrip('.!?…~ ')
    if re.search(r'(?:습니다|ㅂ니다|입니다|합니다|됩니다|십시오|습니까|니까|겠습니다|세요|십니까)$', s):
        return 'formal'
    if re.search(r'요$', s):
        return 'polite'
    if re.search(r'(?:함|임|음|됨|있음|없음|필요|예정|완료|진행|확인|검토)$', s):
        return 'note'
    if re.search(r'(?:다|라|자|냐)$', s) and not re.search(r'(?:니다|세요)$', s):
        return 'plain'
    return 'other'


def _grams(text):
    t = re.sub(r'[^0-9A-Za-z가-힣]', '', text)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def load(path):
    """[{title, notes, text, video, design}] from a deck .html or .pptx."""
    from .html_script import slides_of
    path = Path(path)
    base = slides_of(path)
    texts, design = [], None
    if path.suffix.lower() == '.pptx':
        from pptx import Presentation
        for slide in Presentation(path).slides:
            texts.append(' '.join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame))
    else:
        from lxml import html as lhtml
        doc = lhtml.fromstring(path.read_text(encoding='utf-8'))
        for sec in doc.xpath('//section[contains(concat(" ", normalize-space(@class), " "), " slide ")]'):
            texts.append(' '.join(e.text_content() for e in sec.xpath('.//*[@data-pptx="text"]')))
            if design is None:
                design = next((c for c in (sec.get('class') or '').split() if c in DESIGN_TONE), None)
    return [{'title': t, 'notes': n, 'text': x, 'video': v, 'design': design} for (t, n, v), x in zip(base, texts)]


def check(slides, tone='report', minutes=None):
    """[(slide number or 0 for the deck, kind, message)]."""
    p = TONES[tone]
    found = []
    add = lambda n, kind, msg: found.append((n, kind, msg))
    total = 0.0
    abbrev_seen = set()
    noted = [i for i, s in enumerate(slides) if s['notes'].strip()]
    for i, s in enumerate(slides):
        n = i + 1
        sents = spoken_sentences(s['notes'])
        lines = _lines(s['notes'])
        cues = {c for c, _ in lines if c}
        sec = written(s['notes'])
        said = sum(syllables(x) for x in sents) / p['rate'] * 60 + s['video']
        total += sec if sec is not None else said
        if not sents:
            if not s['video']:
                add(n, '노트 없음', '이 장에서 말할 것이 없습니다 → [핵심] 한 문장과 근거를 노트에 적으세요')
            continue
        # 1. reading the slide aloud
        slide_grams = _grams(s['text'])
        read = [x for x in sents if len(re.sub(r'\s', '', x)) >= 12 and slide_grams
                and len(_grams(x) & slide_grams) >= 0.8 * len(_grams(x))]
        if len(read) >= max(2, len(sents) * 0.5):
            add(n, '화면 읽기', f'말할 문장 {len(sents)}개 중 {len(read)}개가 화면 글과 같습니다 → 화면에 없는 이유·의미·사례를 말하세요')
        # 2. one breath
        size = lambda x: len(re.sub(r'\s', '', x))
        long = [x for x in sents if size(x) > p['sentence']]
        if long:
            x = long[0]
            add(n, '긴 문장', f'{size(x)}자 "{x[:28]}…"' + (f' 외 {len(long) - 1}개' if len(long) > 1 else '')
                + f' → 한 숨에 {p["sentence"]}자 안쪽으로 나누세요')
        # 3. endings that are written, not said, or that do not suit the room
        kinds = [_ending(x) for x in sents]
        notey = [x for x, k in zip(sents, kinds) if k in ('note', 'plain')]
        if notey:
            add(n, '문어체', f'"{notey[0][-20:]}" 등 {len(notey)}문장이 글로 쓰는 어미(~함·~임·~다)입니다 → 말로 하는 어미로')
        if p['voice'] == 'formal':
            polite = [x for x, k in zip(sents, kinds) if k == 'polite']
            if len(polite) > max(1, len(sents) * 0.3):
                add(n, '톤', f'해요체 {len(polite)}문장 → {p["name"]}에서는 합니다체로 맞추세요')
        # 4. hedges and fillers
        for pat, why in HEDGES:
            hit = next((x for x in sents if re.search(pat, x)), None)
            if hit and (tone != 'talk' or why != '군말'):
                m = re.search(pat, hit)
                add(n, '표현', f'"{m.group(0).strip()}" ({why})')
        # 5. too many numbers to hold
        nums = re.findall(r'\d[\d,.]*\s*(?:%p|%|배|배|명|건|원|억|만|천|조|일|시간|분|초|개|곳|위|점|년|월|회)?', ' '.join(sents))
        if len(nums) > p['numbers']:
            add(n, '숫자', f'숫자 {len(nums)}개를 말합니다 → 듣는 사람은 한 장에 {p["numbers"]}개쯤 기억합니다. 핵심 숫자만 말하고 나머지는 화면에')
        # 6. abbreviations said before they are explained
        for ab in re.findall(r'\b[A-Z]{2,6}\b', ' '.join(sents)):
            if ab in KNOWN or ab in abbrev_seen:
                continue
            abbrev_seen.add(ab)
            if not re.search(re.escape(ab) + r'\s*[(（][^)）]*[가-힣]', s['notes']) and not re.search(r'[가-힣]+\s*[(（]\s*' + re.escape(ab), s['notes']):
                add(n, '약어', f'"{ab}"를 처음 말합니다 → 처음엔 풀어서("월간 활성 사용자, MAU")')
        # 7. structure: the key line and the bridge
        if '핵심' not in cues and tone in ('report', 'pitch', 'lecture') and not (noted and i == noted[-1] and len(noted) > 1):
            add(n, '핵심 없음', '[핵심] 그 장에서 남길 한 문장을 노트 맨 앞에 적으세요')
        last_spoken = i == noted[-1] if noted else False
        if not last_spoken and '전환' not in cues and not re.search(r'(다음|이제|그럼|그렇다면|그래서|이어서|여기서)|\?$', sents[-1]):
            add(n, '전환 없음', '다음 장으로 넘어가는 한 문장([전환])이 없습니다')
        # 8. time per slide
        low, high = p['slide']
        dur = sec if sec is not None else said
        if dur > high:
            add(n, '시간', f'약 {clock(dur)} → {p["name"]}에서는 한 장 {clock(high)} 안쪽. 장을 나누거나 줄이세요')
        if tone == 'review' and not any(c in cues for c in ('Q', 'A')):
            add(n, '질문 대비', '[Q] 예상 질문 / [A] 답을 하나 이상 준비하세요')
    # opening and closing
    if noted:
        first = spoken_sentences(slides[noted[0]]['notes'])
        head = ' '.join(first[:2])
        head3 = ' '.join(first[:3])  # greeting, name, then "오늘은 ~에 대해": the third sentence is still the opening
        if p['open'] == 'hook' and OPEN_META.search(head3) and not re.search(r'\?|\d', head3):
            add(noted[0] + 1, '오프닝', '인사와 "~에 대해 발표하겠습니다"로 엽니다 → 질문·장면·숫자 하나로 시작하세요')
        if p['open'] == 'ask' and not ASK.search(head) and not re.search(r'결론|요약|핵심', head):
            add(noted[0] + 1, '오프닝', '첫 두 문장에 결론이나 요청이 없습니다 → "결론부터 말씀드리면 …"으로 시작하세요')
        if p['open'] == 'goal' and not re.search(r'목표|할 수 있|배우|익히|끝나면', ' '.join(first[:4])):
            add(noted[0] + 1, '오프닝', '오늘 끝나면 할 수 있게 될 것(학습 목표)을 처음에 말하세요')
        last = spoken_sentences(slides[noted[-1]]['notes'])
        body = re.sub(r'감사(?:합니다|드립니다)|고맙습니다|이상입니다|경청해\s*주셔서', '', ' '.join(last)).strip(' .')
        if p['close'] == 'ask' and not ASK.search(' '.join(last)):
            add(noted[-1] + 1, '클로징', '마지막에 결정·지원해 달라는 것을 다시 말하지 않습니다 → 요청을 금액·인원·날짜로')
        elif p['close'] in ('message', 'recap') and len(re.sub(r'\s', '', body)) < 15:
            add(noted[-1] + 1, '클로징', '감사 인사로만 끝납니다 → 청중이 가져갈 한 문장(또는 핵심 정리)으로 끝내세요')
    if minutes:
        gap = total - float(minutes) * 60
        if abs(gap) > max(45, float(minutes) * 6):
            add(0, '시간', f'전체 약 {clock(total)} · 목표 {minutes}분보다 {clock(abs(gap))} {"깁니다" if gap > 0 else "짧습니다"}')
    return found, total


def guide(tone):
    p = TONES[tone]
    return '\n'.join([f'톤 {tone} · {p["name"]}: 어미 {"합니다체" if p["voice"] == "formal" else "합니다체·해요체(한 덱 안에서 하나로)"}, '
                      f'한 문장 {p["sentence"]}자 안쪽, 분당 {p["rate"]}음절, 한 장 {p["slide"][0]}~{p["slide"][1]}초, 숫자 한 장 {p["numbers"]}개까지']
                     + [f'- {r}' for r in p['rules']]
                     + ['노트 표기: [핵심] 남길 한 문장 · [전환] 다음 장으로 · [쉼] · [강조] · [클릭] · [질문] · [Q]/[A] 예상 질문(말하지 않음) · [메모]'])


def delivery(path, tone=None, minutes=None, out=None, guide_only=False):
    slides = load(path)
    if not slides:
        raise ValueError('장표를 찾지 못했습니다(section.slide 또는 .pptx).')
    picked = tone or DESIGN_TONE.get(slides[0]['design'] or '', 'report')
    if picked not in TONES:
        raise ValueError(f'--tone은 {", ".join(TONES)} 중 하나입니다.')
    if guide_only:
        return guide(picked)
    found, total = check(slides, picked, minutes)
    # one line for a remark that repeats on several slides, in slide order (the whole deck last)
    merged = {}
    for n, kind, msg in found:
        merged.setdefault((kind, msg), []).append(n)
    found = sorted(((ns, kind, msg) for (kind, msg), ns in merged.items()), key=lambda r: (min(r[0]) == 0, min(r[0])))
    why = '' if tone else f' (덱 디자인 {slides[0]["design"]}에서 고름, --tone으로 바꿈)' if slides[0]['design'] else ' (기본값, --tone으로 바꿈)'
    head = (f'딜리버리 점검 · 톤 {picked}({TONES[picked]["name"]}){why} · {len(slides)}장 · 말하는 시간 약 {clock(total)}'
            + (f' (목표 {minutes}분)' if minutes else ''))
    lines = [head] + [f'{"전체" if ns == [0] else "·".join(f"S{n}" for n in ns)} {kind}: {msg}' for ns, kind, msg in found]
    if not found:
        lines.append('고칠 곳을 찾지 못했습니다. 리허설로 속도와 쉼을 확인하세요(pptkit html prompter).')
    lines.append(guide(picked))
    text = '\n'.join(lines)
    if out:
        Path(out).write_text('# ' + head + '\n\n' + '\n'.join(f'- {l}' for l in lines[1:]) + '\n', encoding='utf-8')
        text += f'\n→ {out}'
    return text


# ---------- prompter: the notes large, with the slide, for rehearsal ----------

def _cue_html(notes):
    from .html_script import HINT
    parts = []
    for cue, text in _lines(notes):
        hint = None if cue else HINT.fullmatch(text.strip())
        if hint and (hint.group('m') or hint.group('s')):  # "(약 40초)" alone: the time is shown beside the slide
            continue
        body = escape(text)
        body = re.sub(r'\[(쉼)\]', '<span class="pause">⏸</span>', body)
        body = re.sub(r'\[(강조|클릭|질문|시연)\]', r'<span class="chip">\1</span>', body)
        if cue == '핵심':
            parts.append(f'<p class="key">{body}</p>')
        elif cue == '전환':
            parts.append(f'<p class="bridge">→ {body}</p>')
        elif cue in ('Q', 'A'):
            parts.append(f'<p class="qa"><b>{cue}</b> {body}</p>')
        elif cue == '메모':
            parts.append(f'<p class="memo">{body}</p>')
        elif cue == '쉼':
            parts.append('<p class="pause">⏸ 쉼</p>')
        elif cue:
            parts.append(f'<p><span class="chip">{escape(cue)}</span> {body}</p>')
        else:
            parts.append(f'<p>{body}</p>')
    return ''.join(parts) or '<p class="memo">(노트 없음)</p>'


def prompter(path, out=None, pdf=False, tone=None):
    """A rehearsal page: each slide's picture, its notes in large type with the cues marked, its time and the running
    total. Pictures come from the deck's preview (made here when missing or older than the deck)."""
    path = Path(path)
    slides = load(path)
    picked = tone or DESIGN_TONE.get(slides[0]['design'] or '', 'report')
    rate = TONES.get(picked, TONES['report'])['rate']
    out = Path(out) if out else path.with_name(path.stem + '.prompter.html')
    shots = []
    if path.suffix.lower() == '.html':
        folder = path.with_suffix('.html-preview')
        if not (folder / 'slide-01.png').is_file() or (folder / 'slide-01.png').stat().st_mtime < path.stat().st_mtime:
            from .html_deck import _measure
            _measure(path, folder)
        shots = sorted(folder.glob('slide-*.png'))
    run = 0.0
    blocks = []
    for i, s in enumerate(slides):
        sents = spoken_sentences(s['notes'])
        sec = written(s['notes'])
        dur = sec if sec is not None else sum(syllables(x) for x in sents) / rate * 60 + s['video']
        run += dur
        img = (f'<img src="{escape(Path(shots[i]).relative_to(out.parent).as_posix() if Path(shots[i]).is_relative_to(out.parent) else Path(shots[i]).as_uri())}" alt="">'
               if i < len(shots) else '<div class="noimg"></div>')
        blocks.append(f'<section><div class="side">{img}<div class="meta"><b>{i + 1:02d}</b> {escape(s["title"][:40])}<br>'
                      f'{clock(dur) if dur else "-"} · 누적 {clock(run)}</div></div><div class="notes">{_cue_html(s["notes"])}</div></section>')
    page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>프롬프터 · {escape(slides[0]["title"] or path.stem)}</title><style>
:root{{--bg:#111418;--ink:#F3F5F7;--muted:#A9B2BC;--key:#FFD166;--accent:#6CB4FF}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Pretendard,'Apple SD Gothic Neo','Malgun Gothic',sans-serif}}
header{{padding:20px 32px;color:var(--muted);font-size:16px;border-bottom:1px solid #2A3038}}
section{{display:grid;grid-template-columns:320px 1fr;gap:32px;padding:28px 32px;border-bottom:1px solid #2A3038;break-inside:avoid}}
.side img,.noimg{{width:320px;aspect-ratio:16/9;border-radius:8px;background:#22272E;display:block}}
.meta{{margin-top:10px;color:var(--muted);font-size:15px;line-height:1.5}} .meta b{{color:var(--ink);font-size:20px}}
.notes p{{margin:0 0 14px;font-size:30px;line-height:1.5;word-break:keep-all}}
.notes .key{{color:var(--key);font-weight:700}} .notes .bridge{{color:var(--accent);font-style:italic}}
.notes .qa{{font-size:20px;color:var(--muted)}} .notes .memo{{font-size:18px;color:#7C8792}}
.pause{{color:var(--accent);font-weight:700}} .chip{{display:inline-block;font-size:18px;padding:2px 10px;border-radius:12px;background:#2E3A48;color:var(--accent);vertical-align:middle}}
@media print{{@page{{size:A4 landscape;margin:12mm}} body{{background:#fff;color:#111}} .notes p{{font-size:20px}} .meta,.qa,.memo{{color:#555}}
  .notes .key{{color:#9A6B00}} .notes .bridge,.pause,.chip{{color:#1F4E9C}} .chip{{background:#E8EEF8}} header{{color:#555}}}}
</style></head><body><header>프롬프터 · 톤 {picked} · {len(slides)}장 · 약 {clock(run)} · [핵심] 노란색 · → 다음 장으로 · ⏸ 쉼 · Q/A는 말하지 않음</header>
{''.join(blocks)}</body></html>'''
    out.write_text(page, encoding='utf-8')
    msg = f'프롬프터 → {out} ({len(slides)}장, 약 {clock(run)})'
    if pdf:
        from .html_deck import _playwright
        target = out.with_suffix('.pdf')
        with _playwright()() as pw:
            browser = pw.chromium.launch()
            try:
                page_ = browser.new_page()
                page_.goto(out.resolve().as_uri(), wait_until='load')
                page_.pdf(path=str(target), landscape=True, format='A4', print_background=True)
            finally:
                browser.close()
        msg += f'\nPDF → {target}'
    return msg
