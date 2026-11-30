"""Load tabular files, normalize KOSIS-style downloads, summarize, pivot. The model only sees summaries."""
import math
import re
from pathlib import Path

import pandas as pd


def load(path) -> pd.DataFrame:
    path = Path(path)
    if any(ch in path.name for ch in "*?["):  # `data: API_NY.GDP*.zip`: downloads get a new name each time
        hits = sorted(path.parent.glob(path.name), key=lambda f: f.stat().st_mtime)
        if not hits:
            raise FileNotFoundError(2, "no file matches", str(path))
        path = hits[-1]  # the newest download wins
    if path.suffix.lower() == ".zip":  # World Bank / OECD downloads: the data file, not the metadata files
        import tempfile
        import zipfile
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith((".csv", ".xlsx")) and "metadata" not in n.lower()]
            if not names:
                raise SystemExit(f"{path.name}: no data csv/xlsx inside")
            out = Path(tempfile.mkdtemp()) / Path(names[0]).name
            out.write_bytes(z.read(names[0]))
        return load(out)
    sheet = None
    if "#" in path.name and not path.exists():  # report.xlsx#품목별: one sheet of a workbook
        name, _, sheet = path.name.partition("#")
        path = path.with_name(name)
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        raw, sheets = _excel_raw(path, sheet)
        df = _office(raw) if _looks_office(raw) else _tidy(raw)
        df.attrs.setdefault("notes", [])
        if len(sheets) > 1:
            df.attrs["notes"].insert(0, f"시트 {len(sheets)}개 중 '{sheet or sheets[0]}': "
                                        + ", ".join(sheets) + " (다른 시트는 파일명#시트명)")
        return df
    if path.suffix.lower() == ".xls":
        return _tidy(pd.read_excel(path, header=None, sheet_name=sheet or 0))
    for enc in ("utf-8-sig", "cp949"):  # Korean Windows exports are often cp949
        try:
            head = path.read_text(encoding=enc)[:200]
            skip = 4 if head.lstrip('"').startswith("Data Source") else 0  # World Bank web download: 4 meta lines
            raw = pd.read_csv(path, header=None, encoding=enc, dtype=str, skiprows=skip,
                              names=range(_csv_width(path, enc)))  # title lines are narrower than the table
            raw = raw.dropna(axis=1, how="all")
            return _office(raw) if not skip and _looks_office(raw) else _tidy(raw.dropna(how="all"))
        except UnicodeDecodeError:
            continue
    raise ValueError(f"cannot decode {path}")


UNIT = re.compile(r"단위\s*[:：]?\s*([^)\]]+?)\s*[)\]]?\s*$")
FOOT = re.compile(r"^\s*(※|\*|주\s*[:：)]|주\d|자료\s*[:：]|출처\s*[:：])")
SUBTOTAL = {"소계", "합계", "총계", "계", "총합계", "전체", "합", "total", "subtotal", "grand total"}
YEAR_HEAD = re.compile(r"^((19|20)\d{2})\s*년?$")


def _csv_width(path, enc):
    import csv
    with open(path, encoding=enc, newline="") as f:
        return max((len(r) for r in csv.reader(f)), default=1)


def _excel_raw(path, sheet=None):
    """Cell values (cached results of formulas) with every merged range filled by its top-left value."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    if sheet and sheet not in wb.sheetnames:
        raise SystemExit(f"{path.name}: no sheet '{sheet}'. sheets: {', '.join(wb.sheetnames)}")
    ws = wb[sheet] if sheet else wb.worksheets[0]
    rows = [[c.value for c in r] for r in ws.iter_rows()]
    for rng in ws.merged_cells.ranges:
        v = rows[rng.min_row - 1][rng.min_col - 1]
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                rows[r - 1][c - 1] = v
    return pd.DataFrame(rows), wb.sheetnames


def _num(v):
    """'1,234' / '△12' (minus) / '(12)' / '12%' / '-' -> float or NaN. Numbers pass through."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return float("nan")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    t = str(v).strip().replace(",", "").replace("%", "").replace(" ", "")
    neg = t.startswith(("△", "-", "−")) and len(t) > 1 or (t.startswith("(") and t.endswith(")"))
    t = t.lstrip("△-−").strip("()")
    try:
        return -float(t) if neg else float(t)
    except ValueError:
        return float("nan")


