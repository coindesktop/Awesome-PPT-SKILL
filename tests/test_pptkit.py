"""Smallest checks that fail if the core logic breaks. Run: python -m pytest tests -q  (or python tests/test_pptkit.py)"""
import os
import re
import tempfile
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
os.environ["PPTKIT_HOME"] = tempfile.mkdtemp()

from pptkit import data, edit, persona, qa, render  # noqa: E402


def test_kosis_download_is_normalized_to_long():
    df = data.load(ROOT / "evals/data/kosis_style_population.csv")
    assert list(df.columns) == ["행정구역별", "성별", "year", "총인구"]
    assert len(df) == 4 * 3 * 5 and df["총인구"].dtype.kind in "if"


def test_pivot_totals_and_other_row():
    pv = data.pivot(data.load(ROOT / "evals/data/sales.csv"), "region", "year", "revenue_100m_krw", top=6)
    assert list(pv.index[-2:]) == ["기타", "합계"] and len(pv) == 8
    assert abs(pv.loc["합계", "합계"] - pv.drop("합계").drop(columns="합계").values.sum()) < 1e-6


def test_profile_then_tone_personalizes():
    rep = persona.profile_report()
    assert rep.startswith("PROFILE MISSING") and "ASSUME" in rep  # defaults are stated, not asked
    persona.set_profile(["role=사무관", "industry=public", "org_culture=gaejosik", "audiences=과장", "brand=none"])
    tone, summary = persona.resolve_tone({"purpose": "report", "ask": "승인", "mode": "handout"})
    assert tone["name"] == "public" and tone["density"]["max_bullets"] == 6 and "자료:" in summary
    persona.set_profile(["industry=startup"])
    assert persona.resolve_tone({"purpose": "ir", "ask": "투자", "mode": "present"})[0]["name"] == "signal"
    friendly, s2 = persona.resolve_tone({"purpose": "proposal", "ask": "파일럿", "mode": "present", "formality": "friendly"})
    assert friendly["name"] == "forest" and friendly["voice"] == "friendly" and "notes:" in s2


def test_weighted_mean_matches_manual():
    df = data.load(ROOT / "evals/data/sales.csv")
    pv = data.pivot(df, "category", "year", "gross_margin", "wmean", weight="revenue_100m_krw")
    d = df[(df.category == "구독") & (df.year == 2026)]
    assert abs(pv.loc["구독", 2026] - (d.gross_margin * d.revenue_100m_krw).sum() / d.revenue_100m_krw.sum()) < 1e-9


def test_example_deck_builds_native_and_passes_qa():
    out = Path(tempfile.mkdtemp()) / "deck.pptx"
    report = render.build(ROOT / "examples/sales-report/deck.md", out)
    assert report.startswith("OK 22 slides, 7 charts, 3 tables") and "WARN" not in report, report
    prs = Presentation(out)
    assert sum(s.has_chart for sl in prs.slides for s in sl.shapes) == 11  # 7 charts + 4 KPI sparklines
    assert qa.check(out) == []
    sample = render.build(ROOT / "examples/sales-report/deck.md", out.with_name("s.pptx"), sample=True)
    assert sample.startswith("OK 2 slides, 1 charts"), sample


def test_lint_flags_wrong_voice_and_density():
    md = Path(tempfile.mkdtemp()) / "d.md"
    md.write_text("---\ndesign: executive\n---\n# t\n- 첫째 문장입니다.\n- b\n- c\n- d\n- e\n- f\n"
                  "# u\nask: 승인\nsteps: [a]\n", encoding="utf-8")
    rep = render.build(md)
    assert "bullets 6>5" in rep and "voice" in rep and "unknown key(s) ['steps'] for closing" in rep, rep


def test_map_read_patch_on_a_foreign_deck():
    import shutil
    d = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "evals/data/review.pptx", d / "r.pptx")
    shutil.copy(ROOT / "evals/data/kpi_quarterly.csv", d)
    m = edit.deck_map(d / "r.pptx")
    assert "S3" in m and "read=L2" in m.splitlines()[3] and "chart:column 5x1" in m, m
    before = {n: edit.read(d / "r.pptx", [n], "L2") for n in (1, 2, 4, 6)}
    (d / "ops.yaml").write_text("- {slide: 3, fix: overlap}\n"
                                "- {slide: 5, shape: 3, chart: {data: kpi_quarterly.csv, x: quarter, y: mau_k}}\n",
                                encoding="utf-8")
    out = edit.patch(d / "r.pptx", d / "ops.yaml")
    assert "qa(S3,S5) OK" in out and (d / "r.bak.pptx").exists(), out
    assert all(edit.read(d / "r.pptx", [n], "L2") == v for n, v in before.items())  # untouched slides unchanged
    assert "2026Q3" in edit.read(d / "r.pptx", [5])


def test_p1_patterns_build_clean():
    out = Path(tempfile.mkdtemp()) / "p1.pptx"
    rep = render.build(ROOT / "examples/p1-patterns/deck.md", out)
    assert rep.startswith("OK 12 slides") and "WARN" not in rep, rep
    assert qa.check(out) == []


