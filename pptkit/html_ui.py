"""Generic app screens as editable parts: `pptkit html ui chat|notify|mail|form|post|search|dialog`.

A service deck often has to show what the user actually sees: the message they get, the notification, the sign-up
form, the post people share. These are drawn as native shapes, text boxes and Lucide icons (no screenshot, no
brand), so every word stays editable in PowerPoint and the colours follow the deck's accent. Text is measured with
the bundled Pretendard and broken at spaces as the browser does (keep-all), so bubbles and cards fit their words.

Items, one per argument:
  chat    "나: 내용" (right) / "이름: 내용" (left, name and initial on the first of a run) / "-- 오늘 --" (date)
          a trailing " @9:41" sets the time under the bubble
  notify  "앱|제목|내용[|시간[|아이콘]]"
  mail    body paragraphs; "[버튼 글]" is a button      (--subject --sender --to --date)
  form    "라벨|값" / "라벨|~안내 문구" (placeholder) / "라벨|값|!오류" / "[x] 동의" / "[ ] 선택" / "[제출 버튼]"
  post    body paragraphs                                (--author --handle --time --image --likes --comments)
  search  "제목|주소|설명"                                 (--query)
  dialog  first line the title, then the message; "[취소]" "[확인]" are buttons (the last one is the main one)
"""
import re
from html import escape
from pathlib import Path

from .html_diagrams import _ink, _mix

KINDS = {
    'chat': '메신저 대화: 받는 사람이 실제로 보는 안내·상담',
    'notify': '푸시 알림 카드: 알림 문구·발송 시점',
    'mail': '메일 화면: 안내 메일·뉴스레터',
    'form': '입력 양식: 신청·가입 화면, 오류 표시',
    'post': 'SNS 게시물: 홍보 문구·반응 수',
    'search': '검색 결과: 검색어와 노출 문구',
    'dialog': '확인 창: 경고·확인 문구와 버튼',
}
INK, MUTED, FAINT, LINE, PAPER = '#191F28', '#5F6B7A', '#636E7C', '#E5E8EB', '#FFFFFF'  # greys that keep 4.5:1 on the panels
SLACK = 1.05  # a bubble is this much wider than its words in Pretendard, so a slightly wider deck font still fits
_FONTS = {}


def _font(bold):
    if bold not in _FONTS:
        from PIL import ImageFont
        path = Path(__file__).parent / 'html_runtime' / 'system' / 'fonts' / f'Pretendard-{"Bold" if bold else "Regular"}.otf'
        _FONTS[bold] = ImageFont.truetype(str(path), 100)
    return _FONTS[bold]


def text_width(text, size, bold=False):
    """Width in px of one line in the bundled Pretendard at letter-spacing 0."""
    return _font(bool(bold)).getlength(str(text)) * size / 100


def wrap(text, size, width, bold=False):
    """(lines, widest) as the browser breaks the text with word-break:keep-all: at spaces, and inside a word only
    when the word alone is wider than the line."""
    lines = []
    for para in str(text).split('\n'):
        cur = ''
        for word in para.split(' '):
            trial = f'{cur} {word}' if cur else word
            if text_width(trial, size, bold) <= width:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = ''
            for ch in word:  # a word longer than the line
                if text_width(cur + ch, size, bold) > width and cur:
                    lines.append(cur)
                    cur = ''
                cur += ch
        lines.append(cur)
    return lines, max((text_width(l, size, bold) for l in lines), default=0)


def clamp(lines, n, size, width, bold=False):
    """At most n lines; the last one cut with … as an app does."""
    if len(lines) <= n:
        return lines
    last = lines[n - 1]
    while last and text_width(last + '…', size, bold) > width:
        last = last[:-1]
    return lines[:n - 1] + [last.rstrip() + '…']


def _box(x, y, w, h, color, radius=0, extra=''):
    return (f'<div data-pptx="shape" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{max(w, 1):.0f}px;'
            f'height:{max(h, 1):.0f}px;background:{color};border-radius:{radius:.0f}px{extra}"></div>')


