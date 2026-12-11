"""Numbers in an HTML deck that come straight from `pptkit pivot`, and can be refreshed from new data.

`pptkit pivot ... --emit chart|table` prints a chart JSON script or a table that remembers the pivot that made it
(`data-pivot`). A number inside a sentence can be bound too: `<span data-pivot="<args>" data-cell="영남,2026">`.
`pptkit html refresh deck.html [--data old.xlsx=new.xlsx]` re-runs every binding, rewrites the numbers in place
(the rest of the HTML is untouched) and lists sentences that still quote an old number or whose direction flipped.
"""
import argparse
import html
import json
import math
import re
import shlex
from pathlib import Path

SKIP = {'--emit', '--type', '--id', '--cell', '-o', '--out'}  # options of the emitting call, not of the pivot itself
TAG = re.compile(r'<(script|table|span)\b([^>]*?\bdata-pivot="([^"]*)"[^>]*)>', re.S)


def pivot_command(argv):
    """The pivot arguments of this call, without the emit options, as one shell-quoted string."""
    argv = list(argv)
    if argv and argv[0] == 'pivot':
        argv = argv[1:]
    out, skip = [], False
    for tok in argv:
        if skip:
            skip = False
            continue
        name = tok.split('=', 1)[0]
        if name in SKIP:
            skip = '=' not in tok
            continue
        out.append(tok)
    return ' '.join(t if SAFE.fullmatch(t) else shlex.quote(t) for t in out)


SAFE = re.compile(r"[^\s'\"\\$`;&|<>()*?#!~]+|[^\s'\"\\$`;&|<>()*?!~]+#[^\s'\"\\$`;&|<>()*?!~]+")


def _attr(text):
    """Value for a double-quoted attribute: single quotes stay readable."""
    return html.escape(text, quote=False).replace('"', '&quot;')


def _num(v, pct=False):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '-'
    v = float(v)
    if pct:  # shares and growth always read with one decimal: 4.0%, -2.0%
        return f'{v:,.1f}'
    if abs(v - round(v)) < 1e-9 and abs(v) >= 1:
        return f'{round(v):,}'
    digits = 1 if pct or abs(v) >= 100 else (2 if abs(v) >= 1 else 4)
    text = f'{v:,.{digits}f}'.rstrip('0').rstrip('.') if '.' in f'{v:,.{digits}f}' else f'{v:,.{digits}f}'
    return text


def _plain(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), 4)


def _body(pv):
    return pv.drop(index='합계', errors='ignore').drop(columns='합계', errors='ignore')


def chart_data(pv, kind):
    """categories / series from a pivot: rows are categories, columns are series; a line chart puts time on the
    category axis."""
    from . import data
    body = _body(pv)
    if kind == 'line' and data.is_time(list(body.columns)) and not data.is_time(list(body.index)):
        body = body.T
    if len(body.columns) == 1 and str(body.columns[0]) in ('합계', 'value', '0'):
        body.columns = [str(pv.columns[0])]
    return ([str(i) for i in body.index],
            [{'name': str(c), 'values': [_plain(v) for v in body[c]]} for c in body.columns])


def xy_points(pv, kind):
    """(columns, points, labels) of a scatter or bubble: a row per item, the first two (three) columns its x, y (size)."""
    body = _body(pv)
    need = 3 if kind == 'bubble' else 2
    if len(body.columns) < need:
        raise SystemExit(f'{kind}에는 --val 열이 {need}개 필요합니다(x,y' + (',크기' if need == 3 else '') + f'). 지금: {", ".join(map(str, body.columns))}')
    cols = list(body.columns[:need])
    rows = [(str(i), [_plain(body.at[i, c]) for c in cols]) for i in body.index]
    rows = [(k, v) for k, v in rows if all(x is not None for x in v)]
    return cols, [v for _, v in rows], [k for k, _ in rows]


def deck_colors():
    """([hex without #, …], where from) for a chart in the one deck of this folder (or the profile brand), else None:
    the accent, the panels' secondary tone, a light tint, then two greys."""
    from .html_accent import accent
    from .html_diagrams import _mix
    from .html_panels import muted
    value, origin = accent(None, None)
    if origin == 'default':
        return None
    return [c.lstrip('#').upper() for c in (value, muted(value), _mix(value, '#FFFFFF', 0.5), '#8C96A1', '#C9CED6')], origin