def test_style_extract_then_build_on_the_template():
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches
    from pptkit import style
    d = Path(tempfile.mkdtemp())
    prs = render.new_deck(persona.load_design("executive"))
    tmp = prs.slides.add_slide(prs.slide_layouts[6])
    logo = tmp.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(11.6), Inches(0.3), Inches(1.2), Inches(0.4))
    logo.fill.solid()
    logo.fill.fore_color.rgb = RGBColor(0xC8, 0x10, 0x2E)
    prs.slide_master.shapes._spTree.append(logo._element)  # brand mark on the master
    prs.save(d / "corp.pptx")
    rep = style.extract(d / "corp.pptx", "corp")
    assert "accent C8102E" in rep and "template linked" in rep, rep
    out = d / "deck.pptx"
    assert "design=corp" in render.build(ROOT / "examples/sales-report/deck.md", out, design="corp")
    built = Presentation(out)
    assert len(built.slides) == 22 and any(s.shape_type == 1 for s in built.slide_master.shapes)
    assert qa.check(out) == []


def test_fetch_parsers_and_cached_pipeline_offline():
    import hashlib
    import json
    from pptkit import sources
    fx = ROOT / "tests/fixtures"
    df, meta = sources.wb_parse(json.loads((fx / "synthetic_wb.json").read_text(encoding="utf-8")))
    assert len(df) == 5 and meta["provider"] == "World Bank WDI"  # null values dropped
    kdf, kmeta = sources.kosis_parse(json.loads((fx / "synthetic_kosis.json").read_text(encoding="utf-8")))
    assert kdf["value"].sum() == 1000 + 1010 + 500 + 510 and kmeta["indicator"] == "합성 테스트 표"
    try:
        sources.kosis_parse({"err": "11", "errMsg": "인증키 오류"})
        raise AssertionError("kosis error not raised")
    except SystemExit as e:
        assert "인증키 오류" in str(e)
    # cached response -> full fetch path without network, then a chart picks up the provenance automatically
    url = sources.wb_url("NY.GDP.MKTP.KD.ZG", ["KOR", "JPN"], "2023-2025")
    cache = persona.home() / "cache" / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".json")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text((fx / "synthetic_wb.json").read_text(encoding="utf-8"), encoding="utf-8")
    d = Path(tempfile.mkdtemp())
    rep = sources.fetch("wb", d, indicator="NY.GDP.MKTP.KD.ZG", countries=["KOR", "JPN"], years="2023-2025")
    assert "(cache)" in rep and (d / "wb_NY.GDP.MKTP.KD.ZG.meta.json").exists(), rep
    (d / "deck.md").write_text("---\ndesign: executive\n---\n# GDP\nchart: line-trend\ndata: wb_NY.GDP.MKTP.KD.ZG.csv\n"
                               "x: year\ny: value\nseries: country\n", encoding="utf-8")
    render.build(d / "deck.md", d / "deck.pptx")
    assert "World Bank WDI" in edit.read(d / "deck.pptx", [1])
    if not os.environ.get("KOSIS_API_KEY"):
        assert sources.key_cmd("status").startswith("kosis: not set")


def test_pivot_one_way_time_order_shares_and_weighted_totals():
    df = data.load(ROOT / "evals/data/sales.csv")
    one = data.pivot(df, "year", None, "revenue_100m_krw")
    assert list(one.index) == [2022, 2023, 2024, 2025, 2026, "합계"]  # chronological, not by size
    assert abs(data.cagr(one.drop(index="합계")).iloc[0] - 12.7) < 0.1
    share = data.pivot(df, "year", "channel", "revenue_100m_krw", pct="row")
    assert abs(share.sum(axis=1) - 100).max() < 1e-6
    wm = data.pivot(df, "year", "category", "gross_margin", agg="wmean", weight="revenue_100m_krw")
    overall = (df.gross_margin * df.revenue_100m_krw).sum() / df.revenue_100m_krw.sum()
    assert abs(wm.loc["합계", "합계"] - overall) < 1e-9


def test_world_bank_web_csv_is_normalized():
    f = Path(tempfile.mkdtemp()) / "wb.csv"
    f.write_text('"Data Source","World Development Indicators",\n\n"Last Updated Date","2026-07-01",\n\n'
                 '"Country Name","Country Code","Indicator Name","Indicator Code","2023","2024",\n'
                 '"Korea, Rep.","KOR","GDP growth","X","1.4","2.0",\n', encoding="utf-8")
    df = data.load(f)
    assert list(map(str, df["year"])) == ["2023", "2024"] and list(df["value"]) == [1.4, 2.0]


def test_stack_op_and_changed_map_sees_notes():
    d = Path(tempfile.mkdtemp())
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    for x, y in ((1, 1), (3, 1.5)):
        s.shapes.add_textbox(*(int(v * 914400) for v in (x, y, 4, 1))).text_frame.text = "box"
    deck = d / "d.pptx"
    prs.save(deck)
    edit.deck_map(deck)
    (d / "ops.yaml").write_text("- {slide: 1, stack: [2, 3], gap: 0.2}\n- {slide: 1, notes: hi}\n", encoding="utf-8")
    edit.patch(deck, d / "ops.yaml")
    a, b = Presentation(deck).slides[0].shapes
    assert a.left == b.left and b.top == a.top + a.height + int(0.2 * 914400)
    assert "S1" in edit.deck_map(deck, changed=True) and not list(d.glob("*.map.json"))