def _p(x, y, w, lines, size, color=INK, bold=False, align='left', lh=None):
    """Text whose lines are already broken; the box is as tall as its lines and a little wider than the widest."""
    lines = [lines] if isinstance(lines, str) else lines
    lh = lh or round(size * 1.45)
    body = '<br>'.join(escape(l) for l in lines)
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;'
            f'height:{lh * len(lines):.0f}px;font-size:{size:g}px;line-height:{lh}px;letter-spacing:0;color:{color};'
            f'{"font-weight:700;" if bold else ""}text-align:{align}">{body}</p>')


def _icon(x, y, size, name, color, stroke=2.0):
    return (f'<i data-pptx="icon" data-icon="{name}" data-stroke="{stroke:g}" style="position:absolute;left:{x:.0f}px;'
            f'top:{y:.0f}px;width:{size:.0f}px;height:{size:.0f}px;color:{color};display:block"></i>')


def _avatar(x, y, d, name, color):
    initial = (name.strip()[:1] or '?').upper()
    bg = _mix(color, '#FFFFFF', 0.78)
    fg = _mix(color, '#000000', 0.25)
    if _ratio(fg, bg) < 4.5:
        fg = _ink(bg)
    return [_box(x, y, d, d, bg, d / 2), _p(x, y + (d - round(d * 0.42 * 1.45)) / 2, d, [initial], round(d * 0.42), fg, True, 'center')]


def _ratio(a, b):
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _on(accent):
    """The accent as a fill that white text reads on (darkened until 4.5:1)."""
    fill = accent.upper()
    for t in (0, 0.15, 0.3, 0.45, 0.6):
        c = _mix(accent, '#000000', t)
        if _ratio('#FFFFFF', c) >= 4.5:
            return c
    return fill


def _fits(kind, bottom, top, height):
    if height and bottom > top + height + 0.5:
        raise ValueError(f'ui {kind}: 내용이 --height {height:.0f}px를 넘습니다(필요 {bottom - top:.0f}px). '
                         '항목을 줄이거나 --height를 키우세요(생략하면 내용에 맞춥니다).')


# ---------- chat ----------

def _chat_items(items):
    out = []
    for raw in items:
        s = str(raw).strip()
        if not s:
            continue
        m = re.fullmatch(r'-{2,}\s*(.+?)\s*-{2,}', s)
        if m:
            out.append({'kind': 'date', 'text': m.group(1)})
            continue
        m = re.match(r'^([^:：]{1,16})\s*[:：]\s*(.+)$', s)
        if not m:
            raise ValueError(f'chat 항목은 "나: 내용" 또는 "이름: 내용"입니다: {s}')
        who, text = m.group(1).strip(), m.group(2).strip()
        tm = re.search(r'\s@(\d{1,2}:\d{2}|오전 \d{1,2}:\d{2}|오후 \d{1,2}:\d{2})$', text)
        time = tm.group(1) if tm else ''
        text = text[:tm.start()].strip() if tm else text
        out.append({'kind': 'me' if who in ('나', 'me', 'Me', '본인') else 'them', 'who': who, 'text': text.replace('\\n', '\n'),
                    'time': time})
    if not any(i['kind'] != 'date' for i in out):
        raise ValueError('chat에 대화 줄이 없습니다.')
    return out


