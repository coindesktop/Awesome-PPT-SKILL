"""pptkit: every command prints a short result meant to be read by a model, not a human dashboard."""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd
import yaml


def fmt_s(s, f):
    return "  ".join(f"{k}={'n/a' if pd.isna(v) else format(v, f)}" for k, v in s.items())


def pivot_args(p):
    """Arguments shared by `pptkit pivot` and the bindings `html refresh` re-runs."""
    p.add_argument("file")
    p.add_argument("--rows", required=True)
    p.add_argument("--cols", help="optional: omit for one total per row")
    p.add_argument("--val", help="value column (may be left out when the file has only one number column)")
    p.add_argument("--where", action="append", default=[], help="keep rows: col=v1,v2 (repeatable)")
    p.add_argument("--group", action="append", default=[], help="merge row labels: 수도권=서울,경기 (repeatable)")
    p.add_argument("--percent", action="store_true", help="values are fractions (0.362): print them as %% (36.2); with --per: a rate in %% (actual/target)")
    p.add_argument("--change", action="store_true", help="with --pct row|col: change of the share vs previous period (%%p)")
    p.add_argument("--pct", choices=["row", "col", "growth", "diff"], help="shares within row/col, or %% change vs previous period")
    p.add_argument("--agg", default="sum", help="sum | mean | count | wmean (needs --weight)")
    p.add_argument("--weight", help="weight column for --agg wmean")
    p.add_argument("--minus", help="difference: sum(val) - sum(minus) per cell, e.g. --val actual --minus target")
    p.add_argument("--per", help="ratio: sum(val) / sum(per) per cell, e.g. --val mrr --per customers")
    p.add_argument("--top", type=int)
    p.add_argument("--unit", help="show values in this unit, e.g. 억 원 (the source unit is read from the file's "
                                  "단위 line, or give --from)")
    p.add_argument("--from", dest="from_unit", help="source unit when the file does not say, e.g. 원")
    p.add_argument("--bridge", metavar="START,END",
                   help="waterfall input: change per row between two --cols values, printed as a values: line")
    return p


def run_pivot(a, say=print):
    """The pivot behind `pptkit pivot`: returns (table, values_are_percent, file attrs); prints its notes through
    `say`. (None, ...) for --bridge, which prints a values: line instead of a table."""
    from . import data
    if a.val and "," in a.val and getattr(a, "emit", None) == "chart" and getattr(a, "type", "") in ("scatter", "bubble"):
        # one row per item, a column per measure (x, y[, size]): each measure pivoted the same way, side by side
        import copy
        import pandas as pd
        if a.cols:
            raise SystemExit("scatter·bubble은 --cols 없이 --rows 항목 --val x열,y열[,크기열]로 만듭니다")
        parts, attrs = [], {}
        for v in [v.strip() for v in a.val.split(",") if v.strip()]:
            b = copy.copy(a)
            b.val, b.emit = v, None
            pv, _, attrs = run_pivot(b, say)
            parts.append(pv.iloc[:, :1].set_axis([v], axis=1))
        return pd.concat(parts, axis=1), False, attrs
    df = data.load(a.file)
    if not a.val:
        nums = [c for c in df.columns if data.is_measure(df[c])]
        if len(nums) != 1:
            raise SystemExit(f"--val 열을 고르세요: {', '.join(map(str, nums)) or '숫자 열 없음'}")
        a.val = nums[0]
    if a.unit:  # 백만 원 in the file -> 억 원 on the slide, computed here and not by the model
        src = a.from_unit or df.attrs.get("unit")
        if not src:
            raise SystemExit("파일에 단위 줄이 없습니다. --from 원 처럼 원래 단위를 주세요")
        k = data.unit_factor(src, a.unit)
        for col in (a.val, a.minus):  # the --per denominator (customers, staff) keeps its own unit
            if col and col in df.columns:
                df[col] = df[col] * k
        say(f"단위: {src} -> {a.unit} (x{k:g})")
    bad = [c for c in (a.rows, a.cols, a.val, a.weight) if c and c not in df.columns]
    if bad:
        raise SystemExit(f"unknown column(s) {bad}; one --val per call. columns: {', '.join(map(str, df.columns))}")
    where = {k: [data.coerce(df[k], v) for v in vs.split(",")] for k, _, vs in (w.partition("=") for w in a.where)}
    for g in a.group:
        name, _, members = g.partition("=")
        df[a.rows] = df[a.rows].where(~df[a.rows].astype(str).isin(members.split(",")), name)
    if a.bridge:
        if not a.cols or a.pct or a.per:
            raise SystemExit("--bridge needs --cols (the period column) and no --pct/--per")
        pv = data.pivot(df, a.rows, a.cols, a.val, a.agg, None, where=where, weight=a.weight)
        try:
            ends = [data.period(df[a.cols], e) if data.PERIOD.fullmatch(e.strip()) else e for e in a.bridge.split(",")]
            items, chg = data.bridge(pv, *ends, top=a.top or 6)
        except KeyError as e:
            raise SystemExit(e.args[0])
        except TypeError:
            raise SystemExit("--bridge takes START,END")
        n = lambda v, d=1: f"{round(v, d):g}"
        say("values: {" + ", ".join(f'{k}: {chr(34) + "=" + chr(34) if v == "=" else n(v)}' for k, v in items) + "}")
        start = items[0][1]
        say(f"change {n(chg)} ({n(chg / start * 100) if start else 'n/a'}%)")
        cum = 0.0
        for k, v in items[1:-1]:
            cum += v
            say(f"  {k}: {n(v)} = {n(v / chg * 100, 0) if chg else 'n/a'}% of change"
                  + (f" (cumulative {n(cum / chg * 100, 0)}%)" if chg and k != items[-2][0] else ""))
        return None, False, df.attrs
    if a.minus:  # shortfall / surplus against a plan column, same unit
        num = data.pivot(df, a.rows, a.cols, a.val, "sum", a.top, where=where)
        sub = data.pivot(df, a.rows, a.cols, a.minus, "sum", a.top, where=where)
        num.columns = sub.columns = [f"{a.val}-{a.minus}"] if not a.cols else num.columns
        pv = data.smart_round(num - sub)
        say(pv.to_string(max_rows=15, na_rep="-"))
        return pv, False, df.attrs
    if a.per:  # revenue per customer and similar ratios, computed per cell (not an average of ratios)
        num = data.pivot(df, a.rows, a.cols, a.val, "sum", a.top, where=where)
        den = data.pivot(df, a.rows, a.cols, a.per, "sum", a.top, where=where)
        num.columns = den.columns = [f"{a.val}/{a.per}"] if not a.cols else num.columns
        pv = num / den
        if a.pct:
            body = pv.drop(index="합계", errors="ignore").drop(columns="합계", errors="ignore")
            pv = data.apply_pct(body, a.pct, data.is_time(body.index), data.is_time(body.columns))
    else:
        pv = data.pivot(df, a.rows, a.cols, a.val, a.agg, a.top, where=where, weight=a.weight, pct=a.pct)
    if a.percent:
        pv = pv * 100
    if a.change and a.pct in ("row", "col"):
        body = pv.drop(index="합계", errors="ignore")
        pv = data.apply_pct(body, "diff", data.is_time(body.index), data.is_time(body.columns))
        say("%p change of the share vs previous row")
    elif a.pct:
        along = "column" if a.cols and data.is_time(list(pv.columns)) and not data.is_time(list(pv.index)) else "row"
        say({"growth": f"% change vs previous {along}", "diff": f"change vs previous {along} (same unit)"}.get(
            a.pct, f"% {a.pct} shares"))
    say(data.smart_round(pv, a.pct in ("growth", "row", "col") or a.percent).to_string(max_rows=15, na_rep="-"))
    if a.pct in ("growth", "diff") and not a.per:  # the summary of the underlying values helps the title
        base = data.pivot(df, a.rows, a.cols, a.val, a.agg, a.top, where=where, weight=a.weight)
        gs = data.growth_summary(base.drop(index="합계", errors="ignore").drop(columns="합계", errors="ignore"))
        if gs is not None and a.agg == "sum":
            say(f"first→last x {fmt_s(gs[2], '.2f')}\n{gs[0]} % {fmt_s(gs[1], '.1f')}")
    rows_t = data.is_time([i for i in pv.index if i != "합계"])  # keep the total row when years run across
    g = data.growth_summary((pv.drop(index="합계", errors="ignore") if rows_t else pv).drop(columns="합계", errors="ignore")) \
        if a.agg == "sum" and not a.pct else None
    if g is not None:
        label, rate, mult = g
        say(f"first→last x {fmt_s(mult, '.2f')}")
        say(f"{label} % {fmt_s(rate, '.1f')}")
    return pv, bool(a.pct in ("growth", "row", "col") or a.percent), df.attrs