def test_gaejosik_lint_accepts_noun_endings():
    import re
    pat = re.compile(r"(다|(어|아|해|에|예|세|지|네|게|래|까|죠)요)[.!]?$")
    assert not any(pat.search(t) for t in ("추가 검토 필요", "수요 증가", "핵심 개요"))
    assert all(pat.search(t) for t in ("검토가 필요합니다", "늘었어요", "확대해요"))


def test_every_storyline_skeleton_uses_known_patterns_and_keys():
    from pptkit import plan
    for sid in plan.CAT["storylines"]:
        meta, slides = render.parse(plan.skeleton(sid))
        assert meta["storyline"] == sid and slides
        for sp in slides:
            assert sp["pattern"] in render.PATTERNS, (sid, sp["pattern"])
            assert not set(sp) - render.COMMON - render.KEYS[sp["pattern"]], (sid, sp["pattern"])
    assert "pitch/vc-seed" in plan.report("pitch") and "ASK THE USER" in plan.report("pitch/vc-seed")


def test_pitch_example_builds_clean():
    out = Path(tempfile.mkdtemp()) / "pitch.pptx"
    msg = render.build(ROOT / "examples/pitch/deck.md", out)
    assert "WARN" not in msg and "design=launch" in msg, msg
    assert qa.check(out) == []


def test_icons_draw_as_vector_shapes_and_unknown_names_warn():
    d = Path(tempfile.mkdtemp())
    (d / "deck.md").write_text("""---
design: corporate
---

# 세 가지 이유
pillars:
  - {icon: rocket, title: 빠름, desc: 설치 없이 2주}
  - {icon: shield-check, title: 안전, desc: 검증 내장}
  - {icon: rockett, title: 쉬움, desc: 오탈자 아이콘}
""", encoding="utf-8")
    msg = render.build(d / "deck.md")
    assert "unknown icon 'rockett'" in msg and "rocket" in msg.split("rockett")[1]
    shapes = [s for s in Presentation(d / "deck.pptx").slides[0].shapes if s.name.startswith("icon:")]
    assert [s.name for s in shapes] == ["icon:rocket", "icon:shield-check"]
    assert all(s._element.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}custGeom") is not None for s in shapes)


def test_report_visuals_waterfall_donut_progress_status():
    d = Path(tempfile.mkdtemp())
    (d / "deck.md").write_text("""---
design: corporate
---

# 증감
chart: waterfall
values: {2025: 100, 증가: 30, 감소: -10, 2026: "="}

# 구성
chart: donut
values: {A: 60, B: 40}

# 달성
pattern: progress
items:
  - {label: 서울, actual: 105, target: 100}
  - {label: 부산, actual: 80, target: 100}

# 상태
pattern: status-table
rows:
  - {item: 이관, owner: 팀, due: 9/30, status: red, note: 지연}
""", encoding="utf-8")
    msg = render.build(d / "deck.md")
    assert msg.startswith("OK 4 slides, 2 charts, 1 tables") and "WARN" not in msg, msg
    prs = Presentation(d / "deck.pptx")
    wf = next(s.chart for s in prs.slides[0].shapes if s.has_chart)
    tot = [s for s in wf.plots[0].series if s.name == "합계"][0]
    assert list(tot.values)[-1] == 120 and wf.value_axis.minimum_scale is not None
    texts = [s.text_frame.text for s in prs.slides[2].shapes if s.has_text_frame]
    assert "105.0% 달성" in texts and "80.0% 미달" in texts
    cells = [c.text for s in prs.slides[3].shapes if s.has_table for r in s.table.rows for c in r.cells]
    assert "● 지연" in cells
    assert [f for f in qa.check(d / "deck.pptx") if "sparse" not in f] == []  # one-row table is sparse by design


def test_bridge_gives_waterfall_values_and_missing_data_builds_a_placeholder():
    import pandas as pd
    df = pd.DataFrame({"r": list("abcd") * 2, "y": [2025] * 4 + [2026] * 4, "v": [10, 20, 30, 40, 15, 18, 31, 44]})
    items, chg = data.bridge(data.pivot(df, "r", "y", "v"), "2025", "2026", top=2)
    assert items == [("2025", 100.0), ("a", 5.0), ("d", 4.0), ("기타 2개", -1.0), ("2026", "=")] and chg == 8
    from pptkit import plan
    d = Path(tempfile.mkdtemp())
    (d / "deck.md").write_text(plan.skeleton("report/performance"), encoding="utf-8")
    msg = render.build(d / "deck.md")
    assert msg.startswith("OK 9 slides") and "data file 'TODO.csv' not found" in msg, msg
    assert any("데이터 대기" in s.text_frame.text for s in Presentation(d / "deck.pptx").slides[5].shapes
               if s.has_text_frame)