def chat(items, left=64, top=80, width=360, height=560, accent='#1F3A68', title=None, frame=True):
    msgs = _chat_items(items)
    others = [m['who'] for m in msgs if m['kind'] == 'them']
    title = title or (others[0] if others else '대화')
    size, lh = 15, 21
    head, foot = 56, 56
    out = [f'<!-- ui chat {width:.0f}x{height:.0f}px: 머리줄·말풍선·입력줄 (말풍선 {sum(m["kind"] != "date" for m in msgs)}개) -->']
    if frame:
        out.append(_box(left, top, width, height, '#EEF1F5', 18))
        out.append(_box(left, top, width, head, PAPER, 18))
        out.append(_box(left, top + head - 18, width, 18, PAPER))
    out += [_icon(left + 14, top + 16, 24, 'chevron-left', INK), _p(left + 46, top + (head - 24) / 2, width - 130, [title], 17, INK, True, lh=24),
            _icon(left + width - 76, top + 18, 20, 'search', INK), _icon(left + width - 42, top + 18, 20, 'menu', INK),
            _box(left, top + head, width, 1, LINE)]
    mine = _on(accent)
    y, prev = top + head + 16, None
    side = 12
    maxw = width * 0.68
    for m in msgs:
        if m['kind'] == 'date':
            w = text_width(m['text'], 12) + 24
            y += 4 if prev is None else 10
            out += [_box(left + (width - w) / 2, y, w, 24, '#D9DEE5', 12), _p(left + (width - w) / 2, y + 3, w, [m['text']], 12, '#4E5968', align='center', lh=18)]
            y += 24 + 12
            prev = None
            continue
        run = prev is not None and prev['kind'] == m['kind'] and prev.get('who') == m.get('who')
        if prev is not None:
            y += 6 if run else 14
        lines, widest = wrap(m['text'], size, (maxw - 30) / SLACK)
        bw, bh = widest * SLACK + 30, len(lines) * lh + 18
        tw = text_width(m['time'], 11) + 4 if m['time'] else 0
        if m['kind'] == 'me':
            x = left + width - side - bw
            out += [_box(x, y, bw, bh, mine, 16), _p(x + 14, y + 9, bw - 26, lines, size, _ink(mine), lh=lh)]
            if m['time']:
                out.append(_p(x - tw - 6, y + bh - 16, tw, [m['time']], 11, FAINT, align='right', lh=16))
        else:
            x = left + side + 40
            if not run:
                out += _avatar(left + side, y, 32, m['who'], accent)
                out.append(_p(x, y, width - 80, [m['who']], 12, MUTED, lh=17))
                y += 20
            out += [_box(x, y, bw, bh, PAPER, 16), _p(x + 14, y + 9, bw - 26, lines, size, INK, lh=lh)]
            if m['time']:
                out.append(_p(x + bw + 6, y + bh - 16, tw, [m['time']], 11, FAINT, lh=16))
        y += bh
        prev = m
    if y + 12 > top + height - foot:
        raise ValueError(f'ui chat: 대화가 화면을 넘습니다(필요 {y + 12 + foot - top:.0f}px, 지금 {height:.0f}px). '
                         '말풍선을 줄이거나 --height를 키우세요.')
    fy = top + height - foot
    out += [_box(left, fy, width, 1, LINE)]
    if frame:
        out += [_box(left, fy + 1, width, foot - 1 - 18, PAPER), _box(left, top + height - 18 - 1, width, 19, PAPER, 18)]
    out += [_icon(left + 14, fy + 16, 24, 'plus', MUTED), _box(left + 48, fy + 10, width - 100, 36, '#F2F4F6', 18),
            _p(left + 64, fy + 18, width - 140, ['메시지 입력'], 14, FAINT, lh=20), _icon(left + width - 40, fy + 16, 24, 'send-horizontal', mine)]
    return '\n'.join(out)


# ---------- notify ----------

def notify(items, left=64, top=80, width=380, height=None, accent='#1F3A68'):
    rows = []
    for raw in items:
        parts = [p.strip() for p in str(raw).split('|')] + ['', '', '', '', '']
        if not parts[1] and not parts[2]:
            raise ValueError(f'notify 항목은 "앱|제목|내용[|시간[|아이콘]]"입니다: {raw}')
        rows.append(parts[:5])
    out = [f'<!-- ui notify {width:.0f}px: 알림 {len(rows)}개 -->']
    y, gap, pad, icon = top, 10, 14, 38
    tx = pad + icon + 12
    for app, title, body, time, ic in rows:
        tw = width - tx - pad
        lines = clamp(wrap(body, 14, tw)[0], 2, 14, tw) if body else []
        h = pad + 18 + 4 + (21 if title else 0) + len(lines) * 20 + pad
        out.append(_box(left, y, width, h, PAPER, 18, ';box-shadow:rgba(16,24,40,0.10) 0px 4px 16px'))
        bg = _on(accent)
        out += [_box(left + pad, y + pad, icon, icon, bg, 10), _icon(left + pad + 9, y + pad + 9, 20, ic or 'bell', _ink(bg))]
        out.append(_p(left + tx, y + pad, tw - 70, [app or '알림'], 12, MUTED, True, lh=18))
        if time:
            out.append(_p(left + width - pad - 70, y + pad, 70, [time], 12, FAINT, align='right', lh=18))
        yy = y + pad + 22
        if title:
            out.append(_p(left + tx, yy, tw, clamp(wrap(title, 15, tw, True)[0], 1, 15, tw, True), 15, INK, True, lh=21))
            yy += 21
        if lines:
            out.append(_p(left + tx, yy, tw, lines, 14, '#333D4B', lh=20))
        y += h + gap
    _fits('notify', y - gap, top, height)
    return '\n'.join(out)