def _cells(row):
    return [v for v in row if v is not None and not (isinstance(v, float) and math.isnan(v)) and str(v).strip() != ""]


def _looks_office(raw):
    """A report-style sheet: title/unit lines above the table, a header over two rows, or subtotal rows."""
    rows = [_cells(r) for r in raw.itertuples(index=False)]
    if rows and len(rows[0]) <= 1:
        return True
    firsts = {str(r[0]).replace(" ", "").lower() for r in rows if r}
    return bool(firsts & SUBTOTAL) or any(str(v).strip().startswith(("※", "자료:", "주:")) for r in rows for v in r[:1])


def _is_head(row):
    """A header row holds labels or years only (2025, 2025년), never measured values."""
    vals = _cells(row)
    return bool(vals) and all(YEAR_HEAD.match(str(v).strip()) or math.isnan(_num(v)) for v in vals)


def _office(raw: pd.DataFrame) -> pd.DataFrame:
    """Korean report sheets: title and unit lines, merged multi-row headers, merged group cells, subtotal and total
    rows, footnotes. Returns a tidy table; what was dropped or read goes to df.attrs (unit, source, notes)."""
    raw = raw.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
    raw.columns = range(raw.shape[1])
    attrs = {"notes": []}
    titles, i = [], 0
    while i < len(raw) and len(_cells(raw.iloc[i])) <= 1:  # title, unit, blank lines
        titles.append(str(_cells(raw.iloc[i])[0]).strip() if _cells(raw.iloc[i]) else "")
        i += 1
    for t in titles:
        m = UNIT.search(t)
        if m:
            attrs["unit"] = m.group(1).strip()
    body_end = len(raw)
    feet = []
    while body_end > i and (len(_cells(raw.iloc[body_end - 1])) <= 1 or FOOT.match(str(_cells(raw.iloc[body_end - 1])[0]))):
        line = str(_cells(raw.iloc[body_end - 1])[0]).strip() if _cells(raw.iloc[body_end - 1]) else ""
        m = re.search(r"(자료|출처)\s*[:：]\s*(.+)", line)
        if m:
            attrs["source"] = m.group(2).strip()
        if line:
            feet.insert(0, f"각주: {line[:60]}")
        body_end -= 1
    attrs["notes"] += feet
    h = i
    while h < body_end and _is_head(raw.iloc[h]):
        h += 1
    head = raw.iloc[i:h] if h > i else raw.iloc[i:i + 1]
    body = raw.iloc[max(h, i + 1):body_end].reset_index(drop=True)
    levels = [[(str(v).strip() if v is not None and str(v).strip() not in ("", "nan") else None) for v in r]
              for r in head.itertuples(index=False)]
    for lv in levels[:-1]:  # an upper header cell covers the columns to its right until the next label
        for c in range(1, len(lv)):
            if lv[c] is None:
                lv[c] = lv[c - 1]
    names = []
    for c in range(raw.shape[1]):
        parts = list(dict.fromkeys(lv[c] for lv in levels if lv[c]))
        names.append(" ".join(parts) or f"열{c + 1}")
    body.columns = names
    numeric = {c: body[c].map(_num).notna().sum() >= max(1, 0.6 * body[c].notna().sum()) for c in names}
    ids = []
    for c in names:  # leading label columns: 권역, 지역
        if numeric[c]:
            break
        ids.append(c)
    for c in ids:  # a group label merged down the rows (or left blank below its first row)
        body[c] = body[c].where(body[c].notna() & (body[c].astype(str).str.strip() != ""), None).ffill()
    sub = body[ids].apply(lambda col: col.astype(str).str.replace(" ", "").str.lower().isin(SUBTOTAL)).any(axis=1) \
        if ids else pd.Series(False, index=body.index)
    if sub.any():
        kinds = sorted({str(v).strip() for c in ids for v in body.loc[sub, c] if str(v).replace(" ", "").lower() in SUBTOTAL})
        attrs["notes"].append(f"{'·'.join(kinds)} {int(sub.sum())}행 제외 (합계는 pivot이 다시 계산)")
        body = body[~sub].reset_index(drop=True)
    for c in names:
        if numeric[c]:
            body[c] = body[c].map(_num)
    empty = [c for c in names if numeric[c] and body[c].isna().all()] + \
            [c for c in names if not numeric[c] and c not in ids and body[c].isna().all()]
    if empty:
        attrs["notes"].append("값이 없는 열 제외: " + ", ".join(empty) + " (수식만 있고 저장된 값이 없으면 엑셀에서 저장 후 다시)")
        body = body.drop(columns=empty)
    measures = [c for c in body.columns if c not in ids]
    timed = {c: YEAR_HEAD.match(c.split(" ")[0]) for c in measures}
    if levels and len(levels) > 1 and all(timed.values()) and any(" " in c for c in measures):
        long = []  # 2025년 3분기 | 2025년 누계 | 2026년 ... -> year + 3분기, 누계
        for year in dict.fromkeys(m.group(1) for m in timed.values()):
            cols = {c: c.split(" ", 1)[1] if " " in c else "값" for c in measures if timed[c].group(1) == year}
            part = body[ids + list(cols)].rename(columns=cols)
            part.insert(len(ids), "year", int(year))
            long.append(part)
        body = pd.concat(long, ignore_index=True)
        attrs["notes"].append("기간별 머리글을 year 열로 정리")
    elif measures and all(timed.values()):
        body = body.rename(columns={c: timed[c].group(1) for c in measures})
        body = body.melt(id_vars=ids, var_name="year", value_name=attrs.get("unit") and "value" or "value")
        body["year"] = body["year"].astype(int)
        attrs["notes"].append("연도 열을 year 열로 정리")
    else:
        dropped = [c for c in measures if timed[c]] if any(timed.values()) and not all(timed.values()) else []
        if dropped:
            attrs["notes"].append("기간 열과 나머지 열이 섞여 있어 그대로 둠: " + ", ".join(measures))
    if len(levels) > 1:
        attrs["notes"].insert(0, f"머리글 {len(levels)}줄 결합")
    if titles and any(titles):
        attrs["notes"].insert(0, f"제목 줄 {len([t for t in titles if t])}개 건너뜀")
    body.attrs.update(attrs)
    return body


