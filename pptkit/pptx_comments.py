"""Review comments left in PowerPoint: `pptkit html comments 검토본.pptx [-o 피드백.md] [--strip]`.

Reviewers often answer with the .pptx itself, comments pinned on the slides. This reads both kinds PowerPoint writes:
the classic comments (ppt/comments/commentN.xml, authors in commentAuthors.xml) and the threaded comments of Microsoft
365 (ppt/comments/modernComment_*.xml with replies and a resolved state, authors in authors.xml). It lists them by
slide, with the slide's title, who wrote and when, the replies and whether they were resolved, as a checklist to work
through in the HTML. --strip writes a copy without any comment (the version that goes out), the original untouched.
"""
import re
import zipfile
from pathlib import Path

from lxml import etree

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
      'p188': 'http://schemas.microsoft.com/office/powerpoint/2018/8/main'}
CLASSIC = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments'
CLASSIC_AUTHORS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/commentAuthors'
MODERN = 'http://schemas.microsoft.com/office/2018/10/relationships/comments'
MODERN_AUTHORS = 'http://schemas.microsoft.com/office/2018/10/relationships/authors'


def _rels(z, part):
    name = str(Path(part).parent / '_rels' / (Path(part).name + '.rels')).replace('\\', '/')
    if name not in z.namelist():
        return []
    root = etree.fromstring(z.read(name))
    out = []
    for r in root.findall('rel:Relationship', NS):
        target = r.get('Target')
        full = target.lstrip('/') if target.startswith('/') else str((Path(part).parent / target)).replace('\\', '/')
        full = re.sub(r'[^/]+/\.\./', '', full)
        out.append((r.get('Id'), r.get('Type'), full))
    return out


def _slides(z):
    """[(slide part, title)] in show order."""
    pres = etree.fromstring(z.read('ppt/presentation.xml'))
    rels = {rid: target for rid, _, target in _rels(z, 'ppt/presentation.xml')}
    out = []
    for sid in pres.findall('.//p:sldIdLst/p:sldId', NS):
        part = rels.get(sid.get('{%s}id' % NS['r']))
        if not part:
            continue
        root = etree.fromstring(z.read(part))
        title = ''
        for sp in root.findall('.//p:sp', NS):
            ph = sp.find('.//p:nvPr/p:ph', NS)
            if ph is not None and ph.get('type') in ('title', 'ctrTitle'):
                title = ''.join(sp.itertext())
                break
        if not title:  # decks drawn as text boxes: the largest run of text on the slide
            texts = [''.join(t.itertext()) for t in root.findall('.//p:sp//p:txBody', NS)]
            title = max(texts, key=len, default='')[:60]
        out.append((part, re.sub(r'\s+', ' ', title).strip()))
    return out


def _text(node):
    return re.sub(r'\s+', ' ', ' '.join(t.text or '' for t in node.iter('{%s}t' % NS['a']) if t.text) or
                  (node.findtext('p:text', namespaces=NS) or '')).strip()


