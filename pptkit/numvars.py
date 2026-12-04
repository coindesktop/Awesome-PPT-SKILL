"""Live numbers: `vars:` in deck.md front matter names a figure by how it is computed, text says `$name`.

A monthly deck then refreshes by swapping the data file and rebuilding: charts and the numbers in titles move
together, and `where: {month: latest}` follows the newest period. The model never types the figure itself.
"""
import json
import re
import shutil
from pathlib import Path

from . import textio
from . import data

REF = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*?)(\.(?:abs|dir|rise|val))?(?![A-Za-z0-9_])"
                 r"(으로|로|을|를|이|가|은|는|과|와|이나|나)?")
WORDS = {".dir": ("증가", "감소", "보합"), ".rise": ("상승", "하락", "보합")}  # from the sign of the value
DIGIT_FINAL = {"0": 21, "1": 8, "2": 0, "3": 16, "4": 0, "5": 0, "6": 1, "7": 8, "8": 8, "9": 0}  # 영 일 이 삼 ...
PAIRS = {"을": ("을", "를"), "를": ("을", "를"), "이": ("이", "가"), "가": ("이", "가"), "은": ("은", "는"),
         "는": ("은", "는"), "과": ("과", "와"), "와": ("과", "와"), "이나": ("이나", "나"), "나": ("이나", "나")}


def _final(text):
    """Final consonant index (0 = none, 8 = ㄹ) of how the value is read aloud: 억 원 -> ㄴ, 2.5% -> 퍼센트 (none)."""
    t = text.rstrip()
    if not t:
        return 0
    ch = t[-1]
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28
    if ch.isdigit():
        return DIGIT_FINAL[ch]
    return 0  # %, %p, letters: read without a final consonant (퍼센트, 포인트)


def josa(value, particle):
    if not particle:
        return ""
    f = _final(value)
    if particle in ("으로", "로"):
        return "로" if f in (0, 8) else "으로"
    with_, without = PAIRS[particle]
    return with_ if f else without


def _value(df, spec, where):
    d = data._filter(df, where)
    val, agg = spec["val"], spec.get("agg", "sum")
    if val not in d.columns:
        raise SystemExit(f"vars: unknown column '{val}'. columns: {', '.join(map(str, df.columns))}")
    if agg == "wmean":
        w = d[spec["weight"]]
        return float((d[val] * w).sum() / w.sum())
    return float(getattr(d[val], {"sum": "sum", "mean": "mean", "count": "count"}[agg])())


KNOWN = {"data", "val", "agg", "weight", "where", "per", "minus", "growth", "diff", "of", "pct", "col", "at", "unit",
         "fmt", "by", "pick", "count"}
TEST = re.compile(r"\s*(over|under|>=|<=|>|<)\s*(-?[\d.]+)\s*")


def _check(name, spec):
    if not isinstance(spec, dict) or "data" not in spec:
        raise SystemExit(f"vars: ${name} needs a mapping with `data:` (see `pptkit spec vars`)")
    bad = set(spec) - KNOWN
    if bad:
        raise SystemExit(f"vars: ${name} has unknown key(s) {sorted(bad)}. known: {', '.join(sorted(KNOWN))}")
    if "by" in spec and not ("pick" in spec or "count" in spec):
        raise SystemExit(f"vars: ${name} by: needs `pick: max|min|over 100` or `count: over 100`")
    for k in ("pick", "count"):
        if k in spec and not (spec[k] in ("max", "min") and k == "pick" or TEST.fullmatch(str(spec[k]))):
            raise SystemExit(f"vars: ${name} {k}: takes max | min | 'over 100' | 'under 90' (count: only the tests)")
    for k in ("growth", "diff"):
        if k in spec and not (isinstance(spec[k], dict) and len(spec[k]) == 1
                              and isinstance(next(iter(spec[k].values())), list)):
            raise SystemExit(f"vars: ${name} {k} takes {{column: [from, to]}}, e.g. {k}: {{month: [prev, latest]}}")


