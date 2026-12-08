"""A web address as material: `pptkit intake https://…` and `pptkit structure https://…` read a public page the way a
visitor sees it (a real browser opens it), and save what it says as Markdown in <out>/sources/ for the other tools.

- A ChatGPT shared conversation (chatgpt.com/share/…): every turn in order, under '## 나 · n' and '## ChatGPT · n'
  headings, so `structure` can tell the person's own words from the AI's summaries and questions. Pictures the person
  uploaded are not in a shared link (they are counted, not shown).
- Any other public page: its headings, paragraphs, list items and tables, from <article> or <main> when the page has
  one, without menus, headers and footers.
A page behind a login, or one that only shows its text after you act on it, yields nothing; save its text yourself then.
Only the page's own address is visited, as any browser would; nothing is sent anywhere else.
"""
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

CHATGPT = re.compile(r'^https?://(?:chatgpt\.com|chat\.openai\.com)/share/(?P<id>[0-9a-f-]{8,})', re.I)

# ChatGPT's share page carries the transcript as JSON in a script ({"label": …, "rows": [{frame, source}]}); an older
# page marks each message with data-message-author-role. Both are read; whichever has text wins.
CHAT_JS = r"""() => {
  const turns = [];
  for (const s of document.querySelectorAll('script')) {
    const t = s.textContent || '';
    if (!t.startsWith('{') || t.indexOf('"rows"') < 0 || t.indexOf('"role"') < 0) continue;
    let d; try { d = JSON.parse(t); } catch (e) { continue; }
    if (!Array.isArray(d.rows)) continue;
    for (const r of d.rows) {
      const f = r.frame || {}, src = r.source || {};
      if (f.role === 'user') {
        const pics = (f.fileAttachments || []).filter(a => a.kind === 'image').length + (f.attachments || []).length;
        turns.push({role: 'user', text: f.text || '', pictures: pics});
      } else if (f.role === 'assistant') {
        let text = src.markdown || (src.dil && src.dil.fallbackMarkdown) || '';
        for (const ref of (src.references || [])) {
          const c = ref && ref.data && ref.data.data && ref.data.data.content;
          if (c && text.indexOf(c.slice(0, 40)) < 0) text += '\n\n' + c;
        }
        turns.push({role: 'assistant', text, pictures: 0});
      }
    }
    if (turns.some(x => x.text)) break;
  }
  if (!turns.some(x => x.text)) {
    turns.length = 0;
    for (const el of document.querySelectorAll('[data-message-author-role]')) {
      turns.push({role: el.getAttribute('data-message-author-role'), text: el.innerText || '', pictures: el.querySelectorAll('img').length});
    }
  }
  return {title: document.title, turns};
}"""

PAGE_JS = r"""() => {
  const root = document.querySelector('article') || document.querySelector('main') || document.body;
  const BLOCK = 'h1,h2,h3,h4,p,li,blockquote,pre,table,figcaption,dt,dd';
  const SKIP = 'nav,header,footer,aside,script,style,noscript,form,dialog,[role=navigation],[role=banner],[role=contentinfo],[aria-hidden=true]';
  const out = [];
  for (const el of root.querySelectorAll(BLOCK)) {
    if (el.closest(SKIP) && !root.matches(SKIP)) continue;
    const up = el.parentElement && el.parentElement.closest(BLOCK);
    if (up && root.contains(up)) continue;  // inside a block already taken (a p in an li, a cell in a table)
    if (!el.getClientRects().length) continue;  // not shown
    const tag = el.tagName.toLowerCase();
    if (tag === 'table') {
      const rows = [...el.querySelectorAll('tr')].map(tr => [...tr.querySelectorAll('th,td')].map(c => c.innerText.trim().replace(/\s+/g, ' ')));
      if (rows.length) out.push({kind: 'table', rows});
      continue;
    }
    const text = (el.innerText || '').trim();
    if (!text) continue;
    if (/^h[1-4]$/.test(tag)) out.push({kind: 'h', level: +tag[1], text: text.replace(/\s+/g, ' ')});
    else out.push({kind: tag === 'li' ? 'li' : 'p', text});
  }
  return {title: document.title, url: location.href, blocks: out};
}"""


def is_url(text):
    return bool(re.match(r'https?://', str(text)))


def _slug(url):
    m = CHATGPT.match(url)
    if m:
        return 'chatgpt-' + m.group('id')[:8]
    from .html_shot import _name
    return 'web-' + _name(url)[:60]


def _demote(text):
    """A turn's own headings two levels down, so the speaker headings stay on top ('# 제목' -> '### 제목')."""
    lines = []
    for line in text.splitlines():
        m = re.match(r'^(#{1,6})\s+(.*)', line)
        if m:
            level = len(m.group(1)) + 2
            line = ('#' * level + ' ' + m.group(2)) if level <= 4 else m.group(2)
        if re.match(r'^\s*:::', line):  # a canvas or writing-block fence
            continue
        lines.append(line)
    return '\n'.join(lines).strip()


