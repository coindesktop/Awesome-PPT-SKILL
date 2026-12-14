"""A deck without motion: `pptkit html still deck.html` (or `pptkit html build deck.html --no-motion`).

Some rooms, hosts and speakers want slides that do not move: one laptop shared by every speaker, a printout, a recording,
or simply a calmer talk. This takes out every entrance, emphasis, exit, motion path, timer and slide transition, so what
appeared click by click is there from the start, and drops the [클릭] cues from the speaker notes (there is nothing to
click). Nothing else changes. `still` rewrites the HTML (the old one kept as .bak); `--no-motion` leaves the HTML as it
is and builds a still .pptx from it.
"""
import re
from pathlib import Path

MOTION = re.compile(r'\s+data-(?:anim|step|delay|dur|dir|emph|emph-step|emph-dur|path|path-step|path-dur|exit|exit-step|'
                    r'exit-dur|transition|advance|morph|timer|repeat-count)(?:="[^"]*")?(?=[\s>/])')
CLICK = re.compile(r'\[클릭\]\s*')


def still_page(page):
    """(page without motion, how many motion attributes went, how many [클릭] cues went)."""
    page, n = MOTION.subn('', page)
    clicks = 0

    def notes(m):
        nonlocal clicks
        body, k = CLICK.subn('', m.group(2))
        clicks += k
        return m.group(1) + re.sub(r'[ \t]{2,}', ' ', body) + m.group(3)

    page = re.sub(r'(<aside data-notes>)(.*?)(</aside>)', notes, page, flags=re.S)
    return page, n, clicks


def still(path, out=None):
    path = Path(path)
    page = path.read_text(encoding='utf-8')
    new, n, clicks = still_page(page)
    target = Path(out) if out else path
    if not out:
        path.with_suffix(path.suffix + '.bak').write_text(page, encoding='utf-8')
    target.write_text(new, encoding='utf-8')
    return (f'모션 빼기 → {target.name}: 움직임 설정 {n}개, 노트의 [클릭] {clicks}개를 지웠습니다'
            + ('' if out else f' (이전: {path.name}.bak)') + '. 클릭마다 나오던 내용이 처음부터 다 보입니다. '
            'pptkit html preview로 겹침이 없는지 보고 build 하세요.')


def still_data(data):
    """The measured deck without motion, for build --no-motion."""
    for slide in data['slides']:
        for key in ('transition', 'transitionDir', 'advance'):
            slide[key] = None
        slide['notes'] = re.sub(r'[ \t]{2,}', ' ', CLICK.sub('', slide.get('notes') or ''))
        for e in slide['entries']:
            e.pop('motion', None)
            e.pop('morph', None)
    return data
