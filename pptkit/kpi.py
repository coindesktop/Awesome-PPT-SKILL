"""Key-metric candidates from a table: `pptkit kpi sales.xlsx [--val 매출] [--time 월]`.

Before a deck says anything, it has to know what the numbers say. This reads the table, names each column's role
(a period, a category, a measure), and computes the candidates a reader usually needs first: where the main measure
stands now and how it moved (last period, against the previous one and the first one, the same period a year
before), how concentrated it is, which category grew or fell most, whose share moved, and ratios that pairs of
measures suggest (returns per order, sales per customer). Each candidate comes with the `pptkit pivot` command that
reproduces it, so the slide quotes a computed number, never a guessed one. What the table cannot answer (no unit,
a short last period) is listed as a question for the user.
"""
import re
from pathlib import Path

from . import data

COUNTY = re.compile(r'(수|건|명|고객|회원|사용자|방문|주문|가입|인원|횟수|count|users?|orders?|visits?)$', re.I)
MONEY = re.compile(r'(매출|금액|비용|원가|이익|수익|가격|단가|예산|revenue|sales|cost|profit|amount|price)', re.I)


def _pct(a, b):
    return None if not b else (a - b) / abs(b) * 100


def _f(v, d=1):
    if v is None:
        return '-'
    r = round(v, d)
    return f'{r:,.{d}f}'.rstrip('0').rstrip('.') if d else f'{r:,.0f}'


def _sign(v, d=1, unit='%'):
    return '-' if v is None else f'{"+" if v >= 0 else ""}{_f(v, d)}{unit}'


def roles(df):
    """(time columns, category columns, measure columns)."""
    measures = [c for c in df.columns if data.is_measure(df[c])]
    times = [c for c in df.columns if c not in measures and data.is_time(df[c].dropna().unique())]
    cats = [c for c in df.columns if c not in measures and c not in times and 1 < df[c].nunique() <= 30]
    return times, cats, measures