# ---------- mail ----------

def mail(items, left=64, top=80, width=640, height=None, accent='#1F3A68', subject='안내 메일', sender='보내는 사람',
         to='나', date=''):
    out = [f'<!-- ui mail {width:.0f}px: 제목·보낸 사람·본문 -->']
    pad = 28
    inner = width - 2 * pad
    body = []
    y = top + pad
    sl = wrap(subject, 22, inner, True)[0]
    body.append(_p(left + pad, y, inner, sl, 22, INK, True, lh=30))
    y += len(sl) * 30 + 16
    body += _avatar(left + pad, y, 40, sender, accent)
    body.append(_p(left + pad + 52, y, inner - 52 - 120, clamp([sender], 1, 15, inner - 172, True), 15, INK, True, lh=21))
    if date:
        body.append(_p(left + width - pad - 120, y, 120, [date], 13, FAINT, align='right', lh=21))
    body.append(_p(left + pad + 52, y + 21, inner - 52, clamp([f'받는 사람: {to}'], 1, 13, inner - 52), 13, MUTED, lh=19))
    y += 40 + 18
    body.append(_box(left + pad, y, inner, 1, LINE))
    y += 20
    btn = _on(accent)
    for raw in items:
        s = str(raw).strip()
        m = re.fullmatch(r'\[(.+)\]', s)
        if m:
            w = text_width(m.group(1), 15, True) + 48
            body += [_box(left + pad, y, w, 44, btn, 10), _p(left + pad, y + 11, w, [m.group(1)], 15, _ink(btn), True, 'center', lh=22)]
            y += 44 + 16
            continue
        lines = wrap(s.replace('\\n', '\n'), 15, inner)[0]
        body.append(_p(left + pad, y, inner, lines, 15, '#333D4B', lh=24))
        y += len(lines) * 24 + 12
    h = y - top + pad - 12
    _fits('mail', top + h, top, height)
    out.append(_box(left, top, width, height or h, PAPER, 14, ';box-shadow:rgba(16,24,40,0.10) 0px 8px 24px'))
    return '\n'.join(out + body)


# ---------- form ----------

def form(items, left=64, top=80, width=400, height=None, accent='#1F3A68', title=None):
    out = [f'<!-- ui form {width:.0f}px: 입력 칸·선택·버튼 -->']
    pad = 24
    inner = width - 2 * pad
    body, y = [], top + pad
    main = _on(accent)
    if title:
        body.append(_p(left + pad, y, inner, wrap(title, 20, inner, True)[0], 20, INK, True, lh=28))
        y += 28 + 16
    for raw in items:
        s = str(raw).strip()
        m = re.fullmatch(r'\[(x|X|v|V| )?\]\s*(.+)', s)
        if m and m.group(1) is not None or (m and s.startswith('[]')):
            on = (m.group(1) or ' ').strip() != ''
            body.append(_box(left + pad, y + 1, 20, 20, main if on else PAPER, 5, '' if on else f';border:1.5px solid #B0B8C1'))
            if on:
                body.append(_icon(left + pad + 3, y + 4, 14, 'check', _ink(main), 3))
            lines = wrap(m.group(2), 14, inner - 30)[0]
            body.append(_p(left + pad + 30, y, inner - 30, lines, 14, '#333D4B', lh=22))
            y += len(lines) * 22 + 12
            continue
        m = re.fullmatch(r'\[(.+)\]', s)
        if m:
            y += 6
            body += [_box(left + pad, y, inner, 50, main, 12), _p(left + pad, y + 14, inner, [m.group(1)], 16, _ink(main), True, 'center', lh=22)]
            y += 50 + 12
            continue
        parts = [p.strip() for p in s.split('|')]
        label, value, note = (parts + ['', ''])[:3]
        holder = value.startswith('~')
        value = value[1:].strip() if holder else value
        error = note.startswith('!')
        body.append(_p(left + pad, y, inner, [label], 13, '#4E5968', True, lh=19))
        y += 19 + 6
        line = '#E5484D' if error else '#D1D6DB'
        body.append(_box(left + pad, y, inner, 46, PAPER, 10, f';border:{2 if error else 1.5}px solid {line}'))
        if value:
            body.append(_p(left + pad + 14, y + 12, inner - 28, clamp([value], 1, 15, inner - 28), 15, FAINT if holder else INK, lh=22))
        y += 46
        if note:
            body.append(_p(left + pad, y + 5, inner, wrap(note.lstrip('!').strip(), 12, inner)[0], 12, '#D92D20' if error else MUTED, lh=17))
            y += 5 + 17
        y += 14
    h = y - top + pad - 12
    _fits('form', top + h, top, height)
    out.append(_box(left, top, width, height or h, PAPER, 16, ';box-shadow:rgba(16,24,40,0.10) 0px 8px 24px'))
    return '\n'.join(out + body)


