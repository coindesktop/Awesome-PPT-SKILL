"""`pptkit html learn deck.pptx`: what the user keeps fixing by hand in PowerPoint, kept as habits for the next deck.

Every build leaves a snapshot of the deck (deck.editable.json). After the user has edited the .pptx, the edits that
repeat (body text made larger, titles made smaller, sentences cut, decorations deleted, one colour swapped for another,
words made bold) are what they would have asked for. With --save they go into the profile: `pptkit profile` and
`html init` show them, and `html preview` points at the places a new deck goes against them.
A single edit is not a habit; a pattern needs at least two places.
"""
import json
import statistics
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from .html_guard import _similar, snapshot

TITLE_PT = 24  # runs this large are headings; below are body text
KINDS = {'vector': '장식·벡터 도형', 'icon': '아이콘', 'image': '그림', 'brand': '로고', 'shape': '도형'}


def _pairs(old, new):
    key = lambda slide: tuple((s['name'], s.get('text')) for s in slide)
    pairs = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, [key(s) for s in old], [key(s) for s in new], autojunk=False).get_opcodes():
        if op == 'equal':
            pairs += [(i1 + k, j1 + k) for k in range(i2 - i1)]
            continue
        j = j1  # an edited slide keeps its shape names even when most of its words changed
        for i in range(i1, i2):
            best = max(range(j, j2), key=lambda k: (_similar(old[i], new[k]), _names(old[i], new[k])), default=None)
            if best is not None and _names(old[i], new[best]) >= 0.5:
                pairs.append((i, best))
                j = best + 1
    return pairs


def _names(a, b):
    sa, sb = {s['name'] for s in a}, {s['name'] for s in b}
    return len(sa & sb) / max(len(sa), len(sb), 1)


def _size(item):
    sizes = [r[1] for r in item.get('runs', []) if r[1]]
    return max(sizes) if sizes else None


def observe(old, new):
    """Raw counts of what changed between two snapshots."""
    seen = {'bigger': [], 'smaller': [], 'title_bigger': [], 'title_smaller': [], 'shorter': [], 'longer': [],
            'deleted': Counter(), 'colors': Counter(), 'bold': 0, 'slides': set()}
    for i, j in _pairs(old, new):
        before, after = {s['name']: s for s in old[i]}, {s['name']: s for s in new[j]}
        for name, o in before.items():
            kind = name.split('/')[-1].split('-')[0]
            if name not in after:
                if kind in KINDS:
                    seen['deleted'][kind] += 1
                    seen['slides'].add(j + 1)
                continue
            a = after[name]
            so, sa = _size(o), _size(a)
            if so and sa and abs(sa - so) >= 1:
                big = so >= TITLE_PT
                seen[('title_' if big else '') + ('bigger' if sa > so else 'smaller')].append((so, sa, j + 1))
            if o.get('text') and a.get('text') and o['text'] != a['text'] and len(o['text']) >= 12:
                r = len(a['text']) / len(o['text'])
                if r < 0.85:
                    seen['shorter'].append((r, j + 1))
                elif r > 1.2:
                    seen['longer'].append((r, j + 1))
            if o.get('text') == a.get('text') and o.get('runs') and a.get('runs'):
                for ro, ra in zip(o['runs'], a['runs']):
                    if ro[3] and ra[3] and ro[3] != ra[3]:
                        seen['colors'][(ro[3], ra[3])] += 1
                    if not ro[2] and ra[2]:
                        seen['bold'] += 1
            if o.get('fill') and a.get('fill') and o['fill'] != a['fill']:
                seen['colors'][(o['fill'], a['fill'])] += 1
    return seen


def habits(seen):
    """[{key, value, text, count}] for the edits that repeat."""
    out = []
    add = lambda key, value, text, count: out.append({'key': key, 'value': value, 'text': text, 'count': count})
    if len(seen['bigger']) >= 2 and len(seen['bigger']) > len(seen['smaller']):
        low = min(sa for _, sa, _ in seen['bigger'])
        add('body_min_pt', round(low), f'본문 글자를 키움({len(seen["bigger"])}곳, 가장 작게 둔 것 {low:g}pt) → 본문 {round(low)}pt 이상', len(seen['bigger']))
    if len(seen['title_smaller']) >= 2 and len(seen['title_smaller']) > len(seen['title_bigger']):
        high = max(sa for _, sa, _ in seen['title_smaller'])
        add('title_max_pt', round(high), f'제목 글자를 줄임({len(seen["title_smaller"])}곳) → 제목 {round(high)}pt 이하', len(seen['title_smaller']))
    if len(seen['title_bigger']) >= 2 and len(seen['title_bigger']) > len(seen['title_smaller']):
        low = min(sa for _, sa, _ in seen['title_bigger'])
        add('title_min_pt', round(low), f'제목 글자를 키움({len(seen["title_bigger"])}곳) → 제목 {round(low)}pt 이상', len(seen['title_bigger']))
    if len(seen['shorter']) >= 2 and len(seen['shorter']) > len(seen['longer']):
        r = statistics.mean(x for x, _ in seen['shorter'])
        add('text_ratio', round(r, 2), f'문장을 줄임({len(seen["shorter"])}곳, 평균 {round((1 - r) * 100)}% 짧게) → 한 줄 문장을 더 짧게', len(seen['shorter']))
    for kind, n in seen['deleted'].most_common():
        if n >= 2:
            add('avoid', kind, f'{KINDS[kind]} {n}개를 지움 → {KINDS[kind]}: 꼭 필요할 때만', n)
    for (a, b), n in seen['colors'].most_common(2):
        if n >= 2:
            add('color_swap', f'{a}>{b}', f'색 #{a}을 #{b}로 바꿈({n}곳) → 처음부터 #{b}', n)
    if seen['bold'] >= 2:
        add('bold_emphasis', True, f'글 일부를 굵게 강조({seen["bold"]}곳) → 핵심 숫자·단어는 굵게', seen['bold'])
    return out