def read(path):
    """[{slide, title, author, when, text, replies: [(author, text)], resolved}] in slide order."""
    out = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        authors = {}
        if 'ppt/commentAuthors.xml' in names:
            for a in etree.fromstring(z.read('ppt/commentAuthors.xml')).findall('p:cmAuthor', NS):
                authors[('c', a.get('id'))] = a.get('name') or a.get('initials') or ''
        if 'ppt/authors.xml' in names:
            for a in etree.fromstring(z.read('ppt/authors.xml')).findall('p188:author', NS):
                authors[('m', a.get('id'))] = a.get('name') or a.get('initials') or ''
        for n, (part, title) in enumerate(_slides(z), 1):
            for _, kind, target in _rels(z, part):
                if target not in names:
                    continue
                root = etree.fromstring(z.read(target))
                if kind == CLASSIC:
                    for cm in root.findall('p:cm', NS):
                        out.append({'slide': n, 'title': title, 'author': authors.get(('c', cm.get('authorId')), ''),
                                    'when': (cm.get('dt') or '')[:16].replace('T', ' '), 'text': cm.findtext('p:text', namespaces=NS) or '',
                                    'replies': [], 'resolved': False})
                elif kind == MODERN:
                    for cm in root.findall('p188:cm', NS):
                        body = cm.find('p188:txBody', NS)
                        replies = [(authors.get(('m', r.get('authorId')), ''), _text(r.find('p188:txBody', NS)))
                                   for r in cm.findall('p188:replyLst/p188:reply', NS) if r.find('p188:txBody', NS) is not None]
                        out.append({'slide': n, 'title': title, 'author': authors.get(('m', cm.get('authorId')), ''),
                                    'when': (cm.get('created') or '')[:16].replace('T', ' '),
                                    'text': _text(body) if body is not None else '', 'replies': replies,
                                    'resolved': (cm.get('status') or '').lower() == 'resolved'})
    return out


def report(path, out=None, include_resolved=False):
    items = read(path)
    path = Path(path)
    if not items:
        return f'{path.name}: 메모가 없습니다.'
    open_items = [c for c in items if not c['resolved']]
    done = len(items) - len(open_items)
    lines = [f'# 메모 · {path.name}', '',
             f'메모 {len(items)}개 · 장 {len({c["slide"] for c in items})}곳' + (f' · 해결됨 {done}개' if done else ''), '']
    for c in items if include_resolved else open_items:
        who = f'{c["author"]}, ' if c['author'] else ''
        lines.append(f'- [ ] S{c["slide"]} "{c["title"][:40]}" ({who}{c["when"]}){" · 해결됨" if c["resolved"] else ""}: {c["text"]}')
        lines += [f'  - 답글{(" " + a) if a else ""}: {t}' for a, t in c['replies']]
    lines += ['', '고칠 곳은 HTML에서 고치고 다시 빌드합니다. 보내는 판에서는 메모를 지웁니다: pptkit html comments 파일 --strip']
    text = '\n'.join(lines)
    if out:
        Path(out).write_text(text + '\n', encoding='utf-8')
        return f'메모 {len(items)}개(남은 것 {len(open_items)}개) → {out}'
    return text


def strip(path, out=None):
    """A copy of the deck without any comment: the parts, their relationships and their content types go."""
    path = Path(path)
    target = Path(out) if out else path.with_name(path.stem + '.메모없음' + path.suffix)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        drop = set()
        for name in names:
            if name.endswith('.rels'):
                part = name.replace('_rels/', '').removesuffix('.rels')
                for _, kind, t in _rels(z, part):
                    if kind in (CLASSIC, MODERN, CLASSIC_AUTHORS, MODERN_AUTHORS):
                        drop.add(t)
        drop |= {n for n in names if n.startswith('ppt/comments/')}
        count = sum(len(etree.fromstring(z.read(n)).findall('p:cm', NS)) + len(etree.fromstring(z.read(n)).findall('p188:cm', NS))
                    for n in drop if n.startswith('ppt/comments/') and n.endswith('.xml'))
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as w:
            for item in z.infolist():
                if item.filename in drop:
                    continue
                data = z.read(item.filename)
                if item.filename.endswith('.rels'):
                    root = etree.fromstring(data)
                    for r in list(root):
                        if r.get('Type') in (CLASSIC, MODERN, CLASSIC_AUTHORS, MODERN_AUTHORS):
                            root.remove(r)
                    data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
                elif item.filename == '[Content_Types].xml':
                    root = etree.fromstring(data)
                    for o in list(root):
                        if (o.get('PartName') or '').lstrip('/') in drop:
                            root.remove(o)
                    data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
                w.writestr(item, data)
    return f'메모 {count}개를 뺀 사본 → {target.name} (원본 {path.name}은 그대로)'