def _chat_markdown(url, data):
    turns = [t for t in data.get('turns', []) if t.get('text', '').strip() or t.get('pictures')]
    if not any(t['text'].strip() for t in turns):
        raise RuntimeError('공유 대화의 내용을 찾지 못했습니다. 링크가 공유를 끈 대화이거나 로그인이 필요합니다. '
                           '대화를 복사해 .md로 저장해 주세요.')
    people = sum(1 for t in turns if t['role'] == 'user')
    title = (data.get('title') or '').strip()
    if not title or re.search(r'확인해 보세요|ChatGPT$|^ChatGPT', title):
        first = next((t['text'] for t in turns if t['role'] == 'user' and t['text'].strip()), '')
        title = (re.sub(r'[#*`>\[\]]', '', first).strip().splitlines() or ['ChatGPT 대화'])[0][:40]
    lines = [f'# {title}', '', f'> 출처: {url} · 가져온 날 {date.today():%Y-%m-%d} · ChatGPT 공유 대화 '
             f'(사람 {people}차례, ChatGPT {len(turns) - people}차례)', '']
    n = {'user': 0, 'assistant': 0}
    pictures = 0
    for t in turns:
        role = 'user' if t['role'] == 'user' else 'assistant'
        n[role] += 1
        lines += [f"## {'나' if role == 'user' else 'ChatGPT'} · {n[role]}", '']
        if t.get('pictures'):
            pictures += t['pictures']
            lines += [f"(올린 그림 {t['pictures']}장: 공유 링크에는 보이지 않습니다. 원본이 필요하면 따로 받으세요.)", '']
        if t['text'].strip():
            lines += [_demote(t['text']), '']
    return '\n'.join(lines), {'kind': 'ChatGPT 공유 대화', 'turns': len(turns), 'people': people, 'pictures': pictures}


def _page_markdown(url, data):
    blocks = data.get('blocks', [])
    text = sum(len(b.get('text', '')) for b in blocks) + sum(len(' '.join(map(' '.join, b['rows']))) for b in blocks if b['kind'] == 'table')
    if text < 120:
        raise RuntimeError('읽을 본문이 거의 없습니다. 로그인이 필요하거나, 눌러야 글이 열리는 페이지입니다. '
                           '브라우저에서 본문을 복사해 .md로 저장해 주세요.')
    title = (data.get('title') or urlparse(url).netloc).strip()
    lines = [f'# {title}', '', f'> 출처: {data.get("url") or url} · 가져온 날 {date.today():%Y-%m-%d}', '']
    tables = 0
    for b in blocks:
        if b['kind'] == 'h':
            lines += ['', '#' * min(b['level'] + 1, 4) + ' ' + b['text'], '']
        elif b['kind'] == 'table':
            rows = [r for r in b['rows'] if any(c for c in r)]
            if not rows:
                continue
            width = max(len(r) for r in rows)
            rows = [r + [''] * (width - len(r)) for r in rows]
            cell = lambda c: c.replace('|', '/')
            lines += ['', '| ' + ' | '.join(map(cell, rows[0])) + ' |', '|' + '---|' * width]
            lines += ['| ' + ' | '.join(map(cell, r)) + ' |' for r in rows[1:]] + ['']
            tables += 1
        elif b['kind'] == 'li':
            lines.append('- ' + re.sub(r'\s*\n\s*', ' ', b['text']))
        else:
            lines += [p.strip() for p in b['text'].split('\n') if p.strip()] + ['']
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip() + '\n', {'kind': '웹 페이지', 'blocks': len(blocks), 'tables': tables}


def fetch(url, out='materials'):
    """Open a public page in a browser and save what it says to <out>/sources/<name>.md. Returns (path, info)."""
    if not is_url(url):
        raise ValueError('주소는 https://로 시작합니다.')
    from .html_deck import _playwright
    folder = Path(out) / 'sources'
    folder.mkdir(parents=True, exist_ok=True)
    chat = bool(CHATGPT.match(url))
    with _playwright()() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as exc:
            raise RuntimeError('Chromium 실행 실패. pptkit html setup을 실행하세요. ' + str(exc)[:200]) from exc
        try:
            page = browser.new_page(locale='ko-KR', viewport={'width': 1280, 'height': 900})
            try:
                page.goto(url, wait_until='domcontentloaded', timeout=45000)
            except Exception as exc:
                raise RuntimeError(f'{url}을 열지 못했습니다: {str(exc).splitlines()[0][:160]}') from exc
            try:
                page.wait_for_load_state('networkidle', timeout=8000)
            except Exception:
                pass  # a page that keeps a connection open: what has loaded is enough
            page.wait_for_timeout(1500)
            data = page.evaluate(CHAT_JS if chat else PAGE_JS)
        finally:
            browser.close()
    text, info = (_chat_markdown if chat else _page_markdown)(url, data)
    path = folder / f'{_slug(url)}.md'
    path.write_text(text, encoding='utf-8')
    return path, info


def localize(paths, out='materials'):
    """Paths with every web address fetched to a local Markdown file: (paths, notes, failed)."""
    local, notes, failed = [], [], []
    for p in paths:
        if not is_url(p):
            local.append(p)
            continue
        try:
            path, info = fetch(p, out)
        except Exception as exc:
            failed.append(f'{p}: {exc}')
            continue
        local.append(str(path))
        detail = (f"사람 {info['people']}차례 · ChatGPT {info['turns'] - info['people']}차례" +
                  (f" · 올린 그림 {info['pictures']}장은 링크에 없음" if info.get('pictures') else '')) if 'turns' in info else \
            f"글 덩어리 {info['blocks']}개 · 표 {info['tables']}개"
        notes.append(f'{p} → {path} ({info["kind"]}: {detail})')
    return local, notes, failed
