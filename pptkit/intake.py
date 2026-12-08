"""`pptkit intake <files…> [-o materials]`: what the user's existing material holds, ready for a deck.

Reports (Word .docx, 한글 .hwpx, PDF), old decks (.pptx), spreadsheets, photos and notes are unpacked into one folder:
the text as an outline (<name>.md, with page or slide numbers), every picture (<name>-img<n>.png), every table
(<name>-t<n>.csv, ready for `pptkit pivot`) and an old deck's chart data (<name>-chart<n>.csv, to redraw natively).
The printed inventory is short: per file its outline, tables, the sentences that carry a figure (with page), and a
role for each picture (a full-bleed cover, a half-page photo, a phone or desktop screen, a logo, a picture of text to
retype, too small to show large). It ends with a first composition: how many slides, in which order, what goes to the
appendix. Nothing leaves the machine.
"""
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

from lxml import etree

IMAGES = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp'}
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


class Source:
    """What one file holds: outline entries (level, text, where), paragraphs (text, where), tables, pictures."""

    def __init__(self, path):
        self.path = Path(path)
        self.kind = ''
        self.heads = []      # (level, text, where)
        self.paras = []      # (text, where)
        self.tables = []     # (rows, where)
        self.images = []     # (bytes, ext, where)
        self.charts = []     # (title, categories, {series: values}, where)
        self.notes = []
        self.units = 0       # pages or slides


# ---------- readers ----------

def _docx(src):
    z = zipfile.ZipFile(src.path)
    root = etree.fromstring(z.read('word/document.xml'))
    styles = {}
    if 'word/styles.xml' in z.namelist():
        for st in etree.fromstring(z.read('word/styles.xml')).iter(W + 'style'):
            name = st.find(W + 'name')
            styles[st.get(W + 'styleId')] = name.get(W + 'val') if name is not None else ''
    n = 0
    for el in root.find(W + 'body'):
        if el.tag == W + 'p':
            text = ''.join(t.text or '' for t in el.iter(W + 't')).strip()
            if not text:
                continue
            n += 1
            ppr = el.find(W + 'pPr')
            level = None
            if ppr is not None:
                sid = ppr.find(W + 'pStyle')
                name = styles.get(sid.get(W + 'val'), sid.get(W + 'val')) if sid is not None else ''
                m = re.search(r'(?:heading|제목)\s*(\d)', name or '', re.I)
                if m:
                    level = int(m.group(1))
                elif re.fullmatch(r'title|제목', (name or '').strip(), re.I):
                    level = 1
                lvl = ppr.find(W + 'outlineLvl')
                if level is None and lvl is not None:
                    level = int(lvl.get(W + 'val')) + 1
            (src.heads.append((level, text, f'¶{n}')) if level and len(text) < 120 else src.paras.append((text, f'¶{n}')))
        elif el.tag == W + 'tbl':
            rows = [[''.join(t.text or '' for t in tc.iter(W + 't')).strip() for tc in tr.iter(W + 'tc')] for tr in el.iter(W + 'tr')]
            src.tables.append((rows, f'¶{n}'))
    for name in sorted(z.namelist()):
        if name.startswith('word/media/'):
            src.images.append((z.read(name), Path(name).suffix.lower(), 'Word'))
    src.units = max(1, round(sum(len(t) for t, _ in src.paras) / 1200))