def kpi(path, val=None, time=None, top=8):
    df = data.load(path)
    name = Path(str(path).split('#')[0]).name
    times, cats, measures = roles(df)
    if not measures:
        raise ValueError('숫자 열(측정값)을 찾지 못했습니다. pptkit data로 열을 확인하세요.')
    if val and val not in measures:
        raise ValueError(f'--val {val}은 숫자 열이 아닙니다. 측정값: {", ".join(map(str, measures))}')
    t = time or (times[0] if times else None)
    if t and t not in df.columns:
        raise ValueError(f'--time {t} 열이 없습니다.')
    main = val or max(measures, key=lambda c: (bool(MONEY.search(str(c))), df[c].abs().sum()))
    cmd = lambda rest: f'pptkit pivot {name} {rest}'
    out = [f'핵심지표 후보 · {name} · {len(df)}행']
    role = [f'기간 {t}' if t else '기간 열 없음', f'범주 {", ".join(map(str, cats)) or "없음"}',
            f'측정값 {", ".join(map(str, measures))}', f'중심 측정값 {main}' + ('' if val else ' (금액·크기로 고름, --val로 바꿈)')]
    out.append('역할: ' + ' · '.join(role))
    cands, questions = [], []
    periods = sorted(df[t].dropna().unique(), key=data.time_pos) if t else []
    if t and len(periods) >= 2:
        first, prev, last = periods[0], periods[-2], periods[-1]
        unit = data.time_pos(last)[0]
        out.append(f'기간: {first} ~ {last} ({len(periods)}개)')
        counts = df.groupby(t).size()
        if counts.get(last, 0) < 0.8 * counts.median():
            questions.append(f'마지막 기간 {last}의 행이 다른 기간보다 적습니다({counts.get(last, 0)}행, 보통 {counts.median():g}행). '
                             '집계가 끝난 기간인지 확인하세요(덜 끝났으면 직전 기간까지만 비교).')
        others = []  # the other measures' trends come after the main measure's breakdowns
        for m in ([main] + [c for c in measures if c != main])[:4]:
            s = df.groupby(t)[m].sum().reindex(periods)
            yoy = None
            if unit in ('M', 'Q'):
                back = 12 if unit == 'M' else 4
                pos = {data.time_pos(p)[1]: p for p in periods}
                ago = pos.get(data.time_pos(last)[1] - back)
                yoy = _pct(s[last], s[ago]) if ago is not None else None
            line = (f'{m} {last} {_f(s[last])} · 직전({prev}) 대비 {_sign(_pct(s[last], s[prev]))} · 처음({first}) 대비 '
                    f'{_sign(_pct(s[last], s[first]))}' + (f' · 전년 같은 기간 대비 {_sign(yoy)}' if yoy is not None else ''))
            (cands if m == main else others).append((line, cmd(f'--rows {t} --val {m} --emit chart --type {"line" if len(periods) > 6 else "column"}')))
        swing = (s := df.groupby(t)[main].sum().reindex(periods)).pct_change().dropna()
        if len(swing) >= 3:
            k = swing.abs().idxmax()
            cands.append((f'{main}이 가장 크게 움직인 기간: {k} ({_sign(swing[k] * 100)}, 직전 대비)',
                          cmd(f'--rows {t} --val {main} --pct growth')))
    else:
        others = []
    if t and len(periods) < 2:
        questions.append(f'기간이 {periods[0] if periods else "하나"}뿐이라 추세·증감은 계산하지 않았습니다. 비교할 이전 기간 자료가 있는지 확인하세요.')
    if not t:
        total = df[main].sum()
        cands.append((f'{main} 합계 {_f(total)}', cmd(f'--rows {cats[0]} --val {main}') if cats else f'pptkit data {name}'))
        questions.append('기간 열이 없어 추세를 볼 수 없습니다. 언제의 자료인지 장표에 적고, 비교 기준(목표·전년)이 있는지 확인하세요.')
    scope = df[df[t] == periods[-1]] if t and periods else df
    for c in cats[:4]:
        share = scope.groupby(c)[main].sum().sort_values(ascending=False)
        tot = share.sum()
        if not tot or len(share) < 2:
            continue
        top1, top2 = share.iloc[0] / tot * 100, share.iloc[:2].sum() / tot * 100
        where = f' --where {t}={periods[-1]}' if t and periods else ''
        cands.append((f'{c}별 {main}{f" ({periods[-1]})" if t and periods else ""}: 1위 {share.index[0]} {_f(top1, 0)}%'
                      + (f', 상위 2개 {_f(top2, 0)}%' if len(share) > 2 else '') + f' ({len(share)}개 중)',
                      cmd(f'--rows {c} --val {main}{where} --pct col')))
        if t and len(periods) >= 2:
            a, b = periods[0], periods[-1]
            g = df[df[t].isin([a, b])].pivot_table(index=c, columns=t, values=main, aggfunc='sum')
            if a in g and b in g:
                rate = ((g[b] - g[a]) / g[a].abs() * 100).replace([float('inf'), float('-inf')], float('nan')).dropna()
                if len(rate) >= 2:
                    hi, lo = rate.idxmax(), rate.idxmin()
                    cands.append((f'{c} 중 가장 많이 늘어난 곳 {hi} {_sign(rate[hi])}, 가장 덜 늘어난(줄어든) 곳 {lo} {_sign(rate[lo])} ({a}→{b})',
                                  cmd(f'--rows {c} --cols {t} --val {main} --where {t}={a},{b} --pct growth')))
            if 2 <= len(share) <= 6:
                mix = df[df[t].isin([a, b])].pivot_table(index=t, columns=c, values=main, aggfunc='sum')
                mix = mix.div(mix.sum(axis=1), axis=0) * 100
                if a in mix.index and b in mix.index:
                    d = (mix.loc[b] - mix.loc[a])
                    k = d.abs().idxmax()
                    if abs(d[k]) >= 2:
                        cands.append((f'{c} 구성 변화: {k} 비중 {_f(mix.loc[a, k], 0)}% → {_f(mix.loc[b, k], 0)}% ({_sign(d[k], 1, "%p")})',
                                      cmd(f'--rows {t} --cols {c} --val {main} --pct row --emit chart --type percent-column')))
    ratios = []
    for a in measures:
        for b in measures:
            if a == b:
                continue
            sa, sb = df[a].sum(), df[b].sum()
            if not sb:
                continue
            if COUNTY.search(str(a)) and COUNTY.search(str(b)) and 0 < sa < sb:
                ratios.append((f'{a}/{b} {_f(sa / sb * 100)}% (비율)', cmd(f'--rows {t or (cats[0] if cats else a)} --val {a} --per {b} --percent')))
            elif MONEY.search(str(a)) and COUNTY.search(str(b)) and not MONEY.search(str(b)):
                ratios.append((f'{b}당 {a} {_f(sa / sb, 2)} (단위당)', cmd(f'--rows {t or (cats[0] if cats else a)} --val {a} --per {b}')))
    cands += others + ratios[:3]
    if not df.attrs.get('unit') and any(MONEY.search(str(m)) for m in measures):
        questions.append(f'금액 열({", ".join(str(m) for m in measures if MONEY.search(str(m)))})의 단위가 파일에 없습니다. 원·천 원·백만 원 중 무엇인지 확인하고 '
                         'pivot --from 단위 --unit "억 원"으로 맞추세요.')
    if (df[measures] < 0).any().any():
        neg = [str(m) for m in measures if (df[m] < 0).any()]
        questions.append(f'음수가 있는 열: {", ".join(neg)}. 반품·환불·손실인지 확인하고 합계에 넣을지 정하세요.')
    out.append('')
    for i, (line, how) in enumerate(cands[:top], 1):
        out.append(f'{i}. {line}\n   ⇒ {how}')
    if len(cands) > top:
        out.append(f'(후보 {len(cands) - top}개 더: --top {len(cands)})')
    if questions:
        out.append('\n확인할 것:')
        out += [f'- {q}' for q in questions]
    out.append('\n고르는 법: 독자가 결정할 일과 이어지는 후보 2~3개를 장표의 주장으로 쓰고, 숫자는 ⇒ 명령의 결과(--emit)를 붙인다. '
               '나머지는 근거나 부록으로 둔다.')
    return '\n'.join(out)
