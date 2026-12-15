"""Survey exports to numbers a slide can quote: `pptkit survey responses.csv [--names 어려움,기대] [--until 2026-12-09]`.

Typeform, Google Forms, Naver Form, Microsoft Forms and SurveyMonkey exports look different: a multi-select is one
column per option (the cell holds the option's own text) or one column with the picks joined by commas; a scale is
numbers; free text is long and varied. This reads each question as what it is, leaves out columns that identify a
person (name, e-mail, phone, student or employee number, address) and form metadata, and prints per question the
base (who answered), counts and shares, ties as 공동 N위, a scale's mean and top-2 share, and for free text only how
many answered and the words that come back (no quotes unless --quotes, and then without names).
--until / --since keep the answers submitted in a date range (a UTC column is read in Korean time), so a number
someone quoted from an earlier download can be checked. --emit bars|chart turns one question into an editable slide
part: rows with a bar and a share, or a native bar chart.
"""
import io
import re
from pathlib import Path

import pandas as pd

META = re.compile(r'^(#|response type|start date|stage date|submit date|network id|tags|ending|timestamp|타임스탬프|'
                  r'제출 시간|제출 일시|응답 일시|응답 시간|시작 시간|완료 시간|ip( address)?|user agent|respondent id|response id|'
                  r'응답자 id|collector id|id|순번|no\.?)$', re.I)
PII = re.compile(r'(이름|성명|성함|닉네임|\bname\b|e-?mail|이메일|메일 ?주소|전화|연락처|휴대폰|핸드폰|phone|mobile|학번|사번|'
                 r'주민|주소|address|생년월일|birth|계좌|카카오톡 ?id|instagram|인스타 ?(id|아이디))', re.I)
WHEN = re.compile(r'(submit date|submitted|타임스탬프|timestamp|제출 (시간|일시)|응답 (일시|시간)|완료 시간|end date)', re.I)
# a question that asks for words: repeated sentences there (a few people typing the same thing) are still free text
OPEN = re.compile(r'(자유롭게|자유 ?의견|적어 ?주세요|써 ?주세요|의견|이유|건의|하고 싶은 말|좋았던 점|아쉬운 점|comments?|feedback|'
                  r'suggestions?|anything else|\bwhy\b)', re.I)
OTHER = re.compile(r'^(other|기타|기타 \(직접 입력\)|기타\(직접 입력\))(\.\d+)?$', re.I)
STOP = set('그리고 그래서 하지만 그런데 너무 정말 진짜 조금 많이 많은 있는 있습니다 있어요 합니다 해요 하는 하고 해서 했습니다 '
           '같아요 같습니다 것 수 등 저는 제가 저도 나는 내가 이번 대한 위해 통해 그냥 약간 좀 더 잘 다른 어떤 이런 저런 '
           '특히 생각 생각합니다 생각이 들어 들어요 됩니다 되는 되고 싶습니다 싶어요 싶은 것을 것이 것도 거 때문에 때'.split())


def _read(path):
    path = Path(path)
    if path.suffix.lower() in ('.xlsx', '.xlsm', '.xls'):
        return pd.read_excel(path, dtype=str)
    from .textio import read
    return pd.read_csv(io.StringIO(read(path)), dtype=str, keep_default_na=False, na_values=[''])


def _title(header):
    text = re.sub(r'[*_]+', '', str(header)).strip()
    return re.sub(r'\s+', ' ', text.split('\n')[0]).strip() or str(header)


def _base(header):
    return re.sub(r'\.\d+$', '', str(header)).strip()


def _self_valued(col, s):
    vals = s.dropna().astype(str).str.strip()
    vals = vals[vals != '']
    return len(vals) > 0 and (vals == _base(col)).all()


def _joined(s):
    """Google Forms puts a multi-select in one cell, picks joined by ', ': the pieces repeat across people."""
    vals = s.dropna().astype(str)
    vals = vals[vals.str.strip() != '']
    if len(vals) < 3 or vals.str.contains(r';|, ').mean() < 0.15:
        return None
    parts = vals.str.split(r'\s*;\s*|,\s+')
    pieces = pd.Series([p.strip() for row in parts for p in row if p.strip()])
    if pieces.nunique() > max(12, len(vals) * 0.6) or pieces.str.len().mean() > 60:
        return None
    return parts


def _numeric(s):
    vals = pd.to_numeric(s.dropna().astype(str).str.strip(), errors='coerce')
    return vals if len(vals) and vals.notna().all() else None


