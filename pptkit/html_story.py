"""From a data table to finished evidence slides: `pptkit html story 매출.xlsx [--pick 1,3,5] [--deck deck.html]`.

`pptkit kpi` finds what the numbers say; this writes each chosen finding as a slide in the deck's own design: the
finding as the title (a sentence with the number, computed, never typed), a native chart from `pptkit pivot` that
remembers its pivot (so `pptkit html refresh` updates it next quarter), the period or category the title talks about
highlighted with its value called out, the side number and two reading lines, and notes with the key line and the
pivot behind it. A new deck (no --deck) opens with a summary slide whose lines jump to each finding.
What the data does not say (why it moved, what to do) is left to the author: the notes say so.
"""
import html
import json
import os
import re
import shlex
from pathlib import Path
from types import SimpleNamespace

from .kpi import analyse

KIND = {'trend': '추세', 'measure': '추세', 'swing': '변화 폭', 'share': '비중', 'spread': '성장 차이', 'mix': '구성 변화',
        'ratio': '비율', 'total': '합계'}


def _t(text, x, y, w, cls='detail', style='', tag='p', extra=''):
    return f'<{tag} data-pptx="text" class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;{style}"{extra}>{text}</{tag}>'


def _r(x, y, w, h=1, color='var(--line)'):
    return f'<div data-pptx="shape" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{color}"></div>'


def _number(n, x=1104):
    return (f'<p data-pptx="text" data-field="slide-number" class="caption muted" '
            f'style="left:{x}px;top:676px;width:112px;text-align:right">{n}</p>')


def _palette(accent):
    from .html_diagrams import _mix
    return [accent, _mix(accent, '#FFFFFF', 0.45), '#8C96A1', _mix(accent, '#000000', 0.35), '#C9CED6']


def chart(source, base, rel, spec_in, ident, tokens):
    """The bound chart script for one candidate: pivot it as `pptkit pivot … --emit chart` does, then style it."""
    from .cli import run_pivot
    from .html_bind import _parse, emit
    args = shlex.split(spec_in['args'])
    a = _parse(' '.join(shlex.quote(x) for x in [rel] + args), base, ())
    a.emit, a.type, a.id = 'chart', spec_in['type'], ident
    pv, pct, attrs = run_pivot(a, say=lambda *x: None)
    frag = emit(a, ['pivot', rel] + args + ['--emit', 'chart', '--type', spec_in['type'], '--id', ident], pv, pct, attrs)
    m = re.search(r'(<script[^>]*>)(.*?)(</script>)', frag, re.S)
    spec = json.loads(m.group(2))
    accent, muted, line = tokens
    series = spec.get('series', [])
    spec['colors'] = ([_palette(accent)[1], accent] if len(series) == 2 and spec_in['type'] == 'column'
                      else [c.lstrip('#') for c in _palette(accent)])
    spec['colors'] = [c.lstrip('#') for c in spec['colors']]
    for s in series:
        s.pop('color', None)
    spec.update(labelColor=muted, gridColor=line, fontSize=16, source=Path(source).name,
                showValues=spec_in['type'] != 'line' and len(spec.get('categories', [])) <= 12)
    values = [abs(v) for s in series for v in s.get('values', []) if isinstance(v, (int, float))]
    if spec_in.get('format'):
        spec['numberFormat'] = spec_in['format']
    elif values and max(values) >= 1000:
        spec['numberFormat'] = '#,##0'
    if spec_in.get('highlight') and spec_in['highlight'] in spec.get('categories', []):
        spec['highlight'] = spec_in['highlight']
    calls = {k: v for k, v in (spec_in.get('callouts') or {}).items() if k in spec.get('categories', [])}
    if calls and spec_in['type'] in ('column', 'bar', 'line'):
        spec['callouts'] = calls
    if len(series) > 1:
        spec['legend'] = 'top'
    return m.group(1) + json.dumps(spec, ensure_ascii=False) + m.group(3)