def _tidy(raw: pd.DataFrame) -> pd.DataFrame:
    """Header rows -> columns. KOSIS repeats id headers on row 2 and puts years across columns."""
    head = raw.iloc[0].astype(str).tolist()
    second = raw.iloc[1].astype(str).tolist() if len(raw) > 1 else []
    years = [c for c in head if re.fullmatch(r"\d{4}(\.\d{1,2})?", c.strip())]
    kosis = second and second[0] == head[0] and len(years) >= 2
    df = raw.iloc[2 if kosis else 1:].reset_index(drop=True)
    df.columns = [c.strip() for c in head]
    if years:  # wide years -> long
        ids = [c for c in df.columns if c not in years]
        value_name = re.sub(r"\s*\(.*\)", "", second[len(ids)]).strip() if kosis else "value"
        df = df.melt(id_vars=ids, value_vars=years, var_name="year", value_name=value_name or "value")
    for c in df.columns:
        num = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
        if num.notna().all():
            df[c] = num
    return df


def is_measure(s) -> bool:
    """A number column that is not a year/period label."""
    if not pd.api.types.is_numeric_dtype(s):
        return False
    return not ((s.dropna() % 1 == 0).all() and is_time(s.dropna().unique()))


def summary(path) -> str:
    df = load(path)
    out = [f"{Path(path).name}: {len(df)} rows x {len(df.columns)} cols"
           + (f" · 단위 {df.attrs['unit']}" if df.attrs.get("unit") else "")]
    out += [f"  정리: {n}" for n in df.attrs.get("notes", [])]
    if df.attrs.get("source"):
        out.append(f"  자료: {df.attrs['source']} (장표 source:에 그대로 쓸 수 있음)")
    for c in df.columns:
        s = df[c]
        if is_measure(s):
            out.append(f"  {c} num {s.min():g}..{s.max():g} sum={s.sum():g}")
        elif is_time(s.dropna().unique()):
            u = sorted(map(str, s.dropna().unique()))
            out.append(f"  {c} time {len(u)}: {u[0]}..{u[-1]}" + (f" (latest: {','.join(u[-3:])})" if len(u) > 3 else ""))
        else:
            top = s.value_counts().index[:6].tolist()
            out.append(f"  {c} cat {s.nunique()}: {','.join(map(str, top))}{' …' if s.nunique() > 6 else ''}")
    return "\n".join(out)