def test_category_chart_table_keeps_every_region_and_progress_keeps_the_miss_visible():
    import pandas as pd
    d = Path(tempfile.mkdtemp())
    regions = list("가나다라마바사아자차")
    pd.DataFrame({"r": regions * 2, "q": ["2025Q3"] * 10 + ["2026Q3"] * 10,
                  "v": [float(10 + i) for i in range(10)] + [11.5 + i for i in range(10)]}).to_csv(d / "q.csv", index=False)
    (d / "deck.md").write_text("""---
design: corporate
---

# 비교
pattern: chart-table
chart: column-trend
data: q.csv
x: r
y: v
series: q
growth: true

# 달성
pattern: progress
items:
  - {label: 대구, actual: 21.9, target: 22.0}
  - {label: 서울, actual: 107.9, target: 105}
callout: [대구 근접]
""", encoding="utf-8")
    render.build(d / "deck.md")
    prs = Presentation(d / "deck.pptx")
    ch = next(s.chart for s in prs.slides[0].shapes if s.has_chart)
    assert list(ch.plots[0].categories) == regions  # file order, not 가나다 sorted
    rows = [[c.text for c in r.cells] for s in prs.slides[0].shapes if s.has_table for r in s.table.rows]
    assert len(rows) == 12 and rows[0][-1] == "증감률" and rows[1][1] == "10.0" and rows[-1][0] == "합계"
    texts = [s.text_frame.text for s in prs.slides[1].shapes if s.has_text_frame]
    assert "99.5% 근접" in texts and "107.9 / 105.0" in texts
    assert qa.check(d / "deck.pptx") == []
    gs = data.growth_summary(pd.DataFrame({"v": [100.0, 110.0]}, index=["2025Q3", "2026Q3"]))
    assert gs[0] == "증감률 2025Q3→2026Q3" and round(float(gs[1]["v"]), 1) == 10.0


def test_spec_prints_only_the_named_keys_and_build_prints_qa(capsys=None):
    import contextlib
    import io
    from pptkit import cli, spec
    one = spec.report(["progress", "waterfall"])
    assert "`progress`" in one and "`waterfall`" in one and "`gantt`" not in one and one.count("## Chart keys") == 1
    assert "patterns: cover" in spec.report([])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli.main(["build", str(ROOT / "examples" / "pitch" / "deck.md"), "-o", str(Path(tempfile.mkdtemp()) / "p.pptx")])
    assert buf.getvalue().strip().splitlines()[-1] == "QA OK", buf.getvalue()


def test_minus_sample_lint_and_category_table_total():
    import contextlib
    import io
    from pptkit import cli
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli.main(["pivot", str(ROOT / "evals" / "data" / "q3_target.csv"), "--rows", "region",
                  "--val", "actual_100m_krw", "--minus", "target_100m_krw"])
    out = buf.getvalue()
    assert "경기" in out and "-3.5" in out and "합계" in out and "2.3" in out
    d = Path(tempfile.mkdtemp())
    (d / "deck.md").write_text("""---
design: corporate
---

# 표지
pattern: cover

# 요약
bullets: [짧은 항목]

# 상세
bullets: ["이 문장은 일부러 아주 길게 써서 개조식 한 줄 기준인 마흔다섯 글자를 훌쩍 넘기도록 만든 문장임"]
""", encoding="utf-8")
    msg = render.build(d / "deck.md", sample=True)
    assert msg.startswith("OK 2 slides") and "WARN S3" in msg, msg  # slide 3 is not drawn but still checked