def build_parser():
    """The whole command line (the skill's documents are checked against it in tests/test_skill_docs.py)."""
    ap = argparse.ArgumentParser(prog="pptkit")
    from . import __version__
    ap.add_argument("--version", action="version", version=f"pptkit {__version__}")  # what CHANGELOG.md calls it
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("profile", help="who the user is (~/.pptkit/profile.yaml)")
    p.add_argument("action", choices=["show", "set", "reset"], nargs="?", default="show")
    p.add_argument("pairs", nargs="*", help="key=value (lists comma-separated)")

    p = sub.add_parser("tone", help="profile x brief -> tone.yaml")
    p.add_argument("--brief", default="brief.yaml")
    p.add_argument("-o", "--out")

    p = sub.add_parser("plan", help="purpose -> storyline options -> deck.md skeleton + questions for the user")
    p.add_argument("what", nargs="?", help="nothing | a purpose (pitch) | a storyline id (pitch/vc-seed)")
    p.add_argument("-o", "--out", help="write the deck.md skeleton for a storyline id")

    p = sub.add_parser("icons", help="find Lucide line icons (Korean or English): `pptkit icons 매출`")
    p.add_argument("query", nargs="*", help="words, e.g. 매출 / chart up / 보안")
    p.add_argument("-n", type=int, default=24, help="how many names to print")
    p.add_argument("--weight", choices=["fill", "duotone"], help="search the solid set (Phosphor) instead")

    p = sub.add_parser("data", help="summarize csv/xlsx files (several at once)")
    p.add_argument("files", nargs="+")

    p = sub.add_parser("survey", help="설문 내보내기(Typeform·구글 폼 등) 문항별 집계: 복수 선택 묶기·하나 선택·척도·서술형, 개인 정보 열 제외, 공동 순위, 기간, --emit bars|chart")
    p.add_argument("file", help="responses.csv / .xlsx")
    p.add_argument("--names", help='question labels in order, e.g. "알게 된 경로,어려움,얻고 싶은 경험"')
    p.add_argument("--since", help="YYYY-MM-DD: answers submitted from this day (Korean time for a UTC column)")
    p.add_argument("--until", help="YYYY-MM-DD: answers submitted up to this day")
    p.add_argument("--quotes", action="store_true", help="show up to five short free-text answers (e-mail and phone masked)")
    p.add_argument("--top", type=int, default=8, help="options shown per question (with --emit: rows on the slide, default 4)")
    p.add_argument("--q", type=int, help="question number for --emit")
    p.add_argument("--emit", choices=["bars", "chart"], help="bars: editable rows with a bar and a share; chart: a native bar chart")
    p.add_argument("--highlight", type=int, default=1, help="how many leading rows take the accent")
    p.add_argument("--count", action="store_true", help="show the number of people beside the share")
    p.add_argument("--labels", help='shorter names for the shown rows, in rank order: "인턴·프로젝트 기회 얻기,경험 쌓기"')
    for k, v in (("--left", 64), ("--y", 196), ("--width", 760), ("--row", 80)):
        p.add_argument(k, type=int, default=v)
    p.add_argument("--deck")
    p.add_argument("--color")
    p = sub.add_parser("kpi", help="핵심지표 후보: 열 역할(기간·범주·측정값), 최근 값·증감·비중·집중도·구성 변화·비율, 후보마다 pivot 명령, 확인할 질문")
    p.add_argument("file", help="csv/xlsx (file.xlsx#시트)")
    p.add_argument("--val", help="the measure to centre on (default: the money-like or largest one)")
    p.add_argument("--time", help="the period column (default: the first time-like column)")
    p.add_argument("--top", type=int, default=8, help="how many candidates")

    p = sub.add_parser("intake", help="기존 자료(pptx·docx·hwpx·pdf·xlsx·csv·사진·md·웹 주소·ChatGPT 공유 링크)를 덱 재료로: 개요·그림·표·차트 데이터를 꺼내고 그림 쓰임·수치 문장·구성안 초안")
    p.add_argument("files", nargs="+", help="files, or public https:// pages (a ChatGPT share link keeps who said what)")
    p.add_argument("-o", "--out", default="materials", help="where to unpack (default: materials)")

    p = sub.add_parser("structure", help="자료 해석·구조화: 문장 역할·수치 사실표·숫자 불일치·일정·할 일·주제·스토리라인과 장 구성 초안")
    p.add_argument("files", nargs="+", help="docx, hwpx, pdf, pptx, md, txt, or a public https:// page / ChatGPT share link")
    p.add_argument("-o", "--out", default="materials", help="where facts.csv, timeline.csv, actions.csv, structure.md go")

    p = sub.add_parser("repo", help="포트폴리오용 사실: 저장소 폴더(여러 개)의 기간·커밋·기술·규모·배포 주소·결과 후보(file:line)")
    p.add_argument("folders", nargs="+", help="git 복제본 폴더")
    p.add_argument("--author", help="내 커밋만 세기: 이름이나 이메일 일부")

    p = pivot_args(sub.add_parser("pivot", help="pivot a csv/xlsx"))
    p.add_argument("--emit", choices=["chart", "table", "cell", "map"],
                   help="print a ready HTML snippet bound to this pivot (html refresh re-runs it)")
    p.add_argument("--cell", help='with --emit cell: "row,column" of the number to bind, e.g. 영남,2026')
    p.add_argument("--type", default="column", help="chart type for --emit chart (column, line, bar, ...)")
    p.add_argument("--id", help="id for the emitted element")
    p.add_argument("-o", "--out", help="also save the pivot as csv (nothing is written without it)")

    p = sub.add_parser("design", help="list designs, or `design show <name>`: a specimen deck (tokens + components)")
    p.add_argument("action", nargs="?", choices=["show"])
    p.add_argument("name", nargs="?")
    p.add_argument("-o", "--out", help="specimen file (default: <name>.specimen.pptx)")

    p = sub.add_parser("style", help="learn a personal design from a deck the user already made")
    p.add_argument("action", choices=["extract"])
    p.add_argument("pptx")
    p.add_argument("--name", help="design name (default: file name)")

    p = sub.add_parser("build", help="deck.md -> pptx")
    p.add_argument("deck")
    p.add_argument("-o", "--out")
    p.add_argument("--sample", action="store_true", help="cover + one slide, for tone approval")
    p.add_argument("--design", help="override the design for this build (compare looks quickly)")

    p = sub.add_parser("html", help="HTML 시안 → 브라우저 검수 → 편집 가능한 PPT")
    hs = p.add_subparsers(dest="html_action", required=True)
    hs.add_parser("setup", help="Chromium 설치 ([html] 추가 의존성 필요)")
    hs.add_parser("designs", help="Studio 디자인 시스템의 세 방향")
    hp = hs.add_parser("init", help="HTML 디자인 시작 파일 복사")
    hp.add_argument("out")
    hp.add_argument("--design",choices=["editorial","product","strategy","report","lecture","pitch","portfolio"],default="editorial")
    hp.add_argument("--no-brand",action="store_true",help="do not apply the brand saved with pptkit html theme --save")
    for action in ("preview", "build", "render"):
        hp = hs.add_parser(action)
        hp.add_argument("input")
        hp.add_argument("-o", "--out")
        if action == "render":
            hp.add_argument("--fonts", help="font folder for this render (default: *.assets/fonts next to the deck)")
            hp.add_argument("--pdf", nargs="?", const=True, metavar="PATH",
                            help="also save the deck as PDF (default: next to the .pptx)")
        else:
            hp.add_argument("--template", help="company .pptx: draw the slides on its layouts (see html template)")
        if action == "build":
            hp.add_argument("--force", action="store_true",
                            help="overwrite even if the existing .pptx was edited in PowerPoint (see html changes)")
            hp.add_argument("--no-motion", action="store_true",
                            help="build without animations and slide transitions (the HTML keeps them; html still removes them)")
    hp = hs.add_parser("device", help="기기 틀 HTML 조각: phone(높이) · laptop(폭) · browser(폭) + 스크린숏")
    hp.add_argument("kind", choices=["phone", "laptop", "browser"])
    hp.add_argument("--left", type=float, default=0)
    hp.add_argument("--top", type=float, default=0)
    hp.add_argument("--size", type=float, required=True, help="phone: height px · laptop/browser: width px")
    hp.add_argument("--height", type=float, help="browser window height px (default width x 0.62)")
    hp.add_argument("--screen", help="screenshot path as the HTML will reference it")
    hp.add_argument("--alt", help="what the screen shows (alt text)")
    hp.add_argument("--url", help="browser address bar text")
    hp = hs.add_parser("flag", help="국기: 덱 폴더에 복사하고 img 조각 출력 (flag-icons 271개)")
    hp.add_argument("names", nargs="+", help="미국 중국 베트남 / US / EU ...")
    hp.add_argument("--deck", required=True, help="the deck .html (flags are copied next to it)")
    hp.add_argument("--left", type=float, default=0)
    hp.add_argument("--top", type=float, default=0)
    hp.add_argument("--size", type=float, default=48, help="height px (4:3 width follows)")
    hp.add_argument("--gap", type=float, default=12)
    hp.add_argument("--round", action="store_true", help="round 1:1 flags")
    hp.add_argument("--across", action="store_true", help="place side by side instead of one under another")
    hp = hs.add_parser("gantt", help="추진 일정: CSV(과제·시작·종료[·담당·구분·마일스톤]) -> 편집형 간트 조각")
    hp.add_argument("input")
    for k, v in (("--left", 64), ("--top", 150), ("--width", 1152)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--height", type=float, help="space for the chart (default 520)")
    hp.add_argument("--unit", choices=["week", "month", "quarter"], help="time columns (default: by span)")
    hp.add_argument("--start", help="first month shown, e.g. 2027-01")
    hp.add_argument("--end", help="last month shown")
    hp.add_argument("--today", help="draw a today line at this date")
    hp.add_argument("--accent", help="colour of the first group / all bars")
    hp.add_argument("--holidays", action="store_true", help="shade Korean public holidays (and weekends in weekly view)")
    hp = hs.add_parser("infographic", help="작은 인포그래픽: pictogram 7/10 · harvey 0 25 50 · rating 4.5 · progress 72")
    hp.add_argument("kind", choices=["pictogram", "harvey", "rating", "progress"])
    hp.add_argument("values", nargs="+", help="pictogram 7/10|72%% · harvey 0 25 50 75 100 · rating 4.5 · progress 72")
    hp.add_argument("--left", type=float, default=64)
    hp.add_argument("--top", type=float, default=180)
    hp.add_argument("--size", type=float, help="icon / ball / star size px")
    hp.add_argument("--width", type=float, default=420, help="progress: total width")
    hp.add_argument("--cols", type=int, default=10, help="pictogram: icons per row")
    hp.add_argument("--icon", default="person-standing", help="pictogram icon (pptkit icons 사람)")
    hp.add_argument("--of", type=float, default=5, help="rating: number of stars / progress: goal (default 100)")
    hp.add_argument("--label", help="pictogram or progress caption")
    hp.add_argument("--accent", help="colour (default: navy; rating: amber)")
    hp = hs.add_parser("calendar", help="월간 일정표: 공휴일(2024-2035)·일정 막대가 든 달력 조각")
    hp.add_argument("month", help="2027-03")
    hp.add_argument("events", nargs="*", help='"3.15|착수 보고" "3.22-3.26|교육 주간"')
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 480)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp.add_argument("--today", help="highlight this date (default: today)")
    hp = hs.add_parser("org", help="조직도·추진 체계: CSV(이름[·직책]·상위) -> 편집형 조직도 조각")
    hp.add_argument("input")
    for k, v in (("--left", 64), ("--top", 150), ("--width", 1152)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--height", type=float, help="warn when the chart is taller than this")
    hp.add_argument("--accent", help="colour of the top box; default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp = hs.add_parser("selftest", help="모든 부품을 담은 점검용 덱을 만들고 이 PC에서 렌더(Windows: PowerPoint)")
    hp.add_argument("-o", "--out", default="pptkit-selftest", help="output folder")
    hp.add_argument("--no-render", action="store_true")
    hp = hs.add_parser("comments", help="PowerPoint 메모 읽기: 검토자가 .pptx에 단 메모(일반·Microsoft 365 스레드 메모, 답글·해결됨)를 장별 확인 목록으로, --strip이면 메모 뺀 사본")
    hp.add_argument("input", help="the reviewed deck .pptx")
    hp.add_argument("-o", "--out", help="write the list as Markdown here / with --strip: the copy's path")
    hp.add_argument("--strip", action="store_true", help="write a copy without any comment (the original stays)")
    hp.add_argument("--all", action="store_true", help="also list comments marked resolved")
    hp = hs.add_parser("pack", help="전달 묶음: PPT(HTML이 새것이면 다시 빌드)·PDF·발표대본·글꼴·영상·읽어보기를 한 폴더와 zip으로, 글꼴·용량·링크·애니메이션·노트·시간 점검")
    hp.add_argument("input", help="deck.html or deck.pptx")
    hp.add_argument("-o", "--out", help="folder (default: <deck>_전달)")
    hp.add_argument("--minutes", type=float, help="the time you have, to check the script against")
    hp.add_argument("--no-zip", action="store_true")
    hp.add_argument("--no-pdf", action="store_true", help="skip the PDF (no PowerPoint or LibreOffice here)")
    hp = hs.add_parser("diff", help="판 비교: 두 판(.html·.pptx)의 장을 맞춰 새 장·뺀 장·옮긴 장과 장별로 바뀐 글·노트·그림을 수정 내역으로")
    hp.add_argument("input", help="the earlier version (.html or .pptx)")
    hp.add_argument("new", help="the later version")
    hp.add_argument("-o", "--out", help="write the change list as Markdown here (e.g. 수정내역.md)")
    hp.add_argument("--images", action="store_true", help="also diff-sheet.png: each changed slide before and after")
    hp = hs.add_parser("plain", help="쉬운 말 점검: 청중 수준(--level 0 일반인·학생, 1 직장인, 2 실무자)보다 어려운 말을 장표·노트에서 찾고 바꿀 말 표(.plain.tsv), --apply로 바꾸기")
    hp.add_argument("input", help="deck.html (or .pptx to check only)")
    hp.add_argument("--level", type=int, choices=[0, 1, 2], default=0)
    hp.add_argument("--apply", metavar="TSV", help="put the plain words from this table into the slides and notes")
    hp.add_argument("-o", "--out", help="the table to write (check) or the deck to write (--apply; default: in place, .bak kept)")
    hp = hs.add_parser("still", help="모션 빼기: 등장·강조·경로·타이머·장 전환과 노트의 [클릭] 표시를 HTML에서 지움 (빌드만 하려면 build --no-motion)")
    hp.add_argument("input")
    hp.add_argument("-o", "--out", help="write here instead of rewriting the deck (default: in place, .bak kept)")
    hp = hs.add_parser("outline", help="덱 한눈에(읽지 않고): 장별 제목·부품 수·자료 바인딩·모션·노트·크기와 줄 번호, --slide 3이면 그 장만(SVG 경로·data: 그림 생략), --text 글만, --find 문구 위치")
    hp.add_argument("input", help="deck.html")
    hp.add_argument("--slide", help="the slides to print, e.g. 3 or 2,5-6")
    hp.add_argument("--text", action="store_true", help="every slide's words and notes, no markup")
    hp.add_argument("--find", help="where a phrase is (slides and notes)")
    hp = hs.add_parser("slides", help="장 순서 바꾸기: --order 1,3,2,4- · --drop 5 · --dup 3 · --move 5:2, 쪽 번호 다시 매김, 복제한 장의 id 새로, 쪽을 가리키는 말·끊긴 링크 알림")
    hp.add_argument("input", help="deck.html")
    hp.add_argument("--order", help="every slide in the new order; ranges allowed (4- is 4 to the end)")
    hp.add_argument("--drop", help="slides to leave out, e.g. 5 or 5,7-8")
    hp.add_argument("--dup", help="slides to copy (the copy follows the slide)")
    hp.add_argument("--move", help="FROM:TO, e.g. 5:2 puts slide 5 second")
    hp.add_argument("-o", "--out", help="write here instead of rewriting the deck (default: in place, .bak kept)")
    hp = hs.add_parser("learn", help="손으로 고친 습관 배우기: 빌드 뒤 PowerPoint에서 되풀이한 수정(본문 키움·제목 줄임·문장 줄임·장식 지움·색 바꿈·굵게)을 찾고 --save면 프로필에 저장해 다음 덱의 init·preview가 알림")
    hp.add_argument("input", nargs="?", help="the deck .pptx the user edited (built by pptkit html build)")
    hp.add_argument("--save", action="store_true", help="keep the habits in the profile")
    hp.add_argument("--forget", action="store_true", help="drop every saved habit")
    hp = hs.add_parser("spark", help="스파크라인: 작은 추세선·면·막대·승패를 편집형 자유형으로 (표 칸·큰 숫자 옆·카드)")
    hp.add_argument("values", help="12,15,14,19,23")
    hp.add_argument("--kind", choices=["line", "area", "bar", "winloss"], default="line")
    hp.add_argument("--dot", choices=["last", "max", "min", "ends", "none"], default="last")
    hp.add_argument("--band", help="normal range low,high (a pale band)")
    for k, v in (("--left", 0), ("--top", 0), ("--width", 160), ("--height", 40)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--color")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp = hs.add_parser("stat", help="지표 카드 줄: 라벨·값·증감(좋고 나쁨 색)·스파크라인, \"라벨|값|증감|1,2,3\" 또는 --data 자료에서 계산")
    hp.add_argument("items", nargs="*", help='"월 매출|871.6억|+0.7%|692,736,779,871.6"')
    hp.add_argument("--data", help="data.csv / .xlsx: each measure's latest value, change and trend")
    hp.add_argument("--val")
    hp.add_argument("--time")
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 176)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--color")
    hp.add_argument("--deck")
    hp.add_argument("--down-good", action="store_true", help="a fall is good (costs, churn); detected from the label otherwise")
    hp = hs.add_parser("story", help="자료 → 장표: pptkit kpi의 핵심지표를 주장 제목·바인딩된 차트·강조·큰 숫자·노트가 있는 장표로 (새 덱이면 요약 장부터)")
    hp.add_argument("source", help="data.csv / data.xlsx[#sheet]")
    hp.add_argument("--deck", help="append to this deck (its design and accent); default: a new deck")
    hp.add_argument("-o", "--out", help="new deck path (default: <data>-story.html)")
    hp.add_argument("--pick", help="kpi candidate numbers, e.g. 1,3,5 (default: up to --count, one per kind first)")
    hp.add_argument("--count", type=int, default=4)
    hp.add_argument("--val", help="the main measure (as pptkit kpi --val)")
    hp.add_argument("--time", help="the period column (as pptkit kpi --time)")
    hp.add_argument("--design", choices=["editorial","product","strategy","report","lecture","pitch"], default="strategy",
                    help="design of a new deck")
    hp = hs.add_parser("theme", help="기존 디자인 시스템 가져오기: 회사 .pptx 테마·웹 주소·CSS·디자인 토큰 .json·로고 이미지 -> 강조·본문·배경·보조·선 색과 서체를 정해 <덱>.assets/brand.css로")
    hp.add_argument("source", nargs="?", help="corp.pptx/.potx, https://brand.example.com, page.html, brand.css, tokens.json")
    hp.add_argument("--deck", help="the deck .html to restyle (default: the one deck in this folder)")
    hp.add_argument("--colors", help='colours given directly: "#0055A4,#FF6B00" (accent first)')
    hp.add_argument("--font", help="the company typeface, e.g. 'Noto Sans KR'")
    hp.add_argument("--dry-run", action="store_true", help="show the mapping and the CSS without writing")
    hp.add_argument("--save", action="store_true", help="remember this brand: every new deck (html init, story) starts in it")
    hp.add_argument("--forget", action="store_true", help="drop the saved brand")
    hp = hs.add_parser("fonts", help="글꼴: 동봉 글꼴과 이 PC의 설치 여부, --install로 사용자 글꼴 폴더에 설치")
    hp.add_argument("input", nargs="?", help="deck.pptx: are its fonts on this PC? / deck.html: its bundled fonts")
    hp.add_argument("--install", action="store_true", help="copy the bundled OFL fonts into this user's font folder")
    hp.add_argument("--list", action="store_true", help="Korean OFL fonts that can be added (고운바탕, 나눔명조, 주아 ...)")
    hp.add_argument("--add", nargs="+", metavar="NAME", help="download these fonts next to --deck and write fonts.css")
    hp.add_argument("--deck", help="the deck .html for --add / --install")
    hp = hs.add_parser("icon", help="아이콘 조각: 선(Lucide) 또는 --weight fill·duotone(Phosphor) -> SVG를 담은 <i data-pptx=icon>")
    hp.add_argument("names", nargs="+", help="chart-bar users 매출 (Korean words pick the best match)")
    for k, v in (("--left", 64), ("--top", 180), ("--size", 48), ("--gap", 24)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--weight", choices=["line", "fill", "duotone"], default="line")
    hp.add_argument("--color", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp.add_argument("--down", action="store_true", help="stack vertically (default: side by side)")
    from .html_frameworks import KINDS as FRAMEWORKS
    hp = hs.add_parser("framework", help="기획 프레임워크 " + str(len(FRAMEWORKS)) + "종: swot·bmc·okr·risk·decision·bsc·roadmap… -> 편집형 조각")
    hp.add_argument("kind", choices=FRAMEWORKS)
    hp.add_argument("--notes", action="store_true", help="bmc/lean: one sticky note per line (workshop look)")
    hp.add_argument("--plain", action="store_true", help="swot: no helpful/harmful, internal/external axes")
    hp.add_argument("--4c", dest="fourc", action="store_true", help="4p: name the customer's view (4C) on each card")
    hp.add_argument("--takeaway", help="the one-line conclusion under the frame (시사점)")
    hp.add_argument("--source", help="where the facts come from (자료: …)")
    hp.add_argument("--reveal", action="store_true", help="slide show: blocks, levels or ranks appear click by click")
    hp.add_argument("items", nargs="+", help='"브랜드 인지도; 전국 매장망" (block contents, ; between lines; "제목|내용" renames)')
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 480)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp = hs.add_parser("frameworks", help="어떤 프레임워크를 쓸지: 목적 단어로 추천하고 바로 실행되는 예시를 보여 줌")
    hp.add_argument("words", nargs="*", help="목적이나 종류(우선순위, 시장 규모, 경쟁, swot …). 없으면 전체 목록")
    from .html_panels import PATTERNS as PANELS
    hp = hs.add_parser("panels", help="한 장에 의도가 둘 이상일 때의 구도(" + "·".join(PANELS) + "): 패널 좌표·머리말·관계어 -> 편집형 조각")
    hp.add_argument("pattern", nargs="?", choices=list(PANELS), help="없으면 구도 목록")
    hp.add_argument("--heads", nargs="*", default=[], help='panel headers in order ("원인: 첫 주문 전 이탈 48%%"); lead: the claim')
    hp.add_argument("--kpi", nargs="*", default=[], help='kpi-top: "지표|값|변화" tiles, 2-4')
    hp.add_argument("--relation", nargs="*", default=[], help="flow3/split: the words between panels (그래서, 왜냐하면, vs, 대신)")
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 480)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp = hs.add_parser("facts", help='패널을 읽어 주는 큰 숫자 묶음: "48%%|첫 주문 전 이탈" -> 편집형 조각')
    hp.add_argument("items", nargs="+", help='"값|설명"')
    for k, v in (("--left", 64), ("--top", 170), ("--width", 360), ("--height", 480)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    from .html_portfolio import KINDS as PORTFOLIO
    hp = hs.add_parser("portfolio", help="포트폴리오 부품(" + "·".join(PORTFOLIO) + "): 인적사항·경력·숙련도·사례·목록 -> 편집형 조각")
    hp.add_argument("kind", nargs="?", choices=PORTFOLIO, help="없으면 종류와 예시")
    hp.add_argument("items", nargs="*", help='"기간|조직|역할|성과" (종류별 형식은 kind 없이 실행), or one .txt/.md file: a line per item')
    hp.add_argument("--frame", choices=["none", "phone", "browser"], default="none", help="compare: screenshots in a device frame")
    hp.add_argument("--background", choices=["light", "dark"], help="the slide it goes on (default: the deck's; dark for product or an inverse slide)")
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 480)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp = hs.add_parser("motion", help="움직임 미리보기: 애니메이션이 있는 장마다 GIF와 클릭별 장면(storyboard.png), 모션 점검")
    hp.add_argument("input", help="deck .html")
    hp.add_argument("-o", "--out", help="default: <deck>.motion next to the deck")
    hp.add_argument("--fps", type=int, default=10)
    hp.add_argument("--slides", help="only these slides, e.g. 3,5")
    hp = hs.add_parser("script", help="발표 대본: 장별 노트를 발표대본.md로, 말하는 시간(분당 300음절·노트 앞 (약 1분) 우선)과 목표 시간 비교")
    hp.add_argument("input", help="deck .html or .pptx")
    hp.add_argument("-o", "--out", help="default: 발표대본.md next to the deck")
    hp.add_argument("--minutes", type=float, help="the slot you were given, e.g. 25")
    hp.add_argument("--rate", type=int, default=300, help="speaking pace in Korean syllables a minute (default 300)")
    hp = hs.add_parser("gallery", help="사진 2~6장 배치(장 수·방향에 맞춘 구도, 칸 모양으로 자른 사본, 캡션) -> 편집형 조각")
    hp.add_argument("images", nargs="+", help="photo paths as the deck will reference them (run in the deck folder)")
    hp.add_argument("--captions", nargs="*", default=[], help="one per photo, in order")
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 480), ("--gap", 12)):
        hp.add_argument(k, type=float, default=v)
    hp = hs.add_parser("shot", help="운영 중인 화면 캡처(휴대폰 390x844·2배, 데스크톱 1440x900): 기기 틀·포트폴리오 카드용")
    hp.add_argument("url")
    hp.add_argument("--device", choices=["phone", "desktop", "both"], default="both")
    hp.add_argument("-o", "--out", default="shots", help="folder for the PNGs (default: shots)")
    hp.add_argument("--name", help="file name stem (default: from the address)")
    hp.add_argument("--dismiss", nargs="*", default=[], help='banner button to press first, e.g. "닫기" (decline buttons are tried anyway)')
    hp.add_argument("--full", action="store_true", help="the whole page, not just the first screen")
    hp = hs.add_parser("migrate", help="이미 만든 덱의 <deck>.assets 런타임 사본을 이 CLI 버전으로: 바뀌는 파일, 예전 파일 백업")
    hp.add_argument("input", help="the deck .html made by pptkit html init")
    hp.add_argument("--dry-run", action="store_true", help="list what would change without writing")
    hp.add_argument("--tokens", action="store_true", help="also replace tokens.css/tokens.json (the deck's colours and sizes)")
    hp = hs.add_parser("photo", help="사진(Openverse, CC0·퍼블릭 도메인): 후보 이미지 → --deck --pick으로 덱에 넣기")
    hp.add_argument("words", help="회의 / 서울 야경 / \"office meeting\"")
    hp.add_argument("--deck", help="the deck .html: save the picked photo next to it")
    hp.add_argument("--pick", type=int, help="number on the candidate sheet")
    hp.add_argument("-n", type=int, default=12, help="how many candidates")
    hp.add_argument("--shape", choices=["wide", "tall", "square"], help="aspect of the photos")
    hp.add_argument("--by", action="store_true", help="also CC BY photos (a credit line is added to the slide)")
    for k, v in (("--left", 0), ("--top", 0), ("--width", 640), ("--height", 360)):
        hp.add_argument(k, type=float, default=v)
    hp = hs.add_parser("mark", help="손그림 강조 표시: circle·underline·box·arrow·check·cross·highlight -> PPT 자유형 선")
    hp.add_argument("kind", choices=["circle", "underline", "box", "arrow", "check", "cross", "highlight"])
    for k, v in (("--left", 64), ("--top", 180), ("--width", 160), ("--height", 60)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--color", help="stroke colour (default #E64D2D; highlight #FFD43B at 45%%)")
    hp.add_argument("--stroke", type=float, default=3.0)
    hp.add_argument("--to", default="right", choices=["right", "left", "up", "down", "up-right", "down-right", "up-left", "down-left"],
                    help="arrow direction inside the box")
    hp.add_argument("--double", action="store_true", help="underline twice")
    hp.add_argument("--seed", type=int, help="another hand (same box, different strokes)")
    hp = hs.add_parser("qr", help="QR 코드: 주소·글 -> PPT에서 색을 바꿀 수 있는 벡터 도형 하나(흰 여백 판 포함)")
    hp.add_argument("text", help="https://... 설문·신청·자료 주소")
    for k, v in (("--left", 64), ("--top", 180), ("--size", 140)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--color", default="#1B2430", help="dark colour of the modules (keep it dark)")
    hp.add_argument("--label", help="caption under the code, e.g. 설문 참여")
    hp.add_argument("--error", default="m", choices=["l", "m", "q", "h"], help="error correction (h for print or a logo nearby)")
    hp.add_argument("--no-plate", action="store_true", help="no white quiet-zone plate (only on a white slide)")
    hp = hs.add_parser("flow", help="업무 흐름도: CSV(단계[·담당·다음·종류]) 또는 \"단계|담당|다음|종류\" -> 담당별 레인, 도형에 붙은 화살표")
    hp.add_argument("items", nargs="+", help='flow.csv / "신청서 작성|신청자" "검토?|팀장|승인:결재, 반려:보완|판단"')
    for k, v in (("--left", 64), ("--top", 170), ("--width", 1152), ("--height", 470)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp = hs.add_parser("diagram", help="실무 도식: process·funnel·timeline·pyramid·matrix·cycle (항목 \"라벨|설명\")")
    hp.add_argument("kind", choices=["process", "funnel", "timeline", "pyramid", "matrix", "cycle"])
    hp.add_argument("items", nargs="+", help='"조사|현황 분석" / funnel "방문|12000" / timeline "2019|창업" / matrix "A|80|70"')
    for k, v in (("--left", 64), ("--top", 180), ("--width", 1152), ("--height", 440)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes (default: the one deck in this folder)")
    hp.add_argument("--x-label", default="")
    hp.add_argument("--y-label", default="")
    hp.add_argument("--quadrants", default="", help='matrix: "좌상,우상,좌하,우하"')
    hp = hs.add_parser("emoji", help="컬러 이모지(Fluent Emoji Flat 1,586개): 후보 보기, --deck이면 PNG로 덱에 넣기")
    hp.add_argument("words", nargs="+", help="축하 돈 로켓 / 🎉 / party-popper")
    hp.add_argument("--deck", help="the deck .html: render the best match of each word next to it")
    hp.add_argument("--left", type=float, default=0)
    hp.add_argument("--top", type=float, default=0)
    hp.add_argument("--size", type=float, default=64)
    hp.add_argument("--gap", type=float, default=16)
    hp.add_argument("--across", action="store_true")
    hp.add_argument("--style", choices=["flat", "3d"], default="flat",
                    help="flat (bundled vector, default) or 3d (Fluent Emoji 3D, downloaded once per emoji)")
    hp = hs.add_parser("brand", help="브랜드 로고(Simple Icons 3,476개): PPT에서 편집되는 벡터 도형 조각")
    hp.add_argument("names", nargs="+", help="카카오톡 노션 python google-cloud ...")
    hp.add_argument("--find", action="store_true", help="list candidates instead of printing snippets")
    hp.add_argument("--left", type=float, default=0)
    hp.add_argument("--top", type=float, default=0)
    hp.add_argument("--size", type=float, default=48)
    hp.add_argument("--gap", type=float, default=24)
    hp.add_argument("--down", action="store_true", help="stack vertically (default: side by side)")
    hp.add_argument("--mono", help="one colour for every logo, e.g. #1B2430 (logo rows on a dark band: #FFFFFF)")
    hp = hs.add_parser("person", help="사람 일러스트(Open Peeps, CC0): 이름마다 같은 사람을 PNG로 덱에 넣기")
    hp.add_argument("names", nargs="+", help="김민준 이서연 ... (페르소나·담당자 이름; 같은 이름은 같은 얼굴)")
    hp.add_argument("--deck", required=True)
    hp.add_argument("--left", type=float, default=0)
    hp.add_argument("--top", type=float, default=0)
    hp.add_argument("--size", type=float, default=160)
    hp.add_argument("--gap", type=float, default=24)
    hp.add_argument("--across", action="store_true")
    hp.add_argument("--circle", action="store_true", help="crop to a circle on a tinted disc")
    hp.add_argument("--face", default="smile", help="웃음 활짝 차분 설명 고민 피곤 진지 놀람 단호 만족 당황 의심 (or a part name)")
    hp.add_argument("--head", help="hairstyle part, e.g. short2, bun, long, grayShort")
    hp.add_argument("--skin", help="1 (light) .. 5 (dark) or #hex")
    hp.add_argument("--hair", help="#hex")
    hp.add_argument("--clothing", help="#hex, e.g. the deck accent")
    hp.add_argument("--glasses", help="glasses, glasses2 .. glasses5 (notionists/lorelei: variant01 ..), or none")
    hp.add_argument("--style", default="peeps", help="peeps (Open Peeps, colour) | notionists (노션 스타일 선화) | lorelei")
    hp.add_argument("--beard", help="notionists/lorelei: variant01 .., or none")
    hp = hs.add_parser("assets", help="쓸 수 있는 부품 한눈에: 종류·예시 명령, --sheet면 견본 장표(PNG)")
    hp.add_argument("--sheet", metavar="FOLDER", help="draw the sample deck here and preview it (contact-sheet.png)")
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent the sheet takes")
    hp = hs.add_parser("bullets", help="개조식 문단(□ ○ - · ※): 기호에 매달린 줄바꿈, 줄 높이 자동 계산 -> 편집형 글")
    hp.add_argument("items", nargs="+", help='"□ 추진 배경" "  ○ 문의 처리에 평균 3.2일" "    - 재문의 **18%**" "※ 자료: …" or one .txt/.md file')
    for k, v in (("--left", 64), ("--top", 220), ("--width", 1152)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--height", type=float, help="stop when the block needs more than this")
    hp.add_argument("--size", type=float, default=20, help="the ○ size in px (□ is 2 larger, - 1 smaller)")
    hp.add_argument("--accent", help="□ mark and **강조**; default: the deck's accent")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes")
    hp = hs.add_parser("delivery", help="발표 노트(발표자 보기·프롬프터)의 톤·내용 점검: 화면 읽기·긴 문장·문어체·전환·오프닝·클로징·시간")
    hp.add_argument("input", help="deck.html or deck.pptx")
    hp.add_argument("--tone", choices=["report", "talk", "lecture", "pitch", "review", "meeting"],
                    help="보고·결재 / 강연 / 교육 / 피칭 / 심사·면접 / 회의 공유 (default: from the deck's design)")
    hp.add_argument("--minutes", type=float, help="the time slot")
    hp.add_argument("-o", "--out", help="also write the findings as markdown")
    hp.add_argument("--guide", action="store_true", help="only the tone guide (read it before writing the notes)")
    hp = hs.add_parser("prompter", help="리허설용 프롬프터: 장 그림 + 큰 글씨 노트(핵심·전환·쉼 표시) + 누적 시간 → HTML/PDF")
    hp.add_argument("input", help="deck.html or deck.pptx")
    hp.add_argument("-o", "--out", help="default: <deck>.prompter.html")
    hp.add_argument("--pdf", action="store_true", help="also a landscape A4 PDF (print or tablet)")
    hp.add_argument("--tone", choices=["report", "talk", "lecture", "pitch", "review", "meeting"], help="sets the speaking pace")
    hp = hs.add_parser("timer", help="활동 타이머: 슬라이드 쇼에서 N분 동안 줄어드는 막대, 끝나면 문구(PowerPoint 애니메이션)")
    hp.add_argument("minutes", type=float, help="0-60")
    for k, v in (("--left", 64), ("--top", 600), ("--width", 1152), ("--height", 14)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--label", help='default: "활동 N분"')
    hp.add_argument("--done", default="시간이 끝났습니다", help="what appears when the bar is gone")
    hp.add_argument("--start", default="click", choices=["click", "open"], help="first click (default) or as the slide opens")
    hp.add_argument("--color", help="default: the deck's accent")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes")
    hp = hs.add_parser("deco", help="장식 도형(덱 색): blob·wave·dots·halftone·grid·plus·rings·arc·squiggle·stripes·sparkle·confetti·corner -> PPT 자유형")
    hp.add_argument("kind", choices=["blob", "wave", "dots", "halftone", "grid", "plus", "rings", "arc", "squiggle", "stripes",
                                     "sparkle", "confetti", "corner"])
    for k, v in (("--left", 64), ("--top", 160), ("--width", 320), ("--height", 320)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--color", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes")
    hp.add_argument("--opacity", type=float, help="0-1 (each kind has a quiet default: blob 0.18, dots 0.35 ...)")
    hp.add_argument("--seed", type=int, help="another shape in the same box")
    hp.add_argument("--count", type=int, help="rings, squiggle waves, sparkles, confetti pieces")
    hp.add_argument("--layers", type=int, help="blob 1-2, wave 1-4")
    hp.add_argument("--gap", type=float, help="dots·halftone·grid·plus·stripes spacing (px)")
    hp.add_argument("--size", type=float, help="dot diameter / plus length (px)")
    hp.add_argument("--stroke", type=float, help="line weight (px)")
    hp.add_argument("--corner", default="tr", choices=["tl", "tr", "bl", "br"], help="arc: which corner of the box")
    hp.add_argument("--to", choices=["right", "left", "down", "up", "down-right", "up-right"],
                    help="halftone: where the dots fade to; stripes: up-right (/) or down-right (\\)")
    hp.add_argument("--flip", action="store_true", help="wave: hang from the top edge")
    hp = hs.add_parser("sticker", help="스티커(글 편집 가능): burst·bubble·ribbon·stamp·note·pill, --tilt로 기울이기")
    hp.add_argument("kind", choices=["burst", "bubble", "ribbon", "stamp", "note", "pill"])
    hp.add_argument("text", help='"NEW" / "이거 진짜 되나요?" / "확인" (\\n = new line)')
    for k, v in (("--left", 64), ("--top", 160)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--width", type=float, help="default: fitted to the text")
    hp.add_argument("--height", type=float)
    hp.add_argument("--color", help="default: the deck's accent")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes")
    hp.add_argument("--fill", help="sticker fill (#hex); bubble default white, note a pale yellow")
    hp.add_argument("--tilt", type=float, help="degrees, clockwise (burst -8, stamp -12, note ±2-3 by default)")
    hp.add_argument("--tail", default="bl", choices=["bl", "br", "tl", "tr", "left", "right"], help="bubble: where the tail points")
    hp.add_argument("--size", type=float, help="font size (px)")
    hp.add_argument("--seed", type=int)
    hp = hs.add_parser("ui", help="앱 화면·사용물(편집형): chat·notify·mail·form·post·search·dialog·survey·ticket·receipt·event·kanban·checklist")
    hp.add_argument("kind", choices=["chat", "notify", "mail", "form", "post", "search", "dialog", "survey", "ticket", "receipt",
                                     "event", "kanban", "checklist"])
    hp.add_argument("items", nargs="+", help='chat "나: 내용" "상담사: 내용 @9:41" "-- 오늘 --" / notify "앱|제목|내용|시간" / '
                                            'form "이름|홍길동" "[x] 동의" "[신청하기]" / search "제목|주소|설명" / dialog "제목" "내용" "[취소]" "[확인]"')
    for k, v in (("--left", 64), ("--top", 80)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--width", type=float, help="default per kind (chat 360, mail 640 ...)")
    hp.add_argument("--height", type=float, help="chat: screen height (560); others fit their content unless given")
    hp.add_argument("--accent", help="default: the deck's accent (--deck, or the one deck here), else profile brand, else navy")
    hp.add_argument("--deck", help="the deck .html whose accent this part takes")
    hp.add_argument("--title", help="chat: the header (default: the other speaker); form: the form's heading")
    hp.add_argument("--bare", action="store_true", help="chat: no panel, header and input bar only (inside pptkit html device phone)")
    hp.add_argument("--subject", help="mail")
    hp.add_argument("--sender", help="mail")
    hp.add_argument("--to", help="mail")
    hp.add_argument("--date", help="mail, receipt; event: 2026-03-04 or 3월 4일(화)")
    hp.add_argument("--author", help="post")
    hp.add_argument("--handle", help="post, e.g. @studio")
    hp.add_argument("--time", help="post: 2시간 전; event: 오후 7:00-9:00")
    hp.add_argument("--image", help="post: a picture under the text (path relative to the deck)")
    hp.add_argument("--likes", help="post")
    hp.add_argument("--comments", help="post")
    hp.add_argument("--query", help="search")
    hp.add_argument("--icon", help="dialog: a Lucide icon over the title, e.g. triangle-alert")
    hp.add_argument("--code", help="ticket: the number on the stub, also put in its QR")
    hp.add_argument("--label", help="ticket: the small heading (default 입장권; 쿠폰, 초대권 ...)")
    hp.add_argument("--place", help="event")
    hp.add_argument("--people", help='event: "김민준,이서연,박지훈"')
    hp = hs.add_parser("frame", help="사진 모양 자르기: arch·circle·pill·squircle·blob·leaf·hexagon·diamond·slant·wave·notch·corner -> PPT에서도 그 모양의 그림")
    hp.add_argument("shape", choices=["arch", "circle", "pill", "squircle", "blob", "leaf", "hexagon", "diamond", "slant", "wave",
                                      "notch", "corner"])
    hp.add_argument("src", help="photo path (relative to the deck, or anywhere with --deck: copied into its .assets/photos)")
    hp.add_argument("--deck", help="the deck .html")
    for k, v in (("--left", 64), ("--top", 160), ("--width", 360)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--height", type=float, help="default by shape (arch 1.3 x width, circle square ...)")
    hp.add_argument("--alt", default="", help="what the photo shows (empty = decorative)")
    hp.add_argument("--seed", type=int, help="blob: another outline")
    hp.add_argument("--corner", default="tl", choices=["tl", "tr", "br", "bl"], help="corner: which one is rounded")
    hp.add_argument("--back", type=float, help="the same outline behind, offset by this many px, in a tint of the accent")
    hp.add_argument("--tone", choices=["duotone", "mono", "tint"], help="also tone the photo to the deck colour (needs --deck)")
    hp.add_argument("--color", help="default: the deck's accent")
    hp = hs.add_parser("tone", help="사진 색 맞춤: duotone·mono·tint 사본을 덱 색으로(원본 유지)")
    hp.add_argument("src")
    hp.add_argument("--deck", required=True)
    hp.add_argument("--mode", default="duotone", choices=["duotone", "mono", "tint"])
    hp.add_argument("--color", help="default: the deck's accent")
    hp.add_argument("--strength", type=float, help="0-1: how far from the photo (duotone/mono default 1, tint 0.28)")
    for k, v in (("--left", 64), ("--top", 160), ("--width", 480)):
        hp.add_argument(k, type=float, default=v)
    hp.add_argument("--height", type=float, help="default: the photo's own proportion")
    hp.add_argument("--alt", default="")
    hp = hs.add_parser("backdrop", help="배경 그림(PNG, 덱 색): mesh·spotlight·grain -> 장표 맨 앞에 까는 이미지")
    hp.add_argument("kind", choices=["mesh", "spotlight", "grain"])
    hp.add_argument("--deck", required=True, help="the deck .html: saved in its .assets/backdrops")
    hp.add_argument("--color", help="default: the deck's accent")
    hp.add_argument("--dark", action="store_true", help="a dark ground (light text on it)")
    hp.add_argument("--seed", type=int, help="another arrangement of the glows")
    for k, v in (("--left", 0), ("--top", 0), ("--width", 1280), ("--height", 720)):
        hp.add_argument(k, type=float, default=v)
    hp = hs.add_parser("refresh", help="data-pivot 바인딩을 새 자료로 다시 계산해 HTML의 차트·표·숫자를 갱신")
    hp.add_argument("input")
    hp.add_argument("--data", action="append", default=[], metavar="OLD=NEW",
                    help="use a new file for bindings made from OLD, e.g. q3.xlsx=q4.xlsx (repeatable)")
    hp.add_argument("--dry-run", action="store_true", help="show what would change without writing")
    hp = hs.add_parser("changes", help="빌드 이후 PowerPoint에서 바뀐 글·숫자·위치·장표")
    hp.add_argument("input")
    hp = hs.add_parser("template", help="회사 PPT 템플릿 요약: 레이아웃·색·서체·비워 둘 영역·레이아웃 그림")
    hp.add_argument("input")
    hp.add_argument("-o", "--out", help="folder for layout PNGs (default: <template>.template)")
    hp.add_argument("--no-render", action="store_true", help="skip the layout pictures")

    p = sub.add_parser("qa", help="failures only")
    p.add_argument("pptx")
    p.add_argument("-s", "--slides", help="e.g. 3,5")
    p.add_argument("--com", action="store_true", help="Windows+PowerPoint: measure text with PowerPoint itself")

    p = sub.add_parser("map", help="any pptx: one line per slide + recommended read level")
    p.add_argument("pptx")
    p.add_argument("--changed", action="store_true", help="only slides changed since the last map")

    p = sub.add_parser("read", help="read only the slides/shapes you need")
    p.add_argument("pptx")
    p.add_argument("-s", "--slides", required=True, help="e.g. 3,5")
    p.add_argument("-l", "--level", default="L1", choices=["L1", "L2", "L3"], help="L1 text+data, L2 +geometry, L3 XML")
    p.add_argument("--shape", help="shape ids, e.g. 4,7")

    p = sub.add_parser("patch", help="apply ops.yaml to any pptx (keeps formatting; first in-place patch saves .bak)")
    p.add_argument("pptx")
    p.add_argument("ops")
    p.add_argument("-o", "--out")

    p = sub.add_parser("fetch", help="public statistics -> csv + .meta.json (cached)")
    p.add_argument("source", choices=["wb", "kosis"])
    p.add_argument("indicator", nargs="?", help="wb indicator code, e.g. NY.GDP.MKTP.KD.ZG")
    p.add_argument("--country", default="KOR", help="wb: ISO3 list, e.g. KOR,JPN,USA")
    p.add_argument("--years", required=True, help="e.g. 2021-2025")
    p.add_argument("--org", help="kosis orgId")
    p.add_argument("--tbl", help="kosis tblId")
    p.add_argument("--prd", default="Y", help="kosis period: Y | Q | M")
    p.add_argument("-o", "--out", default=".", help="output folder")
    p.add_argument("--refresh", action="store_true")

    p = sub.add_parser("key", help="API keys for optional sources (never printed)")
    p.add_argument("action", choices=["set", "status", "rm"])
    p.add_argument("source", nargs="?")

    sub.add_parser("sources", help="available data sources and key status")

    p = sub.add_parser("vars", help="values of the deck's `vars:` (live numbers referenced as $name)")
    p.add_argument("deck")

    p = sub.add_parser("spec", help="deck.md keys of the patterns/charts you use (no args: rules + names)")
    p.add_argument("names", nargs="*")

    p = sub.add_parser("install-skill", help="copy the Claude skill to ~/.claude/skills/ppt")
    p.add_argument("--dest", default=str(Path.home() / ".claude" / "skills" / "ppt"))

    p = sub.add_parser("doctor", help="check this PC (Chromium, PowerPoint/LibreOffice, fonts) and the installed skill version")
    p.add_argument("--dest", default=str(Path.home() / ".claude" / "skills" / "ppt"), help="installed skill folder to compare")

    return ap


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp949
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    ap = build_parser()
    a = ap.parse_args(argv)
    from . import data, edit, persona, qa, render  # lazy: keep `pptkit -h` fast

    if a.cmd == "html":
        from . import html_deck
        try:
            print(html_deck.run(a))
        except (ValueError, FileNotFoundError, RuntimeError) as exc:
            print(f"HTML ERROR: {exc}", file=sys.stderr)
            return 1
    elif a.cmd == "profile":
        if a.action == "set":
            persona.set_profile(a.pairs)
        elif a.action == "reset":
            (persona.home() / "profile.yaml").unlink(missing_ok=True)
        print(persona.profile_report())
    elif a.cmd == "tone":
        bp = Path(a.brief)
        from .textio import read
        brief = yaml.safe_load(read(bp)) if bp.exists() else {}
        tone, summary = persona.resolve_tone(brief or {})
        out = Path(a.out or bp.with_name("tone.yaml"))
        out.write_text(yaml.safe_dump(tone, allow_unicode=True, sort_keys=False), encoding="utf-8")
        print(summary + f"\n-> {out}")
    elif a.cmd == "plan":
        from . import plan
        print(plan.report(a.what))
        if a.out and a.what and "/" in a.what:
            out = Path(a.out)
            if out.exists():
                raise SystemExit(f"{out} exists; not overwriting (delete it or pick another -o)")
            out.write_text(plan.skeleton(a.what), encoding="utf-8")
            print(f"-> {out} (replace every TODO, delete slides you do not need)")
    elif a.cmd == "icons":
        from . import icons
        if not a.query:
            print(f"{len(icons.load())} Lucide line icons, {len(icons.solid()['icons'])} Phosphor solid icons (fill, duotone). "
                  "Search: pptkit icons 매출 [--weight fill]. "
                  "HTML: <i data-pptx=\"icon\" data-icon=\"name\" [data-weight=\"fill|duotone\"]></i>; deck.md: icon: name")
        else:
            names = (icons.solid_search if a.weight else icons.search)(" ".join(a.query), a.n)
            print(" ".join(names) if names else "없음: 다른 말로 찾아보세요(영어 단어도 됩니다)")
    elif a.cmd == "data":
        print("\n\n".join(data.summary(f) for f in a.files))
    elif a.cmd == "survey":
        from . import survey
        try:
            if a.emit:
                if not a.q:
                    raise ValueError("--emit에는 --q 문항 번호가 필요합니다(pptkit survey 파일로 번호 확인).")
                print(survey.emit(a.file, a.q, a.emit, a.top if a.top != 8 else 4, a.since, a.until, a.names, a.left, a.y,
                                  a.width, a.row, a.highlight, a.deck, a.color, a.count, a.labels))
            else:
                print(survey.survey(a.file, a.names, a.since, a.until, a.quotes, a.top))
        except (ValueError, FileNotFoundError) as exc:
            print(f"SURVEY ERROR: {exc}", file=sys.stderr)
            return 1
    elif a.cmd == "kpi":
        from .kpi import kpi
        print(kpi(a.file, a.val, a.time, a.top))
    elif a.cmd == "intake":
        from .intake import intake
        print(intake(a.files, a.out))
    elif a.cmd == "structure":
        from .structure import structure
        print(structure(a.files, a.out))
    elif a.cmd == "repo":
        from .repo_facts import report
        print(report(a.folders, a.author))
    elif a.cmd == "pivot":
        pv, pct, attrs = run_pivot(a)
        if pv is None:
            return 0
        if a.emit:
            from . import html_bind
            print(html_bind.emit(a, argv if argv is not None else sys.argv[1:], pv, pct, attrs))
        if a.out:
            pv.to_csv(a.out, encoding="utf-8-sig")
            print(f"-> {a.out}")
    elif a.cmd == "style":
        from . import style
        print(style.extract(a.pptx, a.name))
    elif a.cmd == "design" and a.action == "show":
        from . import specimen
        if not a.name:
            raise SystemExit(f"design show <name>. available: {', '.join(persona.design_paths())}")
        msg = specimen.show(a.name, a.out)
        print(msg)
        issues = qa.check(Path(a.out or f"{a.name}.specimen.pptx"))
        print("QA OK" if not issues else "\n".join(f"QA {i}" for i in issues))
    elif a.cmd == "design":
        for name in persona.design_paths():
            d = persona.load_design(name)
            print(f"{name:10} [{d.get('formality', '')}] {d['description']}")
    elif a.cmd == "build":
        msg = render.build(a.deck, a.out, a.sample, a.design)
        print(msg)
        out = re.search(r"-> (.+\.pptx)", msg.splitlines()[0])
        if out:  # geometry check in the same call: one round trip instead of build + qa
            built = Path(out[1]) if Path(out[1]).exists() else Path(a.deck).parent / out[1]
            issues = qa.check(built)
            print("QA OK" if not issues else "\n".join(f"QA {i}" for i in issues))
    elif a.cmd == "qa":
        sl = {int(x) for x in a.slides.split(",")} if a.slides else None
        issues = (qa.check_com if a.com else qa.check)(a.pptx, sl)
        print("\n".join(issues) if issues else "OK")
        return 1 if issues else 0
    elif a.cmd == "map":
        print(edit.deck_map(a.pptx, a.changed))
    elif a.cmd == "read":
        ids = {int(x) for x in a.shape.split(",")} if a.shape else None
        print(edit.read(a.pptx, [int(x) for x in a.slides.split(",")], a.level, ids))
    elif a.cmd == "patch":
        print(edit.patch(a.pptx, a.ops, a.out))
    elif a.cmd == "fetch":
        from . import sources
        kw = ({"indicator": a.indicator, "countries": a.country.split(","), "years": a.years} if a.source == "wb"
              else {"org": a.org, "tbl": a.tbl, "years": a.years, "prd": a.prd})
        print(sources.fetch(a.source, a.out, a.refresh, **kw))
    elif a.cmd == "key":
        from . import sources
        print(sources.key_cmd(a.action, a.source))
    elif a.cmd == "sources":
        from . import sources
        print(sources.sources_report())
    elif a.cmd == "vars":
        from . import numvars
        print(numvars.report(a.deck))
    elif a.cmd == "spec":
        from . import spec
        print(spec.report(a.names))
    elif a.cmd == "install-skill":
        from . import doctor
        print(doctor.install_skill(a.dest))
    elif a.cmd == "doctor":
        from . import doctor
        text, ok = doctor.report(a.dest)
        print(text)
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