UNITS = {"원": 1, "천원": 1e3, "만원": 1e4, "십만원": 1e5, "백만원": 1e6, "천만원": 1e7, "억원": 1e8, "십억원": 1e9,
         "조원": 1e12, "천": 1e3, "만": 1e4, "백만": 1e6, "억": 1e8, "조": 1e12,
         "명": 1, "천명": 1e3, "만명": 1e4, "개": 1, "건": 1, "천건": 1e3, "만건": 1e4}


def unit_factor(source, target):
    """How much to multiply values in `source` units to read them in `target` units (백만 원 -> 억 원 = 0.01)."""
    norm = lambda u: str(u).replace(" ", "").replace("KRW", "원")
    src, dst = norm(source), norm(target)
    if dst in ("억", "만", "조", "천", "백만") and src.endswith("원"):
        dst += "원"
    if dst.endswith("원") and src in ("천", "만", "백만", "억", "조"):
        src += "원"
    if src not in UNITS or dst not in UNITS:
        raise SystemExit(f"단위 변환을 모릅니다: {source} -> {target}. 알려진 단위: {', '.join(UNITS)}")
    kind = lambda u: u[-1] if u[-1] in "원명개건" else ""
    if kind(src) and kind(dst) and kind(src) != kind(dst):
        raise SystemExit(f"종류가 다른 단위끼리는 바꿀 수 없습니다: {source} -> {target}")
    return UNITS[src] / UNITS[dst]


def coerce(col, v):
    """CLI values are strings; match the column's type (years are numbers). latest/prev stay words."""
    if isinstance(v, str) and PERIOD.fullmatch(v.strip()):
        return v.strip()
    return pd.to_numeric(v) if pd.api.types.is_numeric_dtype(col) else v


PERIOD = re.compile(r"latest(-\d+)?|prev")


def period(col, word):
    """latest = the newest value of a period column, prev = the one before, latest-4 = four steps back
    (same quarter last year). Order is chronological for time labels, else sorted."""
    vals = list(dict.fromkeys(col.dropna()))
    order = sorted(vals, key=lambda v: time_pos(v)[1]) if is_time(vals) else sorted(vals)
    word = str(word).strip()
    back = 1 if word == "prev" else int(word.split("-")[1]) if "-" in word else 0
    if back >= len(order):
        raise SystemExit(f"'{word}' goes back {back} steps but {col.name} has only {len(order)} values")
    return order[-1 - back]


def _resolve(df, k, v):
    vs = v if isinstance(v, list) else [v]
    return [period(df[k], x) if isinstance(x, str) and PERIOD.fullmatch(x.strip()) else x for x in vs]


def _filter(df, where):
    for k, v in (where or {}).items():
        if k not in df.columns:
            raise SystemExit(f"where: unknown column '{k}'. columns: {', '.join(map(str, df.columns))}")
        df = df[df[k].isin(_resolve(df, k, v))]
    return df


def _wmean(df, keys, val, weight):
    """Weighted mean of val by weight within groups (e.g. revenue-weighted margin)."""
    g = df.assign(_vw=df[val] * df[weight]).groupby(keys)[["_vw", weight]].sum()
    return g["_vw"] / g[weight]


def aggregate(df, x, y, series=None, agg="sum", where=None, weight=None):
    """Long data -> wide frame indexed by x, one column per series (or per y). agg=wmean needs weight."""
    df = _filter(df, where)
    ys = y if isinstance(y, list) else [y]
    if agg == "wmean":
        if series:
            return _wmean(df, [x, series], ys[0], weight).unstack(series).sort_index()
        return pd.concat({c: _wmean(df, x, c, weight) for c in ys}, axis=1).sort_index()
    if series:
        return df.pivot_table(index=x, columns=series, values=ys[0], aggfunc=agg).sort_index()
    return df.groupby(x)[ys].agg(agg).sort_index()


