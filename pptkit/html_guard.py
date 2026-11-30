"""Edits made in PowerPoint after `html build` must not vanish on the next build.

Each build stores the file hash and a small snapshot (per slide: shape name, text, box, table cells, chart values)
in deck.editable.json. Before writing deck.pptx again, the current file is compared with that snapshot; if someone
changed text, numbers, positions or slides in PowerPoint, the build stops and lists the changes so they can be
carried into the HTML first. `pptkit html changes deck.pptx` prints the same list.
"""
from difflib import SequenceMatcher
import hashlib
import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_COLOR_TYPE, MSO_FILL

PX = 9525


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _shape(s):
    item = {'name': s.name, 'box': [round((v or 0) / PX) for v in (s.left, s.top, s.width, s.height)]}
    if s.has_text_frame and s.text_frame.text.strip():
        item['text'] = s.text_frame.text
        item['runs'] = [[r.text, r.font.size.pt if r.font.size else None, r.font.bold, _color(r.font.color)]
                        for para in s.text_frame.paragraphs for r in para.runs]
    try:
        if s.fill.type == MSO_FILL.SOLID:
            item['fill'] = _color(s.fill.fore_color)
    except (AttributeError, TypeError, NotImplementedError):  # pictures, charts, connectors have no fill
        pass
    if getattr(s, 'has_table', False) and s.has_table:
        item['cells'] = [[c.text for c in row.cells] for row in s.table.rows]
    if getattr(s, 'has_chart', False) and s.has_chart:
        try:
            plot = s.chart.plots[0]
            item['chart'] = {'categories': [str(c) for c in plot.categories],
                             'series': {ser.name: list(ser.values) for p in s.chart.plots for ser in p.series}}
        except Exception:  # a chart PowerPoint rebuilt in a form python-pptx cannot read: compare the rest
            pass
    return item


def _color(color):
    try:
        if color.type == MSO_COLOR_TYPE.RGB:
            return str(color.rgb)
        if color.type == MSO_COLOR_TYPE.SCHEME:
            return str(color.theme_color).split()[0].lower()
    except (AttributeError, TypeError):
        pass
    return None


def _chars(runs):
    """Per-character (size, bold, colour) along the runs' text."""
    return [tuple(r[1:]) for r in runs for _ in r[0]]


def _style_words(old, new):
    words = []
    if old[0] != new[0]:
        words.append(f'크기 {old[0] or "기본"}→{new[0] or "기본"}pt')
    if bool(old[1]) != bool(new[1]):
        words.append('굵게' if new[1] else '굵게 해제')
    if old[2] != new[2]:
        words.append(f'색 #{old[2] or "기본"}→#{new[2] or "기본"}')
    return ', '.join(words)


def _format_changes(o, a):
    """Spans of the same text whose size, weight or colour changed: '17.4%' 색 #1B2430→#C00000."""
    text = ''.join(r[0] for r in a['runs'])
    before, after = _chars(o['runs']), _chars(a['runs'])
    if text != ''.join(r[0] for r in o['runs']) or before == after:
        return []
    spans, start = [], None
    for i in range(len(text) + 1):
        differs = i < len(text) and before[i] != after[i]
        if differs and start is None:
            start = i
        elif start is not None and (not differs or before[i] != before[start] or after[i] != after[start]):
            spans.append((start, i))
            start = i if differs else None
    return [(text[x:y], after[x], _style_words(before[x], after[x])) for x, y in spans if text[x:y].strip()]