def emit(a, argv, pv, pct, attrs):
    from . import data
    pv = data.smart_round(pv, pct)
    command = _attr(pivot_command(argv))
    if a.emit == 'cell':
        if not a.cell:
            raise SystemExit('--emit cell에는 --cell "행,열"이 필요합니다(예: --cell 영남,2026).')
        try:
            value = _cell(pv, a.cell)
        except KeyError as exc:
            raise SystemExit(f'{exc.args[0]!r} 행/열이 없습니다. 행: {", ".join(map(str, pv.index))} · 열: {", ".join(map(str, pv.columns))}')
        return (f'<span data-pivot="{command}" data-cell="{_attr(a.cell)}">{_num(value, pct)}</span>')
    ident = a.id or ('pv-' + re.sub(r'[^0-9A-Za-z가-힣]+', '-', a.rows).strip('-'))
    if a.emit == 'map':
        from . import maps
        spec, unknown = maps.spec_from_pivot(pv, attrs, Path(a.file.split('#')[0]).name)
        if a.unit:
            spec['unit'] = a.unit
        note = (f"\n<!-- 지도에 없는 행(색칠하지 않음): {', '.join(unknown)} -->" if unknown else '')
        return (f'<script type="application/json" id="{ident}" data-pivot="{command}">'
                + json.dumps(spec, ensure_ascii=False) + '</script>\n'
                f'<!-- <div data-pptx="map" data-source="{ident}" style="left:..px;top:..px;width:..px;height:..px"></div> -->'
                + note)
    if a.emit == 'chart' and a.type in ('scatter', 'bubble'):
        cols, points, labels = xy_points(pv, a.type)
        spec = {'type': a.type, 'xLabel': str(cols[0]), 'yLabel': str(cols[1]),
                'series': [{'name': a.rows, 'points': points, 'labels': labels}],
                'source': attrs.get('source') or Path(a.file.split('#')[0]).name}
        colors = deck_colors()
        if colors:
            spec['colors'] = colors[0]
        return (f'<script type="application/json" id="{ident}" data-pivot="{command}">'
                + json.dumps(spec, ensure_ascii=False) + '</script>\n'
                f'<!-- <div data-pptx="chart" data-source="{ident}" style="left:..px;top:..px;width:..px;height:..px"></div> '
                f'사분면으로 나누려면 JSON에 "cross":[x,y] -->')
    if a.emit == 'chart':
        cats, series = chart_data(pv, a.type)
        spec = {'type': a.type, 'categories': cats, 'series': series,
                'source': attrs.get('source') or Path(a.file.split('#')[0]).name}
        note = ''
        colors = deck_colors()
        if colors:  # the deck's accent first, then quieter tones of it, as every other part takes the deck's colour
            spec['colors'], note = colors[0], f' <!-- chart colours from {colors[1]} -->'
        return (f'<script type="application/json" id="{ident}" data-pivot="{command}">'
                + json.dumps(spec, ensure_ascii=False) + '</script>\n'
                f'<!-- <div data-pptx="chart" data-source="{ident}" style="left:..px;top:..px;width:..px;height:..px"></div> -->' + note)
    return (f'<table data-pptx="table" id="{ident}" data-pivot="{command}">'
            + table_rows(pv, pct, a.rows) + '</table>')


def table_rows(pv, pct, corner):
    head = f'<tr><th>{html.escape(str(corner))}</th>' + ''.join(
        f'<th style="text-align:right">{html.escape(str(c))}</th>' for c in pv.columns) + '</tr>'
    rows = []
    for idx, row in pv.iterrows():
        total = str(idx) == '합계'
        weight = ';font-weight:700' if total else ''
        first = ' style="font-weight:700"' if total else ''
        rows.append(f'<tr><td{first}>{html.escape(str(idx))}</td>' + ''.join(
            f'<td style="text-align:right{weight}">{_num(v, pct)}</td>' for v in row) + '</tr>')
    return head + ''.join(rows)


# ---------- refresh ----------

def _swapped(command, swaps):
    """The stored command with the data file replaced (old.xlsx=new.xlsx), so the deck now follows the new file."""
    args = shlex.split(html.unescape(command))
    if not args:
        return command
    path, sep, sheet = args[0].partition('#')
    for old, new in swaps:
        if path == old or Path(path).name == Path(old).name:
            args[0] = new + sep + sheet
            return _attr(' '.join(t if SAFE.fullmatch(t) else shlex.quote(t) for t in args))
    return command


def _parse(command, base, swaps):
    from .cli import pivot_args
    args = shlex.split(html.unescape(command))
    ns = pivot_args(argparse.ArgumentParser(prog='pivot', add_help=False, exit_on_error=False))
    ns.add_argument('-o', '--out')
    a = ns.parse_args(args)
    path, _, sheet = a.file.partition('#')
    for old, new in swaps:
        if path == old or Path(path).name == Path(old).name:
            path = new
    if not Path(path).is_absolute() and not Path(path).exists() and (base / path).exists():
        path = str(base / path)
    a.file = path + (f'#{sheet}' if sheet else '')
    return a