TIME = re.compile(r"^(19|20)\d{2}([-./]?(Q[1-4]|H[12]|\d{1,2}))?$|^(19|20)\d{2}년|^Q[1-4]$|^H[12]$|^[1-4]분기$"
                  r"|^[상하]반기$|^\d{1,2}월$|^(\d{4}-)?\d{1,2}-\d주(차)?$|^W\d{1,2}$")


def is_time(values) -> bool:
    """Years, quarters (2026Q3, Q3, 3분기), halves, months (2026-01, 3월): chronological, never sorted by size."""
    vals = [str(v).strip() for v in values]
    return bool(vals) and all(TIME.match(v) for v in vals)


def time_pos(v):
    """(unit, position) so steps can be counted: M = months, Q = quarters, H = halves, Y = years."""
    v = str(v).strip()
    y = re.match(r"(19|20)\d{2}", v)
    year = int(y.group()) if y else 0
    w = re.search(r"(\d{1,2})-(\d)주|^W(\d{1,2})$", v)
    if w:  # 09-1주 = September week 1; W37 = ISO-like week number
        return "W", (year * 60 + int(w.group(1)) * 5 + int(w.group(2))) if w.group(1) else int(w.group(3))
    for pat, unit, mult in ((r"Q([1-4])|([1-4])분기", "Q", 4), (r"H([12])", "H", 2), (r"[-./](\d{1,2})$|^(\d{1,2})월$", "M", 12)):
        m = re.search(pat, v)
        if m:
            return unit, year * mult + int(next(g for g in m.groups() if g))
    if v in ("상반기", "하반기"):
        return "H", year * 2 + (1 if v == "상반기" else 2)
    return "Y", year


def _order(p, timed, keep_file_order, first_seen):
    if timed:
        return p.loc[sorted(p.index, key=lambda i: time_pos(i))]
    if keep_file_order:  # growth/diff on categories (도입 전 → 도입 후) follow the file, not the size
        return p.loc[[i for i in first_seen if i in p.index]]
    return p.loc[p.sum(axis=1).sort_values(ascending=False).index]


def apply_pct(p, pct, timed, cols_timed=False):
    """row | col shares, growth (% vs previous), diff (change vs previous). Along time columns when rows are not time."""
    axis = 1 if (cols_timed and not timed) else 0
    if pct == "row":
        return p.div(p.sum(axis=1), axis=0) * 100
    if pct == "col":
        return p.div(p.sum(axis=0), axis=1) * 100
    if pct == "diff":
        return p.diff(axis=axis)
    if pct == "growth":
        return p.pct_change(axis=axis) * 100
    return p


def pivot(df, rows, cols=None, val=None, agg="sum", top=None, where=None, total="합계", other="기타", weight=None,
          pct=None):
    """rows x cols table (cols optional). Time-like rows stay chronological; others sort by size (file order for
    growth/diff). Totals are sums, or weighted means for wmean. pct: row | col | growth | diff."""
    df = _filter(df, where)
    first_seen = list(dict.fromkeys(df[rows]))
    keys = [rows, cols] if cols else [rows]
    if agg == "wmean":
        p = _wmean(df, keys, val, weight)
        p = p.unstack(cols) if cols else p.to_frame(val)
    elif cols:
        p = df.pivot_table(index=rows, columns=cols, values=val, aggfunc=agg)
    else:
        p = df.groupby(rows)[[val]].agg(agg)
    cols_timed = bool(cols) and is_time(p.columns)
    if cols_timed:
        p = p[sorted(p.columns, key=time_pos)]
    elif cols:  # category columns (근속 1년 미만, 1~3년 ...) keep the file's order, not alphabetical
        p = p[[c for c in dict.fromkeys(df[cols]) if c in p.columns]]
    timed = is_time(p.index)
    p = _order(p, timed, pct in ("growth", "diff"), first_seen)
    if top and len(p) > top and agg == "sum":
        rest = p.iloc[top:].sum().rename(other)
        p = pd.concat([p.iloc[:top], rest.to_frame().T])
    elif top:
        p = p.iloc[:top]
    if pct in ("row", "col") and agg != "sum":
        pct = None  # shares of averages mean nothing
    if pct:
        p = apply_pct(p, pct, timed, cols_timed)
    elif agg == "sum" and cols:
        p[total] = p.sum(axis=1)
        p.loc[total] = p.sum()
    elif agg == "wmean":
        if cols:
            p[total] = _wmean(df, [rows], val, weight)
            p.loc[total] = list(_wmean(df, [cols], val, weight).reindex(p.columns[:-1])) + \
                [(df[val] * df[weight]).sum() / df[weight].sum()]
        else:
            p.loc[total] = (df[val] * df[weight]).sum() / df[weight].sum()
    elif agg == "sum":
        p.loc[total] = p.sum()
    p.index.name, p.columns.name = rows, None
    return p


