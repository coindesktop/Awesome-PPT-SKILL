"""Which frameworks fit which panel (pptkit/panel_fit.json), so `pptkit html panels` can say what to put where.

Every framework's guide example is drawn at each panel size the patterns make, all on one page, and measured once:
a framework fits when the browser finds no overflow, needs no smaller type, and the layout checks stay quiet.
Run again when frameworks or panel sizes change.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pptkit import html_deck  # noqa: E402
from pptkit.html_frameworks import GUIDE, framework  # noqa: E402
from pptkit.html_panels import panels, PATTERNS  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'pptkit' / 'panel_fit.json'
RICE = ['결제 단계 축소|5,000|2|80%|1', '픽업 예약|3,000|1|90%|1.5', '지역 확장|20,000|3|50%|8', '추천 알고리즘|8,000|1|40%|3']


def sizes():
    found = set()
    for pattern in PATTERNS:
        frag = panels(pattern, ['a', 'b', 'c', 'd'], ['a|1|+1', 'b|2|+1', 'c|3|+1'])
        for w, h in re.findall(r'--width (\d+) --height (\d+)', frag):
            found.add((int(w), int(h)))
    # plus a grid of everyday areas, so a frame is scaled only as much as the nearest measured fit requires
    found |= {(w, h) for w in (420, 480, 560, 640, 760, 900, 1152) for h in (240, 300, 360, 436, 480)}
    return sorted(found)


def measure(page_html):
    """extract.js on one page; errors kept per slide instead of raised."""
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / 'fit.html'
        src.write_text(page_html, encoding='utf-8')
        try:
            return html_deck._measure(src), []
        except ValueError as exc:
            bad = {int(m) for m in re.findall(r'^S(\d+)', str(exc), re.M)}
            # measure again without the failing slides so the rest still get their layout checks
            return None, sorted(bad)


def main():
    kinds = list(GUIDE)
    head = ('<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box} body{margin:0;font-family:"Malgun Gothic"}'
            '.slide{width:1280px;height:720px;position:relative;background:#fff;word-break:keep-all;overflow-wrap:anywhere} p{margin:0}</style>')
    fit = {}
    for w, h in sizes():
        drawn = {}
        for k in kinds + ['priority-rice']:
            kind, items = ('priority', RICE) if k == 'priority-rice' else (k, GUIDE[k][2])
            try:
                drawn[k] = framework(kind, items, 64, 170, w, h, '#164F46', fit=False)  # as drawn, not scaled
            except ValueError:  # the framework itself refuses the size
                pass
        keep = list(drawn)
        for _ in range(4):  # drop what overflows, measure the rest again for layout problems
            data, bad = measure(head + ''.join(f'<section class="slide">{drawn[k]}</section>' for k in keep))
            if data is not None:
                break
            keep = [k for pos, k in enumerate(keep, 1) if pos not in bad]
        noisy = {int(m) for n in html_deck.detail_notes(data) + html_deck.overlap_notes(data) for m in re.findall(r'^S(\d+)', n)}
        # needed clearly smaller type or a taller box: not a fit at its own size (a slight squeeze is fine)
        noisy |= {f['slide'] for f in data.get('fitted', []) if f.get('grow') or f['to'] < 0.85 * f['from']}
        fit[f'{w}x{h}'] = [k for pos, k in enumerate(keep, 1) if pos not in noisy]
        print(f'{w}x{h}: {len(fit[f"{w}x{h}"])} fit')
    OUT.write_text(json.dumps(fit, ensure_ascii=False, indent=0), encoding='utf-8')


if __name__ == '__main__':
    main()
