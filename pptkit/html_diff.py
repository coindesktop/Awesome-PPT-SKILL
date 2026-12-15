"""What changed between two versions of a deck: `pptkit html diff v3.html v4.html [-o 수정내역.md] [--images]`.

After a round of feedback the other side asks "what did you change?". This lines up the slides of the two versions
(by their titles and text, so a slide put in, taken out or moved is told apart from a slide that was edited), and for
each edited slide lists the texts replaced, added and removed, whether the speaker notes changed, and pictures, charts
and tables that came or went. Either side may be .html or .pptx. The list is written as Markdown for the change log;
--images puts each changed slide before and after side by side (diff-sheet.png).
"""
import difflib
import re
from pathlib import Path


def _clean(text):
    return re.sub(r'\s+', ' ', str(text or '')).strip()


def _deck(path):
    """[{title, units, notes, media: {image, chart, table}}] in slide order."""
    path = Path(path)
    out = []
    if path.suffix.lower() == '.pptx':
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        for slide in Presentation(path).slides:
            units, media = [], {'image': 0, 'chart': 0, 'table': 0}

            def walk(shapes):
                for sh in shapes:
                    if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
                        walk(sh.shapes)
                        continue
                    if sh.has_text_frame:  # a paragraph is what people add, drop or retype in PowerPoint
                        units.extend(_clean(p.text) for p in sh.text_frame.paragraphs if _clean(p.text))
                    if getattr(sh, 'has_table', False) and sh.has_table:
                        media['table'] += 1
                        units.extend(_clean(c.text) for r in sh.table.rows for c in r.cells if _clean(c.text))
                    if getattr(sh, 'has_chart', False) and sh.has_chart:
                        media['chart'] += 1
                    if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                        media['image'] += 1
            walk(slide.shapes)
            title = _clean(slide.shapes.title.text_frame.text) if slide.shapes.title is not None else (units[0] if units else '')
            notes = _clean(slide.notes_slide.notes_text_frame.text) if slide.has_notes_slide else ''
            out.append({'title': title, 'units': units, 'notes': notes, 'media': media})
        return out
    from lxml import html as lhtml
    doc = lhtml.fromstring(path.read_text(encoding='utf-8'))
    for br in doc.iter('br'):
        br.tail = ' ' + (br.tail or '')
    for sec in doc.xpath('//section[contains(concat(" ", normalize-space(@class), " "), " slide ")]'):
        units = [_clean(e.text_content()) for e in sec.xpath('.//*[@data-pptx="text"] | .//table[@data-pptx="table"]//td | '
                                                              './/table[@data-pptx="table"]//th') if _clean(e.text_content())]
        head = sec.xpath('.//*[@data-title] | .//h1 | .//h2')
        title = _clean(head[0].get('data-title') or head[0].text_content()) if head else (units[0] if units else '')
        note = sec.xpath('.//*[@data-notes]')
        media = {'image': len(sec.xpath('.//img[@data-pptx="image"]')), 'chart': len(sec.xpath('.//*[@data-pptx="chart"]')),
                 'table': len(sec.xpath('.//table[@data-pptx="table"]'))}
        out.append({'title': title, 'units': units, 'notes': _clean(note[0].text_content()) if note else '', 'media': media})
    return out


def _ratio(a, b):
    return difflib.SequenceMatcher(None, ' '.join([a['title']] + a['units']), ' '.join([b['title']] + b['units'])).ratio()


def align(old, new):
    """[(i or None, j or None)] pairing old slide i with new slide j; None for a slide only on one side."""
    sm = difflib.SequenceMatcher(None, [s['title'] for s in old], [s['title'] for s in new], autojunk=False)
    pairs = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            pairs += list(zip(range(i1, i2), range(j1, j2)))
            continue
        olds, news = list(range(i1, i2)), list(range(j1, j2))
        while olds and news:  # an edited title: pair what still reads alike, in order
            best = max(((i, j) for i in olds for j in news), key=lambda p: (_ratio(old[p[0]], new[p[1]]), -abs(p[0] - i1 - (p[1] - j1))))
            if _ratio(old[best[0]], new[best[1]]) < 0.5:
                break
            for i in [x for x in olds if x < best[0]]:
                pairs.append((i, None))
            for j in [x for x in news if x < best[1]]:
                pairs.append((None, j))
            pairs.append(best)
            olds = [x for x in olds if x > best[0]]
            news = [x for x in news if x > best[1]]
        pairs += [(i, None) for i in olds] + [(None, j) for j in news]
    return pairs


