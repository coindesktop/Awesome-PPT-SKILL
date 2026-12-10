"""Korean report bullets (개조식): `pptkit html bullets "□ 추진 배경" "  ○ 문의 처리에 평균 3.2일" "    - 재문의 18%"`.

Each line is one paragraph. The level comes from its mark (□ ○ - · and ※ for a note) or, without one, from the
indent (two spaces a level); the marks are then set by level. Every paragraph is a symbol and a text box side by
side, so wrapped lines hang under the text, not under the mark, as a report expects. Lines are broken here at
spaces with the bundled Pretendard (bold where **강조** asks), so the browser and PowerPoint keep the same lines and
the next paragraph starts right under the last. The whole block stops with the height it needs when it does not
fit --height.
"""
import re
from html import escape

from .html_diagrams import _mix
from .html_ui import _ratio, text_width

MARKS = {'□': 1, '■': 1, '○': 2, '●': 2, '-': 3, '–': 3, '·': 4, '∙': 4, '※': 0}
BY_LEVEL = {1: '□', 2: '○', 3: '-', 4: '·'}


def parse(items):
    """[(level, mark, text)]; level 0 is a note (※) under the paragraph before it."""
    rows = []
    for raw in items:
        for line in str(raw).replace('\\n', '\n').split('\n'):
            if not line.strip():
                continue
            indent = len(line) - len(line.lstrip(' '))
            s = line.strip()
            m = re.match(r'^([□■○●\-–·∙※])\s*(.+)$', s)
            if m:
                mark, text = m.group(1), m.group(2).strip()
                level = MARKS[mark]
            else:
                md = re.match(r'^[*+]\s+(.+)$', s)  # markdown bullets: the indent says the level
                text = md.group(1) if md else s
                level = min(4, indent // 2 + 1)
                mark = BY_LEVEL[level]
            rows.append((level, mark, text))
    if not rows:
        raise ValueError('bullets에 넣을 줄을 주세요: "□ 제목 문장" "  ○ 세부 내용" "    - 근거".')
    return rows


def _tokens(text):
    """[(word, bold)] with **…** marking the bold words."""
    out = []
    for i, part in enumerate(re.split(r'\*\*(.+?)\*\*', text)):
        for word in part.split(' '):
            if word:
                out.append((word, i % 2 == 1))
    return out


def _lines(tokens, size, width, bold_all):
    lines, cur, w = [], [], 0.0
    space = text_width(' ', size)
    for word, bold in tokens:
        ww = text_width(word, size, bold or bold_all)
        if cur and w + space + ww > width:
            lines.append(cur)
            cur, w = [], 0.0
        if not cur and ww > width:  # one word wider than the line: cut it by letters
            piece = ''
            for ch in word:
                if text_width(piece + ch, size, bold or bold_all) > width and piece:
                    lines.append([(piece, bold)])
                    piece = ''
                piece += ch
            cur, w = [(piece, bold)], text_width(piece, size, bold or bold_all)
            continue
        w = w + space + ww if cur else ww
        cur.append((word, bold))
    if cur:
        lines.append(cur)
    return lines


def _html(lines, hot):
    out = []
    for line in lines:
        parts, run, run_bold = [], [], None
        for word, bold in line:
            if run and bold != run_bold:
                parts.append((' '.join(run), run_bold))
                run = []
            run_bold = bold
            run.append(word)
        if run:
            parts.append((' '.join(run), run_bold))
        out.append(' '.join(f'<b style="color:{hot}">{escape(t)}</b>' if b else escape(t) for t, b in parts))
    return '<br>'.join(out)


def bullets(items, left=64, top=220, width=1152, height=None, size=20, accent='#1F4E9C', ink='#1B2430'):
    rows = parse(items)
    hot = accent.upper()
    for t in (0, 0.15, 0.3, 0.45):  # the emphasis colour keeps 4.5:1 on white
        hot = _mix(accent, '#000000', t)
        if _ratio(hot, '#FFFFFF') >= 4.5:
            break
    style = {1: (size + 2, True, ink, 0, 16), 2: (size, False, ink, 28, 8), 3: (size - 1, False, '#333D4B', 56, 6),
             4: (size - 2, False, '#333D4B', 84, 4)}
    out, y, prev = [], float(top), 1
    count = 0
    for level, mark, text in rows:
        if level == 0:  # ※ note: under the paragraph it explains, smaller and grey
            fs, bold, color, indent, gap = size - 3, False, '#5B6573', style[prev][3], 6
        else:
            fs, bold, color, indent, gap = style[level]
            prev = level
        lh = round(fs * 1.5)
        if count:
            y += gap
        mw = round(fs * 1.15)
        tw = width - indent - mw
        lines = _lines(_tokens(text), fs, tw - 2, bold)
        mark_color = hot if level == 1 else color
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{left + indent:.0f}px;top:{y:.0f}px;width:{mw}px;'
                   f'height:{lh}px;font-size:{fs}px;line-height:{lh}px;letter-spacing:0;color:{mark_color};'
                   f'{"font-weight:700;" if level == 1 else ""}">{escape(mark)}</p>')
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{left + indent + mw:.0f}px;top:{y:.0f}px;width:{tw:.0f}px;'
                   f'height:{lh * len(lines)}px;font-size:{fs}px;line-height:{lh}px;letter-spacing:0;color:{color};'
                   f'{"font-weight:700;" if bold else ""}">{_html(lines, hot)}</p>')
        y += lh * len(lines)
        count += 1
    used = y - top
    if height and used > height + 0.5:
        raise ValueError(f'bullets: {used:.0f}px가 필요해 --height {height:.0f}px를 넘습니다. '
                         '문장을 줄이거나(개조식은 한 줄에 한 뜻), 장을 나누거나, --size를 1~2 줄이세요.')
    room = f', 아래 여유 {height - used:.0f}px' if height else ''
    return f'<!-- bullets {count}문단 {used:.0f}px{room}: 기호와 글이 따로 편집됩니다 -->\n' + '\n'.join(out)