def test_vars_follow_the_latest_period_on_refresh():
    import shutil
    import pandas as pd
    d = Path(tempfile.mkdtemp())
    for f in ("deck.md", "monthly.csv"):
        shutil.copy(ROOT / "examples" / "monthly-report" / f, d / f)
    msg = render.build(d / "deck.md")
    assert msg.startswith("OK 6 slides") and "WARN" not in msg, msg
    def title():
        return next(s.text_frame.text for s in Presentation(d / "deck.pptx").slides[1].shapes
                    if s.has_text_frame and "매출" in s.text_frame.text)
    assert title().startswith("2026-09 매출 170.5억 원")
    df = pd.read_csv(d / "monthly.csv")
    nxt = df[df.month == "2026-09"].assign(month="2026-10", revenue_100m_krw=lambda x: (
        x.revenue_100m_krw * x.team.map(lambda t: 0.8 if t == "수도권1팀" else 0.92)).round(1))
    pd.concat([df, nxt]).to_csv(d / "monthly.csv", index=False)
    msg = render.build(d / "deck.md")
    assert title().startswith("2026-10 매출") and "VARS $mon 2026-09 -> 2026-10" in msg, msg
    assert "SIGN FLIPPED" in msg  # +1.6% -> -10.0%: the 증가 wording must be re-read
    assert (d / "deck.2026-09.pptx").exists() and "S6: " in msg and "(10월 3주)" in msg  # dates stay static
    texts = [s.text_frame.text for sl in Presentation(d / "deck.pptx").slides for s in sl.shapes if s.has_text_frame]
    assert any(re.search(r"\d% 감소", t) for t in texts)  # $mom.abs $mom.dir follows the sign
    assert any("수도권1팀 달성률이 가장 낮" in t for t in texts)  # $low picked the new lowest team
    assert "date: is still 2026-10-05" in msg  # the period moved but the cover date did not
    from pptkit import numvars
    vals = {"rev": "166.3억 원", "g": "-2.5%", "c": "257건"}
    got = numvars.substitute("$rev를 기록, $g.abs 감소, $c가 늘고 $rev으로", vals, set())
    assert got == "166.3억 원을 기록, 2.5% 감소, 257건이 늘고 166.3억 원으로", got
    try:
        numvars.resolve({"vars": {"x": {"data": "monthly.csv", "val": "deals", "growth": {"month": ["prev", "latest"]},
                                        "diff": True}}}, d)
        raise AssertionError("bad diff accepted")
    except SystemExit as e:
        assert "diff takes" in str(e)
    assert numvars.fmt(-6.5, "pct", {"growth": {}, "unit": "억 원"}) == "-6.5%"  # no money unit on a rate
    assert numvars.substitute("$g.dir, $g.rise, $z.dir", {"g": "-2.5%", "z": "+0.0%"}, set()) == "감소, 하락, 보합"
    wf = next(s.chart for s in Presentation(d / "deck.pptx").slides[4].shapes if s.has_chart)
    assert list(wf.plots[0].categories)[-1] == "2026-10 매출"
    from pptkit import numvars as nv
    assert nv.embedded(d / "deck.pptx")["mon"] == "2026-10"  # the figures travel inside the deck too
    (d / ".deck.vars.json").unlink()
    df2 = pd.read_csv(d / "monthly.csv")
    pd.concat([df2, df2[df2.month == "2026-10"].assign(month="2026-11")]).to_csv(d / "monthly.csv", index=False)
    msg2 = render.build(d / "deck.md")
    assert (d / "deck.2026-10.pptx").exists() and "VARS $mon 2026-10 -> 2026-11" in msg2, msg2


def test_regression_round_11_fixes():
    import pandas as pd
    from pptkit import persona, plan
    sk = plan.skeleton("sales/pre-launch")
    assert "# 요청 사항\npattern: closing\nask: \"TODO" in sk  # the closing headline is ask, the # line a label
    assert "ambiguous" in plan.report()
    d = Path(tempfile.mkdtemp())
    pd.DataFrame({"year": [2025, 2026, 2025, 2026], "c": ["KOR", "KOR", "JPN", "JPN"], "v": [1.4, 2.0, 0.1, 0.9]}
                 ).to_csv(d / "API_X_v2_123.csv", index=False)
    (d / "deck.md").write_text("""---
design: corporate
labels: {KOR: 한국, 2026: 2026(잠정)}
---

# 성장률
chart: line-trend
data: API_X*.csv
x: year
y: v
series: c

# 트랙션
pattern: traction
metrics:
  - {value: 86곳, label: 유료 기관}
data: traction.csv
x: month
y: mrr

# 요금
tiers:
  - {name: 베이직, price: 29만 원, unit: /월}
  - {name: 프로, price: 별도 협의, unit: /월}
common: [모바일 기록, 자동 보고서]
""", encoding="utf-8")
    msg = render.build(d / "deck.md")
    assert "needs columns month, mrr" in msg, msg
    prs = Presentation(d / "deck.pptx")
    ch = next(s.chart for s in prs.slides[0].shapes if s.has_chart)
    assert list(ch.plots[0].categories)[-1] == "2026(잠정)" and "한국" in [x.name for x in ch.plots[0].series]
    t1 = [s.text_frame.text for s in prs.slides[1].shapes if s.has_text_frame]
    assert "86곳" in t1 and any("데이터 대기" in t for t in t1)  # metrics stay, only the chart waits
    assert any("모든 요금제 공통: 모바일 기록 · 자동 보고서" in s.text_frame.text
               for s in prs.slides[2].shapes if s.has_text_frame)
    _, summary = persona.resolve_tone({"formality": "casual"})
    assert "formality=casual is not used" in summary


def test_design_system_card_styles_specimen_and_validation():
    from pptx.oxml.ns import qn
    from pptkit import persona, specimen
    d = Path(tempfile.mkdtemp())
    looks = {}
    for name in ("soft", "mono", "launch"):
        msg = specimen.show(name, d / f"{name}.pptx")
        assert msg.startswith("OK 11 slides") and "WARN" not in msg, msg
        assert qa.check(d / f"{name}.pptx") == [], name
        prs = Presentation(d / f"{name}.pptx")
        kpi = prs.slides[4]  # the KPI tiles are cards
        shapes = [s for s in kpi.shapes if s.shape_type == 1]
        looks[name] = (any(s._element.spPr.find(qn("a:effectLst")) is not None for s in shapes),
                       sum(1 for s in shapes if s.line.fill.type == 1))
        tbl = next(s for s in prs.slides[5].shapes if s.has_table)
        assert "2D5ABB26" in tbl._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId")).text
    assert looks["soft"][0] and not looks["mono"][0]  # elevated cards carry a shadow, outline cards do not
    assert looks["mono"][1] >= 4  # four outlined tiles
    assert {"mono", "soft"} <= set(persona.design_paths())
    os.environ["PPTKIT_HOME"] = str(d / "home")
    (d / "home" / "designs").mkdir(parents=True)
    (d / "home" / "designs" / "broken.md").write_text("---\nname: broken\ncolors: {bg: FFFFFF}\n---\n", encoding="utf-8")
    try:
        persona.load_design("broken")
        raise AssertionError("broken design accepted")
    except SystemExit as e:
        assert "colors missing" in str(e) and "accent" in str(e)
    finally:
        del os.environ["PPTKIT_HOME"]