def _wordy(text):
    return len(re.sub(r'[^가-힣A-Za-z]', '', text)) >= 3  # "64%", "02" are not worth a line


def changes(a, b):
    """(lines, kind) for one slide pair: kind 'same', 'notes' (only the notes) or 'edited'."""
    lines = []
    sm = difflib.SequenceMatcher(None, a['units'], b['units'], autojunk=False)
    gone, came = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ('replace', 'delete'):
            gone += a['units'][i1:i2]
        if tag in ('replace', 'insert'):
            came += b['units'][j1:j2]
    kept = sum(i2 - i1 for tag, i1, i2, _, _ in sm.get_opcodes() if tag == 'equal')
    page = re.compile(r'\d{1,3}')
    gone = [x for x in gone if not page.fullmatch(x)]  # page numbers move with every slide put in or taken out
    came = [y for y in came if not page.fullmatch(y)]
    if a['title'] != b['title'] and a['title'] and b['title']:
        lines.append(f'제목: "{_short(a["title"])}" → "{_short(b["title"])}"')
        gone = [x for x in gone if x != a['title']]
        came = [y for y in came if y != b['title']]
    if (gone or came) and kept < 0.3 * max(len(a['units']), len(b['units']), 1) and len(gone) + len(came) > 6:
        lines.append(f'다시 구성: 글 {len(a["units"])}개 → {len(b["units"])}개')
        lines += [f'더함: "{_short(y)}"' for y in [c for c in came if _wordy(c)][:3]]
    else:
        pairs = []
        alike = lambda x, y: 1.0 if (len(x) >= 2 and x in y) or (len(y) >= 2 and y in x) else difflib.SequenceMatcher(None, x, y).ratio()
        for x in gone:  # an edited line pairs with the new line that reads most like it (or holds it)
            best = max(came, key=lambda y: alike(x, y), default=None)
            if best is not None and alike(x, best) >= 0.45:
                pairs.append((x, best))
                came.remove(best)
            else:
                pairs.append((x, None))
        for x, y in pairs:
            if y is not None and (_wordy(x) or _wordy(y)):
                lines.append(f'바꿈: "{_short(x)}" → "{_short(y)}"')
            elif y is not None:
                came.append(y)  # a short change, counted below
            elif _wordy(x):
                lines.append(f'뺌: "{_short(x)}"')
        lines += [f'더함: "{_short(y)}"' for y in came if _wordy(y)]
        small = sum(1 for x, y in pairs if y is None and not _wordy(x)) + sum(1 for y in came if not _wordy(y))
        if small:
            lines.append(f'숫자·짧은 글 {small}곳 바뀜')
    for key, word in (('image', '그림'), ('chart', '차트'), ('table', '표')):
        if a['media'][key] != b['media'][key]:
            lines.append(f'{word} {a["media"][key]}개 → {b["media"][key]}개')
    notes = a['notes'] != b['notes']
    if not lines and not notes:
        return [], 'same'
    if notes:
        r = difflib.SequenceMatcher(None, a['notes'], b['notes']).ratio()
        lines.append(f'노트: {"새로 씀" if r < 0.4 else "고침"} ({len(a["notes"])}자 → {len(b["notes"])}자)')
    return lines, 'edited' if len(lines) > (1 if notes else 0) else 'notes'


def _short(text, n=46):
    text = _clean(text)
    return text if len(text) <= n else text[:n - 1] + '…'