def compute(spec, base: Path, cache: dict):
    """One var. Kinds: plain value; per (ratio), minus, growth/diff between two periods, of (share %),
    or `col` + `at` for a period label itself (2026Q3)."""
    path = base / spec["data"]
    if path not in cache:
        cache[path] = data.load(path)
    df = cache[path]
    where = dict(spec.get("where") or {})
    if "col" in spec:  # the period label: `{data: x.csv, col: quarter, at: latest}` -> 2026Q3
        return str(data.period(df[spec["col"]], spec.get("at", "latest"))), "label"
    if "growth" in spec or "diff" in spec:
        (col, (a, b)), = (spec.get("growth") or spec.get("diff")).items()
        va, vb = (_value(df, spec, {**where, col: x}) for x in (a, b))
        return ((vb / va - 1) * 100, "pct") if "growth" in spec else (vb - va, "signed")
    v = _value(df, spec, where)
    if "per" in spec:
        v /= _value(df, {**spec, "val": spec["per"]}, where)
        return (v * 100, "pct") if spec.get("pct", True) else (v, "num")
    if "minus" in spec:
        return v - _value(df, {**spec, "val": spec["minus"]}, where), "signed"
    if "of" in spec:
        return v / _value(df, spec, spec["of"]) * 100, "pct"
    return v * (100 if spec.get("pct") else 1), "pct" if spec.get("pct") else "num"


def _passes(v, test):
    op, n = TEST.fullmatch(str(test)).groups()
    n = float(n)
    return {"over": v >= n, ">=": v >= n, ">": v > n, "under": v < n, "<": v < n, "<=": v <= n}[op]


def ranked(spec, base: Path, cache: dict):
    """`by: team` + `pick: min` -> ('수도권1팀', its value text); `pick: over 100` -> the names that pass (or 없음);
    `count: over 100` -> how many pass. The metric per category is the rest of the spec (per, growth, ...)."""
    inner = {k: v for k, v in spec.items() if k not in ("by", "pick", "count", "unit", "fmt")}
    path = base / spec["data"]
    if path not in cache:
        cache[path] = data.load(path)
    names = list(dict.fromkeys(data._filter(cache[path], spec.get("where"))[spec["by"]]))
    got = {}
    for n in names:
        sub = {**inner, "where": {**(spec.get("where") or {}), spec["by"]: n}}
        got[n] = compute(sub, base, cache)
    kind = next(iter(got.values()))[1] if got else "num"
    if "count" in spec:
        c = sum(_passes(v, spec["count"]) for v, _ in got.values())
        return f"{c}{spec.get('unit', '')}", None
    if spec["pick"] in ("max", "min"):
        n = (max if spec["pick"] == "max" else min)(got, key=lambda k: got[k][0])
        return n, fmt(got[n][0], kind, {**inner, "unit": spec.get("unit", "")})
    hits = [n for n, (v, _) in got.items() if _passes(v, spec["pick"])]
    return ("·".join(hits) if hits else "없음"), None


def fmt(v, kind, spec):
    if kind == "label":
        return v
    if spec.get("fmt"):
        return format(v, spec["fmt"])
    sign = "+" if kind in ("signed",) or (kind == "pct" and ("growth" in spec or "diff" in spec)) else ""
    body = f"{v:{sign},.0f}" if kind != "pct" and float(round(v, 1)).is_integer() and abs(v) >= 100 \
        else f"{v:{sign},.1f}"  # rates always to one decimal (102.0%, 99.4%)
    return body + ("%" if kind == "pct" else spec.get("unit", ""))  # a rate never takes the money unit


def resolve(meta, base: Path):
    """{name: text} for every var in the front matter."""
    out, cache = {}, {}
    for name, spec in (meta.get("vars") or {}).items():
        _check(name, spec)
        if "by" in spec:
            out[name], val = ranked(spec, base, cache)
            if val is not None:
                out[f"{name}.val"] = val  # $low.val: the picked team's figure
            continue
        v, kind = compute(spec, base, cache)
        out[name] = fmt(v, kind, spec)
    return out