# ---------- post ----------

def post(items, left=64, top=80, width=420, height=None, accent='#1F3A68', author='작성자', handle='', time='',
         image=None, likes='', comments=''):
    out = [f'<!-- ui post {width:.0f}px: 작성자·본문{"·사진" if image else ""}·반응 -->']
    pad = 20
    inner = width - 2 * pad
    body, y = [], top + pad
    body += _avatar(left + pad, y, 40, author, accent)
    body.append(_p(left + pad + 52, y, inner - 90, clamp([author], 1, 15, inner - 90, True), 15, INK, True, lh=21))
    sub = ' · '.join(x for x in (handle, time) if x)
    if sub:
        body.append(_p(left + pad + 52, y + 20, inner - 90, clamp([sub], 1, 13, inner - 90), 13, FAINT, lh=19))
    body.append(_icon(left + width - pad - 22, y + 9, 22, 'ellipsis', MUTED))
    y += 40 + 14
    for raw in items:
        lines = wrap(str(raw).replace('\\n', '\n'), 15, inner)[0]
        body.append(_p(left + pad, y, inner, lines, 15, '#333D4B', lh=23))
        y += len(lines) * 23 + 8
    y += 6
    if image:
        ih = round(inner * 0.75)
        body.append(f'<img data-pptx="image" src="{escape(str(image))}" alt="게시물 사진" style="position:absolute;left:{left + pad:.0f}px;'
                    f'top:{y:.0f}px;width:{inner:.0f}px;height:{ih}px;object-fit:cover;border-radius:12px">')
        y += ih + 14
    x = left + pad
    for ic, n in (('heart', likes), ('message-circle', comments), ('send', ''), ):
        body.append(_icon(x, y, 22, ic, INK if ic != 'heart' or not likes else '#E5484D'))
        x += 30
        if n:
            w = text_width(n, 14, True) + 4
            body.append(_p(x - 2, y + 1, w, [n], 14, INK, True, lh=20))
            x += w + 12
    body.append(_icon(left + width - pad - 22, y, 22, 'bookmark', INK))
    y += 22 + pad
    _fits('post', y, top, height)
    out.append(_box(left, top, width, height or (y - top), PAPER, 16, ';box-shadow:rgba(16,24,40,0.10) 0px 8px 24px'))
    return '\n'.join(out + body)


# ---------- search ----------

def search(items, left=64, top=80, width=640, height=None, accent='#1F3A68', query='검색어'):
    out = [f'<!-- ui search {width:.0f}px: 검색창과 결과 {len(items)}개 -->']
    pad = 24
    inner = width - 2 * pad
    body, y = [], top + pad
    body += [_box(left + pad, y, inner, 48, PAPER, 24, ';border:2px solid ' + _on(accent)),
             _icon(left + pad + 16, y + 13, 22, 'search', _on(accent)),
             _p(left + pad + 50, y + 13, inner - 70, clamp([query], 1, 16, inner - 70), 16, INK, lh=22)]
    y += 48 + 20
    link = _on(accent)
    for raw in items:
        parts = [p.strip() for p in str(raw).split('|')] + ['', '']
        title, url, desc = parts[:3]
        if not title:
            raise ValueError(f'search 항목은 "제목|주소|설명"입니다: {raw}')
        if url:
            body.append(_p(left + pad, y, inner, clamp([url], 1, 12, inner), 12, '#4E5968', lh=17))
            y += 19
        body.append(_p(left + pad, y, inner, clamp(wrap(title, 18, inner, True)[0], 1, 18, inner, True), 18, link, True, lh=25))
        y += 27
        if desc:
            lines = clamp(wrap(desc, 14, inner)[0], 2, 14, inner)
            body.append(_p(left + pad, y, inner, lines, 14, '#4E5968', lh=21))
            y += len(lines) * 21
        y += 20
    h = y - top + pad - 20
    _fits('search', top + h, top, height)
    out.append(_box(left, top, width, height or h, PAPER, 14, ';box-shadow:rgba(16,24,40,0.10) 0px 8px 24px'))
    return '\n'.join(out + body)