def test_free_table_image_logo_footer_and_nested_bullets():
    import shutil
    from pptx.oxml.ns import qn
    d = Path(tempfile.mkdtemp())
    for f in (ROOT / "examples" / "quarterly-review").iterdir():
        if f.suffix in (".md", ".png", ".csv"):
            shutil.copy(f, d / f.name)
    (d / "screen.png").unlink()  # the image slide must fall back to a placeholder
    msg = render.build(d / "deck.md")
    assert msg.startswith("OK 6 slides, 0 charts, 2 tables") and "image 'screen.png' not found" in msg, msg
    assert qa.check(d / "deck.pptx") == []
    prs = Presentation(d / "deck.pptx")
    tb = next(s for s in prs.slides[1].shapes if s.has_table).table
    assert tb.cell(0, 1).is_merge_origin and tb.cell(0, 1).span_width == 2  # "2025 | <"
    assert tb.cell(0, 0).is_merge_origin and tb.cell(0, 0).span_height == 2  # "구분" over "^"
    last = [tb.cell(len(tb.rows) - 1, j) for j in range(len(tb.columns))]
    assert last[0].text == "영업이익" and last[0].text_frame.paragraphs[0].runs[0].font.bold  # total: last
    assert str(last[-1].text_frame.paragraphs[0].runs[0].font.color.rgb) == "0F8A5F"  # +53.3% in the positive colour
    assert sum(1 for s in prs.slides[1].shapes if s.shape_type == 13) == 1  # the logo
    assert all(any(s.has_text_frame and "대외비" in s.text_frame.text for s in sl.shapes) for sl in prs.slides)
    assert any("출처" in s.text_frame.text for s in prs.slides[1].shapes if s.has_text_frame)  # typed table: deck source
    paras = [p_ for s in prs.slides[3].shapes if s.has_text_frame for p_ in s.text_frame.paragraphs
             if p_.text.startswith("남부 대리점")]
    assert paras and int(paras[0]._p.pPr.get("marL")) > 400000  # a second-level bullet is indented
    assert any("이미지 대기: screen.png" in s.text_frame.text for s in prs.slides[4].shapes if s.has_text_frame)
    _, slides = render.parse("# t\nbullets:\n  - 가:\n      - 나\n  - 다\n  - - 라\n")
    assert slides[0]["bullets"] == ["가", "\t나", "다", "\t라"]


def test_qa_measures_mixed_runs_and_unwrapped_lines():
    from pptx.util import Inches, Pt
    from lxml import etree
    d = Path(tempfile.mkdtemp())
    prs = Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    def box(top, h, parts, wrap=True):
        tb = sl.shapes.add_textbox(Inches(0.5), Inches(top), Inches(2.2), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = wrap
        for k in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, k, 0)
        p = tf.paragraphs[0]
        p.line_spacing = Pt(max(sz for _, sz in parts) * 1.15)
        for text, sz in parts:
            r = p.add_run()
            r.text, r.font.size = text, Pt(sz)
            ea = etree.SubElement(r.font._rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}ea")
            ea.set("typeface", "Pretendard")
    box(0.5, 1.2, [("24", 72), ("시간", 21)])  # one line: big digits + small unit
    box(2.0, 0.3, [("한 줄로 쓴 긴 문장이지만 줄바꿈 없음", 12)], wrap=False)
    box(3.0, 0.4, [("이 문장은 좁은 상자에서 여러 줄로 접혀 넘칩니다 정말로 깁니다", 16)])  # a real overflow
    prs.save(d / "q.pptx")
    issues = qa.check(d / "q.pptx")
    assert len(issues) == 1 and "이 문장은" in issues[0], issues
    tone, summary = persona.resolve_tone({"studio_design": "strategy", "purpose": "proposal"})
    rules = summary.split("RULES: ")[1].split("\n")[0].split("; ")
    assert len(rules) == len(set(rules)) and "\nSTUDIO strategy: HTML" in "\n" + summary