def _shape(df, when):
    """What each column is, decided on every answer (a short date range must not turn a choice into free text):
    ([{kind, cols, other, title}], pii titles, meta names)."""
    cols, specs, pii, meta, i = list(df.columns), [], [], [], 0
    while i < len(cols):
        c = cols[i]
        s = df[c]
        if META.match(re.sub(r'\s*\(.*?\)\s*$', '', _title(c))) or c == when:  # 'Start Date (UTC)' too
            meta.append(str(c))
            i += 1
            continue
        if PII.search(_title(c)):
            pii.append(_title(c))
            i += 1
            continue
        if not s.dropna().astype(str).str.strip().ne('').any():
            i += 1
            continue
        if _self_valued(c, s):  # Typeform / SurveyMonkey: a column per option
            group = []
            while i < len(cols) and _self_valued(cols[i], df[cols[i]]):
                group.append(cols[i])
                i += 1
            other = cols[i] if i < len(cols) and OTHER.match(str(cols[i])) else None
            i += 1 if other is not None else 0
            specs.append({'kind': 'multi', 'cols': group, 'other': other, 'title': None, 'spread': True})
            continue
        i += 1
        other = cols[i] if i < len(cols) and OTHER.match(str(cols[i])) else None
        i += 1 if other is not None else 0
        vals = s.dropna().astype(str).str.strip()
        vals = vals[vals != '']
        nums = _numeric(s)
        if nums is not None and nums.nunique() <= 11 and nums.min() >= 0 and nums.max() <= 10 and (nums == nums.round()).all():
            kind = 'scale'
        elif _joined(s) is not None:
            kind = 'multi'
        elif OPEN.search(_title(c)) and vals.str.len().mean() >= 12:
            kind = 'text'
        elif vals.nunique() <= 15 and vals.nunique() <= max(2, len(vals) * 0.5) and vals.str.len().mean() < 60:
            kind = 'single'
        else:
            kind = 'text'
        specs.append({'kind': kind, 'cols': [c], 'other': other, 'title': _title(c), 'spread': False})
    return specs, pii, meta


def _count(spec, df):
    """The numbers of one question over the given answers."""
    other = df[spec['other']].dropna() if spec['other'] is not None else pd.Series(dtype=str)
    other = other[other.astype(str).str.strip() != '']
    q = {'kind': spec['kind'], 'title': spec['title'], 'other': [str(v) for v in other]}
    if spec['kind'] == 'multi' and spec['spread']:
        group = spec['cols']
        picked = df[group].notna() & df[group].apply(lambda x: x.astype(str).str.strip().ne(''))
        answered = picked.any(axis=1) | df.index.isin(other.index)
        counts = {_base(g): int(picked[g].sum()) for g in group}
        if len(other):
            counts['기타(직접 입력)'] = int(len(other))
        q.update(n=int(answered.sum()), counts=counts,
                 per_person=round(float(picked.sum(axis=1)[picked.any(axis=1)].mean()), 2) if picked.any(axis=1).any() else 0)
        return q
    s = df[spec['cols'][0]]
    vals = s.dropna().astype(str).str.strip()
    vals = vals[vals != '']
    if spec['kind'] == 'scale':
        nums = pd.to_numeric(vals, errors='coerce').dropna()
        scale_max = int(max(nums.max(), 5)) if len(nums) else 5
        q.update(n=int(len(nums)), mean=round(float(nums.mean()), 2) if len(nums) else 0, max=scale_max,
                 top2=round(float((nums >= scale_max - 1).mean() * 100), 1) if len(nums) else 0,
                 counts={str(int(k)): int(v) for k, v in nums.value_counts().sort_index().items()})
    elif spec['kind'] == 'multi':
        rows = vals.str.split(r'\s*;\s*|,\s+')
        counts = {}
        for row in rows:
            for piece in {x.strip() for x in row if x.strip()}:
                counts[piece] = counts.get(piece, 0) + 1
        if len(other):
            counts['기타(직접 입력)'] = counts.get('기타(직접 입력)', 0) + len(other)
        q.update(n=int(len(vals)), counts=counts,
                 per_person=round(sum(len({x.strip() for x in r if x.strip()}) for r in rows) / len(rows), 2) if len(rows) else 0)
    elif spec['kind'] == 'single':
        counts = {str(k): int(v) for k, v in vals.value_counts().items()}
        if len(other):
            counts['기타(직접 입력)'] = counts.get('기타(직접 입력)', 0) + len(other)
        q.update(n=int(len(vals) + len(other)), counts=counts)
    else:
        q.update(n=int(len(vals)), answers=vals.tolist(), chars=round(float(vals.str.len().mean()), 1) if len(vals) else 0)
    return q