def _cell(pv, ref):
    row, _, col = ref.partition(',')
    row, col = row.strip(), col.strip()
    def find(labels, key):
        for lab in labels:
            if str(lab) == key:
                return lab
        raise KeyError(key)
    r = find(pv.index, row)
    c = find(pv.columns, col) if col else pv.columns[-1]
    return pv.loc[r, c]


def _slide_at(page, pos):
    return page.count('<section', 0, pos)


NUMBER = re.compile(r'[-+]?\d[\d,]*(?:\.\d+)?')


def _numbers(text):
    return {m.group().lstrip('+').replace(',', '') for m in NUMBER.finditer(text)}


def _visible_text(page):
    """(slide, text) of data-pptx text elements outside bound spans, charts and tables."""
    out = []
    bound = r'<span\b[^>]*data-pivot="[^"]*"[^>]*>(.*?)</span>'
    clean = lambda t: ' '.join(html.unescape(re.sub(r'<[^>]+>', '', t)).split())
    for m in re.finditer(r'<(\w+)\b[^>]*data-pptx="text"[^>]*>(.*?)</\1>', page, re.S):
        free = clean(re.sub(bound, ' ', m.group(2), flags=re.S))  # numbers outside the bindings
        shown = clean(re.sub(bound, r'\1', m.group(2), flags=re.S))
        out.append((_slide_at(page, m.start()), free, shown))
    return out