def test_messy_office_sheets_are_tidied():
    """Title lines, unit line, merged and two-row headers, subtotals, footnotes and △ negatives."""
    xl = ROOT / "evals/data/messy/q3_sales_report.xlsx"
    df = data.load(xl)
    assert list(df.columns) == ["권역", "지역", "year", "3분기", "누계"] and len(df) == 20
    assert df.attrs["unit"] == "백만 원" and df.attrs["source"].startswith("영업관리시스템")
    assert not df["지역"].isin(["소계", "합계"]).any() and df["권역"].notna().all()
    items = data.load(f"{xl}#품목별")
    assert items.loc[(items["품목"] == "교육") & (items["year"].astype(str) == "2025"), "value"].item() == -20
    text = data.summary(xl)
    assert "단위 백만 원" in text and "소계·합계 4행 제외" in text and "자료: 영업관리시스템" in text
    assert data.unit_factor("백만 원", "억") == 0.01 and data.unit_factor("천원", "억 원") == 1e-5
    for bad in (("명", "억 원"), ("백만 원", "달러")):
        try:
            data.unit_factor(*bad)
            raise AssertionError(bad)
        except SystemExit:
            pass
    d = Path(tempfile.mkdtemp())
    (d / "m.csv").write_text("2026년 채널별 매출\n(단위: 천원)\n채널,2025년,2026년\n온라인,\"1,200,000\",\"1,450,000\"\n"
                             "직영점,\"(30,000)\",820000\n합계,\"1,170,000\",\"2,270,000\"\n※ 자료: 재무팀\n", encoding="utf-8")
    m = data.load(d / "m.csv")
    assert len(m) == 4 and m["value"].min() == -30000 and m.attrs["source"] == "재무팀"
    kosis = data.load(ROOT / "evals/data/kosis_style_population.csv")  # the plain path is unchanged
    assert "notes" not in kosis.attrs or not kosis.attrs["notes"]



def test_pivot_bindings_emit_and_refresh_from_new_data():
    """Numbers flow from pivot into the HTML without retyping, and a new quarter's file refreshes them."""
    import contextlib, io, shutil
    import openpyxl
    from pptkit import cli, html_bind
    d = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "evals/data/messy/q3_sales_report.xlsx", d / "q3.xlsx")
    wb = openpyxl.load_workbook(d / "q3.xlsx")
    wb["지역별"]["E10"] = 2950  # 부산 2026 Q3 falls: 영남 growth shrinks, 부산 growth turns negative
    wb.save(d / "q4.xlsx")
    def emit(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["pivot", str(d / "q3.xlsx"), *args])
        return out.getvalue().strip().splitlines()[-1]
    old = os.getcwd()
    os.chdir(d)
    try:
        chart = emit("--rows", "권역", "--cols", "year", "--val", "3분기", "--unit", "억 원", "--emit", "chart", "--id", "region")
        table = emit("--rows", "지역", "--cols", "year", "--val", "3분기", "--unit", "억 원", "--where", "권역=영남",
                     "--emit", "table", "--id", "tb")
        busan = emit("--rows", "지역", "--cols", "year", "--val", "3분기", "--pct", "growth", "--where", "권역=영남",
                     "--emit", "cell", "--cell", "부산,2026")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["pivot", str(d / "q3.xlsx"), "--rows", "지역", "--val", "3분기", "--unit", "억 원", "--where", "year=2026",
                      "--emit", "map", "--id", "m"])
        map_script = [l for l in out.getvalue().splitlines() if l.startswith("<script")][0]
    finally:
        os.chdir(old)
    assert chart.startswith("<!--")  # the chart call ends with the div to place; the script is the line before
    assert ">23.6</span>" in busan and "--unit '억 원'" in table and 'id="tb"' in table
    table = table.replace("<th>지역</th>", '<th style="background:#1F3A68;color:#fff">지역</th>')
    deck = d / "deck.html"
    assert '"부산": 37.2' in map_script and '"map": "korea-sido"' in map_script and '"unit": "억 원"' in map_script
    deck.write_text('<section class="slide"><p data-pptx="text">부산은 ' + busan + '% 성장, 37.2억 원으로 1위</p>'
                    + table + map_script + '</section>', encoding="utf-8")
    report = html_bind.refresh(deck, [("q3.xlsx", "q4.xlsx")])
    page = deck.read_text(encoding="utf-8")
    assert ">-2.0</span>" in page and "q4.xlsx" in page and "q3.xlsx" not in page
    assert '"부산": 29.5' in page and "지도: 값 갱신" in report
    assert '<th style="background:#1F3A68;color:#fff">지역</th>' in page and ">29.5</td>" in page
    assert "부호가 바뀌었습니다" in report and "이전 자료 값(37.2)" in report
    assert (d / "deck.html.bak").read_text(encoding="utf-8").count("q3.xlsx") == 3
    assert html_bind.refresh(deck).startswith("바인딩 3개 확인: 바뀐 값이 없습니다")
    assert "q3.xlsx" in (d / "deck.html.bak").read_text(encoding="utf-8")  # the Q3 backup survives
    assert html_bind.pivot_command(["pivot", "a.xlsx#품목별", "--rows", "품목", "--unit", "억 원", "--emit", "cell",
                                    "--cell", "구독,2026"]) == "a.xlsx#품목별 --rows 품목 --unit '억 원'"