# Google Forms in Korean writes "2026. 11. 20 오후 4:12:33" (and "2026/11/20 4:12:33 오후 GMT+9"); pandas reads neither
KO_TIME = re.compile(r'^\s*(\d{4})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{1,2})\.?\s*(오전|오후)?\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(오전|오후)?')


def _ko_time(text):
    m = KO_TIME.match(str(text))
    if not m:
        return pd.NaT
    y, mo, d, ap, h, mi, sec, ap2 = m.groups()
    h, ap = int(h), ap or ap2
    if ap:
        h = h % 12 + (12 if ap == '오후' else 0)
    return pd.Timestamp(int(y), int(mo), int(d), h, int(mi), int(sec or 0))


def _times(col):
    t = pd.to_datetime(col, errors='coerce', format='mixed')
    bad = t.isna() & col.notna()
    if bad.any():
        t = t.astype('datetime64[ns]')
        t[bad] = pd.to_datetime(col[bad].map(_ko_time), errors='coerce')
    return t


def read_survey(path, since=None, until=None, tz=9):
    """(questions, info): questions in form order, each {no, kind, title, n, ...}; info: n, dates, left out columns."""
    df = _read(path)
    info = {'file': Path(path).name, 'rows': len(df), 'window': None}
    when = next((c for c in df.columns if WHEN.search(str(c))), None)
    specs, info['pii'], info['meta'] = _shape(df, when)
    if when is not None:
        t = _times(df[when])
        if (since or until) and t.isna().all():
            raise ValueError(f'제출 시각({when})을 날짜로 읽지 못해 --since/--until을 쓸 수 없습니다. 예: {df[when].iloc[0]!s}')
        if 'utc' in str(when).lower():
            t = t + pd.to_timedelta(tz, unit='h')  # read in Korean time
        keep = pd.Series(True, index=df.index)
        if since:
            keep &= t >= pd.Timestamp(since)
        if until:
            keep &= t < pd.Timestamp(until) + pd.to_timedelta(1, unit='D')
        df, t = df[keep], t[keep]
        if t.notna().any():
            info['window'] = (t.min(), t.max(), 'KST' if 'utc' in str(when).lower() and tz == 9 else '')
    elif since or until:
        raise ValueError('제출 시각 열(Submit Date, 타임스탬프 등)이 없어 --since/--until을 쓸 수 없습니다.')
    info['n'] = len(df)
    out = [_count(spec, df) for spec in specs]
    for k, q in enumerate(out, 1):
        q['no'] = k
        if q['title'] is None:
            q['title'] = f'복수 선택 문항 (선택지 {len(specs[k - 1]["cols"])}개)'
    return out, info


def ranked(counts):
    """[(rank label, option, count)] by count; equal counts share a rank (공동 2위)."""
    items = sorted(counts.items(), key=lambda kv: (-kv[1], list(counts).index(kv[0])))
    out = []
    for opt, c in items:
        rank = 1 + sum(1 for _, x in items if x > c)
        tie = sum(1 for _, x in items if x == c) > 1
        out.append((f'{"공동 " if tie else ""}{rank}위', opt, c))
    return out


def words(answers, top=8):
    counts = {}
    for a in answers:
        for w in set(re.findall(r'[가-힣A-Za-z]{2,}', str(a))):
            if re.search(r'(습니다|니다|어요|아요|해요|네요|지만|는데|었|았|겠|싶|하고|해서|하는|했|된|되|면서|려고)', w):
                continue  # a verb, not a topic
            w = re.sub(r'(으로|에서|에게|은|는|이|가|을|를|에|의|도|로|과|와)$', '', w) if len(w) > 2 else w
            if len(w) >= 2 and w not in STOP:
                counts[w] = counts.get(w, 0) + 1
    return sorted(((w, c) for w, c in counts.items() if c >= 2), key=lambda x: -x[1])[:top]


def _mask(text):
    text = re.sub(r'[\w.+-]+@[\w-]+\.[\w.]+', '(메일)', str(text))
    text = re.sub(r'01[016-9][-. ]?\d{3,4}[-. ]?\d{4}', '(전화)', text)
    return text