def _flat(shapes, prefix=''):
    """Shapes with group members listed too (a map's labels live in its group), named group/member."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    out = []
    for s in shapes:
        if s.shape_type == MSO_SHAPE_TYPE.GROUP:
            out += _flat(s.shapes, f'{prefix}{s.name}/')
        else:
            item = _shape(s)
            item['name'] = prefix + item['name']
            out.append(item)
    return out


def snapshot(path):
    return [_flat(slide.shapes) for slide in Presentation(path).slides]


def save(output, report):
    """Add the hash and snapshot of the freshly written deck to its .editable.json."""
    output = Path(output)
    report = dict(report, sha256=digest(output), snapshot=snapshot(output))
    output.with_suffix('.editable.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')


def _clip(t, n=36):
    t = ' '.join(str(t).split())
    return t if len(t) <= n else t[:n - 1] + '…'


def _textdiff(a, b, ctx=10):
    """'…1,321억 원으로…' → '…1,325억 원으로…': the changed part with a little context, so a long sentence
    still shows what changed and the old words can be found in the HTML."""
    a, b = ' '.join(str(a).split()), ' '.join(str(b).split())
    if max(len(a), len(b)) <= 40:
        return f"'{a}' → '{b}'"
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    q = 0
    while q < min(len(a), len(b)) - p and a[-1 - q] == b[-1 - q]:
        q += 1
    cut = lambda t: ('…' if p > ctx else '') + t[max(0, p - ctx):len(t) - max(0, q - ctx)] + ('…' if q > ctx else '')
    return f"'{cut(a)}' → '{cut(b)}'"


def _label(item):
    return f"{item['name']}" + (f" '{_clip(item['text'], 20)}'" if item.get('text') else '')


def _norm(t):
    return ' '.join(str(t or '').split())


def _slide_changes(n, old, new):
    """Changes on one slide as dicts: {'slide', 'kind', 'line', ...what a rebuild must reproduce}."""
    out = []
    add = lambda kind, line, **kw: out.append({'slide': n, 'kind': kind, 'line': line, **kw})
    before, after = {s['name']: s for s in old}, {s['name']: s for s in new}
    for name, o in before.items():
        if name not in after:
            add('delete', f'S{n}: 삭제됨 {_label(o)}', shape=o)
            continue
        a = after[name]
        if o.get('text') != a.get('text'):
            add('text', f"S{n} {name}: {_textdiff(o.get('text', ''), a.get('text', ''))}", text=a.get('text', ''),
                old=o.get('text', ''), name=name)
        elif o.get('runs') and a.get('runs'):  # same words, maybe a number made red or bold in PowerPoint
            for span, style, words in _format_changes(o, a)[:4]:
                add('format', f"S{n} {name} 서식 '{_clip(span, 20)}': {words}", span=span, style=list(style), text=a['text'])
        if o.get('fill') != a.get('fill') and o.get('fill') and a.get('fill'):
            add('fill', f"S{n} {_label(o)}: 채우기 #{o['fill']} → #{a['fill']}", fill=a['fill'], shape=a)
        if o.get('cells') != a.get('cells') and o.get('cells') and a.get('cells'):
            cells = [(r, c, v, a['cells'][r][c]) for r, row in enumerate(o['cells']) for c, v in enumerate(row)
                     if r < len(a['cells']) and c < len(a['cells'][r]) and a['cells'][r][c] != v]
            for r, c, v, w in cells:
                add('cell', f"S{n} {name} 표 ({r + 1},{c + 1}): '{_clip(v, 20)}' → '{_clip(w, 20)}'", cell=(r, c, w),
                    old=v, text=w, name=name)
            if len(o['cells']) != len(a['cells']) or len(o['cells'][0]) != len(a['cells'][0]):
                add('table', f"S{n} {name} 표 크기: {len(o['cells'])}×{len(o['cells'][0])} → "
                             f"{len(a['cells'])}×{len(a['cells'][0])}", cells=a['cells'])
        if o.get('chart') and a.get('chart') and o['chart'] != a['chart']:
            for ser, vals in a['chart']['series'].items():
                if o['chart']['series'].get(ser) != vals:
                    add('chart', f"S{n} {name} 차트 '{ser}': {o['chart']['series'].get(ser)} → {vals}",
                        series=ser, values=vals)
            if o['chart']['categories'] != a['chart']['categories']:
                add('categories', f"S{n} {name} 차트 항목: {o['chart']['categories']} → {a['chart']['categories']}",
                    categories=a['chart']['categories'])
        if max(abs(x - y) for x, y in zip(o['box'], a['box'])) > 4:
            add('move', f"S{n} {_label(o)}: 위치·크기 {tuple(o['box'])} → {tuple(a['box'])} px", shape=a)
    for name, a in after.items():
        if name not in before:
            x, y, w, h = a['box']
            add('add', f'S{n}: 새 도형 {_label(a)} ({x},{y},{w}×{h}px)', shape=a)
    return out


def compare(old, new):
    """Changes between two snapshots, in slide order. Slides are aligned by content, so an inserted slide is one
    change and an edited slide is still compared with itself."""
    key = lambda slide: tuple((s['name'], s.get('text')) for s in slide)
    out = []
    first = lambda slide: next((s.get('text') for s in slide if s.get('text')), '')
    for op, i1, i2, j1, j2 in SequenceMatcher(None, [key(s) for s in old], [key(s) for s in new], autojunk=False).get_opcodes():
        if op == 'equal':
            out += [c for k in range(i2 - i1) for c in _slide_changes(j1 + k + 1, old[i1 + k], new[j1 + k])]
            continue
        pairs, j = [], j1  # edited slides pair with their most similar successor, in order
        for i in range(i1, i2):
            best = max(range(j, j2), key=lambda k: _similar(old[i], new[k]), default=None)
            if best is not None and _similar(old[i], new[best]) >= 0.5:
                pairs.append((i, best))
                j = best + 1
        for i, k in pairs:
            out += _slide_changes(k + 1, old[i], new[k])
        for i in sorted(set(range(i1, i2)) - {i for i, _ in pairs}):
            out.append({'slide': i + 1, 'kind': 'slide-delete', 'text': first(old[i]), 'shapes': old[i],
                        'line': f"원래 S{i + 1} 삭제됨: '{_clip(first(old[i]))}'"})
        for k in sorted(set(range(j1, j2)) - {k for _, k in pairs}):
            out.append({'slide': k + 1, 'kind': 'slide-add', 'text': first(new[k]), 'shapes': new[k],
                        'line': f"S{k + 1}: 새 장표 '{_clip(first(new[k]))}' (HTML에 section으로 추가)"})
    return sorted(out, key=lambda c: c['slide'])


def _similar(a, b):
    """Share of shapes (name and text) two slides have in common."""
    sa = {(s['name'], s.get('text')) for s in a}
    sb = {(s['name'], s.get('text')) for s in b}
    return len(sa & sb) / max(len(sa), len(sb), 1)


def _carried(change, draft, current):
    """Whether the new build reproduces one PowerPoint edit. Shapes are found by content, not by name: names of
    unnamed HTML elements shift when elements are added."""
    shapes = [s for slide in draft for s in slide]
    texts = [_norm(s.get('text')) for s in shapes]
    near = lambda a, b: max(abs(x - y) for x, y in zip(a, b)) <= 6
    kind = change['kind']
    if kind == 'text':
        return _norm(change['text']) in texts
    if kind == 'cell':
        r, c, v = change['cell']
        return any(r < len(s['cells']) and c < len(s['cells'][r]) and _norm(s['cells'][r][c]) == _norm(v)
                   for s in shapes if s.get('cells'))
    if kind == 'table':
        return any([[_norm(x) for x in row] for row in s['cells']] == [[_norm(x) for x in row] for row in change['cells']]
                   for s in shapes if s.get('cells'))
    if kind == 'chart':
        return any(s['chart']['series'].get(change['series']) is not None
                   and all(abs((a or 0) - (b or 0)) < 1e-6 for a, b in zip(s['chart']['series'][change['series']], change['values']))
                   for s in shapes if s.get('chart'))
    if kind == 'categories':
        return any(s['chart']['categories'] == change['categories'] for s in shapes if s.get('chart'))
    if kind == 'format':
        for sh in shapes:
            if _norm(sh.get('text')) == _norm(change['text']) and sh.get('runs'):
                text = ''.join(r[0] for r in sh['runs'])
                at = text.find(change['span'])
                if at >= 0 and all(list(c) == change['style'] for c in _chars(sh['runs'])[at:at + len(change['span'])]):
                    return True
        return False
    if kind == 'fill':
        near6 = lambda a, b: max(abs(x - y) for x, y in zip(a, b)) <= 6
        return any(sh.get('fill') == change['fill'] and near6(sh['box'], change['shape']['box']) for sh in shapes)
    if kind == 'add' and change['shape'].get('text'):  # a note someone typed in: the words matter, not its exact box
        return _norm(change['shape']['text']) in texts
    if kind in ('move', 'add'):
        shape = change['shape']
        same = [s for s in shapes if (_norm(s.get('text')) == _norm(shape.get('text')) if shape.get('text')
                                      else not s.get('text') and s['name'] == shape['name'])]
        if not shape.get('text') and kind == 'add':
            same = [s for s in shapes if not s.get('text')]
        return any(near(s['box'], shape['box']) for s in same)
    if kind == 'delete':
        shape = change['shape']
        if shape.get('text'):
            now = sum(_norm(s.get('text')) == _norm(shape['text']) for slide in current for s in slide)
            return texts.count(_norm(shape['text'])) <= now
        return not any(near(s['box'], shape['box']) and not s.get('text') and not s.get('cells') for s in shapes)
    if kind == 'slide-add':
        return len(draft) >= len(current) and (not change['text'] or _norm(change['text']) in texts)
    if kind == 'slide-delete':
        return len(draft) <= len(current)
    return False


def changes(output):
    """(status, changes) for the deck at `output`; status is 'none', 'saved' (re-saved, same content),
    'changed', 'untracked' (no snapshot: older build or not made by pptkit) or 'missing'."""
    output = Path(output)
    meta = output.with_suffix('.editable.json')
    if not output.exists():
        return 'missing', []
    try:
        info = json.loads(meta.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 'untracked', []
    if 'sha256' not in info:
        return 'untracked', []
    if digest(output) == info['sha256']:
        return 'none', []
    current = snapshot(output)
    found = compare(info['snapshot'], current)
    _echoes(found, current)
    return ('changed' if found else 'saved'), found


NUM = re.compile(r'\d[\d,]*(?:\.\d+)?%?p?')


def _echoes(found, current):
    """A number changed in one place often appears elsewhere too (the table cell and the title). Point at the
    places that still show the old number so the edit is not half-done."""
    for c in found:
        if c['kind'] not in ('text', 'cell'):
            continue
        gone = set(NUM.findall(str(c['old']))) - set(NUM.findall(str(c['text'])))
        gone = {g for g in gone if any(ch.isdigit() for ch in g) and len(g.strip(',')) >= 2}
        hits = []
        for n, slide in enumerate(current, 1):
            for s in slide:
                if s['name'] == c['name'] and n == c['slide']:
                    continue
                body = ' '.join([s.get('text') or ''] + [x for row in s.get('cells') or [] for x in row])
                found_here = [g for g in gone if g in NUM.findall(body)]
                if found_here:
                    hits.append(f"S{n} {s['name']}({', '.join(sorted(found_here))})")
        if hits:
            c['line'] += f"\n    ↳ 바뀌기 전 숫자가 그대로 있는 곳: {', '.join(hits[:4])}. 함께 고칠지 확인하세요."


def _listing(items):
    lines = [c['line'] for c in items]
    return ''.join(f'  {line}\n' for line in lines[:30]) + (f'  … 외 {len(lines) - 30}건\n' if len(lines) > 30 else '')


def guard(output, force=False):
    """Before measuring: refuse to overwrite a file pptkit did not write. Returns (status, changes)."""
    status, found = changes(output)
    if status == 'untracked' and not force and not Path(output).with_suffix('.editable.json').exists():
        raise ValueError(f'{output}이 이미 있고 pptkit이 만든 기록이 없습니다. 다른 -o를 쓰거나, 덮어써도 되면 --force를 주세요.')
    return status, found


def settle(output, draft, state, force=False):
    """After building `draft`: allow it to replace `output` only if every PowerPoint edit is reproduced
    (or --force). Returns the note to print."""
    status, found = state
    if status == 'saved':
        return 'PowerPoint에서 다시 저장된 파일이지만 글·숫자·위치·글자 서식·채우기 변경은 없어 덮어씁니다.\n'
    if status != 'changed':
        return ''
    if force:
        return f'PowerPoint에서 고친 {len(found)}건을 버리고 덮어씁니다(--force):\n' + _listing(found)
    current, built = snapshot(output), snapshot(draft)
    missing = [c for c in found if not _carried(c, built, current)]
    if not missing:
        return f'PowerPoint에서 고친 {len(found)}건이 새 결과에 모두 들어 있어 덮어씁니다.\n'
    raise ValueError(f'{Path(output).name}은 빌드 후 PowerPoint에서 {len(found)}건 고쳐졌고, 그중 {len(missing)}건이 '
                     f'아직 HTML에 없습니다:\n' + _listing(missing)
                     + '이 내용을 HTML에 반영한 뒤 다시 빌드하세요. 버려도 되면 --force를 주세요.')