def test_gantt_and_org_generators():
    import pandas as pd
    from pptkit import html_diagrams as hd
    plan = pd.DataFrame([["준비", "요구사항", "2027.01.04", "2027-01-29", "기획팀", ""],
                         ["준비", "착수 보고", "2027-02-24", "2027-02-24", "PMO", "Y"],
                         ["구축", "개발", "2027-03", "2027-06", "개발팀", ""]],
                        columns=["구분", "과제", "시작", "종료", "담당", "마일스톤"])
    g = hd.gantt(plan, today="2027-03-20", accent="#164F46")
    assert "month, 2027-01-01..2027-06-30" in g and g.count(">1월<") == 1 and "오늘 3.20" in g
    assert "준비 #164F46" in g and "구축 #1F3A68" in g  # accent first, then the palette without repeating it
    assert hd._date("2027년 3월", end=True).isoformat() == "2027-03-31" and hd._date("27.1.5").isoformat() == "2027-01-05"
    assert "week" in hd.gantt(plan.iloc[:2]) and "quarter" in hd.gantt(plan.assign(종료=["2028-12"] * 3))
    team = pd.DataFrame([["단장", "전무", ""], ["A팀", "", "단장"], ["B팀", "", "단장"], ["설계", "2명", "A팀"], ["세부", "1명", "설계"]],
                        columns=["이름", "직책", "상위"])
    o = hd.org(team)
    assert "1 + 2 teams + 2 members" in o and ">세부<" in o
    for bad, msg in ((team.assign(상위=["", "단장", "단장", "C팀", "설계"]), "C팀"),
                     (team.assign(상위=["", "", "단장", "A팀", "설계"]), "한 명")):
        try:
            hd.org(bad)
            raise AssertionError(msg)
        except ValueError as exc:
            assert msg in str(exc)



def test_diagram_generators():
    from pptkit import html_diagrams as hd
    p = hd.diagram("process", ["조사|현황", "설계|대안", "구축|개발"])
    assert p.count('data-shape="arrow"') == 1 and p.count('data-shape="chevron"') == 2 and ">현황<" in p
    f = hd.diagram("funnel", ["방문|12,000", "가입|3,000", "결제|600"])
    assert "전환 25.0%" in f and "전환 20.0%" in f and "전체 5.0%" in f and f.count('data-shape="funnel"') == 3
    m = hd.diagram("matrix", ["A|80|70", "B|20|30"], quadrants="검토,우선,보류,개선", x_label="쉬움", y_label="효과")
    assert ">우선<" in m and "쉬움 →" in m
    assert hd.diagram("pyramid", ["비전", "전략", "실행"]).count('data-shape="trapezoid"') == 2
    assert hd.diagram("cycle", ["계획", "실행", "점검"]).count(">2<") == 1
    assert hd.diagram("timeline", ["2019|창업", "2026|상장"]).count("border-radius") >= 2
    assert hd._ink("#1F3A68") == "#FFFFFF" and hd._ink("#E8EEF6") == "#1B2430"
    try:
        hd.diagram("venn", ["a"])
        raise AssertionError("venn")
    except ValueError:
        pass



def test_korean_holidays_calendar_and_gantt_shading():
    import pandas as pd
    from datetime import date
    from pptkit import html_diagrams as hd
    hol = hd.kr_holidays()
    assert hol[date(2026, 9, 25)][0] == "추석" and hol[date(2025, 6, 3)][1] == "election"
    assert hol[date(2027, 2, 9)][0] == "설날 대체 휴일" and min(hol).year == 2024 and max(hol).year == 2035
    cal = hd.calendar("2026-09", ["9.14-9.18|교육 주간", "9.22|중간 점검", "9.21-9.30|시범 운영"], today="2026-09-10")
    assert ">추석<" in cal and ">교육 주간<" in cal and cal.count(">시범 운영<") == 2  # split across two week rows
    assert hd._event("9.14-9.18|교육", 2026, 9)[:2] == (date(2026, 9, 14), date(2026, 9, 18))
    assert hd._event("2026-10-05|보고", 2026, 9)[0] == date(2026, 10, 5)
    future = hd.calendar("2030-03", today="2026-12-01")
    assert "대통령 선거일 (예정)" in future
    plan = pd.DataFrame([["설계", "2027-01-04", "2027-02-26"], ["개발", "2027-03", "2027-07"]], columns=["과제", "시작", "종료"])
    g = hd.gantt(plan, start="2027-01", end="2027-03", unit="week", holidays=True)
    assert "#FBE3E0" in g and "설날" in g and "2026.12" not in g  # holiday bands; no label for the sliver of December


def test_version_and_changelog():
    import contextlib
    import io
    import pptkit
    from pptkit import cli
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            cli.main(["--version"])
        except SystemExit:
            pass
    assert out.getvalue().strip() == f"pptkit {pptkit.__version__}"
    root = Path(__file__).resolve().parents[1]
    assert 'dynamic = ["version"]' in (root / "pyproject.toml").read_text(encoding="utf-8")  # one source: pptkit/__init__.py
    log = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## {pptkit.__version__} (" in log and "옮겨 오기" in log


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