# ---------- dialog ----------

def dialog(items, left=64, top=80, width=360, height=None, accent='#1F3A68', icon=None):
    texts = [str(i).strip() for i in items if str(i).strip()]
    buttons = [re.fullmatch(r'\[(.+)\]', t).group(1) for t in texts if re.fullmatch(r'\[(.+)\]', t)]
    words = [t for t in texts if not re.fullmatch(r'\[(.+)\]', t)]
    if not words:
        raise ValueError('dialog는 첫 줄이 제목, 다음 줄이 내용, "[확인]"처럼 괄호 친 줄이 버튼입니다.')
    buttons = buttons or ['확인']
    out = [f'<!-- ui dialog {width:.0f}px: 제목·내용·버튼 {len(buttons)}개 -->']
    pad = 24
    inner = width - 2 * pad
    body, y = [], top + pad + 4
    if icon:
        body.append(_icon(left + (width - 40) / 2, y, 40, icon, _on(accent)))
        y += 40 + 14
    tl = wrap(words[0], 19, inner, True)[0]
    body.append(_p(left + pad, y, inner, tl, 19, INK, True, 'center', lh=27))
    y += len(tl) * 27 + 8
    for w in words[1:]:
        lines = wrap(w.replace('\\n', '\n'), 15, inner)[0]
        body.append(_p(left + pad, y, inner, lines, 15, '#4E5968', align='center', lh=23))
        y += len(lines) * 23 + 4
    y += 20
    gap = 8
    bw = (inner - gap * (len(buttons) - 1)) / len(buttons)
    main = _on(accent)
    for i, b in enumerate(buttons):
        x = left + pad + i * (bw + gap)
        last = i == len(buttons) - 1
        fill = main if last else '#F2F4F6'
        body += [_box(x, y, bw, 48, fill, 12), _p(x, y + 13, bw, clamp([b], 1, 16, bw - 12, True), 16, _ink(fill) if last else '#4E5968', True, 'center', lh=22)]
    y += 48 + pad
    _fits('dialog', y, top, height)
    out.append(_box(left, top, width, height or (y - top), PAPER, 20, ';box-shadow:rgba(16,24,40,0.18) 0px 12px 32px'))
    return '\n'.join(out + body)


DEFAULT_SIZE = {'chat': (360, 560), 'notify': (380, None), 'mail': (640, None), 'form': (400, None), 'post': (420, None),
                'search': (640, None), 'dialog': (360, None)}


def ui(kind, items, left=64, top=80, width=None, height=None, accent='#1F3A68', **opts):
    if kind not in KINDS:
        raise ValueError(f'ui 종류는 {", ".join(KINDS)} 중 하나입니다.')
    if not items:
        raise ValueError(f'ui {kind}에 넣을 항목을 주세요. pptkit html ui --help')
    w, h = DEFAULT_SIZE[kind]
    width, height = width or w, height or h
    if kind == 'chat':
        return chat(items, left, top, width, height, accent, opts.get('title'), not opts.get('bare'))
    if kind == 'notify':
        return notify(items, left, top, width, height, accent)
    if kind == 'mail':
        return mail(items, left, top, width, height, accent, opts.get('subject') or '안내 메일', opts.get('sender') or '보내는 사람',
                    opts.get('to') or '나', opts.get('date') or '')
    if kind == 'form':
        return form(items, left, top, width, height, accent, opts.get('title'))
    if kind == 'post':
        return post(items, left, top, width, height, accent, opts.get('author') or '작성자', opts.get('handle') or '',
                    opts.get('time') or '', opts.get('image'), opts.get('likes') or '', opts.get('comments') or '')
    if kind == 'search':
        return search(items, left, top, width, height, accent, opts.get('query') or '검색어')
    return dialog(items, left, top, width, height, accent, opts.get('icon'))