def survey(path, names=None, since=None, until=None, quotes=False, top=8):
    qs, info = read_survey(path, since, until)
    labels = [x.strip() for x in str(names).split(',')] if names else []
    for q, label in zip(qs, labels):
        if label:
            q['title'] = label
    head = f'설문 요약 · {info["file"]} · 응답 {info["n"]}명'
    if info['window']:
        a, b, zone = info['window']
        head += f' ({a:%Y-%m-%d %H:%M} ~ {b:%Y-%m-%d %H:%M}{" " + zone if zone else ""})'
    lines = [head]
    if info['pii']:
        lines.append(f'개인 정보 열 {len(info["pii"])}개({", ".join(info["pii"][:4])})는 읽지 않았습니다. 장표에는 집계만 씁니다.')
    if since or until:
        full, _ = read_survey(path)
        lines.append(f'기간: {since or "처음"} ~ {until or "끝"}만 셌습니다(전체 응답과 다르면 아래 문항에 표시).')
    for q in qs:
        kind = {'multi': '복수 선택', 'single': '하나 선택', 'scale': '척도', 'text': '서술형'}[q['kind']]
        extra = f' · 1인 평균 {q["per_person"]}개' if q['kind'] == 'multi' else ''
        lines.append(f'\nQ{q["no"]} {q["title"]} ({kind} · {q["n"]}명{extra})')
        if q['kind'] in ('multi', 'single'):
            for rank, opt, c in ranked(q['counts'])[:top]:
                lines.append(f'   {rank} {opt} {c} ({c / q["n"] * 100 if q["n"] else 0:.0f}%)')
            if len(q['counts']) > top:
                lines.append(f'   (선택지 {len(q["counts"]) - top}개 더)')
            if since or until:
                same = next((f for f in full if f['no'] == q['no'] and f['kind'] == q['kind']), None)
                if same and same['n'] != q['n']:  # the same question in every answer: do the leading options keep their order?
                    common = set(q['counts']) & set(same['counts'])
                    a = [o for _, o, _ in ranked(q['counts']) if o in common][:5]
                    b = [o for _, o, _ in ranked(same['counts']) if o in common][:5]
                    if a != b:
                        lines.append(f'   ↳ 전체 응답({same["n"]}명)에서는 순서가 다릅니다: ' + ' > '.join(b[:4]))
        elif q['kind'] == 'scale':
            dist = ' · '.join(f'{k}점 {v}' for k, v in q['counts'].items())
            lines.append(f'   평균 {q["mean"]} / {q["max"]} · 상위 2점 {q["top2"]}% · {dist}')
        else:
            lines.append(f'   평균 {q["chars"]}자 · 자주 나온 말: ' + (' · '.join(f'{w} {c}' for w, c in words(q['answers'])) or '없음'))
            if quotes:
                from collections import Counter
                same = Counter(x for x in q['answers'] if 8 <= len(x) <= 80)  # the same sentence once, with how many wrote it
                for a, k in sorted(same.items(), key=lambda kv: -kv[1])[:5]:
                    lines.append(f'   “{_mask(a)}”' + (f' ×{k}' if k > 1 else ''))
    lines.append('\n장표로: pptkit survey 파일 --q 번호 --emit bars [--top 4] [--deck deck.html]  ·  차트: --emit chart')
    lines.append('비율은 그 문항에 답한 사람 기준입니다. 서술형 원문을 장표에 옮길 때는 이름·연락처를 빼고 짧게, 동의가 필요한지 확인하세요.')
    return '\n'.join(lines)