def _hwpx(src):
    z = zipfile.ZipFile(src.path)
    sections = sorted(n for n in z.namelist() if re.match(r'Contents/section\d+\.xml$', n))
    styles = {}
    if 'Contents/header.xml' in z.namelist():
        for st in etree.fromstring(z.read('Contents/header.xml')).iter():
            if etree.QName(st).localname == 'style':
                styles[st.get('id')] = st.get('name') or ''
    n = 0
    for sec in sections:
        root = etree.fromstring(z.read(sec))
        for p in root.iter():
            tag = etree.QName(p).localname
            if tag == 'tbl':
                rows = []
                for tr in p.iter():
                    if etree.QName(tr).localname == 'tr':
                        rows.append([''.join(t.text or '' for t in tc.iter() if etree.QName(t).localname == 't').strip()
                                     for tc in tr if etree.QName(tc).localname == 'tc'])
                src.tables.append((rows, f'¶{n}'))
                continue
            if tag != 'p' or any(etree.QName(a).localname == 'tbl' for a in p.iterancestors()):
                continue
            text = ''.join(t.text or '' for t in p.iter() if etree.QName(t).localname == 't').strip()
            if not text:
                continue
            n += 1
            name = styles.get(p.get('styleIDRef'), '')
            m = re.search(r'개요\s*(\d)|제목\s*(\d)?', name)
            level = (int(m.group(1) or m.group(2) or 1)) if m else None
            if level is None and len(text) < 50:  # report numbering: Ⅰ. / 1. / 가.
                level = 1 if re.match(r'^[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+\.\s', text) else 2 if re.match(r'^\d+\.\s', text) else None
            (src.heads.append((level, text, f'¶{n}')) if level else src.paras.append((text, f'¶{n}')))
    for name in sorted(z.namelist()):
        if name.startswith('BinData/') and Path(name).suffix.lower() in IMAGES:
            src.images.append((z.read(name), Path(name).suffix.lower(), '한글'))
    src.units = max(1, round(sum(len(t) for t, _ in src.paras) / 1200))


def _pdf(src):
    try:
        import pymupdf
    except ImportError:
        raise RuntimeError('PDF를 읽으려면 pptkit[html]을 설치하세요(pymupdf).')
    import contextlib
    quiet = contextlib.redirect_stdout(io.StringIO())  # pymupdf prints layout advice of its own
    quiet.__enter__()
    try:
        _pdf_read(src, pymupdf)
    finally:
        quiet.__exit__(None, None, None)


def _pdf_read(src, pymupdf):
    doc = pymupdf.open(src.path)
    src.units = len(doc)
    sizes = Counter()
    lines = []
    for pno, page in enumerate(doc, 1):
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                text = ''.join(s['text'] for s in line['spans']).strip()
                if text:
                    size = round(max(s['size'] for s in line['spans']), 1)
                    sizes[size] += len(text)
                    lines.append((text, size, f'p.{pno}'))
        try:
            for t in page.find_tables().tables:
                rows = [[(c or '').strip() for c in row] for row in t.extract()]
                if len(rows) >= 2 and len(rows[0]) >= 2:
                    src.tables.append((rows, f'p.{pno}'))
        except Exception:
            pass
        for img in page.get_images(full=True):
            try:
                data = doc.extract_image(img[0])
            except Exception:
                continue
            if data and data.get('width', 0) >= 80 and data.get('height', 0) >= 80:
                src.images.append((data['image'], '.' + data.get('ext', 'png'), f'p.{pno}'))
    body = sizes.most_common(1)[0][0] if sizes else 11
    big = sorted({s for _, s, _ in lines if s >= body * 1.2}, reverse=True)
    for text, size, where in lines:
        if size >= body * 1.2 and len(text) < 80:
            src.heads.append((min(big.index(size) + 1, 3), text, where))
        else:
            src.paras.append((text, where))


def _pptx(src):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(src.path)
    src.units = len(prs.slides)

    def walk(shapes):
        for s in shapes:
            if s.shape_type == MSO_SHAPE_TYPE.GROUP:
                yield from walk(s.shapes)
            else:
                yield s
    for i, slide in enumerate(prs.slides, 1):
        where = f's.{i}'
        title = slide.shapes.title.text.strip() if slide.shapes.title is not None and slide.shapes.title.has_text_frame else ''
        src.heads.append((1, title or f'(제목 없는 {i}장)', where))
        for s in walk(slide.shapes):
            if s.has_text_frame and s != slide.shapes.title:
                for p in s.text_frame.paragraphs:
                    text = ''.join(r.text for r in p.runs).strip()
                    if text:
                        src.paras.append((text, where))
            if getattr(s, 'has_table', False) and s.has_table:
                src.tables.append(([[c.text.strip() for c in row.cells] for row in s.table.rows], where))
            if getattr(s, 'has_chart', False) and s.has_chart:
                ch = s.chart
                try:
                    cats = [str(c) for c in ch.plots[0].categories]
                    series = {sr.name or f'계열{k + 1}': list(sr.values) for k, sr in enumerate(ch.plots[0].series)}
                    title_ = ch.chart_title.text_frame.text if ch.has_title else ''
                    src.charts.append((title_, cats, series, where))
                except Exception:
                    pass
            if s.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    src.images.append((s.image.blob, '.' + s.image.ext, where))
                except Exception:
                    pass
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
            src.notes.append((slide.notes_slide.notes_text_frame.text.strip(), where))