def diff(old_path, new_path, out=None, images=False, limit=6):
    old, new = _deck(old_path), _deck(new_path)
    pairs = align(old, new)
    added = [j for i, j in pairs if i is None]
    removed = [i for i, j in pairs if j is None]
    moved = []
    for i in list(removed):  # the same slide taken out in one place and put in another
        best = max(added, key=lambda j: _ratio(old[i], new[j]), default=None)
        if best is not None and _ratio(old[i], new[best]) >= 0.8:
            moved.append((i, best))
            removed.remove(i)
            added.remove(best)
    edited, notes_only, same = [], [], []
    for i, j in pairs:
        if i is None or j is None:
            continue
        lines, kind = changes(old[i], new[j])
        {'same': same, 'notes': notes_only, 'edited': edited}[kind].append((i, j, lines))
    for i, j in moved:
        lines, kind = changes(old[i], new[j])
        if kind != 'same':
            edited.append((i, j, lines))
    a, b = Path(old_path).name, Path(new_path).name
    md = [f'# 판 비교 · {a} → {b}', '',
          f'{len(old)}장 → {len(new)}장 · 바뀐 장 {len(edited)} · 노트만 바뀐 장 {len(notes_only)} · 새 장 {len(added)} · '
          f'뺀 장 {len(removed)} · 옮긴 장 {len(moved)} · 그대로 {len(same)}', '']
    if added:
        md += ['## 새 장', ''] + [f'- S{j + 1} "{_short(new[j]["title"])}"' for j in added] + ['']
    if removed:
        md += ['## 뺀 장', ''] + [f'- (이전 S{i + 1}) "{_short(old[i]["title"])}"' for i in removed] + ['']
    if moved:
        md += ['## 옮긴 장', ''] + [f'- "{_short(new[j]["title"])}": S{i + 1} → S{j + 1}' for i, j in moved] + ['']
    if edited:
        md += ['## 바뀐 장', '']
        for i, j, lines in sorted(edited, key=lambda x: x[1]):
            where = f'S{j + 1}' + (f' (이전 S{i + 1})' if i != j else '')
            md.append(f'### {where} "{_short(new[j]["title"], 60)}"')
            md += [f'- {x}' for x in lines[:limit]]
            if len(lines) > limit:
                md.append(f'- …외 {len(lines) - limit}곳')
            md.append('')
    if notes_only:
        md += ['## 노트만 바뀐 장', ''] + [f'- S{j + 1} "{_short(new[j]["title"])}": {lines[-1].replace("노트: ", "")}'
                                         for i, j, lines in notes_only] + ['']
    if same:
        md += ['## 그대로인 장', '', ', '.join(f'S{j + 1}' for i, j, _ in same), '']
    text = '\n'.join(md)
    report = [md[0].lstrip('# '), md[2]]
    if out:
        Path(out).write_text(text, encoding='utf-8')
        report.append(f'→ {out} (장별 수정 내역)')
    if images:
        sheet = _sheet(old_path, new_path, [(i, j) for i, j, _ in sorted(edited, key=lambda x: x[1])] + [(None, j) for j in added],
                       Path(out).with_name('diff-sheet.png') if out else Path(new_path).with_name('diff-sheet.png'))
        report.append(f'→ {sheet} (바뀐 장 전후 그림)')
    return '\n'.join(report) if out else text


def _pngs(path):
    """Slide PNGs of a deck, from its preview folder or made now (.html: browser, .pptx: render)."""
    path = Path(path)
    if path.suffix.lower() == '.pptx':
        folder = path.with_suffix('.ppt-preview')
        if not list(folder.glob('slide-*.png')):
            from .html_deck import render_pptx
            render_pptx(path, folder)
    else:
        folder = path.with_suffix('.html-preview')
        if not list(folder.glob('slide-*.png')) or folder.stat().st_mtime < path.stat().st_mtime:
            from .html_deck import _measure
            _measure(path, folder)
    return sorted(folder.glob('slide-*.png'))


def _sheet(old_path, new_path, pairs, target):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(Path(__file__).parent / 'html_runtime' / 'system' / 'fonts' / 'Pretendard-Bold.otf'), 18)
    a, b = _pngs(old_path), _pngs(new_path)
    w, h, gap, label = 560, 315, 16, 30
    rows = [p for p in pairs if (p[1] is None or p[1] < len(b))][:20]
    canvas = Image.new('RGB', (2 * w + 3 * gap, max(1, len(rows)) * (h + label + gap) + gap), '#E9ECEF')
    draw = ImageDraw.Draw(canvas)
    for k, (i, j) in enumerate(rows):
        y = gap + k * (h + label + gap)
        draw.text((gap, y), f'이전 S{i + 1}' if i is not None else '(새 장)', fill='#20221F', font=font)
        draw.text((2 * gap + w, y), f'지금 S{j + 1}', fill='#20221F', font=font)
        if i is not None and i < len(a):
            canvas.paste(Image.open(a[i]).convert('RGB').resize((w, h)), (gap, y + label))
        canvas.paste(Image.open(b[j]).convert('RGB').resize((w, h)), (2 * gap + w, y + label))
    canvas.save(target)
    return target