def bridge(p, start, end, top=6, other="기타"):
    """Waterfall input from a rows x periods pivot: start total, the per-row changes (largest first, the tail
    summed into one "기타 n개" bar), end total. Returns ([(label, value)], total change)."""
    cols = {str(c): c for c in p.columns if c != "합계"}
    if str(start) not in cols or str(end) not in cols:
        raise KeyError(f"--bridge takes two of: {', '.join(cols)}")
    a, b = cols[str(start)], cols[str(end)]
    d = (p[b].fillna(0) - p[a].fillna(0)).drop(index="합계", errors="ignore")
    d = d.reindex(d.abs().sort_values(ascending=False).index)
    items = [(str(k), float(v)) for k, v in d.iloc[:top].items()]
    if len(d) > top:
        items.append((f"{other} {len(d) - top}개", float(d.iloc[top:].sum())))
    tot_a = float(p[a].drop(index="합계", errors="ignore").sum())
    return [(f"{a}", tot_a)] + items + [(f"{b}", "=")], float(d.sum())


RATE = {"W": "주 복리 성장률", "M": "CMGR (월 복리)", "Q": "CQGR (분기 복리)", "H": "반기 복리 성장률", "Y": "CAGR (연 복리)"}


def growth_summary(p):
    """(label, compound rate per period unit, first→last multiple) between the first and last time points.
    Steps are counted from the labels, so 2024-12 → 2025-06 is 6 months, not one step. None if not time-like."""
    idx = [i for i in p.index if is_time([i])]
    if len(idx) < 2:
        cols = [c for c in p.columns if is_time([c])]
        return growth_summary(p[cols].T) if len(cols) >= 2 else None  # time across columns: one rate per row
    (ua, a_pos), (ub, b_pos) = time_pos(idx[0]), time_pos(idx[-1])
    steps = b_pos - a_pos if ua == ub and b_pos > a_pos else len(idx) - 1
    a, b = p.loc[idx[0]].astype(float), p.loc[idx[-1]].astype(float)
    ok = (a > 0) & (b >= 0)
    mult = (b / a).where(ok)
    if len(idx) == 2:  # two points: a plain change (2025Q3→2026Q3), not a compound rate per period
        return f"증감률 {idx[0]}→{idx[-1]}", (mult - 1) * 100, mult
    rate = ((mult ** (1 / steps)) - 1) * 100
    return RATE[ua], rate, mult


def cagr(p):
    """Compound growth per period from the first to the last time point (kept for callers that need only the rate)."""
    g = growth_summary(p)
    return None if g is None else g[1]


def period_name(values):
    v = [x for x in values if is_time([x])]
    return RATE[time_pos(v[0])[0]] if v else RATE["Y"]


def smart_round(p, pct=False):
    """Keep significant digits: shares and growth at 0.1, small ratios (0.02) at 4 places."""
    if pct:
        return p.round(1)
    m = p.abs().max().max() if p.size else 0
    if pd.isna(m) or m >= 100:
        return p.round(1)
    if m < 10 and (p.abs() >= 0.5).all().all():  # ratios around 1 (achievement 1.007) need 3 places to read as %
        return p.round(3)
    return p.round(2 if m >= 1 else 4)