def _clean(text):
    """Markdown and HTML markup off a line: emphasis, code ticks, quotes, check boxes, links, tags, entities (&#124;) and
    backslash escapes (a chat export writes 20\\~30분 and 실사용\\: for 20~30분 and 실사용:)."""
    from html import unescape
    text = text.replace('\\[', '\x01').replace('\\]', '\x02')
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\\([\\`*_{}()#+\-.!~:|<>&])', r'\1', unescape(text)).replace('\x01', '[').replace('\x02', ']')
    text = re.sub(r'<br\s*/?>', ' ', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'^\s*(?:>\s*)+', '', text)
    text = re.sub(r'^\s*(?:[-*+•]|\d+[.)])\s+', '', text)
    text = re.sub(r'^\[[ xX]\]\s*', '', text)
    return re.sub(r'\s+', ' ', text.replace('**', '').replace('__', '').replace('`', '')).strip()


def _text(src):
    """Markdown or plain text: # headings, tables as tables, code blocks left out, markup cleaned."""
    from .textio import read
    lines = read(src.path).splitlines()
    rule = re.compile(r'^\s*\|?\s*:?-{2,}')
    i, fence = 0, False
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith('```'):
            fence = not fence
            i += 1
            continue
        if fence:
            i += 1
            continue
        if line.strip().startswith('|') and i + 1 < len(lines) and rule.match(lines[i + 1]):
            rows, start = [], i
            while i < len(lines) and lines[i].strip().startswith('|'):
                if not rule.match(lines[i]):
                    rows.append([_clean(c) for c in lines[i].strip().strip('|').split('|')])
                i += 1
            src.tables.append((rows, f'l.{start + 1}'))
            continue
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            src.heads.append((len(m.group(1)), _clean(m.group(2)), f'l.{i + 1}'))
        elif line.strip() and _clean(line):
            src.paras.append((_clean(line), f'l.{i + 1}'))
        i += 1
    src.units = max(1, round(sum(len(t) for t, _ in src.paras) / 1200))


# ---------- pictures ----------

def _pixels(im):
    return getattr(im, 'get_flattened_data', im.getdata)()  # Pillow 12 renamed getdata


def role(data):
    """(role, why) for a picture: where it can go on a slide."""
    from PIL import Image
    with Image.open(io.BytesIO(data)) as im:
        w, h = im.size
        alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
        clear = 0.0
        if alpha:
            a = im.convert('RGBA').getchannel('A').resize((64, 64))
            clear = sum(1 for v in _pixels(a) if v < 30) / 4096
        small = im.convert('RGB').resize((64, 64))
    px = list(_pixels(small))
    colors = len({(r // 32, g // 32, b // 32) for r, g, b in px})
    white = sum(1 for r, g, b in px if min(r, g, b) > 232) / len(px)
    aspect = w / h
    low = max(w, h) < 600
    tag = ' · 작게만(해상도 낮음)' if low else ''
    if clear > 0.1:
        return '로고·누끼', f'투명 배경 {w}x{h}'
    if aspect < 0.6 and h >= 900:  # a phone screen is far taller than an A4 scan (0.71)
        return ('휴대폰 화면', f'세로 {w}x{h}: pptkit html device phone') if colors < 120 or white > 0.25 \
            else ('세로 사진', f'세로 {w}x{h}: 반쪽 사진')
    if white > 0.55 and colors < 40:
        return '글·도표 그림', f'흰 바탕 단색 위주 {w}x{h}: 글과 수치는 네이티브 글·표·차트로 다시 쓰기'
    if 1.3 <= aspect <= 2.1 and colors < 90:
        return '데스크톱 화면', f'{w}x{h}: device laptop|browser'
    if aspect >= 1.3 and w >= 1600:
        return '전면 사진', f'가로 {w}x{h}: 표지·간지 배경'
    if aspect < 0.9:
        return '세로 사진', f'{w}x{h}: 반쪽 사진(글 옆){tag}'
    return '사진', f'{w}x{h}: 카드·갤러리{tag}'


# ---------- report ----------

def _figures(src, limit=6):
    from .repo_facts import CLAIM, OUTCOME
    found = []
    for text, where in src.paras + src.notes:
        undated = re.sub(r'\d{4}\s*년(\s*\d{1,2}\s*월)?(\s*\d{1,2}\s*일)?|\d{4}[.-]\d{1,2}([.-]\d{1,2})*', ' ', text)
        figures = CLAIM.findall(undated)
        if figures and 8 <= len(text):
            found.append((3 * bool(OUTCOME.search(undated)) + min(len(figures), 3) - (len(text) > 200), where, text))
    found.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for score, where, text in found:
        if text not in seen and score >= 2:
            seen.add(text)
            out.append((where, text[:140] + ('…' if len(text) > 140 else '')))
        if len(out) >= limit:
            break
    return out


def _chars(src):
    return sum(len(t) for t, _ in src.paras)


def _write(src, out, seen):
    """Unpack into out/: the outline, pictures (deduplicated), tables and chart data. Returns the file names."""
    stem = re.sub(r'[^\w가-힣-]+', '_', src.path.stem).strip('_') or 'source'
    made = {'outline': None, 'images': [], 'tables': [], 'charts': [], 'same': []}
    if src.heads or src.paras:
        lines, by = [f'# {src.path.name}', ''], {}
        for level, text, where in src.heads:
            by.setdefault(where, []).append(('#' * min((level or 1) + 1, 4)) + f' {text}  <!-- {where} -->')
        for text, where in src.paras:
            by.setdefault(where, []).append(f'- {text}')
        order = []
        for _, _, where in src.heads:
            order.append(where)
        for _, where in src.paras:
            order.append(where)
        for where in dict.fromkeys(order):
            lines += by[where]
        if src.notes:
            lines += ['', '## 발표자 노트'] + [f'- ({w}) {t}' for t, w in src.notes]
        (out / f'{stem}.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        made['outline'] = f'{stem}.md'
    for k, (data, ext, where) in enumerate(src.images, 1):
        digest = hashlib.sha1(data).hexdigest()
        if digest in seen:  # the same picture in another file (or twice in this one): kept once
            made['same'].append(seen[digest])
            continue
        name = f'{stem}-img{k}{ext if ext in IMAGES else ".png"}'
        try:
            r, why = role(data)
        except Exception:
            continue  # not a picture PIL can open (EMF, WMF): left out
        seen[digest] = name
        (out / name).write_bytes(data)
        made['images'].append((name, r, why, where))
    for k, (rows, where) in enumerate(src.tables, 1):
        name = f'{stem}-t{k}.csv'
        with open(out / name, 'w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerows(rows)
        numeric = [c for c in range(1, len(rows[0])) if sum(1 for r in rows[1:] if c < len(r) and re.fullmatch(r'[-+]?[\d,.]+%?', r[c] or '')) >= max(1, (len(rows) - 1) // 2)] if rows else []
        made['tables'].append((name, len(rows), len(rows[0]) if rows else 0, rows[0][:4] if rows else [], len(numeric), where))
    for k, (title, cats, series, where) in enumerate(src.charts, 1):
        name = f'{stem}-chart{k}.csv'
        with open(out / name, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(['항목'] + list(series))
            for i, c in enumerate(cats):
                w.writerow([c] + [(int(v) if isinstance(v, float) and v.is_integer() else v) if i < len(vals) and (v := vals[i]) is not None
                                  else '' for vals in series.values()])
        made['charts'].append((name, title, len(cats), list(series), where))
    return made


READERS = {'.docx': _docx, '.hwpx': _hwpx, '.pdf': _pdf, '.pptx': _pptx, '.md': _text, '.txt': _text}


def read_source(path):
    """The text of one document as a Source (headings, paragraphs with their place, tables, notes), or None for a
    kind with no text to read (pictures, spreadsheets, .hwp)."""
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if not reader or not path.is_file():
        return None
    src = Source(path)
    reader(src)
    return src


def intake(paths, out='materials'):
    from .web_source import localize
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    seen, lines, manifest, total_chars, chapters, appendix, conversations = {}, [], [], 0, [], [], []
    paths, fetched, failed = localize(paths, out)
    if fetched or failed:
        lines.append('## 웹 주소\n' + '\n'.join([f'- {n}' for n in fetched] + [f'- 읽지 못함: {f}' for f in failed]))
    for path in paths:
        path = Path(path)
        ext = path.suffix.lower()
        src = Source(path)
        if not path.is_file():
            lines.append(f'## {path.name}\n- 파일이 없습니다.')
            continue
        if ext == '.hwp':
            lines.append(f'## {path.name}\n- .hwp(한글 97~2018 형식)는 직접 읽지 않습니다. 한글에서 [다른 이름으로 저장]으로 '
                         '.hwpx나 PDF로 저장해 다시 주세요.')
            continue
        if ext in ('.xlsx', '.xls', '.xlsm', '.csv'):
            from .data import summary
            lines.append(f'## {path.name} (표 자료)\n' + summary(str(path)) +
                         f'\n- 차트·표로: pptkit pivot {path.name} --rows <열> --values <열> --emit chart|table')
            manifest.append({'file': path.name, 'kind': 'data'})
            continue
        readers = READERS
        if ext in IMAGES:
            data = path.read_bytes()
            src.images.append((data, ext, '사진'))
            src.kind = 'image'
        elif ext in readers:
            try:
                readers[ext](src)
            except (zipfile.BadZipFile, etree.XMLSyntaxError, KeyError) as exc:
                lines.append(f'## {path.name}\n- 읽지 못했습니다({type(exc).__name__}). 파일이 손상됐거나 암호가 걸렸는지 확인하세요.')
                continue
        else:
            lines.append(f'## {path.name}\n- 지원하지 않는 형식입니다(pptx, docx, hwpx, pdf, xlsx, csv, md, txt, 사진).')
            continue
        made = _write(src, out, seen)
        unit = {'.pdf': '쪽', '.pptx': '장'}.get(ext, '')
        head = f'## {path.name}' + (f' · {src.units}{unit}' if unit else '') + (f' · 본문 {_chars(src):,}자' if src.paras else '')
        block = [head]
        if made['outline']:
            block.append(f'- 개요 → {out.name}/{made["outline"]}')
        from .structure import speaker_of
        turns = Counter(speaker_of(t) for _, t, _ in src.heads if speaker_of(t))
        heads = [h for h in src.heads if not speaker_of(h[1])]  # in a conversation the speaker headings are not chapters
        levels = Counter(h[0] for h in heads)
        level = 1 if ext == '.pptx' else next((lv for lv in sorted(levels) if levels[lv] >= 2), min(levels, default=1))
        tops = [h for h in heads if h[0] == level]
        if turns['person'] and turns['ai']:
            conversations.append(path.name)
            block.append(f"- 대화: 사람 {turns['person']}차례 · AI·질문자 {turns['ai']}차례. 질문 순서대로 장을 만들지 말고, "
                         f"pptkit structure로 사람이 한 말에서 근거를 고르세요")
            tops = []
        if tops:
            block.append('- 큰 제목: ' + ' / '.join(f'{t[:30]}({w})' for _, t, w in tops[:12]) + (' …' if len(tops) > 12 else ''))
        for name, rows, cols, header, numeric, where in made['tables']:
            hint = (f'수치 열 있음 → 차트 후보(pptkit pivot {out.name}/{name} --rows {header[0] if header else "열"} --val <수치 열> '
                    '--emit chart)') if numeric else '글 표 → 네이티브 표(7행 이하로)'
            block.append(f'- 표 {out.name}/{name}: {rows}행×{cols}열 ({where}) 머리글 {" | ".join(header)} · {hint}'
                         + (' · 8행 넘음: 요점만 본문, 전체는 부록' if rows > 9 else ''))
            if rows > 9:
                appendix.append(f'{name}(표 {rows}행)')
        for name, title, n_cat, series, where in made['charts']:
            block.append(f'- 차트 데이터 {out.name}/{name}: {title or "제목 없음"} · 항목 {n_cat} × 계열 {len(series)} ({where}) → '
                         f'pptkit pivot {out.name}/{name} --rows 항목 --val {series[0]} --emit chart로 새 디자인에 다시 그리기')
        if made['images']:
            roles = Counter(r for _, r, _, _ in made['images'])
            block.append(f'- 그림 {len(made["images"])}개: ' + ' · '.join(f'{r} {c}' for r, c in roles.most_common()))
            for name, r, why, where in made['images'][:8]:
                block.append(f'  - {out.name}/{name} ({where}) {r}: {why}')
            if len(made['images']) > 8:
                block.append(f'  - … 나머지 {len(made["images"]) - 8}개는 {out.name}/intake.json')
        if made['same']:
            block.append('- 같은 그림이 이미 있음: ' + ', '.join(f'{out.name}/{n}' for n in dict.fromkeys(made['same'])))
        figs = _figures(src)
        if figs:
            block.append('- 수치가 든 문장(요약 장·결과 후보, 원문 확인 후 사용):')
            block += [f'  - ({w}) {t}' for w, t in figs]
        if ext == '.pptx':
            per = Counter()
            for t, w in src.paras:
                per[w] += len(t)
            heavy = sorted((w for w, n in per.items() if n > 300), key=lambda w: int(w[2:]))
            if heavy:
                block.append('- 글이 많은 장(300자 넘음, 나누거나 노트로): ' + ', '.join(heavy[:10]))
        lines.append('\n'.join(block))
        total_chars += _chars(src)
        if ext != '.pptx':
            chapters += [(t, w, path.name) for _, t, w in tops]
        manifest.append({'file': path.name, 'kind': ext.lstrip('.') or src.kind, 'units': src.units, 'chars': _chars(src),
                         'outline': made['outline'], 'images': [{'file': n, 'role': r, 'why': y, 'where': w} for n, r, y, w in made['images']],
                         'tables': [{'file': n, 'rows': r, 'cols': c, 'where': w} for n, r, c, _, _, w in made['tables']],
                         'charts': [{'file': n, 'title': t, 'series': sr, 'where': w} for n, t, _, sr, w in made['charts']]})
    (out / 'intake.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
    if total_chars or chapters:
        body = max(4, min(20, round(total_chars / 700)))
        plan = ['## 구성안 초안(원문 순서가 아니라 결론부터)',
                f'- 분량: 본문 {max(3, body - 2)}~{body}장 + 부록 (본문 {total_chars:,}자 기준, 한 장에 메시지 하나)',
                '- 1 표지 → 2 요약(결론 한 문장 + 위 수치 문장에서 고른 핵심 수치 2~3개, pptkit html facts·portfolio stats)']
        for k, (t, w, f) in enumerate(chapters[:10], 3):
            plan.append(f'- {k} {t[:40]} ({f} {w}): 장 제목은 그 절의 결론 한 문장으로')
        if len(chapters) > body:
            plan.append(f'- 절({len(chapters)}개)이 분량보다 많습니다: 같은 결론으로 이어지는 절은 한 장으로 묶고, 배경 설명은 요약 장의 한 줄로')
        photos = [i for m in manifest for i in m.get('images', []) if i['role'] in ('사진', '세로 사진', '전면 사진')]
        if len(photos) >= 2:
            plan.append(f'- 사진 {len(photos)}장: 표지·간지에는 전면 사진 하나, 현장·사례는 pptkit html gallery로 2~6장씩 '
                        '(이야기에 필요한 사진만, 나머지는 부록)')
        screens = [i for m in manifest for i in m.get('images', []) if i['role'] in ('휴대폰 화면', '데스크톱 화면')]
        if screens:
            plan.append(f'- 화면 {len(screens)}장: pptkit html device phone|laptop|browser 틀에 넣어 사용 장면으로')
        if conversations:
            plan.append(f'- 대화·인터뷰 자료({", ".join(conversations)}): 이야기의 순서는 질문 순서가 아니라 듣는 사람의 순서로. '
                        '경험을 나누는 강연이면 pptkit plan talk, 사례 발표면 pptkit plan talk/case (references/talks.md)')
        plan.append('- 끝 다음 행동·결정 요청 한 장' + (f' / 부록: {", ".join(appendix[:5])}' if appendix else ''))
        texts = ' '.join(str(Path(x)) for x in paths if Path(x).suffix.lower() in READERS)
        if texts:
            plan.append(f'- 다음: pptkit structure {texts} -o {out.name} (문장 역할·수치 사실표·숫자 불일치·일정·할 일·스토리라인)')
        plan.append('- 배치 기준과 자료별 쓰는 법: references/source-materials.md')
        lines.append('\n'.join(plan))
    lines.append(f'꺼낸 파일 → {out}/ (목록: {out.name}/intake.json)')
    return '\n\n'.join(lines)