def finding(c, k, n, mode, script, ident, name, number_led=False, last=False):
    """One finding. Chart-led: the chart wide on the left, the number and reading on the right. Number-led (every
    other slide, so a run of findings keeps a rhythm): the number large on the left, a smaller chart on the right."""
    big, label = c['big']
    body = _t(f'KEY METRIC {k:02} · {KIND.get(c["kind"], "지표")}', 64, 40, 900, 'label accent')
    body += _t(html.escape(c['claim']), 64, 70, 1152, 'title', tag='h2')
    if number_led:
        body += _t(html.escape(big), 60, 244, 560, 'accent', 'font-size:120px;line-height:1.2;font-weight:700;letter-spacing:-4px')
        body += _t(html.escape(label), 68, 404, 540, 'label muted')
        body += _r(68, 448, 540)
        for i, line in enumerate(c['reading'][:3]):
            body += _t(html.escape(line), 68, 470 + i * 52, 540, 'detail')
        body += f'<div data-pptx="chart" data-source="{ident}" style="left:664px;top:244px;width:560px;height:316px"></div>{script}'
    else:
        body += f'<div data-pptx="chart" data-source="{ident}" style="left:48px;top:236px;width:812px;height:404px"></div>{script}'
        body += _r(904, 244, 2, 388)
        body += _t(html.escape(big), 944, 244, 280, 'accent', 'font-size:60px;line-height:1.1;font-weight:700;letter-spacing:-2px')
        body += _t(html.escape(label), 948, 330, 276, 'label muted')
        body += _r(948, 378, 268)
        for i, line in enumerate(c['reading'][:3]):
            body += _t(html.escape(line), 948, 400 + i * 60, 268, 'detail')
    body += _t(f'자료: {html.escape(name)} · 숫자는 pptkit pivot 계산값', 64, 676, 900, 'caption muted') + _number(n)
    notes = (f'[핵심] {c["claim"]}.\n'
             f'[메모] 숫자: pptkit pivot {name} {c["cmd"]}. 왜 이렇게 됐는지와 그래서 무엇을 할지는 자료에 없다. '
             '확인한 원인과 제안을 한 문장씩 덧붙인다.\n'
             + ('[전환] 이 숫자를 바탕으로 결정해 주실 것을 말씀드리겠습니다.' if last else '[전환] 이어서 다음 지표를 보겠습니다.'))
    return (f'<section class="slide {mode}" id="story-{k}">{body}<aside data-notes>{html.escape(notes)}</aside></section>')