def emit(path, q_no, kind='bars', top=4, since=None, until=None, names=None, left=64, top_px=196, width=760, row=80,
         highlight=1, deck=None, color=None, count=False, labels=None):
    """labels: shorter names for the shown rows, in rank order ("인턴·프로젝트 기회 얻기,경험 쌓기,…")."""
    from html import escape
    from .html_accent import accent
    from .html_diagrams import _mix
    qs, info = read_survey(path, since, until)
    qnames = [x.strip() for x in str(names).split(',')] if names else []
    for q, label in zip(qs, qnames):
        if label:
            q['title'] = label
    q = next((x for x in qs if x['no'] == int(q_no)), None)
    if q is None or q['kind'] not in ('multi', 'single'):
        raise ValueError(f'--q {q_no}: 선택형 문항 번호를 주세요(pptkit survey {info["file"]}로 확인).')
    hexa, origin = accent(color, deck)
    rows = ranked(q['counts'])[:top]
    short = [x.strip() for x in str(labels).split(',')] if labels else []
    rows = [(r, short[i] if i < len(short) and short[i] else o, c) for i, (r, o, c) in enumerate(rows)]
    base = q['n'] or 1
    kind_word = '여러 개 선택' if q['kind'] == 'multi' else '하나 선택'
    source = f'자료: {escape(q["title"])} · 응답 {q["n"]}명, {kind_word}'
    if kind == 'chart':
        import json
        ident = f'survey-q{q["no"]}'
        spec = {'type': 'bar', 'categories': [o for _, o, _ in rows], 'series': [{'name': '응답 비율(%)', 'values': [float(f'{c / base * 100:.0f}') for _, _, c in rows]}],
                'highlight': [o for _, o, _ in rows[:highlight]] if highlight else None, 'numberFormat': '0"%"', 'colors': [hexa.lstrip('#')],
                'showValues': True, 'source': source.replace('자료: ', '')}
        spec = {k: v for k, v in spec.items() if v is not None}
        return (f'<!-- survey Q{q["no"]} · accent {hexa} from {origin} -->\n'
                f'<script type="application/json" id="{ident}">{json.dumps(spec, ensure_ascii=False)}</script>\n'
                f'<!-- <div data-pptx="chart" data-source="{ident}" style="left:..px;top:..px;width:..px;height:..px"></div> -->')
    from .html_theme import _readable
    ink = _readable(hexa, '#FFFFFF')  # the leading share in the accent, deepened until it reads on white
    light = _mix(hexa, '#FFFFFF', 0.55)
    track = _mix(hexa, '#FFFFFF', 0.88)
    out = [f'<!-- survey Q{q["no"]} {escape(q["title"])} · {q["n"]}명 · accent {hexa} from {origin} -->']
    gap = 12
    bar_w = max(120, round(width * 0.24))
    pct_w = 92 if count else 72
    label_w = width - bar_w - pct_w - 64
    from .html_ui import text_width
    long_labels = []
    for i, (rank, opt, c) in enumerate(rows):
        y = top_px + i * (row + gap)
        lead = i < highlight
        share = c / base * 100
        size = 24 if row >= 72 else 20
        while size > 17 and text_width(opt, size, True) > label_w:
            size -= 1  # a long option: smaller type first, then two lines
        lines = 1 if text_width(opt, size, True) <= label_w else 2
        if lines == 2:
            long_labels.append(opt)
        out.append(f'<div data-pptx="shape" style="left:{left}px;top:{y}px;width:{width}px;height:{row}px;background:#FFFFFF;'
                   f'border-radius:16px;border:1px solid #D5D8CF"></div>')
        out.append(f'<p data-pptx="text" style="left:{left + 24}px;top:{y + (row - size * 1.25 * lines) / 2:.0f}px;width:{label_w}px;'
                   f'font-size:{size}px;line-height:1.25;color:#20221F;font-weight:700">{escape(opt)}</p>')
        bx = left + 24 + label_w + 12
        out.append(f'<div data-pptx="shape" style="left:{bx}px;top:{y + row / 2 - 6:.0f}px;width:{bar_w}px;height:12px;background:{track};border-radius:6px"></div>')
        out.append(f'<div data-pptx="shape" style="left:{bx}px;top:{y + row / 2 - 6:.0f}px;width:{max(6, round(bar_w * c / rows[0][2]))}px;height:12px;'
                   f'background:{hexa if lead else light};border-radius:6px"></div>')
        tail = f'{share:.0f}%' + (f'<span style="font-size:14px;font-weight:400"> {c}명</span>' if count else '')
        out.append(f'<p data-pptx="text" style="left:{bx + bar_w + 8}px;top:{y + (row - 28 * 1.3) / 2:.0f}px;width:{pct_w}px;font-size:26px;'
                   f'line-height:1.3;text-align:right;font-weight:700;color:{ink if lead else "#5B6573"}">{tail}</p>')
    y = top_px + len(rows) * (row + gap)
    out.append(f'<p data-pptx="text" style="left:{left}px;top:{y + 4}px;width:{width}px;font-size:13px;color:#5B6573">{source}'
               f'{" · 비율은 답한 사람 중 고른 사람" if q["kind"] == "multi" else ""}</p>')
    if long_labels:
        out.insert(1, f'<!-- 두 줄로 들어간 선택지 {len(long_labels)}개: --labels "짧은 이름,…"으로 줄이면 한 줄에 크게 들어갑니다 -->')
    return '\n'.join(out)