def refresh(path, swaps=(), dry_run=False):
    from .cli import run_pivot
    path = Path(path)
    page = original = path.read_text(encoding='utf-8')
    base = path.parent
    cache, edits, report, old_values, new_values, flips = {}, [], [], set(), set(), []
    for m in TAG.finditer(page):
        tag, attrs, command = m.group(1), m.group(2), m.group(3)
        key = (command, tuple(swaps))
        if key not in cache:
            a = _parse(command, base, swaps)
            if tag == 'script':  # a scatter or bubble pivots each of its measures: run_pivot needs to know
                close_at = page.find('</script>', m.end())
                kind = (json.loads(page[m.end():close_at] or '{}') or {}).get('type')
                if kind in ('scatter', 'bubble'):
                    a.emit, a.type = 'chart', kind
            pv, pct, _ = run_pivot(a, say=lambda *x: None)
            if pv is None:
                raise ValueError(f'--bridge는 바인딩할 수 없습니다: {html.unescape(command)}')
            from . import data
            pv = data.smart_round(pv, pct)
            cache[key] = (a, pv, pct)
        a, pv, pct = cache[key]
        close = page.find(f'</{tag}>', m.end())
        if close < 0:
            raise ValueError(f'닫는 </{tag}>가 없습니다: {m.group(0)[:60]}')
        inner = page[m.end():close]
        n = _slide_at(page, m.start())
        ident = re.search(r'\bid="([^"]*)"', attrs) or re.search(r'\bdata-cell="([^"]*)"', attrs)
        label = f"S{n} {html.unescape(ident.group(1)) if ident else tag}"
        if tag == 'script' and 'map' in json.loads(inner):
            from . import maps
            spec = json.loads(inner)
            fresh, _ = maps.spec_from_pivot(pv, {}, '')
            old_values |= {_num(v, pct).replace(',', '') for v in {**spec.get('values', {}), **(spec.get('points') or {})}.values()
                           if isinstance(v, (int, float))}
            new_values |= {_num(v, pct).replace(',', '') for v in {**fresh.get('values', {}), **fresh.get('points', {})}.values()
                           if isinstance(v, (int, float))}
            key = 'points' if 'points' in fresh else 'values'
            changed = spec.get(key) != fresh[key]
            spec[key] = fresh[key]
            new_inner = json.dumps(spec, ensure_ascii=False)
            report.append(f"{label} 지도: {'값 갱신' if changed else '변화 없음'} ({len(fresh[key])}개 {'지점' if key == 'points' else '지역'})")
        elif tag == 'script' and json.loads(inner).get('type') in ('scatter', 'bubble'):
            spec = json.loads(inner)
            cols, points, labels = xy_points(pv, spec['type'])
            old = spec['series'][0] if spec.get('series') else {}
            old_values |= {_num(v, pct).replace(',', '') for p in old.get('points', []) for v in p}
            new_values |= {_num(v, pct).replace(',', '') for p in points for v in p}
            changed = old.get('points') != points or old.get('labels') != labels
            spec['series'] = [{**old, 'points': points, 'labels': labels}] + spec.get('series', [])[1:]
            new_inner = json.dumps(spec, ensure_ascii=False)
            report.append(f"{label} 차트: {'값 갱신' if changed else '변화 없음'} ({len(points)}개 점)")
        elif tag == 'script':
            spec = json.loads(inner)
            old_series = {s.get('name'): s for s in spec.get('series', [])}
            cats, series = chart_data(pv, spec.get('type', 'column'))
            merged = []
            for i, s in enumerate(series):
                keep = dict(old_series.get(s['name']) or (spec['series'][i] if i < len(spec.get('series', [])) else {}))
                keep.update(name=s['name'], values=s['values'])
                merged.append(keep)
            for s in spec.get('series', []):
                old_values |= {_num(v, pct).replace(',', '') for v in s.get('values', []) if v is not None}
            new_values |= {_num(v, pct).replace(',', '') for s in merged for v in s['values'] if v is not None}
            changed = spec.get('categories') != cats or [s.get('values') for s in spec.get('series', [])] != [s['values'] for s in merged]
            flips += _marks(spec, cats, merged, label, pct)
            spec.update(categories=cats, series=merged)
            new_inner = json.dumps(spec, ensure_ascii=False)
            report.append(f"{label} 차트: {'값 갱신' if changed else '변화 없음'} ({len(cats)}개 항목 × {len(merged)}개 계열)")
        elif tag == 'table':
            old_cells = [html.unescape(re.sub(r'<[^>]+>', '', c)).strip()
                         for c in re.findall(r'<t[hd]\b[^>]*>(.*?)</t[hd]>', inner, re.S)]
            new_inner = _restyle(inner, table_rows(pv, pct, a.rows))
            new_cells = [html.unescape(re.sub(r'<[^>]+>', '', c)).strip()
                         for c in re.findall(r'<t[hd]\b[^>]*>(.*?)</t[hd]>', new_inner, re.S)]
            old_values |= {c.replace(',', '') for c in old_cells if NUMBER.fullmatch(c or 'x')}
            new_values |= {c.replace(',', '') for c in new_cells if NUMBER.fullmatch(c or 'x')}
            diff = sum(x != y for x, y in zip(old_cells, new_cells)) + abs(len(old_cells) - len(new_cells))
            report.append(f'{label} 표: ' + (f'셀 {diff}개 갱신' if diff else '변화 없음'))
        else:
            ref = re.search(r'\bdata-cell="([^"]*)"', attrs)
            if not ref:
                raise ValueError(f'{label}: span 바인딩에는 data-cell="행,열"이 필요합니다.')
            try:
                value = _cell(pv, html.unescape(ref.group(1)))
            except KeyError as exc:
                raise ValueError(f'{label}: 새 자료에 {exc.args[0]!r} 행/열이 없습니다. data-cell을 고치세요.')
            old_text = html.unescape(re.sub(r'<[^>]+>', '', inner)).strip()
            new_text = _num(value, pct)
            new_inner = html.escape(new_text)
            if old_text != new_text:
                report.append(f"{label} 본문 숫자: {old_text} → {new_text}")
                try:
                    before = float(old_text.replace(',', ''))
                    if (before < 0) != (float(value) < 0) and before != 0:
                        flips.append(f'{label}: {old_text} → {new_text} 부호가 바뀌었습니다. 늘었다/줄었다 같은 문장을 다시 쓰세요.')
                except ValueError:
                    pass
        opening = m.group(0)
        moved = _swapped(command, swaps)
        if moved != command:
            opening = opening.replace(f'data-pivot="{command}"', f'data-pivot="{moved}"')
            if tag == 'script':  # a source line naming the old file follows the new one
                for old, new in swaps:
                    new_inner = new_inner.replace(Path(old).name, Path(new).name)
        edits.append((m.start(), close, opening + new_inner))
    for start, end, text in sorted(edits, reverse=True):
        page = page[:start] + text + page[end:]
    stale = []
    gone = {v for v in old_values - new_values if len(v.replace('.', '').replace('-', '')) >= 2}
    for n, free, shown in _visible_text(page):
        hits = sorted(_numbers(free) & gone)
        if hits:
            stale.append(f"S{n} '{shown[:34]}': 이전 자료 값({', '.join(hits[:3])})이 문장에 그대로 있습니다. "
                         '바인딩하거나 고쳐 쓰세요.')
    changed = page != original
    if not dry_run and changed:  # an unchanged deck keeps the previous backup
        path.with_suffix(path.suffix + '.bak').write_text(original, encoding='utf-8')
        path.write_text(page, encoding='utf-8')
    if not changed:
        lines = [f'바인딩 {len(edits)}개 확인: 바뀐 값이 없습니다.']
    else:
        lines = [f'바인딩 {len(edits)}개 갱신' + (' (미리보기, 파일은 그대로)' if dry_run
                                               else f' → {path.name} (이전 파일: {path.name}.bak)')]
    lines += [f'  {r}' for r in report]
    if flips or stale:
        lines.append('문장 확인:')
        lines += [f'  {x}' for x in flips + stale]
    if not edits:
        lines = ['data-pivot 바인딩이 없습니다. pptkit pivot ... --emit chart|table로 만든 요소만 갱신됩니다.']
    return '\n'.join(lines)