def substitute(obj, values, missing):
    """$name -> value in every string of a slide spec (titles included). Unknown $names are collected."""
    if isinstance(obj, str):
        def rep(m):
            if m[1] not in values:
                missing.add(m[1])
                return m[0]
            v = values[m[1]]
            if m[2] == ".abs":  # 감소 2.5% instead of 감소 -2.5%
                v = v.lstrip("+-")
            elif m[2] in WORDS:  # $mom.dir -> 증가 / 감소 by the sign, so the verb follows the data
                up, down, flat = WORDS[m[2]]
                v = down if v.startswith("-") else flat if re.fullmatch(r"[+]?0(\.0+)?%?.*", v) else up
            elif m[2] == ".val":
                if f"{m[1]}.val" not in values:
                    missing.add(f"{m[1]}.val")
                    return m[0]
                v = values[f"{m[1]}.val"]
            return v + josa(v, m[3])  # 166.3억 원을, 2.5%를: the particle follows the value
        return REF.sub(rep, obj)
    if isinstance(obj, list):
        return [substitute(x, values, missing) for x in obj]
    if isinstance(obj, dict):
        return {k: substitute(x, values, missing) for k, x in obj.items()}
    return obj


def _said(s):
    """The sentences of a slide that carry claims (title, takeaways, callout, bullets ...), shortened."""
    out = []
    for k in ("title", "statement", "takeaways", "callout", "bullets", "ask"):
        if k == "title" and s.get("pattern") == "closing":
            continue  # "# 요청 사항" is a label, not a claim
        v = s.get(k)
        for t in (v if isinstance(v, list) else [v] if v else []):
            if isinstance(t, str) and "$" not in t:
                out.append(t if len(t) <= 34 else t[:33] + "…")
    for n in s.get("next") or []:  # closing steps carry dates: a live step name does not move its date
        if isinstance(n, dict) and "$" not in str(n.get("when", "$")):
            out.append(f"{n.get('t', '')} ({n.get('when', '')})"[:40])
    return out


RT_CUSTOM = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties"
CT_CUSTOM = "application/vnd.openxmlformats-officedocument.custom-properties+xml"
NS_CP = "http://schemas.openxmlformats.org/officeDocument/2006/custom-properties"
NS_VT = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"
PROP = "pptkit_vars"
FMTID = "{D5CDD505-2E9C-101B-9397-08002B2CF9AE}"


def embed(prs, values, date):
    """Last build's figures travel inside the .pptx (custom document property), so a copied folder without the
    hidden .vars.json still gets the backup and the change report. Other custom properties are kept."""
    from lxml import etree
    from pptx.opc.package import Part
    from pptx.opc.packuri import PackURI
    payload = json.dumps({**values, "__date": str(date or "")}, ensure_ascii=False)
    pkg = prs.part.package
    part = next((r.target_part for r in pkg.iter_rels() if r.reltype == RT_CUSTOM), None)
    root = etree.fromstring(part.blob) if part is not None else etree.Element(
        f"{{{NS_CP}}}Properties", nsmap={None: NS_CP, "vt": NS_VT})
    for el in root.findall(f"{{{NS_CP}}}property"):
        if el.get("name") == PROP:
            root.remove(el)
    pids = [int(el.get("pid", 1)) for el in root.findall(f"{{{NS_CP}}}property")]
    prop = etree.SubElement(root, f"{{{NS_CP}}}property", fmtid=FMTID, pid=str(max(pids + [1]) + 1), name=PROP)
    etree.SubElement(prop, f"{{{NS_VT}}}lpwstr").text = payload
    blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    if part is None:
        pkg.relate_to(Part(PackURI("/docProps/custom.xml"), CT_CUSTOM, pkg, blob), RT_CUSTOM)
    else:
        part._blob = blob


