"""`pptkit html slides deck.html --order 1,3,2,4-` (or --drop, --dup, --move): change the order of slides without
reading or rewriting them.

Slides are cut out of the HTML whole and put back in the new order. The slide-number text that shows in the browser is
renumbered (PowerPoint numbers the field itself), a duplicated slide gets a new id so links still lead to one place,
and words that name a page ("3쪽", "p.5", "슬라이드 2") or links to a dropped slide are listed, because they may now
point somewhere else.
"""
import re
import shutil
from pathlib import Path

from .html_outline import _clip, _pick, info, sections

PAGE_REF = re.compile(r'(?:p\.?\s?\d+|\d+\s?(?:쪽|페이지|번째 장|번째 슬라이드)|슬라이드\s?\d+|\d+\s?p\b)', re.I)
NUMBER = re.compile(r'(<[^>]*\bdata-field="slide-number"[^>]*>)\s*\d*\s*(<)')


def _order(count, order=None, drop=None, dup=None, move=None):
    """New order as a list of old slide numbers (a duplicate appears twice)."""
    seq = list(range(1, count + 1))
    if order:
        seq = _pick(order, count)
        if len(set(seq)) != len(seq):
            raise ValueError('--order에 같은 장이 두 번 있습니다. 복제는 --dup을 쓰세요.')
        missing = sorted(set(range(1, count + 1)) - set(seq))
        if missing:
            raise ValueError(f'--order에 빠진 장: {missing}. 빼려면 --drop {",".join(map(str, missing))}을 쓰세요.')
    if move:
        src, _, dst = str(move).partition(':')
        src, dst = int(src), int(dst)
        if src not in seq or not 1 <= dst <= len(seq):
            raise ValueError(f'--move {move}: 1~{len(seq)}장 안에서 "옮길 장:갈 자리"로 쓰세요(예: 5:2).')
        seq.remove(src)
        seq.insert(dst - 1, src)
    if dup:
        for k in sorted(_pick(dup, count), reverse=True):
            seq.insert(seq.index(k) + 1, k)
    if drop:
        gone = set(_pick(drop, count))
        seq = [k for k in seq if k not in gone]
        if not seq:
            raise ValueError('모든 장을 뺄 수는 없습니다.')
    return seq


REFS = '(?:id|data-source|data-from|data-to|data-target|for)="{0}"|(?:href|data-href)="#{0}"'


def _fresh(name, used):
    k = 2
    while f'{name}-{k}' in used:
        k += 1
    used.add(f'{name}-{k}')
    return f'{name}-{k}'


def _new_ids(sec, used):
    """A copied slide with its own ids: the slide's (links lead to the first one), its charts' data scripts and the
    boxes its connectors join (both copies would otherwise read the same element)."""
    for old in dict.fromkeys(re.findall(r'\bid="([^"]+)"', sec)):
        new = _fresh(old, used)
        sec = re.sub(REFS.format(re.escape(old)), lambda m: m.group().replace(old, new), sec)
    return sec


def rearrange(path, out=None, order=None, drop=None, dup=None, move=None):
    path = Path(path)
    if not any((order, drop, dup, move)):
        raise ValueError('--order, --drop, --dup, --move 중 하나를 주세요.')
    page, slides = info(path)
    secs = sections(page)
    if not secs:
        raise ValueError(f'{path.name}에 <section class="slide">가 없습니다.')
    gaps = [page[a[1]:b[0]] for a, b in zip(secs, secs[1:])]
    if any(g.strip() for g in gaps):
        raise ValueError('장 사이에 다른 내용(스크립트·주석)이 있어 순서를 바꾸지 않았습니다. 그 내용을 장 밖(맨 아래)으로 옮긴 뒤 다시 실행하세요.')
    seq = _order(len(secs), order, drop, dup, move)
    used = set(re.findall(r'\bid="([^"]+)"', page))
    seen, body = set(), []
    for k in seq:
        sec = secs[k - 1][2]
        if k in seen:  # the copy of a duplicated slide
            sec = _new_ids(sec, used)
        seen.add(k)
        body.append(sec)
    body = [NUMBER.sub(lambda m, n=n: f'{m.group(1)}{n}{m.group(2)}', sec) for n, sec in enumerate(body, 1)]
    joint = gaps[0] if gaps else '\n'
    new_page = page[:secs[0][0]] + joint.join(body) + page[secs[-1][1]:]
    target = Path(out) if out else path
    if not out:
        shutil.copyfile(path, path.with_name(path.name + '.bak'))
    target.write_text(new_page, encoding='utf-8')

    lines = [f'{target.name}: {len(secs)}장 → {len(seq)}장' + ('' if out else f' (이전 판 {path.name}.bak)')]
    seen = set()
    for n, k in enumerate(seq, 1):
        s = slides[k - 1]
        tag = '' if n == k and k not in seen else (f' (복제한 S{k})' if k in seen else f' (원래 S{k})')
        seen.add(k)
        lines.append(f'  S{n} "{_clip(s["title"])}"{tag}')
    dropped = sorted(set(range(1, len(secs) + 1)) - set(seq))
    if dropped:
        lines.append('  뺀 장: ' + ', '.join(f'S{k} "{_clip(slides[k - 1]["title"], 24)}"' for k in dropped))
    checks = []
    gone_ids = {slides[k - 1]['id'] for k in dropped if slides[k - 1]['id']}
    for n, k in enumerate(seq, 1):
        s = slides[k - 1]
        for where, txt in (('장', ' '.join(s['words'])), ('노트', s['notes'])):
            for m in PAGE_REF.finditer(txt):
                checks.append(f'S{n} {where}: "…{txt[max(0, m.start() - 12):m.end() + 8]}…" (쪽을 가리키는 말)')
    for gid in gone_ids:
        for n, sec in enumerate(body, 1):
            if f'data-href="#{gid}"' in sec:
                checks.append(f'S{n}: 뺀 장(#{gid})으로 가는 링크가 남아 있습니다')
    if checks:
        lines.append('확인할 곳(순서가 바뀌어 다른 곳을 가리킬 수 있음):')
        lines += [f'  {c}' for c in checks[:20]]
    lines.append('다음: pptkit html outline으로 확인 → pptkit html build')
    return '\n'.join(lines)