def _load(pptx):
    pptx = Path(pptx)
    meta = pptx.with_suffix('.editable.json')
    if not pptx.exists():
        raise FileNotFoundError(pptx)
    try:
        info = json.loads(meta.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        info = {}
    if 'snapshot' not in info:
        raise ValueError(f'{meta.name}에 빌드 당시 기록이 없어 무엇을 고쳤는지 알 수 없습니다. pptkit html build로 만든 .pptx를 고친 뒤 실행하세요.')
    return info['snapshot'], snapshot(pptx)


def saved():
    from .persona import load_profile
    got = load_profile().get('habits')
    return got if isinstance(got, list) else []


def line():
    """One line for html init and profile: the habits kept so far, or ''."""
    got = saved()
    return ('기억한 습관: ' + ' · '.join(h['text'].split(' → ')[-1] for h in got)
            + ' (pptkit html learn --forget로 지우기)') if got else ''


def store(found):
    from .persona import load_profile, save_profile
    prof = load_profile()
    kept = {(h['key'], str(h['value']) if h['key'] in ('avoid', 'color_swap') else ''): h for h in prof.get('habits') or []}
    today = date.today().isoformat()
    for h in found:
        slot = (h['key'], str(h['value']) if h['key'] in ('avoid', 'color_swap') else '')
        old = kept.get(slot)
        kept[slot] = {**h, 'count': h['count'] + (old['count'] if old else 0), 'seen': today}
    prof['habits'] = list(kept.values())
    save_profile(prof)


def forget():
    from .persona import load_profile, save_profile
    prof = load_profile()
    had = prof.pop('habits', None)
    save_profile(prof)
    return '기억한 습관을 지웠습니다.' if had else '기억한 습관이 없습니다.'


def report(pptx, save=False):
    old, new = _load(pptx)
    seen = observe(old, new)
    found = habits(seen)
    name = Path(pptx).name
    if not found:
        return (f'{name}: 두 곳 이상에서 되풀이한 수정이 없습니다. 한 번 고친 것은 습관으로 보지 않습니다.'
                + (f' (고친 장: {", ".join(f"S{k}" for k in sorted(seen["slides"]))})' if seen['slides'] else ''))
    lines = [f'{name}에서 되풀이한 수정 {len(found)}가지:'] + [f'  - {h["text"]}' for h in found]
    if save:
        store(found)
        lines.append('프로필에 저장했습니다. 다음 덱의 html init·preview가 이 습관을 알려 줍니다(pptkit profile로 보기).')
    else:
        lines.append('다음 덱에도 반영하려면: pptkit html learn ' + name + ' --save')
    lines.append('이번 덱의 수정은 pptkit html changes로 확인해 HTML에 옮긴 뒤 다시 빌드하세요.')
    return '\n'.join(lines)


def preview_notes(data):
    """Lines for html preview: where a new deck goes against a saved habit."""
    got = {h['key']: h['value'] for h in saved() if h['key'] != 'avoid'}
    avoid = {h['value'] for h in saved() if h['key'] == 'avoid'}
    if not got and not avoid:
        return []
    notes = []
    for n, slide in enumerate(data['slides'], 1):
        small, kinds = [], Counter()
        for e in slide['entries']:
            kinds[e.get('kind')] += 1
            if e.get('kind') != 'text':
                continue
            size = max((r['size'] for r in e.get('runs', [])), default=0) * 0.75
            if not size:
                continue
            if 'body_min_pt' in got and 12 <= size < TITLE_PT and size < got['body_min_pt']:  # captions stay small
                small.append(f'{size:g}pt')
            if e.get('title') and 'title_max_pt' in got and size > got['title_max_pt']:
                notes.append(f'S{n} 제목 {size:g}pt: 지난번에 제목을 {got["title_max_pt"]}pt 이하로 줄였습니다')
        if small:
            notes.append(f'S{n} 본문 {len(small)}곳({", ".join(sorted(set(small))[:3])}): 지난번에 본문을 {got["body_min_pt"]}pt 이상으로 키웠습니다')
        for kind in sorted(avoid):
            if kinds[kind]:
                notes.append(f'S{n} {KINDS.get(kind, kind)} {kinds[kind]}개: 지난번에 지운 종류입니다')
    return notes