def embedded(pptx_path: Path):
    """The figures a previous pptkit build stored in that deck, or {}."""
    try:
        from pptx import Presentation
        pkg = Presentation(pptx_path).part.package
        part = next((r.target_part for r in pkg.iter_rels() if r.reltype == RT_CUSTOM), None)
        if part is None:
            return {}
        from lxml import etree
        for el in etree.fromstring(part.blob).findall(f"{{{NS_CP}}}property"):
            if el.get("name") == PROP:
                return json.loads(el[0].text or "{}")
    except Exception:  # not a pptkit deck, or unreadable: nothing to compare with
        pass
    return {}


def previous(md_path: Path, out: Path):
    """Last build's figures: the hidden .vars.json next to deck.md, else the ones inside the deck being replaced."""
    store = md_path.with_name(f".{md_path.stem}.vars.json")
    if store.exists():
        return json.loads(store.read_text(encoding="utf-8"))
    return embedded(out) if out.exists() else {}


def changes(md_path: Path, old, values, slides, save=True, date=None, label=None):
    """Lines naming vars whose value moved since the last build, and the slides that quote them."""
    store = md_path.with_name(f".{md_path.stem}.vars.json")
    lines = []
    for k, v in values.items():
        if k in old and old[k] != v:
            used = [str(i) for i, s in enumerate(slides, 1) if re.search(rf"\${re.escape(k)}(?![A-Za-z0-9_])",
                                                                          json.dumps(s, ensure_ascii=False))]
            flip = old[k][:1] in "+-" and v[:1] in "+-" and old[k][:1] != v[:1]
            lines.append(f"VARS ${k} {old[k]} -> {v} (S{','.join(used) or '-'})"
                         + (" SIGN FLIPPED: 증가/감소 wording is now wrong" if flip else ""))
    if lines:
        lines.insert(0, "VARS changed since the last build: re-read the sentences on the slides listed")
    if lines:  # sentences without a $var did not move with the data: they are the likeliest to be wrong now
        static = [(i, _said(s)) for i, s in enumerate(slides, 1) if s.get("pattern") not in ("cover", "section")]
        static = [(i, said) for i, said in static if said]
        if static:
            lines.append("VARS text without $vars did not change with the data; check each claim against "
                         "`pptkit pivot`:")
            lines += [f"  S{i}: " + " | ".join(said[:4]) for i, said in static]
        if label and old.get(label) != values.get(label) and date and str(date) == old.get("__date"):
            lines.append(f"VARS date: is still {date} from the last build; update `date:` in the front matter")
    if save and values:
        store.write_text(json.dumps({**values, "__date": str(date or "")}, ensure_ascii=False, indent=0),
                         encoding="utf-8")
    return lines


def label_var(meta):
    return next((k for k, sp in (meta.get("vars") or {}).items() if isinstance(sp, dict) and "col" in sp), None)


def backup(old, meta, values, out: Path):
    """Before a rebuild moves the period label (2026-09 -> 2026-10), keep the old deck as deck.2026-09.pptx.
    A deck being replaced with no record of its period is kept as deck.prev.pptx rather than lost."""
    label = label_var(meta)
    if not (label and out.exists()):
        return None
    if not old.get(label):
        keep = out.with_name(f"{out.stem}.prev.pptx")
        shutil.copy2(out, keep)
        return f"SAVED the deck being replaced -> {keep.name} (no record of its period)"
    if old[label] == values.get(label):
        return None
    keep = out.with_name(f"{out.stem}.{re.sub(r'[^0-9A-Za-z가-힣_-]', '_', old[label])}.pptx")
    if not keep.exists():
        shutil.copy2(out, keep)
    return f"SAVED last period's deck -> {keep.name}"


def report(md_path):
    from .render import parse
    md_path = Path(md_path)
    meta, _ = parse(textio.read(md_path))
    if not meta.get("vars"):
        return "no `vars:` in the front matter"
    return "\n".join(f"${k} = {v}" for k, v in resolve(meta, md_path.parent).items())