def summary(chosen, ks, mode, name, questions):
    body = _t(f'SUMMARY · {html.escape(name)}', 64, 40, 900, 'label accent')
    body += _t(f'자료에서 먼저 볼 숫자 {len(chosen)}가지', 64, 70, 1152, 'title', tag='h2')
    gap = min(104, 420 // max(1, len(chosen)))
    for i, (c, k) in enumerate(zip(chosen, ks)):
        y = 200 + i * gap
        body += _t(f'{i + 1:02}', 64, y + 6, 60, 'label accent')
        body += _t(html.escape(c['claim']), 136, y, 760, 'body', extra=f' data-href="#story-{k}"')
        body += _t(html.escape(c['headline']), 936, y - 4, 280, 'subhead accent', 'text-align:right')
        body += _r(64, y + gap - 18, 1152)
    note = f' · 확인할 것 {len(questions)}개는 발표 전에 정합니다' if questions else ''
    body += _t(f'자료: {html.escape(name)}{note}', 64, 676, 1000, 'caption muted') + _number(1)
    notes = (f'[핵심] 결론부터 말씀드리면, {chosen[0]["claim"]}.\n'
             '나머지 근거를 차례로 보겠습니다.\n'
             '[메모] 줄을 누르면 그 장으로 간다. 독자가 결정할 일과 이어지지 않는 줄은 지운다.\n[전환] 첫 번째 숫자부터 보겠습니다.')
    return f'<section class="slide {mode}" id="story-summary">{body}<aside data-notes>{html.escape(notes)}</aside></section>'


def pick_default(cands, count):
    """Findings worth a slide each: the main measure's latest change first, then the strongest finding of each other
    kind (score: how far from "nothing happened"), then the next strongest; drawable and not repeating another."""
    usable = [i for i, c in enumerate(cands) if c.get('chart') and not c.get('repeats')]
    lead = [i for i in usable if cands[i]['kind'] == 'trend'][:1]
    rest = sorted((i for i in usable if i not in lead), key=lambda i: -cands[i]['score'])
    chosen, kinds = [], set()
    for i in rest:
        if cands[i]['kind'] not in kinds:
            chosen.append(i)
            kinds.add(cands[i]['kind'])
    chosen += [i for i in rest if i not in chosen]
    chosen = lead + sorted(chosen[:max(0, count - len(lead))], key=lambda i: -cands[i]['score'])
    return chosen


def story(source, deck=None, out=None, pick=None, val=None, time=None, design='strategy', count=4):
    from .html_accent import deck_var
    r = analyse(source, val, time)
    cands = r['cands']
    if pick:
        try:
            idx = [int(x) - 1 for x in str(pick).split(',') if x.strip()]
        except ValueError:
            raise ValueError('--pick은 pptkit kpi의 후보 번호입니다(예: 1,3,5).')
        bad = [i + 1 for i in idx if not 0 <= i < len(cands) or not cands[i].get('chart')]
        if bad:
            raise ValueError(f'후보 {", ".join(map(str, bad))}번은 없거나 차트로 그릴 수 없습니다. pptkit kpi {r["name"]}로 번호를 확인하세요.')
    else:
        idx = pick_default(cands, count)
    if not idx:
        raise ValueError('장표로 만들 후보가 없습니다. pptkit kpi로 열 역할을 확인하세요(기간·범주·측정값).')
    chosen = [cands[i] for i in idx]
    fresh = not deck
    path = Path(deck) if deck else Path(out or Path(str(source).split('#')[0]).stem + '-story.html')
    if fresh:
        if path.exists():
            raise ValueError(f'{path}가 이미 있습니다. --deck {path}로 덧붙이거나 -o로 다른 이름을 주세요.')
        from .html_deck import run
        run(SimpleNamespace(html_action='init', out=path, design=design))
    elif not path.is_file():
        raise FileNotFoundError(path)
    page = path.read_text(encoding='utf-8')
    accent, mode = deck_var(path, '--accent')
    mode = mode or design
    tokens = (accent or '#1F3A68', (deck_var(path, '--muted')[0] or '#5B6573').lstrip('#'), (deck_var(path, '--line')[0] or '#D3D9E3').lstrip('#'))
    file_part, sep, sheet = str(source).partition('#')
    rel = os.path.relpath(Path(file_part).resolve(), path.parent.resolve()).replace(os.sep, '/') + (sep + sheet if sep else '')
    start = max([int(x) for x in re.findall(r'id="story-(\d+)"', page)] or [0])
    ks = [start + i + 1 for i in range(len(chosen))]
    before = 0 if fresh else page.count('<section')
    slides = [summary(chosen, ks, mode, r['name'], r['questions'])] if fresh and len(chosen) > 1 else []
    for c, k in zip(chosen, ks):
        ident = f'story-{k}-chart'
        script = chart(source, path.parent, rel, c['chart'], ident, tokens)
        slides.append(finding(c, k, before + len(slides) + 1, mode, script, ident, r['name'], number_led=(k - start) % 2 == 0, last=k == ks[-1]))
    if fresh:
        first = page.find('<section')
        page = page[:first] + ''.join(slides) + re.sub(r'<section\b.*?</section>', '', page[first:], flags=re.S)
        page = re.sub(r'<title>.*?</title>', f'<title>{html.escape(r["name"])} 핵심지표</title>', page, count=1, flags=re.S)
    else:
        end = page.rfind('</section>') + len('</section>')
        page = page[:end] + ''.join(slides) + page[end:]
    path.write_text(page, encoding='utf-8')
    lines = [f'자료 장표 {len(slides)}장 → {path}' + (' (요약 1장 + 지표 장)' if fresh and len(chosen) > 1 else f' (S{before + 1}부터)')]
    for c, k in zip(chosen, ks):
        lines.append(f'  {cands.index(c) + 1}. {c["claim"]}')
    if r['questions']:
        lines.append('확인할 것(발표 전에 사용자에게):')
        lines += [f'- {q}' for q in r['questions']]
    lines.append('제목은 자료가 말하는 사실만입니다. 왜 그런지·무엇을 할지는 노트의 [메모]대로 확인해서 덧붙이세요.')
    lines.append(f'다음: pptkit html preview {path.name} → build. 새 자료가 오면 pptkit html refresh {path.name} --data 옛파일=새파일'
                 ' (제목·강조의 숫자와 기간은 refresh가 알려 주는 대로 고칩니다).')
    return '\n'.join(lines)
