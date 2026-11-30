"""Edits made in PowerPoint after `html build` must not vanish on the next build.

Each build stores the file hash and a small snapshot (per slide: shape name, text, box, table cells, chart values)
in deck.editable.json. Before writing deck.pptx again, the current file is compared with that snapshot; if someone
changed text, numbers, positions or slides in PowerPoint, the build stops and lists the changes so they can be
carried into the HTML first. `pptkit html changes deck.pptx` prints the same list.
"""
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path

from pptx import Presentation

PX = 9525


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _shape(s):
    item = {'name': s.name, 'box': [round((v or 0) / PX) for v in (s.left, s.top, s.width, s.height)]}
    if s.has_text_frame and s.text_frame.text.strip():
        item['text'] = s.text_frame.text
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


def snapshot(path):
    return [[_shape(s) for s in slide.shapes] for slide in Presentation(path).slides]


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


def _slide_changes(n, old, new):
    out = []
    before, after = {s['name']: s for s in old}, {s['name']: s for s in new}
    for name, o in before.items():
        if name not in after:
            out.append(f'S{n}: 삭제됨 {_label(o)}')
            continue
        a = after[name]
        if o.get('text') != a.get('text'):
            out.append(f"S{n} {name}: {_textdiff(o.get('text', ''), a.get('text', ''))}")
        if o.get('cells') != a.get('cells') and o.get('cells') and a.get('cells'):
            cells = [(r, c, v, a['cells'][r][c]) for r, row in enumerate(o['cells']) for c, v in enumerate(row)
                     if r < len(a['cells']) and c < len(a['cells'][r]) and a['cells'][r][c] != v]
            shape_change = len(o['cells']) != len(a['cells']) or len(o['cells'][0]) != len(a['cells'][0])
            out += [f"S{n} {name} 표 ({r + 1},{c + 1}): '{_clip(v, 20)}' → '{_clip(w, 20)}'" for r, c, v, w in cells[:8]]
            if len(cells) > 8:
                out.append(f'S{n} {name} 표: 셀 {len(cells) - 8}개 더 바뀜')
            if shape_change:
                out.append(f"S{n} {name} 표 크기: {len(o['cells'])}×{len(o['cells'][0])} → "
                           f"{len(a['cells'])}×{len(a['cells'][0])}")
        if o.get('chart') and a.get('chart') and o['chart'] != a['chart']:
            for ser, vals in a['chart']['series'].items():
                if o['chart']['series'].get(ser) != vals:
                    out.append(f"S{n} {name} 차트 '{ser}': {o['chart']['series'].get(ser)} → {vals}")
            if o['chart']['categories'] != a['chart']['categories']:
                out.append(f"S{n} {name} 차트 항목: {o['chart']['categories']} → {a['chart']['categories']}")
        if max(abs(x - y) for x, y in zip(o['box'], a['box'])) > 4:
            out.append(f"S{n} {_label(o)}: 위치·크기 {tuple(o['box'])} → {tuple(a['box'])} px")
    for name, a in after.items():
        if name not in before:
            out.append(f'S{n}: 새 도형 {_label(a)}')
    return out


def compare(old, new):
    """Readable changes between two snapshots. Slides are aligned by content, so an inserted slide is one change."""
    key = lambda slide: tuple((s['name'], s.get('text')) for s in slide)
    out = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, [key(s) for s in old], [key(s) for s in new], autojunk=False).get_opcodes():
        if op == 'equal':
            out += [c for k in range(i2 - i1) for c in _slide_changes(j1 + k + 1, old[i1 + k], new[j1 + k])]
            continue
        pairs = min(i2 - i1, j2 - j1) if op == 'replace' else 0
        for k in range(pairs):
            out += _slide_changes(j1 + k + 1, old[i1 + k], new[j1 + k])
        for k in range(i1 + pairs, i2):
            first = next((s.get('text') for s in old[k] if s.get('text')), '')
            out.append(f"원래 S{k + 1} 삭제됨: '{_clip(first)}'")
        for k in range(j1 + pairs, j2):
            first = next((s.get('text') for s in new[k] if s.get('text')), '')
            out.append(f"S{k + 1}: 새 장표 '{_clip(first)}'")
    return out


def changes(output):
    """(lines, status) for the deck at `output`; status is 'none', 'saved' (re-saved, same content),
    'changed', 'untracked' (no snapshot: older build or not made by pptkit) or 'missing'."""
    output = Path(output)
    meta = output.with_suffix('.editable.json')
    if not output.exists():
        return [], 'missing'
    try:
        info = json.loads(meta.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return [], 'untracked'
    if 'sha256' not in info:
        return [], 'untracked'
    if digest(output) == info['sha256']:
        return [], 'none'
    lines = compare(info['snapshot'], snapshot(output))
    return lines, 'changed' if lines else 'saved'


def guard(output, force=False):
    """Stop a build that would overwrite PowerPoint edits. Returns a note line ('' when nothing to say)."""
    lines, status = changes(output)
    if status in ('none', 'missing'):
        return ''
    if status == 'saved':
        return 'PowerPoint에서 다시 저장된 파일이지만 글·숫자·위치 변경은 없어 덮어씁니다(서식만 바꿨다면 사라집니다).\n'
    if status == 'untracked':
        info = Path(output).with_suffix('.editable.json')
        if info.exists() or force:  # an older pptkit build: no snapshot to compare
            return ''
        raise ValueError(f'{output}이 이미 있고 pptkit이 만든 기록이 없습니다. 다른 -o를 쓰거나, 덮어써도 되면 --force를 주세요.')
    body = ''.join(f'  {line}\n' for line in lines[:30]) + (f'  … 외 {len(lines) - 30}건\n' if len(lines) > 30 else '')
    if force:
        return f'PowerPoint에서 고친 {len(lines)}건을 버리고 덮어씁니다(--force):\n' + body
    raise ValueError(f'{Path(output).name}은 빌드 후 PowerPoint에서 {len(lines)}건 고쳐졌습니다:\n' + body
                     + '이 내용을 HTML에 먼저 반영한 뒤 다시 빌드하세요. 버려도 되면 --force를 주세요.')