def _marks(spec, cats, merged, label, pct):
    """A chart's highlight and callouts after new data (spec still holds the old values). A highlight on the last
    period follows the new last period; a callout that is just the bar's number takes the new number; any other
    callout whose bar changed, or a mark on a category that is gone, is reported. Returns the report lines."""
    old_cats = [str(c) for c in spec.get('categories', [])]
    old_first = (spec.get('series') or [{}])[0].get('values', [])
    new_first = merged[0]['values'] if merged else []
    old_at = lambda c: old_first[old_cats.index(c)] if c in old_cats and old_cats.index(c) < len(old_first) else None
    new_at = lambda c: new_first[cats.index(c)] if c in cats and cats.index(c) < len(new_first) else None
    notes, calls = [], dict(spec.get('callouts') or {})
    hl = spec.get('highlight')
    moved = {}
    if isinstance(hl, str) and old_cats and hl == old_cats[-1] and cats and cats[-1] != hl and hl in cats:
        moved = {hl: cats[-1]}  # "the latest period" stays the latest period
        spec['highlight'] = cats[-1]
        notes.append(f'{label} 강조: 마지막 기간 {hl} → {cats[-1]}로 옮겼습니다. 제목의 기간도 고치세요.')
    for c in [h for h in ([spec.get('highlight')] if isinstance(spec.get('highlight'), str) else spec.get('highlight') or []) if h]:
        if c not in cats:
            notes.append(f'{label} 강조: {c}가 새 자료에 없습니다. highlight를 고치세요.')
    fresh = {}
    for c, text in calls.items():
        target = moved.get(c, c)
        before, after = old_at(c), new_at(target)
        if target not in cats:
            notes.append(f'{label} 설명 "{text}": {c}가 새 자료에 없습니다.')
            fresh[c] = text
        elif before is not None and str(text).replace(',', '') == _num(before, pct).replace(',', '') and after is not None:
            fresh[target] = _num(after, pct)  # the callout was the number itself
        else:
            fresh[target] = text
            if after is not None and before is not None and after != before:
                notes.append(f'{label} 설명 "{text}": {c} 값이 {_num(before, pct)} → {_num(after, pct)}로 바뀌었습니다. 고쳐 쓰세요.')
    if calls:
        spec['callouts'] = fresh
    return notes


def _restyle(old_inner, new_rows):
    """New rows in the old table's clothes: each cell keeps the attributes of the old cell at the same place
    (the header row, body rows by position, the 합계 row), so colours and widths survive a refresh."""
    row_re = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
    cell_re = re.compile(r'<(t[hd])\b([^>]*)>(.*?)</\1>', re.S)
    old_rows = [(attrs, cell_re.findall(body)) for attrs, body in row_re.findall(old_inner)]
    if not old_rows:
        return new_rows
    head, rest = old_rows[0], old_rows[1:]
    total = next((r for r in rest if r[1] and re.sub(r'<[^>]+>', '', r[1][0][2]).strip() == '합계'), None)
    body = [r for r in rest if r is not total] or rest or [head]
    out = []
    for i, (_, cells) in enumerate(row_re.findall(new_rows)):
        new_cells = cell_re.findall(cells)
        is_total = new_cells and re.sub(r'<[^>]+>', '', new_cells[0][2]).strip() == '합계'
        model = head if i == 0 else (total if is_total and total else body[min(i - 1, len(body) - 1)])
        tr_attrs, old_cells = model
        parts = []
        for j, (tag, attrs, text) in enumerate(new_cells):
            if old_cells:
                otag, oattrs, _ = old_cells[min(j, len(old_cells) - 1)]
                tag, attrs = otag, oattrs
            parts.append(f'<{tag}{attrs}>{text}</{tag}>')
        out.append(f'<tr{tr_attrs}>' + ''.join(parts) + '</tr>')
    prefix = old_inner[:old_inner.find('<tr')] if '<tr' in old_inner else ''
    return prefix + ''.join(out)
