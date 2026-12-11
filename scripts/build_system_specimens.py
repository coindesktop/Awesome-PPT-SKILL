"""Author the shipped HTML specimens. All PPT output goes through pptkit html.

Numbers are copied from pptkit pivot output for the repository's fictional eval
fixtures; this script only lays out HTML and never calculates business metrics.
"""
import re
import json
from pathlib import Path
from html import escape

ROOT=Path(__file__).resolve().parents[1]
SYSTEM=ROOT/'pptkit/html_runtime/system'


def compile_tokens():
    data=json.loads((SYSTEM/'tokens.json').read_text(encoding='utf-8'))
    def val(v): return 'var(--'+v[1:-1]+')' if v.startswith('{') else v
    def block(selector,items): return selector+'{\n'+''.join(f'  --{k}:{val(v)};\n' for k,v in items.items())+'}\n'
    css='/* Generated from tokens.json. Edit that source, then run scripts/build_system_specimens.py. */\n'
    css+=block(':root',data['primitive']|data['semantic']|data['component'])
    for mode,overrides in data['modes'].items():
        css+=block('.'+mode,data['semantic']|overrides|data['component'])
    (SYSTEM/'tokens.css').write_text(css,encoding='utf-8')


def t(text,x,y,w,cls='body',style='',tag='p'):
    return f'<{tag} data-pptx="text" class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;{style}">{text}</{tag}>'


def r(x,y,w,h=1,color='var(--line)',extra=''):
    return f'<div data-pptx="shape" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{color};{extra}"></div>'


def img(name,x,y,w,h):
    return f'<img data-pptx="image" src="../assets/{name}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px" alt="디자인 견본용 생성 비주얼">'


def folio(label,n,source='PPTKIT STUDIO / 디자인 시스템 견본'):
    return t(label,64,38,900,'label')+t(source,64,675,1080,'caption muted')+t(f'{n:02}',1168,674,48,'caption muted','text-align:right')


def chart(key,x,y,w,h,categories,values,kind='line',color='#164F46',maxvalue=None,unit=None):
    data={'type':kind,'categories':categories,'series':[{'name':'검증 데이터','values':values,'color':color}],
          'source':'저장소 evals/data 가상 검증 데이터','font':'Pretendard','fontSize':16,'labelColor':'#61716B',
          'gridColor':'#DBE3DD','showValues':False}
    if maxvalue is not None:data['maxValue']=maxvalue
    if unit is not None:data['majorUnit']=unit
    return f'<div data-pptx="chart" data-source="{key}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div><script type="application/json" id="{key}">{json.dumps(data,ensure_ascii=False)}</script>'


def table(x,y,w,widths,rows,height=None,highlight=None):
    cols=''.join(f'<col style="width:{v}%">' for v in widths)
    body=''
    for i,row in enumerate(rows):
        tag='th' if i==0 else 'td'
        cells=''.join(f'<{tag}>{v}</{tag}>' for v in row)
        body+=f'<tr class="{"highlight" if i==highlight else ""}">{cells}</tr>'
    return f'<table data-pptx="table" style="left:{x}px;top:{y}px;width:{w}px;'+(f'height:{height}px;' if height else '')+f'"><colgroup>{cols}</colgroup>{body}</table>'


def slide(mode,content,notes='',extra='',attrs=''):
    return f'<section class="slide {mode} {extra}"{attrs}>{content}<aside data-notes>{escape(notes)}</aside></section>'


def document(mode,slides):
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PPTKIT Studio · {mode}</title><link rel="stylesheet" href="../tokens.css"><link rel="stylesheet" href="../system.css"></head>
<body>{''.join(slides)}<script src="../chart.umd.js"></script><script src="../charts.js"></script><script src="../icons.js"></script><script src="../connectors.js"></script></body></html>'''


def editorial():
    slides=[]
    c=img('editorial-architecture.png',704,0,576,720)
    c+=t('FIELDNOTES',64,42,560,'label')+t('WORK / CULTURE / PERSPECTIVE',64,78,560,'caption muted')
    c+=t('일의 구조를<br>다시 읽다.',58,198,630,'cover',tag='h1')
    c+=r(64,440,70,5,'var(--accent)')
    c+=t('명확한 관점이 만드는<br>더 나은 팀의 움직임.',64,482,560,'body muted')
    c+=t('EDITORIAL SERIES — 01',64,655,560,'label')
    c+=t('생성 이미지 / 설명용',1000,682,240,'caption white','text-align:right')
    slides.append(slide('editorial',c,'편집형의 표지. 사진의 크기와 타이포그래피를 대등하게 두고 여백을 명확히 확보한다.'))
    c=folio('01 / POINT OF VIEW',2)
    c+=t('좋은 결정은<br>명확한 관점에서<br>시작됩니다.',60,164,720,'cover',tag='h2')
    c+=r(822,166,2,420)+t('IN FOCUS',872,172,330,'label accent')
    c+=t('무엇이 중요한가',872,234,340,'subhead')
    c+=t('모든 정보를 같은 크기로<br>설명하면 핵심은 흐려집니다.<br>이 장에서 남길 생각부터<br>정리합니다.',872,300,340,'body muted')
    c+=t('관점 → 근거 → 다음 행동',872,537,340,'detail')
    slides.append(slide('editorial',c,'비대칭 읽기 구도. 왼쪽은 주장, 오른쪽은 해석이다. 실제 보고의 내용에 맞게 바꾼다.'))
    c=folio('02 / EVIDENCE',3,'자료: evals/data/startup_traction.csv · 디자인 검증용 가상 데이터')
    c+=t('반복되는 기록에서<br>성장의 방향이 보입니다.',64,130,1020,'title',tag='h2')
    c+=t('10.17×',58,330,380,'metric accent')
    c+=t('첫 관측 월 대비 MRR',64,470,340,'detail')
    c+=t('2025.10 — 2026.09',64,518,340,'label muted')
    c+=t('월 반복매출 / 만 원',476,287,700,'label muted')
    c+=chart('editorial-mrr',460,336,754,274,['10월','11월','12월','1월','2월','3월','4월','5월','6월','7월','8월','9월'],[290,380,520,690,880,1110,1350,1620,1890,2210,2560,2950],color='#E64D2D',maxvalue=3200,unit=1000)
    slides.append(slide('editorial',c,'숫자와 해석을 분리한다. 10.17배는 pptkit pivot의 first→last 값이며 가상 검증 데이터다.'))
    c=img('editorial-architecture.png',0,0,640,720)
    c+=t('03 / A DIFFERENT ANGLE',704,42,512,'label')
    c+=t('정보를 더하기 전,<br>읽는 방향을<br>설계합니다.',700,200,520,'title',tag='h2')
    c+=r(704,437,60,5,'var(--accent)')
    c+=t('이미지는 분위기를 정하고,<br>문장은 생각을 붙잡습니다.<br>두 요소에 같은 역할을 맡기지 않습니다.',704,480,510,'body muted')
    c+=t('이미지: 생성 비주얼 · 실제 장소 아님',32,682,560,'caption white')
    c+=t('PPTKIT STUDIO',704,675,440,'caption muted')+t('04',1168,674,48,'caption muted','text-align:right')
    slides.append(slide('editorial',c,'사진을 화면의 절반까지 확장하는 챕터 장표. 사진 위의 본문은 최소화한다.'))
    c=folio('04 / COMPOSITION',5)
    c+=t('같은 내용도,<br>다른 구도가 필요합니다.',64,126,1120,'title',tag='h2')
    c+=table(64,310,1152,[22,39,39],[['전달할 관계','대표 구도','가장 크게 보여줄 것'],['주장과 해석','큰 문장 + 짧은 논평','핵심 주장'],['변화와 추세','지표 + 넓은 차트','변화의 방향'],['맥락과 사례','큰 사진 + 캡션','상황을 설명하는 장면'],['다음 행동','짧은 결론 + 하나의 요청','결정해야 할 일']],height=282)
    slides.append(slide('editorial',c,'읽기 관계에 따른 편집형 구도 선택표. 표 자체는 PowerPoint 네이티브 표다.'))
    c=t('FIELDNOTES / ENDNOTE',64,42,1100,'label')
    c+=t('생각을 정리하고,<br>한 장면을 남기다.',58,220,1160,'cover',tag='h2')
    c+=r(64,518,1152,1,'var(--line)')
    c+=t('다음 장에서는 어떤 생각을 남기고 싶나요?',64,558,1120,'body')
    c+=t('EDITORIAL / PPTKIT STUDIO',64,675,1050,'caption')+t('06',1168,675,48,'caption','text-align:right')
    slides.append(slide('editorial',c,'핵심 문장만 남기는 마무리. 본문을 반복하지 않는다.',extra='bright'))
    return slides


def product():
    slides=[]
    c=img('product-loop.png',592,90,688,548)
    c+=t('CARENOTE',64,42,560,'label')+t('PRODUCT STORY / 2026',848,42,368,'label muted','text-align:right')
    c+=t('기록은 짧게,<br>돌봄은 깊게.',58,216,720,'cover',tag='h1')
    c+=t('돌봄 현장의 목소리를<br>팀이 함께 쓰는 기록으로.',64,468,600,'body muted')
    c+=r(64,589,216,3,'var(--accent)')+t('말하고 · 확인하고 · 공유하다',64,610,800,'label')
    c+=t('케어노트: 저장소의 가상 서비스 사례 · 이미지: 생성 브랜드 비주얼',64,680,1120,'caption muted')
    slides.append(slide('product',c,'제품형 표지. 생성 비주얼은 연결을 상징하며 실제 제품 사진이 아니다.'))
    c=folio('01 / THE PRODUCT',2,'기능 설명용 가상 UI 목업 · 실제 서비스 화면 아님')
    c+=t('말로 남긴 돌봄을<br>팀의 기록으로.',64,177,560,'title',tag='h2')
    c+=t('현장에서 남긴 내용을<br>확인 가능한 초안으로 정리하고,<br>필요한 사람에게 전달합니다.',64,350,490,'body muted')
    c+=r(64,540,42,3,'var(--accent)')+t('입력의 부담은 줄이고,<br>검토의 책임은 분명하게.',64,565,510,'detail')
    c+=r(610,155,606,455,color='var(--color-white)',extra='border:1px solid var(--line);')
    c+=r(610,155,606,58,color='var(--color-ink)')
    c+=t('carenote',638,171,270,'label white')+t('돌봄 기록',1040,172,145,'caption white','text-align:right')
    c+=t('오늘의 기록',642,242,510,'subhead')
    c+=r(642,309,542,79,color='var(--color-paper)')
    c+=t('음성 메모에서 초안을 만들었어요',662,327,500,'detail')
    for i,(a,b) in enumerate([('식사 및 활동','내용 확인'),('복약 관련 메모','담당자 검토'),('보호자 공유','공유 전 확인')]):
        yy=417+i*54
        c+=t(a,642,yy,280,'detail')+t(b,1000,yy+2,170,'label accent','text-align:right')
        if i<2:c+=r(642,yy+39,542)
    slides.append(slide('product',c,'제품 화면과 주장을 나란히 둔다. 화면의 모든 문자와 기본 도형도 native PPT 요소다.',extra='paper'))
    c=folio('02 / HOW IT WORKS',3)
    c+=t('작은 입력에서,<br>팀의 다음 행동까지.',64,126,1120,'title',tag='h2')
    steps=[('01','말로 남기기','현장의 내용을 편한 말로 남깁니다.'),('02','초안 확인하기','누락과 사실관계를 직접 검토합니다.'),('03','기록 공유하기','검토한 내용을 필요한 곳에 전달합니다.')]
    for i,(n,title,desc) in enumerate(steps):
        x=64+392*i
        c+=t(n,x,313,360,'metric accent')+r(x,455,344,2,'var(--line)')
        c+=t(title,x,487,360,'subhead')+t(desc,x,552,344,'detail muted')
    slides.append(slide('product',c,'사용 순서를 숫자와 구분선으로 연결한다. 기능명 나열보다 실제 행동을 먼저 보여준다.'))
    c=folio('03 / TRACTION',4,'자료: evals/data/startup_traction.csv · 디자인 검증용 가상 데이터')
    c+=t('현장의 사용이<br>성장으로 이어집니다.',64,126,1110,'title',tag='h2')
    c+=t('월 반복매출 / 만 원',64,289,720,'label muted')
    c+=chart('product-mrr',48,334,760,287,['4월','5월','6월','7월','8월','9월'],[1350,1620,1890,2210,2560,2950],kind='column',color='#E64D2D',maxvalue=3200,unit=1000)
    c+=r(860,306,2,310)+t('86',904,316,312,'jumbo accent')+t('유료 이용 기관',914,510,300,'subhead')+t('2026년 9월 기준',914,570,300,'label muted')
    slides.append(slide('product',c,'월별 매출과 현재 유료 기관 수를 별도로 보여준다. 전체 수치는 검증용 가상 데이터다.',extra='paper'))
    c=folio('04 / PRICING',5,'자료: evals/data/startup_memo.md · 디자인 검증용 가상 요금제')
    c+=t('팀의 규모에 맞게.',64,132,1100,'title',tag='h2')
    for i,(name,size,price) in enumerate([('ESSENTIAL','30인 이하 기관','29'),('SCALE','31인 이상 기관','59')]):
        x=64+588*i
        c+=t(name,x,278,540,'label accent')+r(x,322,540,1)
        c+=t(price,x-4,355,236,'metric')+t('만 원 / 월',x+244,425,290,'detail muted')
        c+=t(size,x,513,540,'subhead')+t('음성 기록 · 누락 확인 · 보호자 요약',x,575,540,'detail muted')
    slides.append(slide('product',c,'비교 가능한 요금 구성. 둥근 가격 카드 대신 정렬과 선으로 비교 기준을 유지한다.'))
    c=t('CARENOTE / NEXT STEP',64,42,1120,'label')
    c+=t('돌봄에 더 가까운<br>기록의 시작.',58,214,1160,'cover',tag='h2')
    c+=t('우리 기관의 기록 흐름으로 데모를 확인해 보세요.',64,486,1140,'body')
    c+=r(64,587,286,58,color='var(--color-ink)')+t('데모 상담 시작하기 →',88,602,250,'detail white')
    c+=t('PRODUCT / PPTKIT STUDIO · 가상 서비스 견본',64,680,1100,'caption')
    slides.append(slide('product',c,'제품형 결론에서는 다음 행동 하나를 선명하게 남긴다.',extra='bright'))
    return slides


def strategy():
    slides=[]
    c=folio('QUARTERLY REVIEW / 2026 Q3',1,'PPTKIT STUDIO · 전략 보고형 · 디자인 검증용 가상 데이터')
    c+=r(64,104,1152,2,'var(--ink)')
    c+=t('사용자 성장과<br>수익화 지표를<br>함께 봅니다.',60,172,780,'cover',tag='h1')
    c+=t('2026',958,173,260,'label accent','text-align:right')+t('Q3',936,210,280,'jumbo accent','text-align:right')
    c+=r(876,430,340)+t('검토 범위',876,459,340,'label muted')
    c+=t('사용자 기반 · 유료 전환<br>이탈 · 사용자당 매출',876,504,340,'detail')
    c+=r(64,605,1152,32,'var(--accent)')
    slides.append(slide('strategy',c,'전략형 표지. 기간과 검토 범위를 명확히 하고 주제의 핵심을 제목에 둔다.'))
    c=folio('01 / EXECUTIVE SUMMARY',2,'자료: evals/data/kpi_quarterly.csv · 2026 Q3 · 디자인 검증용 가상 데이터')
    c+=t('성장·전환·유지를 같은 화면에서 봅니다',64,121,1152,'title',tag='h2')
    metrics=[('637','천 명','월간 활성 사용자'),('4.2','%','유료 전환율'),('4.4','%','이탈률')]
    for i,(value,unit,label) in enumerate(metrics):
        x=64+i*392
        c+=t(label,x,230,360,'label muted')+t(value,x-4,268,270,'metric accent')+t(unit,x+280,345,80,'detail')
        c+=r(x,422,344)
    rows=[('사용자 기반','첫 관측 분기 대비 1.43배로 확대되었습니다.'),('전환 경로','현재 전환율을 기준으로 단계별 이탈을 점검합니다.'),('유지와 수익','이탈률과 ARPU를 함께 보며 후속 실험을 정합니다.')]
    for i,(title,desc) in enumerate(rows):
        y=461+i*55
        c+=t(f'0{i+1}',64,y,60,'label accent')+t(title,144,y-2,210,'detail')+t(desc,362,y-2,840,'detail muted')
    slides.append(slide('strategy',c,'단위가 다른 지표를 동일한 축의 차트에 섞지 않는다. 숫자와 해석을 분리한다.'))
    c=folio('02 / USER BASE',3,'자료: evals/data/kpi_quarterly.csv · 월간 활성 사용자 / 천 명 · 가상 검증 데이터')
    c+=t('사용자 기반은 첫 관측 분기 대비 1.43배',64,121,1152,'title',tag='h2')
    c+=chart('strategy-mau',48,235,828,378,['25 Q1','25 Q2','25 Q3','25 Q4','26 Q1','26 Q2','26 Q3'],[446,464,499,527,568,609,637],color='#164F46',maxvalue=700,unit=200)
    c+=r(926,240,2,354)+t('637',966,256,250,'metric accent')+t('천 명 / 2026 Q3',976,398,240,'label muted')
    c+=t('규모의 확대와 함께<br>전환·유지 지표를<br>같이 확인합니다.',976,473,240,'detail')
    slides.append(slide('strategy',c,'추세 차트는 네이티브 데이터 차트이며 가로축 기간과 세로축 단위를 명시한다.'))
    c=folio('03 / PERFORMANCE REVIEW',4,'자료: evals/data/kpi_quarterly.csv · 2026 Q3 · 디자인 검증용 가상 데이터')
    c+=t('숫자를 다음 검증 질문으로 연결합니다',64,121,1152,'title',tag='h2')
    c+=table(64,248,1152,[23,17,35,25],[['핵심 지표','현재값','확인할 질문','다음 검증'],['월간 활성 사용자','637천 명','유입과 재방문의 기여는?','유입 경로별 분석'],['유료 전환율','4.2%','어느 단계에서 멈추는가?','전환 경로 점검'],['이탈률','4.4%','어떤 이용자가 떠나는가?','이탈 코호트 확인'],['사용자당 매출','42,932원','요금제별 차이는 무엇인가?','가격·사용 패턴 비교']],height=326,highlight=2)
    c+=t('해석 원칙',64,607,160,'label accent')+t('관측값과 원인을 구분하고, 확인되지 않은 원인은 질문으로 남깁니다.',228,604,980,'detail muted')
    slides.append(slide('strategy',c,'강조 행은 의사결정에 필요한 항목 하나에만 사용한다. 질문은 제안이며 원인이 확인되었다는 주장이 아니다.'))
    c=folio('04 / WORKPLAN',5,'아래는 지표 검토를 바탕으로 한 실행 계획 예시이며, 확정 일정이 아닙니다.')
    c+=t('진단에서 실험으로, 실험에서 검증으로',64,121,1152,'title',tag='h2')
    for i,title in enumerate(['진단','실험','검증']):
        x=358+i*286
        c+=r(x,245,262,55,'var(--accent)' if i==1 else 'var(--panel)')
        c+=t(title,x+20,258,220,'detail white' if i==1 else 'detail')
    labels=['전환 경로','이탈 원인','수익 구조']
    entries=[['단계별 이탈 위치','요금 안내 비교','전환 변화 확인'],['이탈 코호트 분류','유지 메시지 실험','재방문 변화 확인'],['요금제별 이용 분석','가치 설명 보강','ARPU 변화 확인']]
    for ri,label in enumerate(labels):
        y=333+ri*91
        c+=t(label,64,y+17,250,'subhead')+r(64,y+75,1152)
        for ci,text in enumerate(entries[ri]):
            x=358+ci*286
            c+=t(text,x+18,y+22,244,'detail muted')
    slides.append(slide('strategy',c,'프로젝트 계획 예시. 단계별 산출물을 같은 정렬선에 놓고 담당자나 날짜를 임의로 확정하지 않는다.'))
    c=folio('05 / DECISION',6,'STRATEGY / PPTKIT STUDIO · 디자인 시스템 견본')
    c+=t('다음 분기에는<br>전환 경로의 검증을<br>제안합니다.',60,160,840,'cover',tag='h2')
    c+=r(932,168,2,403,'var(--line)')
    c+=t('DECISION NOTES',980,177,236,'label accent')
    c+=t('확인할 것',980,259,236,'subhead')+t('실험 범위와 성공 기준',980,318,236,'detail muted')
    c+=t('정할 것',980,405,236,'subhead')+t('책임자와 검토 주기',980,464,236,'detail muted')
    slides.append(slide('strategy',c,'전략형 결론. 요청할 결정을 크게 남기고 의사결정 조건을 옆에 둔다.'))
    return slides


def report():
    """The `pptkit html init --design report` starter: a Korean internal report (개조식). A section label and title
    over an accent rule, one governing message per slide in a shaded box, □ ○ - paragraphs from pptkit html bullets,
    dense tables with units, a footnote line, and a closing request box. The team, numbers and plan are fictional."""
    from pptkit.html_bullets import bullets
    acc='#1F4E9C'
    src='디자인 검증용 가상 자료'
    def head(label,title,n,source=src):
        # the page number is PowerPoint's slide-number field: it follows the slide when slides move
        return (t(label,64,30,900,'label accent')+t(title,64,56,1152,'title',tag='h2')+r(64,108,1152,2,'var(--accent)')
                +t('※ '+source,64,676,1040,'caption muted')
                +f'<p data-pptx="text" data-field="slide-number" class="caption muted" style="left:1104px;top:676px;width:112px;text-align:right">- {n} -</p>')
    def message(text,y=128):
        return (r(64,y,1152,62,'var(--panel)')+r(64,y,6,62,'var(--accent)')
                +t(text,92,y+17,1100,'detail','font-weight:700'))
    def grid(x,y,w,widths,rows,num=(),highlight=None,fills=None):
        cols=''.join(f'<col style="width:{v}%">' for v in widths)
        body=''
        for i,row in enumerate(rows):
            tag='th' if i==0 else 'td'
            cells=''
            for j,v in enumerate(row):
                style=[]
                if j in num: style.append('text-align:right')
                if i and fills and fills.get((i,j)): style.append(f'background:{fills[(i,j)]}')
                if i and j==0: style.append('font-weight:700')
                cells+=f'<{tag}'+(f' style="{";".join(style)}"' if style else '')+f'>{v}</{tag}>'
            body+=f'<tr class="{"highlight" if i==highlight else ""}">{cells}</tr>'
        return f'<table data-pptx="table" style="left:{x}px;top:{y}px;width:{w}px"><colgroup>{cols}</colgroup>{body}</table>'
    slides=[]
    # 1. cover
    c=r(0,0,1280,10,'var(--accent)')
    c+=r(1096,54,120,36,'var(--surface)','border:1.5px solid var(--accent);border-radius:18px')+t('검토용',1096,61,120,'label accent','text-align:center;letter-spacing:0')
    c+=t('2026년 하반기 · 고객경험',64,200,800,'label accent')
    c+=t('고객 문의 처리<br>개선 계획(안)',60,238,900,'cover',tag='h1')
    c+=t('접수 창구 통합과 시범 운영 승인 요청',64,392,900,'detail muted')
    c+=r(64,496,1152,1,'var(--line)')
    c+=t('2026. 9.',64,524,300,'detail','font-weight:700')+t('고객경험팀',64,560,300,'detail muted')
    c+=t('※ '+src+'(팀·수치·계획은 예시)',64,676,1100,'caption muted')
    slides.append(slide('report',c,'보고서형 표지. 제목에는 무엇을 하려는지(개선 계획)와 단계(안)를 쓰고, 날짜와 작성 부서를 아래에 둔다.'))
    # 2. contents
    c=head('CONTENTS','목차',2)
    items=[('Ⅰ','추진 배경','문의는 늘었지만 처리 방식은 그대로'),('Ⅱ','현황 및 문제점','채널별 문의·처리 기간'),
           ('Ⅲ','개선 방안','창구 통합·자동 상향·답변 모음'),('Ⅳ','추진 일정 및 건의 사항','10월~1월 시범 운영, 승인 요청')]
    for i,(num,title,desc) in enumerate(items):
        y=160+i*112
        c+=t(num,64,y,80,'subhead accent')
        c+=f'<p data-pptx="text" data-href="#part-{i+1}" class="subhead" style="left:150px;top:{y+4}px;width:520px;">{title}</p>'
        c+=t(desc,700,y+12,516,'detail muted')+r(64,y+80,1152,1,'var(--line)')
    slides.append(slide('report',c,'목차. 로마 숫자 장 번호와 장 제목, 오른쪽에 그 장의 요지 한 줄. 장 제목을 누르면 그 장으로 간다(data-href="#part-1").'))
    # 3. background
    c=head('Ⅰ. 추진 배경','문의는 늘었지만 처리 방식은 3년째 같습니다',3,'자료: 상담 시스템 기록(2026. 1.~6.) · '+src)
    c+=message('접수 창구가 셋으로 나뉘어 같은 고객을 여러 번 응대하고, 처리 기간이 길어져 재문의가 늘고 있음')
    c+=bullets(['□ 문의량은 늘었지만 인력과 처리 방식은 그대로임',
                '  ○ 월 문의 **12,400건**(전년 대비 +21%), 상담 인력 18명은 동일',
                '    - 전화·메일·채팅이 따로 접수되어 같은 고객을 평균 1.6회 중복 응대',
                '  ○ 처리 기간 평균 **3.2일**, 재문의 비율 18%(전년 대비 +5%p)',
                '□ 처리 지연이 이탈로 이어지는 신호가 보임',
                '  ○ 처리 3일 초과 고객의 다음 분기 재구매율 **-9%p**',
                '  ○ 상담 만족도 3.6점(5점 만점)으로 2분기 연속 하락',
                '※ 재구매율은 같은 기간 처리 3일 이하 고객과 비교한 값'],64,232,1152,420,23,acc).split('\n',1)[1]
    slides.append(slide('report',c,'개조식 본문: pptkit html bullets. □는 판단, ○는 근거, -는 세부. 한 줄에 한 뜻, 숫자는 **로 강조.',
                        attrs=' id="part-1" data-section="Ⅰ. 추진 배경"'))
    # 4. status
    c=head('Ⅱ. 현황 및 문제점','채팅 문의가 절반을 넘었고, 처리도 가장 오래 걸립니다',4,'자료: 상담 시스템 기록(2026. 1.~6.) · '+src)
    c+=message('채팅 비중 54%, 평균 처리 3.6일: 늘어난 문의가 가장 느린 창구로 몰리고 있음')
    c+=t('(단위: 건, %, 일)',64,214,560,'caption muted','text-align:right')
    c+=grid(64,240,560,[28,24,20,28],[['채널','월 문의','비중','평균 처리'],['전화','3,100','25','1.8'],['메일','2,600','21','3.9'],
            ['채팅','6,700','54','3.6'],['합계','12,400','100','3.2']],num=(1,2,3),highlight=3)
    c+=t('월별 문의 건수(천 건)',680,214,536,'label muted')
    c+=chart('report-volume',664,240,552,300,['1월','2월','3월','4월','5월','6월'],[9.8,10.4,11.1,11.6,12.0,12.4],kind='column',color=acc,maxvalue=15,unit=5).replace(
        '"showValues": false','"showValues": false, "target": {"value": 10, "label": "처리 가능 10"}')
    c+=bullets(['○ 6개월 사이 문의 **+27%**, 증가분의 대부분이 채팅','○ 메일은 건수는 적지만 처리 기간이 가장 김(3.9일)'],64,560,1152,90,18,acc).split('\n',1)[1]
    slides.append(slide('report',c,'현황: 표에는 단위를 오른쪽 위에, 강조 행은 하나. 차트와 표의 숫자는 같은 자료에서. 아래에 읽는 법 두 줄.',
                        attrs=' id="part-2" data-section="Ⅱ. 현황 및 문제점"'))
    # 5. plan
    c=head('Ⅲ. 개선 방안','창구를 하나로 묶고, 3일이 넘는 문의는 자동으로 올립니다',5)
    c+=message('세 가지 과제로 평균 처리 기간을 3.2일에서 1.5일로 줄이는 것이 목표임')
    c+=grid(64,222,1152,[18,52,15,15],[['과제','주요 내용','담당','시기'],
            ['① 접수 창구 통합','○ 전화·메일·채팅을 한 화면에서 접수<br>○ 고객별 이전 문의 이력을 함께 표시','상담운영파트','10월'],
            ['② 자동 상향','○ 접수 후 3일이 지나면 담당 파트장에게 자동 알림<br>○ 상향 건은 주간 회의에서 원인 분류','상담운영파트','11월'],
            ['③ 답변 모음 정비','○ 자주 묻는 질문 120건을 표준 답변으로 정리<br>○ 채팅 첫 응답에 표준 답변 추천','고객지원파트','11~12월']])
    c+=r(64,500,1152,64,'var(--panel)')+t('목표',88,521,100,'label accent')
    c+=t('평균 처리 3.2일 → 1.5일 · 재문의 18% → 10% · 상담 만족도 3.6 → 4.0점',170,518,1030,'detail','font-weight:700')
    slides.append(slide('report',c,'개선 방안: 과제·내용·담당·시기를 한 표에. 목표는 측정할 수 있는 숫자로 표 아래 한 줄.',
                        attrs=' id="part-3" data-section="Ⅲ. 개선 방안"'))
    # 6. schedule and request
    c=head('Ⅳ. 추진 일정 및 건의 사항','10월부터 4개월 시범 운영 후 확대 여부를 정합니다',6)
    on='#C9D6EE'
    c+=grid(64,140,700,[34,16.5,16.5,16.5,16.5],[['과제','10월','11월','12월','1월'],['① 접수 창구 통합','','','',''],
            ['② 자동 상향','','','',''],['③ 답변 모음 정비','','','',''],['중간·결과 보고','','중간','','결과']],
            fills={(1,1):on,(1,2):on,(1,3):on,(1,4):on,(2,2):on,(2,3):on,(2,4):on,(3,2):on,(3,3):on})
    c+=t('기대 효과',64,416,300,'label accent')+r(64,446,700,1,'var(--line)')
    c+=bullets(['○ 중복 응대가 줄어 상담원 1인당 하루 처리 **+6건**','○ 3일 넘는 문의를 주간 단위로 원인별 관리',
                '○ 1월 결과로 전사 확대 여부를 숫자로 판단'],64,464,700,180,20,acc).split('\n',1)[1]
    c+=r(812,140,404,330,'var(--panel)','border:2px solid var(--accent)')
    c+=t('건의 사항',840,164,340,'subhead accent','font-size:26px!important')
    c+=bullets(['○ 시범 운영 예산 **1.2억 원** 승인','  - 통합 접수 도구 사용료 0.8억 원','  - 상담원 교육 0.4억 원',
                '○ 상담 인력 2명 재배치 협조','○ 12월 중간 보고 일정 확정'],840,222,350,230,20,acc).split('\n',1)[1]
    c+=t('※ 예산 세부 내역은 붙임 1 참조',812,486,404,'caption muted')
    slides.append(slide('report',c,'마무리: 왼쪽은 언제 무엇을, 오른쪽 상자는 결정권자에게 요청하는 것. 요청은 금액·인원·날짜로.',
                        attrs=' id="part-4" data-section="Ⅳ. 추진 일정 및 건의 사항"'))
    return slides


def lecture():
    """The `pptkit html init --design lecture` starter: a workshop session. Goals the learner can check, one idea with
    a contrast, an activity with what/how long/what to leave and a timer bar, a quiz whose answer appears on a click,
    and a close that recaps and points to the next session. The notes are written in the lecture delivery tone
    (references/delivery.md): [핵심], [질문], [클릭], [전환], with [메모] lines for the author. Course and names are fictional."""
    from pptkit.html_deco import deco, timer
    from pptkit.html_parts import qr
    acc = '#0F7B6C'
    src = '디자인 검증용 가상 수업'
    def head(label, title, n):
        return (t(label, 64, 40, 900, 'label accent') + t(title, 64, 70, 1152, 'title', tag='h2')
                + t('※ ' + src, 64, 676, 900, 'caption muted')
                + f'<p data-pptx="text" data-field="slide-number" class="caption muted" style="left:1104px;top:676px;width:112px;text-align:right">{n}</p>')
    def icon(name, x, y, size, color='var(--accent)'):
        return f'<i data-pptx="icon" data-icon="{name}" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px;color:{color}"></i>'
    slides = []
    # 1. cover
    c = deco('blob', 760, 90, 470, 470, acc, layers=2).split('\n', 1)[1] + deco('dots', 64, 560, 280, 96, acc).split('\n', 1)[1]
    c += t('워크숍 · 2차시 · 90분', 64, 168, 700, 'label accent')
    c += t('고객 인터뷰로<br>진짜 문제 찾기', 60, 206, 760, 'cover', tag='h1')
    c += t('질문 설계부터 인사이트 정리까지', 64, 372, 700, 'detail muted')
    c += r(64, 448, 120, 4, 'var(--accent)')
    c += t('운영 · 학습지원팀', 64, 470, 500, 'detail')
    slides.append(slide('lecture', c,
        '(약 1분)\n[핵심] 오늘 끝나면 고객 인터뷰 질문을 스스로 고쳐 쓸 수 있게 됩니다.\n'
        '지난 시간에 인터뷰 대상을 정했죠?\n[질문] 혹시 인터뷰를 해 봤는데 "좋아요"라는 답만 들은 분 계세요?\n[쉼]\n'
        '오늘 그 이유와 고치는 법을 다룹니다.\n[전환] 먼저 오늘 끝나면 무엇을 할 수 있는지 보겠습니다.\n'
        '[메모] 교육형 표지: 과정·차시·시간을 위에, 장식은 오른쪽 한 곳에만.'))
    # 2. goals
    c = head('오늘의 목표', '오늘 끝나면 할 수 있는 것', 2)
    goals = [('미래를 묻는 질문을 과거의 행동을 묻는 질문으로 바꿀 수 있다', '확인 · 활동 1'),
             ('인터뷰 답에서 행동과 의견을 구분할 수 있다', '확인 · 퀴즈'),
             ('인터뷰 한 건을 한 장의 메모로 정리할 수 있다', '확인 · 과제')]
    for i, (goal, check) in enumerate(goals):
        y = 196 + i * 140
        c += f'<div data-pptx="shape" style="left:64px;top:{y}px;width:72px;height:72px;background:var(--accent);border-radius:36px"></div>'
        c += f'<p data-pptx="text" class="subhead white" style="left:64px;top:{y + 14}px;width:72px;text-align:center">{i + 1}</p>'
        c += t(goal, 164, y + 6, 840, 'body', 'font-weight:700')
        c += t(check, 164, y + 48, 600, 'label muted')
        if i < 2:
            c += r(164, y + 108, 1052, 1, 'var(--line)')
    slides.append(slide('lecture', c,
        '(약 1분)\n[핵심] 목표는 세 가지이고, 모두 오늘 직접 해 봅니다.\n'
        '첫째는 질문을 고쳐 쓰는 것, 둘째는 답을 가려 듣는 것, 셋째는 한 장으로 정리하는 것입니다.\n'
        '각 목표 옆에 어디서 확인하는지 적어 두었습니다.\n[전환] 그럼 좋은 질문이 무엇인지부터 보겠습니다.\n'
        '[메모] 목표는 "~할 수 있다"로, 확인 방법(활동·퀴즈·과제)을 함께.'))
    # 3. concept: a contrast
    c = head('개념', '좋은 질문은 과거의 행동을 묻습니다', 3)
    for k, (tag, name, color, ex, why) in enumerate([
            ('피할 질문', 'x', '#C2410C', '"이런 기능이 있으면 쓰시겠어요?"', '미래와 의견을 물으면 대부분 "네"라고 답합니다'),
            ('좋은 질문', 'check', acc, '"지난번에 이 일을 할 때 어떻게 하셨어요?"', '실제로 한 일을 물으면 불편이 구체적으로 나옵니다')]):
        x = 64 + k * 588
        c += f'<div data-pptx="shape" style="left:{x}px;top:190px;width:564px;height:420px;background:var(--panel);border-radius:20px"></div>'
        c += icon(name, x + 36, 226, 40, color) + t(tag, x + 92, 230, 400, 'label', f'color:{color}')
        c += t(ex, x + 36, 300, 492, 'subhead')
        c += r(x + 36, 470, 492, 1, 'var(--line)') + t(why, x + 36, 494, 492, 'body muted')
    slides.append(slide('lecture', c,
        '(약 2분)\n[핵심] 미래를 물으면 의견이 나오고, 과거를 물으면 행동이 나옵니다.\n'
        '왼쪽 질문을 받으면 대부분 쓰겠다고 답합니다.\n그런데 실제로는 잘 쓰지 않습니다.\n[쉼]\n'
        '오른쪽처럼 지난번에 어떻게 했는지 물으면, 어디서 막혔는지가 나옵니다.\n'
        '[질문] 여러분이 준비한 질문 중에 "~하시겠어요?"로 끝나는 게 몇 개인가요?\n여기까지 괜찮으세요?\n'
        '[전환] 그럼 직접 바꿔 써 보겠습니다.\n[메모] 개념 장: 대비 두 칸, 예시는 큰 글씨로, 이유는 한 줄.'))
    # 4. activity with a timer
    c = head('활동 1', '내 질문 세 개를 과거형으로 바꿔 쓰기', 4)
    for k, (icon_name, label, body) in enumerate([('pencil', '무엇을', '준비한 질문 중 "~하시겠어요?" 세 개를 고릅니다'),
                                                  ('users', '어떻게', '둘씩 짝을 지어 서로의 질문을 과거의 행동으로 바꿉니다'),
                                                  ('file-text', '남길 것', '바꾼 질문 세 개를 활동지에 적어 냅니다')]):
        x = 64 + k * 392
        c += f'<div data-pptx="shape" style="left:{x}px;top:186px;width:368px;height:300px;background:var(--panel);border-radius:20px"></div>'
        c += icon(icon_name, x + 32, 218, 40) + t(label, x + 32, 278, 300, 'label accent')
        c += t(body, x + 32, 316, 304, 'body')
    c += timer(10, 64, 600, 1152, 14, acc, '활동 10분 · 둘씩 짝', 'click', '시간이 끝났습니다. 두 팀만 들어 볼게요').split('\n', 1)[1]
    slides.append(slide('lecture', c,
        '(약 1분)\n[핵심] 10분 동안 둘씩 짝을 지어 질문 세 개를 바꿔 씁니다.\n'
        '먼저 혼자 세 개를 고르고, 짝과 바꿔서 고쳐 주세요.\n다 쓰면 활동지에 적어 둡니다.\n'
        '[클릭] 지금부터 10분 시작합니다.\n[메모] 활동 장: 무엇을·어떻게·남길 것 세 칸과 타이머. 클릭하면 막대가 10분 동안 줄어든다.\n'
        '[전환] 시간이 끝나면 두 팀의 질문을 들어 보고, 퀴즈로 확인하겠습니다.'))
    # 5. quiz: the answer on a click
    c = head('확인', '어느 답이 "행동"일까요?', 5)
    options = [('A', '"그 앱 정말 편할 것 같아요."'), ('B', '"지난주엔 엑셀에 붙여 넣다가 두 번 틀렸어요."'),
               ('C', '"저는 원래 꼼꼼한 편이에요."'), ('D', '"이런 기능이 있으면 좋겠네요."')]
    for k, (letter, text) in enumerate(options):
        x, y = 64 + (k % 2) * 588, 190 + (k // 2) * 196
        right = letter == 'B'
        c += f'<div data-pptx="shape" style="left:{x}px;top:{y}px;width:564px;height:172px;background:var(--panel);border-radius:18px"></div>'
        if right:
            c += (f'<div data-pptx="shape" data-anim="fade" data-step="1" style="left:{x}px;top:{y}px;width:564px;height:172px;'
                  f'background:var(--surface);border:4px solid var(--accent);border-radius:18px"></div>')
        c += t(letter, x + 32, y + 28, 60, 'subhead accent') + t(text, x + 100, y + 34, 430, 'body')
        if right:
            c += (f'<p data-pptx="text" data-anim="fade" data-step="1" class="label accent" style="left:{x + 100}px;top:{y + 124}px;'
                  f'width:400px;">정답 · 실제로 한 일과 겪은 불편</p>')
    slides.append(slide('lecture', c,
        '(약 1분 30초)\n[핵심] 행동은 언제, 무엇을, 어떻게 했는지가 들어 있는 답입니다.\n'
        '[질문] 네 개 중에 행동을 말한 답은 무엇일까요? 손으로 알려 주세요.\n[쉼]\n'
        '[클릭] 정답은 B입니다. 지난주, 엑셀, 두 번 틀림이 모두 들어 있습니다.\n'
        'A와 D는 의견이고, C는 자기 평가입니다.\n[전환] 마지막으로 오늘 배운 것을 세 가지로 정리하겠습니다.\n'
        '[메모] 퀴즈 장: 정답 테두리와 정답 설명이 첫 클릭에 나온다(data-anim).'))
    # 6. recap and next
    c = head('정리', '오늘의 세 가지', 6)
    for i, text in enumerate(['미래를 묻지 말고 지난번의 행동을 묻는다', '답에서 의견과 행동을 나눠 적는다', '인터뷰 한 건은 한 장의 메모로 남긴다']):
        y = 188 + i * 96
        c += t(f'{i + 1}', 64, y, 60, 'subhead accent') + t(text, 140, y + 6, 700, 'body', 'font-weight:700')
    c += r(64, 500, 760, 1, 'var(--line)')
    c += t('다음 시간', 64, 524, 300, 'label accent') + t('인터뷰 메모를 묶어 문제 문장 만들기', 64, 556, 760, 'body')
    c += qr('https://example.com/survey', 1032, 196, 184, label='수업 설문 1분').split('\n', 1)[1]
    slides.append(slide('lecture', c,
        '(약 1분)\n[핵심] 오늘의 세 가지를 기억해 주세요: 지난번을 묻고, 행동을 가려 듣고, 한 장으로 남깁니다.\n'
        '다음 시간에는 오늘 메모를 묶어 문제 문장을 만듭니다.\n그 전까지 인터뷰 한 건을 해 오시면 됩니다.\n'
        '오른쪽 QR로 1분 설문을 부탁드립니다.\n[메모] 정리 장: 핵심 세 가지, 다음 차시, 설문 QR(주소는 실제 설문으로 바꾼다).'))
    return slides


def pitch():
    """The `pptkit html init --design pitch` starter: a seed-round investor deck in the usual order. Cover with one
    number, problem in three numbers, solution in three steps, market as TAM/SAM/SOM (pptkit html framework tam, its
    basis recomputed), unit economics as one equation, traction with a goal line and the last month highlighted,
    competition as a positioning map with crossed axes, team, roadmap and the ask with the use of funds. The notes
    are in the pitch delivery tone (references/delivery.md) with [Q]/[A] for the questions investors ask. The company,
    people and every number are fictional."""
    from pptkit.html_frameworks import framework
    acc = '#4F46E5'
    src = '모락(가상 회사) · 디자인 검증용 가상 자료'
    def head(label, title, n, source=src):
        return (t(label, 64, 40, 900, 'label accent') + t(title, 64, 70, 1152, 'title', tag='h2')
                + t(source, 64, 676, 1000, 'caption muted')
                + f'<p data-pptx="text" data-field="slide-number" class="caption muted" style="left:1104px;top:676px;width:112px;text-align:right">{n}</p>')
    def icon(name, x, y, size, color='var(--accent)'):
        return f'<i data-pptx="icon" data-icon="{name}" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px;color:{color}"></i>'
    def spec(key, x, y, w, h, data):
        data = {'font': 'Pretendard', 'fontSize': 16, 'labelColor': '#5B6170', 'gridColor': '#E2E3EE', **data}
        return (f'<div data-pptx="chart" data-source="{key}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div>'
                f'<script type="application/json" id="{key}">{json.dumps(data, ensure_ascii=False)}</script>')
    def part(fragment):
        return re.sub(r'<!--.*?-->\n?', '', fragment)
    def unit(text):  # the unit rides on the number's line, smaller
        return f'<span style="font-size:34px;letter-spacing:0">{text}</span>'
    slides = []
    # 1. cover: who, what, and one number
    c = t('SEED ROUND · 2026 · 가상 회사', 64, 64, 700, 'label accent')
    c += t('퇴근 후 20분,<br>저녁이 해결됩니다.', 60, 196, 780, 'cover', tag='h1')
    c += t('혼자·둘이 사는 가구를 위한 저녁 밀키트 구독 · 모락', 64, 400, 760, 'detail muted')
    c += r(64, 470, 120, 4, 'var(--accent)')
    c += t('투자 검토용 · 모든 회사·인물·수치는 가상입니다', 64, 640, 700, 'caption muted')
    c += r(880, 0, 400, 720, 'var(--accent)')
    c += t('TRACTION', 928, 236, 300, 'label white') + t('62%', 924, 270, 330, 'metric white')
    c += t('처음 산 고객의 4주 재구매율', 928, 410, 300, 'detail white')
    slides.append(slide('pitch', c,
        '(약 30초)\n[핵심] 퇴근 후 20분이면 저녁이 끝나는 구독, 모락입니다.\n'
        '혼자 또는 둘이 사는 가구는 저녁마다 배달과 장보기 사이에서 돈과 재료를 버립니다.\n'
        '[강조] 처음 산 고객 열 명 중 여섯 명이 한 달 안에 다시 샀습니다.\n[쉼]\n'
        '[전환] 먼저 이 가구들이 겪는 문제를 숫자로 보여 드리겠습니다.'))
    # 2. problem: three numbers and one voice
    c = head('01 / PROBLEM', '혼자 사는 저녁은 비싸고, 재료는 버려집니다', 2, '가상 설문 n=400 · 수도권 1~2인 가구 · 디자인 검증용 가상 자료')
    stats = [('배달 주문', '3.4', '회/주', '장보기 대신 배달을 고릅니다'), ('버리는 식재료', '32', '%', '산 재료의 3분의 1이 남습니다'),
             ('저녁 준비', '38', '분', '장보기를 빼고도 이만큼 걸립니다')]
    for i, (label, value, u, desc) in enumerate(stats):
        x = 64 + i * 392
        c += t(label, x, 196, 340, 'label muted') + t(value + unit(' ' + u), x - 4, 226, 348, 'metric accent')
        c += r(x, 380, 344) + t(desc, x, 400, 344, 'detail')
    c += r(64, 514, 1152, 112, 'var(--panel)')
    c += t('“장을 보면 반은 버리고, 배달은 매번 2만 원이 넘어요.”', 96, 538, 1000, 'subhead')
    c += t('가상 인터뷰 응답 · 30대 1인 가구', 96, 592, 700, 'caption muted')
    slides.append(slide('pitch', c,
        '[핵심] 혼자 사는 사람의 저녁은 비싸고, 재료는 버려집니다.\n'
        '설문에 답한 사람들은 일주일에 세 번 넘게 배달을 시킵니다.\n'
        '장을 봐도 산 재료의 3분의 1을 버립니다.\n'
        '[강조] 가장 큰 불만은 돈보다 버리는 재료였습니다.\n'
        '[Q] 설문 대상은 누구인가요?\n[A] 수도권 1~2인 가구 400명입니다. 견본의 숫자는 가상입니다.\n'
        '[전환] 그래서 저희는 필요한 만큼만 보내기로 했습니다.'))
    # 3. solution: three steps
    c = head('02 / SOLUTION', '필요한 만큼만 담고, 20분 레시피로 끝냅니다', 3)
    steps = [('list-checks', '고르기', '일요일까지 이번 주 저녁 3~5끼를 고릅니다'), ('truck', '받기', '월·목 새벽, 1~2인분으로 손질해 보냅니다'),
             ('cooking-pot', '20분 조리', '카드 한 장 레시피로 영상 없이 따라 합니다')]
    for i, (ico, title, desc) in enumerate(steps):
        x = 64 + i * 392
        c += r(x, 196, 344, 300, 'var(--panel)') + icon(ico, x + 32, 228, 56)
        c += t(f'0{i + 1}', x + 264, 232, 48, 'label muted', 'text-align:right')
        c += t(title, x + 32, 316, 280, 'subhead') + t(desc, x + 32, 376, 280, 'detail muted')
        if i < 2:
            c += icon('chevron-right', x + 352, 326, 32, 'var(--muted)')
    c += r(64, 540, 1152) + t('기존 밀키트', 64, 572, 200, 'label muted') + t('2~4인분 · 남는 재료가 생김', 210, 568, 380, 'detail muted')
    c += t('모락', 640, 572, 120, 'label accent') + t('1~2인분 · 한 끼에 다 씀', 740, 568, 476, 'detail')
    slides.append(slide('pitch', c,
        '[핵심] 적은 양으로 손질해 보내고, 조리는 20분으로 끝냅니다.\n'
        '고객은 일요일까지 이번 주 저녁을 고릅니다.\n'
        '재료는 새벽에 손질된 상태로 도착합니다.\n'
        '레시피는 카드 한 장이라 영상 없이 따라 합니다.\n'
        '[강조] 그래서 남는 재료가 거의 없습니다.\n'
        '[전환] 이 해결책이 얼마나 큰 시장을 겨냥하는지 보겠습니다.'))
    # 4. market: TAM / SAM / SOM with the basis recomputed
    c = head('03 / MARKET', '수도권 1~2인 가구만으로 1.8조 원 시장입니다', 4, '가구 수·지출은 공개 통계로 바꿔 넣으세요 · 디자인 검증용 가상 자료')
    c += part(framework('tam', ['TAM|12조 원|국내 신선식품 온라인 시장', 'SAM|1.8조 원|수도권 1~2인 가구의 식재료 온라인 구매|420만 가구 × 연 43만 원',
                                'SOM|540억 원|3년 안에 가져올 몫|SAM × 3%'], 64, 168, 1152, 480, acc))
    slides.append(slide('pitch', c,
        '[핵심] 저희가 노리는 유효 시장은 1.8조 원입니다.\n'
        '국내 신선식품 온라인 전체가 전체 시장(TAM)입니다.\n'
        '그중 수도권의 혼자 또는 둘이 사는 가구가 유효 시장(SAM)입니다.\n'
        '[강조] 3년 안에 그 3%를 수익 시장(SOM)으로 가져옵니다.\n'
        '[메모] 가구 수와 연 지출은 공개 통계로 바꾸고 출처를 단다. framework tam이 곱셈 근거를 다시 계산한다.\n'
        '[전환] 이 시장에서 박스 하나가 얼마를 남기는지 보겠습니다.'))
    # 5. business model: one box as an equation (a chart-free slide between the market and the traction charts)
    c = head('04 / BUSINESS MODEL', '박스 하나에 공헌이익 6,800원이 남습니다', 5)
    terms = [('객단가', '32,000', '1인분 8,000원 × 4끼'), ('식재료 원가', '19,500', '원가율 61%'),
             ('배송·포장', '5,700', '주 2회 묶음 배송'), ('공헌이익', '6,800', '박스 1개당')]
    for i, (label, value, note) in enumerate(terms):
        x, last = 64 + i * 300, i == len(terms) - 1
        c += r(x, 196, 252, 196, 'var(--accent)' if last else 'var(--panel)')
        tone = ' white' if last else ''
        c += t(label, x + 24, 220, 204, 'label' + (tone or ' muted')) + t(value, x + 22, 262, 210, 'title' + (tone or ' accent'))
        c += t('원', x + 24, 318, 204, 'detail' + tone) + t(note, x + 24, 350, 210, 'caption' + (tone or ' muted'))
        if not last:
            c += t('=' if i == 2 else '−', x + 252, 268, 48, 'subhead muted', 'text-align:center')
    for i, (label, text) in enumerate([('가격', '배달 한 끼보다 싼 1인분 8,000원'), ('구독', '주 단위 결제 · 언제든 건너뛰기'),
                                       ('원가 계획', '공동 구매로 원가율 61% → 55%')]):
        x = 64 + i * 392
        c += r(x, 460, 344) + t(label, x, 486, 344, 'label accent') + t(text, x, 520, 344, 'body')
    slides.append(slide('pitch', c,
        '[핵심] 박스 하나를 팔면 6,800원이 남습니다.\n'
        '객단가에서 원가와 배송·포장비를 빼면 이 숫자가 나옵니다.\n'
        '[강조] 원가는 공동 구매로 더 낮춥니다.\n'
        '가격은 1인분 8,000원으로 배달보다 쌉니다.\n'
        '[Q] 배송비가 오르면 어떻게 되나요?\n[A] 주 2회 묶음 배송이라 배송비 비중이 고정돼 있습니다.\n'
        '[전환] 이 구조가 실제로 팔리는지 숫자로 보여 드리겠습니다.'))
    # 6. traction: goal line, last month highlighted
    c = head('05 / TRACTION', '6개월 만에 구독자가 4.1배가 됐습니다', 6)
    c += spec('pitch-traction', 48, 160, 820, 470, {'type': 'column', 'categories': ['1월', '2월', '3월', '4월', '5월', '6월'],
              'series': [{'name': '구독자(천 명)', 'values': [1.2, 1.6, 2.1, 2.8, 3.6, 4.9], 'color': acc}], 'numberFormat': '0.0',
              'maxValue': 8, 'majorUnit': 2, 'showValues': True, 'highlight': '6월', 'callouts': {'6월': '4.9천 명'},
              'target': {'value': 6, 'label': '연말 목표 6천 명'}, 'source': '디자인 검증용 가상 자료'})
    c += r(916, 168, 2, 450)
    c += t('4주 재구매율', 960, 176, 256, 'label muted') + t('62%', 956, 206, 260, 'metric accent')
    c += r(960, 352, 256) + t('CAC 회수 기간', 960, 384, 256, 'label muted') + t('4.2' + unit(' 개월'), 956, 414, 260, 'metric accent')
    slides.append(slide('pitch', c,
        '[핵심] 6개월 만에 구독자가 4.1배로 늘었습니다.\n'
        '광고보다 지인 추천으로 들어온 고객이 더 많습니다.\n'
        '[강조] 처음 산 고객 열 명 중 여섯 명이 한 달 안에 다시 샀습니다.\n'
        '고객 획득 비용(CAC)은 넉 달 남짓이면 회수됩니다.\n'
        '[Q] 성장이 광고비 덕분은 아닌가요?\n[A] 신규 고객의 절반 이상이 추천 코드로 들어왔습니다.\n'
        '[전환] 그렇다면 왜 다른 회사는 이 자리에 없을까요?'))
    # 7. competition: positioning with crossed axes
    c = head('06 / COMPETITION', '싸고 빨리 먹는 자리는 비어 있습니다', 7)
    c += spec('pitch-map', 48, 160, 780, 480, {'type': 'scatter', 'xLabel': '1인분 가격(원)', 'yLabel': '준비 시간(분)',
              'xMin': 4000, 'xMax': 16000, 'xStep': 4000, 'yMin': 0, 'yMax': 60, 'yStep': 20, 'xFormat': '#,##0', 'cross': [10000, 30],
              'series': [{'name': '다른 선택지', 'points': [[14000, 8], [11500, 35], [6000, 52], [9000, 44]],
                          'labels': ['배달 앱', '2~4인 밀키트', '장보기', '반찬 구독'], 'color': '#9CA3AF'},
                         {'name': '모락', 'points': [[8000, 20]], 'labels': ['모락'], 'color': acc}], 'source': '디자인 검증용 가상 자료'})
    for i, (label, text) in enumerate([('우리 자리', '1인분 1만 원 아래, 준비 20분 안쪽'), ('왜 비어 있나', '적은 양 손질은 물류비가 커서 다들 피했습니다'),
                                       ('우리 답', '주 2회 묶음 배송과 공용 손질 라인')]):
        y = 176 + i * 150
        c += t(label, 876, y, 340, 'label accent') + t(text, 876, y + 34, 340, 'detail')
    slides.append(slide('pitch', c,
        '[핵심] 싸고 빨리 먹는 자리가 비어 있습니다.\n'
        '배달 앱은 빠르지만 비쌉니다.\n'
        '장보기는 싸지만 시간이 오래 걸립니다.\n'
        '[강조] 적은 양 손질은 물류비가 커서 다른 회사들이 피해 왔습니다.\n'
        '저희는 묶음 배송으로 이 비용을 나눕니다.\n'
        '[전환] 이 일을 해낼 팀을 소개합니다.'))
    # 8. team
    c = head('07 / TEAM', '식품 유통·새벽 배송·주문 시스템을 해 본 세 사람', 8, '등장 인물과 경력은 모두 가상입니다')
    team = [('한', '한지우', 'CEO', '식품 유통 MD 8년', '산지 직매입 120곳 운영'), ('서', '서도윤', 'COO', '새벽 배송 센터 운영 6년', '하루 1만 건 출고 관리'),
            ('윤', '윤서아', 'CTO', '주문·재고 시스템 개발 7년', '수요 예측 모델 운영')]
    for i, (initial, name, role, one, two) in enumerate(team):
        x = 64 + i * 392
        c += f'<div data-pptx="shape" style="left:{x}px;top:184px;width:120px;height:120px;border-radius:50%;background:var(--panel)"></div>'
        c += t(initial, x, 214, 120, 'subhead accent', 'text-align:center')
        c += t(role, x, 336, 300, 'label accent') + t(name, x, 364, 300, 'subhead')
        c += r(x, 428, 320) + t(one, x, 446, 320, 'detail') + t(two, x, 480, 320, 'detail muted')
    c += r(64, 560, 1152, 72, 'var(--panel)') + t('자문', 92, 584, 100, 'label accent')
    c += t('외식 프랜차이즈 메뉴 개발 셰프 · 콜드체인 물류 컨설턴트', 196, 580, 980, 'detail')
    slides.append(slide('pitch', c,
        '[핵심] 식품 유통, 새벽 배송, 주문 시스템을 직접 해 본 세 사람입니다.\n'
        '대표는 식품 유통에서 산지 매입을 오래 맡았습니다.\n'
        '운영 책임자는 새벽 배송 센터를 운영했습니다.\n'
        '개발 책임자는 주문과 재고 시스템을 만들었습니다.\n'
        '[메모] 인물과 경력은 가상이다. 실제 팀으로 바꾼다.\n'
        '[전환] 이 팀이 다음 18개월 동안 할 일을 보여 드리겠습니다.'))
    # 9. roadmap
    c = head('08 / ROADMAP', '18개월 안에 구독자 2만 명, 월 흑자', 9)
    c += r(64, 300, 1152, 3, 'var(--line)')
    plan = [('2026 3Q', '서울 전역 배송', '배송 권역 4개 → 25개 구'), ('2026 4Q', '공동 구매', '원가율 61% → 55%'),
            ('2027 1Q', '경기 남부 확장', '두 번째 손질 센터'), ('2027 2Q', '구독자 2만 명', '월 공헌이익 흑자')]
    for i, (when, what, how) in enumerate(plan):
        x = 64 + i * 296
        last = i == len(plan) - 1
        c += f'<div data-pptx="shape" style="left:{x}px;top:{291}px;width:20px;height:20px;border-radius:50%;background:{"var(--accent)" if last else "var(--surface)"};border:3px solid var(--accent)"></div>'
        c += t(when, x, 236, 260, 'label accent') + t(what, x, 336, 270, 'subhead') + t(how, x, 392, 270, 'detail muted')
    c += r(64, 500, 1152, 128, 'var(--panel)') + t('검증할 가설', 92, 524, 300, 'label accent')
    c += t('적은 양 손질 비용은 주 2회 묶음 배송으로 회수된다 · 추천 유입이 광고 유입보다 오래 남는다', 92, 560, 1090, 'detail')
    slides.append(slide('pitch', c,
        '[핵심] 18개월 안에 구독자 2만 명과 월 흑자를 만듭니다.\n'
        '올해 하반기에 서울 전역으로 배송을 넓힙니다.\n'
        '연말에는 공동 구매로 원가율을 낮춥니다.\n'
        '[강조] 내년 상반기에 경기 남부로 확장하고 흑자로 돌아섭니다.\n'
        '[전환] 이 계획에 필요한 자금을 말씀드리겠습니다.'))
    # 10. the ask and the use of funds
    c = head('09 / THE ASK', '시드 15억 원으로 18개월을 갑니다', 10)
    c += spec('pitch-funds', 48, 160, 600, 470, {'type': 'doughnut', 'categories': ['제품·손질 센터', '마케팅', '물류·운영 인력'],
              'series': [{'name': '자금 사용처(억 원)', 'values': [6, 5.25, 3.75]}], 'colors': [acc, '#A5A1F2', '#C9CBD6'],
              'legend': 'right', 'hole': 62, 'source': '디자인 검증용 가상 자료'})
    c += r(700, 168, 2, 450)
    c += t('ROUND', 744, 176, 300, 'label accent') + t('15' + unit(' 억 원 · 시드'), 740, 206, 476, 'metric accent')
    c += r(744, 372, 472) + t('다음 단계', 744, 400, 300, 'label accent')
    c += t('7월 첫 미팅 → 8월 실사 자료 공유<br>→ 9월 클로징', 744, 436, 472, 'body')
    c += t('invest@morak.example (가상)', 744, 560, 472, 'detail muted')
    slides.append(slide('pitch', c,
        '[핵심] 시드 15억 원으로 18개월을 갑니다.\n'
        '자금의 대부분은 제품과 마케팅에 씁니다.\n'
        '[강조] 다음 달 첫 미팅에서 실사 자료를 드리겠습니다.\n'
        '투자를 검토해 주시면 함께 저녁 시장을 바꾸겠습니다.'))
    return slides


def working_artifacts():
    """Reusable native objects, with proposed forms visibly distinguished from facts."""
    slides=[]
    c=folio('SERVICE / USEFUL OBJECTS',1,'제안 양식 · 생활 수선 프로그램 예제 / 실제 운영 자료가 아닙니다')
    c+=t('고쳐 쓰는<br>첫 주말.',60,168,540,'',
         'font-size:78px;font-weight:700;line-height:1.18;letter-spacing:-2.5px',tag='h1')
    c+=t('안내지를 따라 시작하고,<br>기록지에 다음 시도를 남깁니다.',64,400,510,'body muted')
    c+=r(64,548,74,4,'var(--accent)')+t('받는 것에서 시작하는 서비스 소개',64,577,520,'detail')
    # Place the rear sheet's text outside the foreground sheet's footprint.
    c+=r(640,122,318,410,'#F4F7F7')+r(640,122,318,12,'#C9F46A')
    c+=t('01 / 처음 받는 안내',664,158,264,'label','color:#14212D')
    c+=t('첫 수선<br>안내지',664,211,264,'',
         'font-size:42px;font-weight:700;line-height:1.2;color:#14212D')
    c+=r(664,332,264,1,'#C5CFD1')
    for y,number,copy in [(356,'1','고칠 부분 살피기'),(412,'2','도구 사용법 익히기'),(468,'3','강사와 함께 시도하기')]:
        c+=t(number,664,y,28,'label','color:#53696F')
        c+=t(copy,702,y-3,224,'detail','color:#14212D')
    c+=r(940,290,276,328,'#C9F46A')
    c+=t('02 / 사용하며 쓰는 기록',964,322,228,'label','color:#14212D')
    c+=t('나의 수선 기록',964,373,228,'',
         'font-size:28px;font-weight:700;line-height:1.3;color:#14212D')
    for y,label in [(434,'오늘 고친 부분'),(513,'다음에 해 볼 것')]:
        c+=t(label,964,y,228,'detail','color:#14212D')+r(964,y+43,228,1,'#779B4A')
    slides.append(slide('product service',c,'앱 화면이 없는 대면 서비스. 안내지와 기록지를 편집 가능한 도형·글자로 제안한다. 문구는 운영자가 실제 과정에 맞게 수정한다.'))

    c=folio('LEARNING / WORKSHEET',2,'제안 양식 + 가상 작성 예시 · 실제 회의 기록이 아닙니다')
    c+=t('원문 옆에서<br>사실을<br>확인합니다.',60,152,476,'',
         'font-size:62px;font-weight:700;line-height:1.22;letter-spacing:-2px',tag='h2')
    c+=t('검토 기준을 설명하는 대신<br>한 문장을 직접 고쳐 봅니다.',64,426,450,'body muted')
    c+=r(64,563,72,4,'var(--accent)')+t('회의 메모 정리 / 실습 장면',64,591,430,'label')
    c+=r(564,124,652,498,'#FFFFFF')
    c+=t('사실 확인 워크시트',596,154,530,'subhead')
    c+=t('원문 → 요약 → 검토 → 수정',596,208,580,'detail muted')
    c+=r(596,252,588,2,'#D8492C')
    c+=t('원문',596,278,92,'label accent')
    c+=t('“일정은 금요일에 다시 논의합시다.”',712,273,470,'detail')
    c+=t('AI 요약',596,334,104,'label accent')
    c+=t('“금요일 출시를 확정했다.”',712,329,470,'detail')
    c+=r(596,386,588,1,'#DDD8CD')
    c+=t('무엇을 확인하나요?',596,408,540,'detail','font-weight:700')
    c+=t('확정 여부 / 날짜의 의미 / 원문에 없는 추정',596,448,580,'detail muted')
    c+=t('수정한 문장',596,507,540,'label accent')
    c+=r(596,580,588,1,'#B5AEA1')
    slides.append(slide('editorial',c,'가상 예시임을 표시한다. 수정란은 참가자가 채운다. 실제 교육에서는 사용자 원문과 검토 목적에 맞춰 항목을 바꾼다.'))

    c=folio('OPERATIONS / DECISION GATE',3,'운영 조건표 템플릿 · 수치·일정·담당자는 실제 기획에 맞게 입력')
    c+=t('시작 조건이 충족되면<br>실행으로 넘어갑니다.',64,126,1090,'title',tag='h2')
    c+=table(64,287,1152,[22,41,37],[
        ['시작 조건','확인할 자료','미충족 시 조치'],
        ['모집 기준 충족','확정 인원 / 최소 운영 인원','발주 전 모집 연장 여부 결정'],
        ['공간·담당 확보','장소 예약 / 진행자 배정','일정 조정 후 참가자 안내'],
        ['비용 범위 확인','수량 × 단가 + 부대 비용','필수 물량부터 범위 조정'],
    ],height=272)
    c+=t('확인 시점: 발주·모집 확정 전',64,594,560,'detail','font-weight:700')
    c+=t('결정 담당: 운영 책임자 지정',704,594,512,'detail muted','text-align:right')
    slides.append(slide('strategy',c,'최소 인원이나 예산 상한을 임의로 정하지 않는다. 운영안에서 정한 조건과 담당자를 이 표에 연결한다. 표 셀은 PowerPoint에서도 편집 가능하다.'))
    return slides


def devices():
    """Product screens in native device frames (pptkit html device) and icon badges, on the strategy tokens."""
    import sys
    sys.path.insert(0, str(SYSTEM.parents[2]))
    from pptkit.html_parts import browser, laptop, phone
    slides=[]
    c=folio('PRODUCT / DEVICE MOCKUPS',1,'화면: assets/ui-dashboard.png · ui-mobile.png (견본용 가상 서비스) · 기기 틀은 편집형 도형')
    c+=t('같은 서비스를<br>책상과 현장에서.',64,150,430,'title',tag='h2')
    c+=t('웹 대시보드에서 전체 현황을 보고,<br>모바일에서 바로 처리합니다.',64,300,400,'body muted')
    c+=r(64,430,56,4,'var(--accent)')+t('pptkit html device laptop · phone',64,456,400,'label muted')
    c+=laptop(520,126,560,'../assets/ui-dashboard.png','3분기 운영 현황 대시보드(가상 서비스)')
    c+=phone(1012,236,392,'../assets/ui-mobile.png','모바일 오늘의 현황 화면(가상 서비스)').replace('<img ','<img data-overlap ')  # laid over the laptop on purpose
    slides.append(slide('strategy',c,'기기 틀은 도형, 화면은 그림이다. 스크린숏만 바꾸면 그대로 재사용한다.'))
    c=folio('PRODUCT / ONE SCREEN, THREE JOBS',2,'화면: assets/ui-dashboard.png (견본용 가상 서비스) · 아이콘: Lucide')
    c+=t('한 화면에서 세 가지를 끝냅니다',64,104,1100,'title',tag='h2')
    c+=browser(64,192,700,700*900/1440+30,'../assets/ui-dashboard.png','운영 현황 대시보드(가상 서비스)','app.example.com/dashboard')
    for k,(icon,head,desc) in enumerate([('gauge','지표를 한눈에','매출·고객·전환·이탈을 첫 화면에'),
                                         ('bell-ring','이상 징후 알림','목표를 벗어나면 담당자에게'),
                                         ('file-chart-column','보고서 자동 생성','회의 자료를 버튼 하나로')]):
        y=222+k*142
        c+=r(820,y,56,56,'var(--panel)',"border-radius:28px")
        c+=f'<i data-pptx="icon" data-icon="{icon}" style="left:834px;top:{y+14}px;width:28px;height:28px;color:var(--accent)"></i>'
        c+=t(head,900,y-2,320,'subhead','font-size:26px!important')+t(desc,900,y+40,320,'detail muted')
    slides.append(slide('strategy',c,'기능 설명은 화면 하나와 짧은 문장 세 개로. 아이콘은 항목을 구별하는 데만 쓴다.'))
    return slides


def schedule_org():
    """추진 일정 and 추진 체계 from small tables (pptkit html gantt / org), on the strategy tokens."""
    import pandas as pd
    from pptkit.html_diagrams import gantt, org
    plan=pd.DataFrame([
        ['1단계 준비','요구사항 정리','2027-01-04','2027-01-29','기획팀',''],['1단계 준비','업체 선정','2027-01-18','2027-02-19','구매팀',''],
        ['1단계 준비','착수 보고','2027-02-24','2027-02-24','PMO','Y'],['2단계 구축','시스템 설계','2027-03','2027-04','개발팀',''],
        ['2단계 구축','개발·연동','2027-04-15','2027-07-31','개발팀',''],['2단계 구축','중간 보고','2027-06-10','2027-06-10','PMO','Y'],
        ['3단계 확산','시범 운영','2027-08','2027-09','운영팀',''],['3단계 확산','전사 확산','2027-10','2027-12','운영팀',''],
        ['3단계 확산','완료 보고','2027-12-15','2027-12-15','PMO','Y']],columns=['구분','과제','시작','종료','담당','마일스톤'])
    team=pd.DataFrame([['김민준','추진단장(전무)',''],['기획분과','분과장 이서연','김민준'],['구축분과','분과장 박도윤','김민준'],
        ['운영분과','분과장 최지우','김민준'],['품질분과','분과장 정하은','김민준'],['요구사항 관리','2명','기획분과'],
        ['일정·위험 관리','1명','기획분과'],['설계','3명','구축분과'],['개발·연동','6명','구축분과'],['데이터 이관','2명','구축분과'],
        ['교육·변화관리','2명','운영분과'],['현장 지원','4명','운영분과'],['테스트','3명','품질분과'],['보안 점검','1명','품질분과']],
        columns=['이름','직책','상위'])
    c=folio('PLAN / SCHEDULE',1,'pptkit html gantt plan.csv · 가상 일정 예시')
    c+=t('1년 안에 준비·구축·확산을 마칩니다',64,92,1100,'title',tag='h2')
    c+=gantt(plan,64,176,1152,470,today='2027-03-20',accent='#164F46')
    slides=[slide('strategy',c,'구분별 색, 막대는 기간, 점은 마일스톤. 오늘 선은 --today로 넣는다. 날짜는 CSV에서 고친다.')]
    c=folio('PLAN / GOVERNANCE',2,'pptkit html org team.csv · 가상 조직 예시')
    c+=t('추진단 아래 4개 분과가 역할을 나눕니다',64,92,1100,'title',tag='h2')
    c+=org(team,64,178,1152,470,accent='#164F46')
    slides.append(slide('strategy',c,'맨 위 1명(조직), 분과는 가로, 팀원은 분과 아래 세로. 상위 열 이름이 목록에 있어야 한다.'))
    return slides


def diagrams():
    """pptkit html diagram: six everyday business diagrams on the strategy tokens, all native shapes and text."""
    from pptkit.html_diagrams import diagram
    acc='#164F46'
    specs=[('PROCESS','네 단계로 전사 확산까지 갑니다','process',
            ['조사|현황과 문제 정의','설계|대안 비교·선정','구축|개발과 연동','확산|전사 적용과 안정화'],dict(top=230)),
           ('FUNNEL','방문자 100명 중 5명이 결제합니다','funnel',['방문|12,000','회원가입|3,200','체험 시작|1,450','결제|640'],dict(top=176,height=440)),
           ('TIMELINE','창업 7년, 매출 1,300억 원 기업으로','timeline',
            ['2019|창업','2021|시리즈 A|투자 50억 원','2023|해외 진출|베트남·일본 법인','2025|매출 1,000억 원','2026|1,321억 원|사상 최대'],dict(top=250)),
           ('PYRAMID','비전부터 실행까지 한 줄로 연결합니다','pyramid',
            ['비전|지역 1위 생활 서비스','전략|구독 전환·지역 확장','과제|영업 인력 증원·채널 정비','실행|분기별 성과 점검'],dict(top=176,height=460)),
           ('MATRIX','효과가 크고 쉬운 과제부터 합니다','matrix',
            ['결제 흐름 개선|82|78','온보딩 개편|64|58','추천 기능|78|30','전면 재설계|25|80','알림 문구 수정|35|30'],
            dict(top=170,height=470,x_label='실행 용이성',y_label='효과',quadrants='검토,우선 추진,보류,빠른 개선')),
           ('CYCLE','계획부터 개선까지 분기마다 돕니다','cycle',['계획|목표·지표 설정','실행|과제 추진','점검|분기 리뷰','개선|다음 분기 반영'],dict(top=160,height=480))]
    slides=[]
    for n,(label,title,kind,items,opt) in enumerate(specs,1):
        c=folio(f'DIAGRAM / {label}',n,f'pptkit html diagram {kind} · 가상 예시')
        c+=t(title,64,92,1100,'title',tag='h2')
        c+=diagram(kind,items,accent=acc,**opt)
        slides.append(slide('strategy',c,f'{kind}: 항목은 "라벨|설명". 모든 요소가 PowerPoint 도형·글 상자다.'))
    from pptkit.html_diagrams import pictogram, harvey, rating, progress
    c=folio('DIAGRAM / INFOGRAPHIC',len(specs)+1,'pptkit html infographic · 가상 예시')
    c+=t('이용자 10명 중 7명이 다시 찾습니다',64,92,1100,'title',tag='h2')
    c+=pictogram('7/10',left=64,top=190,size=52,accent=acc,label='재방문 이용자 70%')
    c+=t('기능 충족도',760,176,400,'label')
    for i,(name,vals) in enumerate([('예약',[100,75]),('결제',[75,50]),('정산',[25,100])]):
        c+=t(name,760,222+i*52,120,'body')
        c+=harvey(vals,left=880,top=218+i*52,size=34,gap=30,accent=acc)
    c+=t('당사 · 경쟁사',880,378,300,'caption')
    c+=t('앱 평점',760,430,400,'label')
    c+=rating(4.5,left=760,top=470,size=36)
    c+=progress(72,left=64,top=360,width=560,accent=acc,label='목표 달성률')
    c+=pictogram('3/20',left=64,top=550,size=30,cols=20,icon='user-round',accent='#B54034',label='20명 중 3명이 이탈')
    slides.append(slide('strategy',c,'infographic: 사람 아이콘·하비 볼·별점·진행 막대. 모두 PowerPoint 도형·아이콘이다.'))
    from pptkit.html_diagrams import flow
    rows=[('요청 시작','신청자','','시작'),('구매 요청서 작성','신청자','',''),('요청 검토','팀장','',''),
          ('예산 범위 안인가?','팀장','예:구매 진행, 아니오:재무 검토','판단'),
          ('재무 검토','재무팀','승인:구매 진행, 반려:구매 요청서 작성','판단'),
          ('구매 진행','구매팀','',''),('납품 검수','신청자','',''),('완료','구매팀','','끝')]
    c=folio('DIAGRAM / FLOW',len(specs)+2,'pptkit html flow · 가상 예시')
    c+=t('구매 요청은 네 부서를 거쳐 완료됩니다',64,92,1100,'title',tag='h2')
    c+=flow([dict(zip(('label','lane','next','kind'),r)) for r in rows],top=176,height=470,accent=acc)
    slides.append(slide('strategy',c,'flow: CSV(단계·담당·다음·종류). 화살표는 상자에 붙은 연결선이라 PowerPoint에서 상자를 옮기면 따라온다.'))
    return slides


def frameworks():
    """pptkit html framework: planning frameworks on the strategy tokens (virtual content)."""
    from pptkit.html_frameworks import framework
    acc='#164F46'
    specs=[
     ('SWOT','지역 밀착형 구독 서비스의 현재 위치','swot',[
       '[상] 전국 120개 매장의 픽업 거점; 재구매율 62%; 지역 생산자 직거래 계약',
       '[상] 앱 첫 화면 이탈률 48%; [중] 수도권 밖 인지도 낮음; 배송 마감 시간 이른 편',
       '[+] 1인 가구 증가; [+] 지자체 로컬푸드 지원 사업; 새벽 배송 경쟁사의 가격 인상',
       '[-] 대형 플랫폼의 지역 진출; 농산물 가격 변동; [!] 개인정보 규제 강화']),
     ('TOWS','SWOT에서 네 갈래 전략을 끌어냅니다','tows',[
       '픽업 거점 120곳; 재구매율 62%','앱 이탈률 48%; 수도권 밖 인지도','1인 가구 증가; 로컬푸드 지원','플랫폼 진출; 규제 강화',
       '거점을 1인 가구 픽업 허브로; 지자체 협약 확대','간편 가입으로 이탈 줄이기; 지역 커뮤니티 홍보',
       '산지 이력으로 플랫폼과 차별화','개인정보 최소 수집 설계; 적자 지역 철수 기준']),
     ('3C','고객·자사·경쟁사를 한 장에서 비교합니다','3c',[
       '30~40대 맞벌이 가구; 주 2회 이상 장보기; 신선도와 산지를 중시',
       '지역 생산자 210곳과 직거래; 당일 수확 당일 배송; 소량 묶음 구성',
       '대형 플랫폼: 가격·품목 우위; 동네 마트: 접근성 우위; 산지 정보는 약함']),
     ('3C VENN','세 관점이 겹치는 곳에 핵심 성공 요인이 있습니다','3c',[
       '30~40대 맞벌이; 신선도 중시','생산자 210곳; 당일 배송','플랫폼: 가격 우위; 마트: 접근성','핵심 성공 요인|산지 신뢰; 소량 구성']),
     ('4P','가을 시즌 실행 계획','4p',[
       '제철 꾸러미 3종; 1인 가구용 소용량','첫 달 30% 할인; 정기 구독 10% 상시 할인',
       '매장 픽업 120곳; 수도권 새벽 배송','지역 맘카페 체험단; 생산자 인터뷰 콘텐츠']),
     ('PEST','외부 환경 변화','pest',[
       '로컬푸드 지원 조례 확대; 공공 급식 지역 식재료 비율 상향','물가 상승률 둔화; 외식비 부담으로 집밥 수요 증가',
       '1인 가구 비중 35% 돌파; 친환경 소비 관심 증가','산지 이력 추적 기술 보급; 냉장 물류 비용 하락']),
     ('FIVE FORCES','산업 구조: 구매자의 교섭력이 가장 큽니다','5forces',[
       '[상] 플랫폼 3사와 지역 업체 다수가 경쟁; 가격 할인 경쟁 심화','[중] 초기 물류 투자 부담 큼; 지역 생산자 확보가 진입 장벽',
       '[하] 동네 마트·전통 시장; 밀키트','[하] 지역 생산자 분산; 계약 재배로 교섭력 약화','[상] 전환 비용 낮음; 가격 비교 쉬움']),
     ('BUSINESS MODEL CANVAS','지역 생산자와 1인 가구를 잇는 구조','bmc',[
       '지역 농협; 냉장 물류사; 지자체','산지 발굴; 품질 검수; 꾸러미 구성','생산자 네트워크; 픽업 매장; 주문 데이터',
       '당일 수확 제철 식재료를 소량으로; 산지와 생산자를 밝힘','정기 구독; 생산자 소식지','앱; 매장 픽업; 새벽 배송',
       '30~40대 맞벌이; 1인 가구','물류비 38%; 검수·포장 21%; 마케팅 12%','정기 구독료; 단건 판매; 기업 복지몰 납품']),
     ('LEAN CANVAS','새 서비스 가설을 한 장에','lean',[
       '신선 식재료를 소량으로 사기 어렵다; 산지를 믿기 어렵다','1~2인분 제철 꾸러미; 생산자 실명 공개','주간 재구매율; 픽업 비율',
       '오늘 수확한 우리 동네 제철 식재료','지역 생산자 210곳 독점 계약','매장 픽업; 지역 커뮤니티','1인 가구; 맞벌이 가구',
       '물류; 검수 인력; 앱 운영','구독료; 단건 판매']),
     ('CUSTOMER JOURNEY','첫 주문까지의 불편은 가입 단계에 몰려 있습니다','journey',[
       '인지|지역 카페 후기 확인|맘카페; 인스타그램|1|가격 정보가 바로 안 보임|후기에 가격 표시',
       '탐색|앱 설치 후 상품 보기|앱 첫 화면|0.5|품목이 너무 많음|제철 3종 먼저 노출',
       '가입|회원 가입·주소 입력|가입 화면|-1.6|입력 단계 7개|간편 가입 3단계로',
       '첫 주문|꾸러미 주문·픽업 선택|주문 화면|0.8|픽업 시간 선택 어려움|가까운 매장 자동 추천',
       '재구매|구독 전환|알림; 소식지|1.6|구독 해지 방법 불분명|해지 경로 명시']),
     ('OKR','2027 상반기 목표와 핵심 결과','okr',[
       '지역 1위 신선 구독 서비스가 된다|수도권 밖 3개 시 확장',
       '정기 구독 가구 수|8,200|12,000|6,000|성장팀','주간 재구매율(%)|62|70|55|CRM팀',
       'O:운영 효율을 높인다|원가 절감','검수 불량률(%)|1.2|0.8↓|1.6|품질팀','픽업 매장 수|60|180|20|영업팀']),
    ]
    takeaways={'swot':'강점인 픽업 거점을 앞세워 수도권 밖 1인 가구부터 공략합니다.',
               '3c':'경쟁사가 약한 산지 정보와 소량 구성으로 차별화합니다.',
               '4p':'가격보다 체험 기회를 늘려 첫 구매 문턱을 낮춥니다.',
               'pest':'지원 조례와 1인 가구 증가가 겹치는 지역을 먼저 엽니다.',
               'decision':'B사와 우선 협상하고, 확장성은 계약 조건으로 보완합니다.'}
    slides=[]
    import importlib.util
    more=[
     ('AS-IS / TO-BE','주문·재고·응대를 앱 하나로 바꿉니다','asis',['주문 절차|전화·문자로 주문; 담당자가 수기 입력|앱에서 3단계 주문; 자동 접수|처리 시간 -70%',
       '재고 관리|주 1회 엑셀 집계; 품절 뒤늦게 확인|실시간 재고 연동; 품절 예고 알림|품절 -45%','고객 응대|평일 9-18시 전화만|챗봇 24시간; 사람 상담 연결|응답 3분 이내']),
     ('LOGIC TREE','매출 정체의 원인을 세 갈래로 나눕니다','tree',['매출 정체 원인 > 신규 유입 감소 > 광고 효율 하락','매출 정체 원인 > 신규 유입 감소 > 추천 경로 약화',
       '매출 정체 원인 > 기존 고객 이탈 > 가입 단계 이탈*','매출 정체 원인 > 기존 고객 이탈 > 배송 불만','매출 정체 원인 > 객단가 하락 > 할인 의존',
       '매출 정체 원인 > 객단가 하락 > 소량 구매 증가']),
     ('KPI TREE','매출은 고객 수와 객단가로 나뉩니다','kpitree',['매출|1,321억|+12%|×','매출 > 구매 고객 수|63.7만|+8%|×','매출 > 객단가|20.7만 원|+4%|×',
       '매출 > 구매 고객 수 > 방문자|820만|+5%','매출 > 구매 고객 수 > 구매 전환율|7.8%|+0.2%p','매출 > 객단가 > 주문 단가|5.2만 원|-1%',
       '매출 > 객단가 > 구매 빈도|4.0회|+5%']),
     ('RISK MATRIX','대응을 마치면 노출 점수가 45% 줄어듭니다','risk',['물류 파업|2|5|대체 물류사 사전 계약|물류팀|1,4',
       '개인정보 유출|1|5|접근 권한 최소화|보안팀','농산물 가격 급등|4|3|계약 재배 비중 확대|구매팀|3,2','앱 장애|3|4|이중화 서버|개발팀|2,2',
       '생산자 이탈|2|3|장기 계약 인센티브|산지팀|1,2','신규 경쟁사 진입|4|2']),
     ('RACI','시범 운영의 역할을 나눕니다','raci',['업무|기획팀|개발팀|운영팀|경영진','요구사항 정의|A|R|C|I','앱 개발|C|A|I|I','시범 운영|R|C|A|I','확산 결정|C|I|R|A']),
     ('BCG MATRIX','매출의 절반이 스타, 밀키트는 키울지 정할 물음표입니다','bcg',['신선 구독|18|1.8|620','밀키트|24|0.6|180','기업 복지몰|6|1.4|340','오프라인 매장|2|0.4|120']),
     ('ANSOFF','성장 투자의 절반은 기존 고객, 다각화는 10%로 묶습니다','ansoff',['시장 침투 (50%)|기존 고객 구독 전환; 묶음 할인',
       '제품 개발 (20%)|소용량 1인 꾸러미; 밀키트 라인','시장 개발* (20%)|수도권 밖 3개 시 진출; 기업 복지몰','다각화 (10%)|지역 식당 납품; 농산물 가공식품']),
     ('VALUE CHAIN','원가의 4분의 1이 출하 물류, 남는 마진은 8%입니다','valuechain',['기업 인프라 (5%)|재무·법무 공동 운영','인적 자원 (6%)|생산자 큐레이터 육성',
       '기술 개발 (8%)|산지 이력 추적 시스템','조달 (4%)|계약 재배; 공동 구매','구매 물류 (12%)|산지 직송; 검수 센터','운영 (21%)|소량 포장; 품질 검사',
       '출하 물류* (24%)|새벽 배송; 매장 픽업','마케팅·판매 (10%)|지역 커뮤니티; 체험단','서비스 (2%)|신선도 보장 교환; 구독 관리']),
     ('FISHBONE','첫 주문 전 이탈의 핵심 원인은 가입 단계와 첫 화면입니다','fishbone',['첫 주문 전 이탈률 48%','사람|상담 인력 부족; 응대 시간 제한',
       '방법|가입 단계 7개*; 본인 인증 중복','설비|앱 첫 화면 느림*; 구형 기기 오류','재료|상품 사진 품질 낮음','측정|이탈 지점 추적 없음','환경|경쟁사 첫 구매 할인']),
    ]
    specs+=more
    specs+=[
     ('POSITIONING','산지 큐레이션 쪽 빈자리로 옮겨 갑니다','positioning',['가격 낮음|가격 높음|범용 상품|산지 큐레이션|매출',
       '우리 서비스*|1|1.5|320|2.5,3.5','대형 플랫폼 A|-3|-2|4,800','대형 플랫폼 B|-1.5|-3|2,600','프리미엄 마켓|3.5|3|900','동네 마트|-3.5|1|400']),
     ('STAKEHOLDER','반대하는 지자체는 개별 설득, 생산자 협회는 정보 공유','stakeholder',['경영진|9|8|+|월간 경영 회의 보고',
       '지자체|8|4|-|공청회 전 개별 면담','생산자 협회|5|9|+|분기 간담회','물류 협력사|7|3|0|계약 갱신 때 조건 공유',
       '고객 커뮤니티|3|8|+|체험단 후기 공유','언론|4|2|0|보도자료']),
     ('7S','확장 전에 구조와 시스템부터 전략에 맞춥니다','7s',['공유 가치|지역과 함께 크는 신선함','전략|수도권 밖 3개 시 확장','구조!|수도권 본사 중심',
       '시스템!|수기 배차·재고','스타일|현장 중심 의사결정','인력|생산자 큐레이터 20명','기술|수요 예측·검수']),
     ('PERSONA','핵심 고객은 시간이 부족한 맞벌이 부모입니다','persona',['김지은|34세 · 맞벌이 회사원|퇴근하고 장 볼 시간이 없어요',
       '목표|주 3회 집밥; 아이 간식은 믿을 수 있는 재료로','불편|소량 구매가 비쌈; 새벽 배송 마감이 이름','행동|퇴근길 앱 주문; 주말 대량 구매',
       '채널|맘카페; 인스타그램; 지역 앱','가격 민감|품질 중시|72','혼자 결정|가족과 상의|35','계획 구매|즉흥 구매|60']),
     ('EMPATHY MAP','믿을 수 있는 재료를 빠르게 사고 싶어 합니다','empathy',['신선한 걸 먹이고 싶다; 장보기 시간이 아깝다','마트 할인 전단; 이웃의 택배 상자',
       '"산지 직송이 달라"; 친구의 추천','퇴근길 앱 검색; 주말에 몰아서 장보기','가격 비교 피로; 배송 시간이 안 맞음','시간 절약; 믿을 수 있는 산지','김지은(34)']),
     ('GAP ANALYSIS','중요도까지 따지면 산지 신뢰도와 불량률이 먼저입니다','gap',['산지 신뢰도|3.1|4.5|점|5','앱 사용 편의|2.8|4.2|점|3',
       '배송 정시율|3.9|4.5|점|4','가격 만족|3.5|3.6|점|2','불량률|3.1|1.5↓|%|4']),
     ('MINTO PYRAMID','결론부터: 세 가지 근거로 확장을 제안합니다','minto',['S: 수도권 구독 3년 연속 40% 성장','C: 올해 수도권 신규 가입 둔화',
       'Q: 다음 성장은 어디서 찾나?','수도권 밖 3개 시로 확장한다 > 수요가 있다 > 1인 가구 35%',
       '수도권 밖 3개 시로 확장한다 > 수요가 있다 > 대기 고객 4,200명','수도권 밖 3개 시로 확장한다 > 할 수 있다 > 생산자 210곳 확보',
       '수도권 밖 3개 시로 확장한다 > 할 수 있다 > 거점 매장 협약','수도권 밖 3개 시로 확장한다 > 남는다 > 18개월 손익분기*',
       '수도권 밖 3개 시로 확장한다 > 남는다 > 물류비 12% 절감']),
     ('DECISION MATRIX','냉장 인증이 없는 C사는 탈락, B사가 1위입니다','decision',['대안|냉장 인증:필수|비용:30|정시율:30|확장성:20|IT 연동:20',
       'A사 (전국 택배)|O|3|4|5|3','B사 (지역 냉장)|O|5|5|2|4','C사 (자체 배송)|X|2|3|4|5']),
     ('BALANCED SCORECARD','데이터·산지 역량이 원가와 재구매로 이어집니다','bsc',['재무 > 매출 성장*|매출 증가율|+15%',
       '재무 > 원가 절감|물류비 비중|8%→6%','고객 > 재구매 확대|재구매율|70%|매출 성장','고객 > 신선 신뢰|불량 클레임|0.8%↓|재구매 확대',
       '프로세스 > 산지 직송 체계|직송 비중|60%|신선 신뢰','프로세스 > 수요 예측|예측 오차|±10%|원가 절감',
       '학습 > 데이터 역량|분석 인력|5명|수요 예측','학습 > 산지 파트너십|협약 농가|120곳|산지 직송 체계']),
     ('ROADMAP','지금은 구독 개편, 지역 확장은 검토 단계입니다','roadmap',[
       'Now|정기 구독 개편: 주기·품목 자유 변경*; 픽업 매장 60곳: 수도권 확대; [상] 결제 단계 축소: 5단계→2단계',
       'Next|산지 라이브: 주 1회 생방송; 기업 구독: 사내 복지몰 연동; 냉장 사물함: 아파트 단지 시범',
       'Later|[중] 지역 확장: 부산·대구 검토; 밀키트 PB; 탄소 발자국 표시']),
     ('PRICING','3~4인 가구용 스탠다드를 주력으로 둡니다','pricing',[
       '라이트|월 9,900원|1~2인 가구|주 1회 배송; 기본 품목 12종; 무료 반품; -품목 직접 선택; -픽업 매장',
       '스탠다드*|월 19,900원|3~4인 가구|주 2회 배송; 품목 30종 직접 선택*; 무료 반품; 픽업 매장 이용; -산지 라이브 할인',
       '프리미엄|월 34,900원|미식가·대가족|매일 배송 가능; 전 품목 선택; 무료 반품; 픽업 매장 이용; 산지 라이브 20% 할인']),
     ('GOLDEN CIRCLE','무엇을 파는지보다 왜 하는지부터 말합니다','golden',[
       '우리는 동네 식탁이 산지와 가까워져야 한다고 믿습니다; 신선함은 거리에서 나옵니다',
       '산지 직송과 수요 예측으로 유통 단계를 2단계로 줄입니다; 픽업 매장으로 마지막 1km를 해결합니다',
       '정기 구독 신선 식품 박스; 픽업 매장; 산지 라이브 커머스']),
     ('VALUE PROPOSITION','고충 셋 중 둘을 풀고, 기대 이익은 모두 만듭니다','vpc',[
       '퇴근 후 30분 안에 저녁 차리기; 장보기 계획 세우기','장 볼 시간 없음; 채소가 금방 상함; 배송비 부담',
       '산지 확인된 식재료; 남기지 않는 양','신선 식품 구독 박스; 픽업 매장','P2 산지 직송 2일 신선; P3 픽업 무료',
       'G1 생산자 정보 표시; G2 1~2인 소포장','김지은']),
     ('TAM / SAM / SOM','3년 안에 수도권 구독 시장의 3%를 목표로 합니다','tam',['TAM|12조 원|국내 신선식품 온라인 시장',
       'SAM|1.8조 원|수도권 1~2인 가구 정기 구독|420만 가구 × 연 43만 원','SOM|540억 원|3년 내 점유 목표|SAM × 3%']),
     ('AARRR FUNNEL','추천 전환이 가장 약하고, 첫 주문 전환은 목표에 못 미칩니다','aarrr',['획득|120,000|앱 설치','활성화|48,000|첫 주문|50%',
       '유지|21,600|30일 재구매|40%','추천|3,200|초대 링크|10%','수익|15,000|유료 구독']),
     ('IMPACT / EFFORT','결제 단계 축소와 픽업 예약부터 시작합니다','priority',['결제 단계 축소|5|2','픽업 예약 기능|4|2','지역 확장|5|5',
       '추천 알고리즘|4|4','배너 교체|2|1','공지 개편|2|2','레거시 이전|2|5']),
     ('RICE','점수로 줄 세우면 결제 단계 축소가 압도적입니다','priority',['결제 단계 축소|5,000|2|80%|1','픽업 예약|3,000|1|90%|1.5',
       '지역 확장|20,000|3|50%|8','추천 알고리즘|8,000|1|40%|3','산지 라이브|4,000|2|60%|4']),
     ('MOSCOW','1차 출시는 결제·구독 관리·배송 조회에 집중합니다','moscow',['결제: 카드·간편결제; 구독 관리: 주기 변경·일시 정지; 배송 조회',
       '픽업 예약: 매장 선택; 알림톡','산지 라이브; 리뷰 사진','해외 배송; 선물하기']),
     ('SCENARIO','기준 시나리오는 계획대로 3개 시 진출입니다','scenario',['규제|완화|강화','수요|정체|성장',
       '빠른 확장 (30%)|거점 2배; 투자 유치 앞당김','기준 성장 (40%)*|계획대로 3개 시 진출; 규제 대응 인력 확보',
       '틈새 집중 (20%)|1~2인 가구 소포장 강화','방어 운영 (10%)|핵심 지역 집중; 고정비 절감']),
     ('IPA','배송 속도와 가격이 중요도에 비해 만족도가 낮습니다','ipa',['배송 속도|4.6|3.1','신선도|4.8|4.5','가격|4.2|3.4',
       '포장|3.1|4.2','앱 편의|3.5|3.0','고객 상담|3.9|3.9','품목 다양성|3.3|3.6','픽업 매장 접근성|4.3|4.4']),
     ('ERRC GRID','인테리어와 할인은 덜고, 산지 정보와 라이브 주문을 더합니다','errc',['매장 인테리어; 업계 수준의 광고',
       '품목 수; 할인 행사 빈도','산지 정보 공개; 신선도 보장','생산자 라이브 주문; 동네 픽업']),
     ('STRATEGY CANVAS','산지 정보와 소량 구성에서 경쟁사와 갈라섭니다','canvas',['가격|품목 수|배송 속도|산지 정보|소량 구성|픽업 편의',
       '우리 서비스*|3|2|3|5|5|4','대형 마트|4|5|2|1|2|2','온라인 플랫폼|4|4|5|2|3|1']),
     ('STP','1인 가구에게 "퇴근길 30분, 산지에서 온 한 끼"로 다가갑니다','stp',['1인 가구*|420만 가구|5|퇴근 후 간편식',
       '맞벌이 부부|310만 가구|4|주말 장보기','시니어|280만 가구|3|건강 식단','대학생|150만 명|2|가격 민감','P: 퇴근길 30분, 산지에서 바로 온 한 끼']),
     ('PDCA','점검 단계: 정시율 91%, 오전 물량이 원인입니다','pdca',['#배송 지연 줄이기','배차 기준 정리; 목표 정시율 95%',
       '새 배차표 2주 시범; 기사 교육','점검*|정시율 91%; 오전 지연 집중','오전 물량 분산; 다음 주기 재측정']),
     ('5 WHY','배송 지연의 근본 원인은 종이 검수입니다','5why',['새벽 배송 지연률 12%','차량 출발이 평균 30분 늦다',
       '포장이 출발 시각까지 끝나지 않는다','입고 검수가 늦게 끝난다','검수를 종이 목록으로 대조한다','대책: 바코드 검수 스캐너 도입과 입고 시간대 분리']),
     ('PARETO','네 가지 원인이 클레임의 85%입니다','pareto',['포장 파손|42건','배송 지연|31건','품목 누락|12건','신선도 불만|8건',
       '결제 오류|5건','기타|7건','앱 오류|4건']),
     ('BREAK-EVEN','월 1만 개를 넘기면 이익이 납니다','breakeven',['고정비|1.2억 원','단가|2만 원','변동비|8천 원','판매량|1.4만 개']),
     ('LOGIC MODEL','교육과 판로 매칭이 농가 소득으로 이어지는 구조입니다','logic',['예산 3억 원; 코디네이터 4명; 협력 농가 60곳',
       '농가 교육; 판로 매칭; 공동 물류','교육 120회; 매칭 300건; 지표: 수료율 85%','농가 소득 증가; 지역 조달 확대; 지표: 농가 소득 +15%',
       '지역 먹거리 순환; 탄소 감축; 지표: 지역 조달률 40%','지자체 예산 유지; 협력 농가 이탈 10% 이내']),
    ]
    bmc=next(x for x in specs if x[2]=='bmc')
    specs.insert(specs.index(bmc)+1,('BMC / STICKY NOTES','워크숍에서는 포스트잇 모양으로 씁니다','bmc',bmc[3]))
    for n,(label,title,kind,items) in enumerate(specs,1):
        c=folio(f'FRAMEWORK / {label}',n,f'pptkit html framework {kind}{" --notes" if "STICKY" in label else ""} · 가상 예시')
        c+=t(title,64,92,1100,'title',tag='h2')
        frag=framework(kind,items,top=170,height=480,accent=acc,notes='STICKY' in label)
        c+=frag
        free=re.search(r'free below from top (\d+)',frag)
        if free and kind in takeaways:  # the room the cards leave: the one-line conclusion the frame leads to
            y=int(free.group(1))
            c+=r(64,y,1152,1,'var(--line)')
            c+=t('시사점',64,y+22,140,'label accent')
            c+=t(takeaways[kind],210,y+18,1000,'subhead')
        slides.append(slide('strategy',c,f'{kind}: 항목마다 "내용; 내용". 모든 칸이 PowerPoint 도형·글 상자다.'))
    return slides


def multi_intent():
    """One slide, several intents: the seven panel patterns filled with real parts."""
    from pptkit.html_frameworks import framework
    from pptkit.html_panels import panels, facts, muted
    acc='#164F46'; sub=muted(acc)
    def plan(frag):
        return {int(m[0]):tuple(int(v) for v in m[2:]) for m in re.findall(r'(\d+) (\w+) --left (\d+) --top (\d+) --width (\d+) --height (\d+)',frag)}
    def lines(x,y,w,rows,size=18):
        return ''.join(t(row,x,y+k*round(size*1.9),w,'body',f'font-size:{size}px;line-height:{round(size*1.45)}px') for k,row in enumerate(rows))
    slides=[]
    def add(n,label,title,body,note):
        c=folio(f'MULTI-INTENT / {label}',n,f'pptkit html panels {label.lower()} · 가상 예시')+t(title,64,92,1100,'title',tag='h2')+body
        slides.append(slide('strategy',c,note))
    f=panels('lead',['첫 주문 전 이탈을 절반으로 줄이면 줄어든 매출의 70%를 되찾습니다','이탈 사유 7가지 중 넷이 85%']); b=plan(f)
    add(1,'LEAD','어디서 고객을 잃고 있는가',f
        +framework('pareto',['포장 파손|42건','배송 지연|31건','품목 누락|12건','신선도 불만|8건','결제 오류|5건','기타|7건','앱 오류|4건'],
                   *b[2],acc),
        '결론(왼쪽)과 근거 하나(오른쪽). 결론 문장은 근거의 숫자를 그대로 쓴다.')
    f=panels('main-side',['퍼널: 단계별 사용자 수와 전환율','읽는 법']); b=plan(f)
    add(2,'MAIN-SIDE','추천 전환이 가장 약하고, 첫 주문 전환은 목표에 못 미칩니다',f
        +framework('aarrr',['획득|120,000|앱 설치','활성화|48,000|첫 주문|50%','유지|21,600|30일 재구매|40%','추천|3,200|초대 링크|10%',
                            '수익|15,000|유료 구독'],*b[1],acc)
        +facts(['14.8%|유지 → 추천 전환, 다섯 단계 중 가장 낮음','40%|첫 주문 전환, 목표 50%에 못 미침','12.5%|획득에서 수익까지 전체 전환'],*b[2],sub),
        '주 근거는 강조색, 오른쪽 해석은 보조색. 해석 숫자는 왼쪽 그림에서 다시 찾을 수 있어야 한다.')
    f=panels('split',['2026 실적','2027 목표'],relations=['→']); b=plan(f)
    add(3,'SPLIT','첫 주문 전환을 40%에서 55%로 올려 유료 구독을 두 배로',f
        +framework('aarrr',['획득|120,000','활성화|48,000','유지|21,600','추천|3,200','수익|15,000'],*b[1],sub)
        +framework('aarrr',['획득|130,000','활성화|71,500|첫 주문|55%','유지|32,200','추천|6,400','수익|30,000'],*b[2],acc),
        '같은 틀·같은 순서로 나란히. 과거는 보조색, 목표는 강조색. 사이의 관계어는 vs·→·대신 중 하나.')
    f=panels('flow3',['문제','원인','대책'],relations=['왜?','그래서']); b=plan(f)
    add(4,'FLOW3','종이 검수가 새벽 배송을 늦춥니다. 검수 스캐너로 막습니다',f
        +facts(['12%|새벽 배송 지연률(목표 5% 이하)','30분|차량 평균 출발 지연'],*b[1],sub)
        +lines(b[2][0],b[2][1]+8,b[2][2],['포장이 출발 시각까지 끝나지 않는다','입고 검수가 늦게 끝난다','검수를 종이 목록으로 대조한다'])
        +facts(['2주|바코드 검수 스캐너 도입','−70%|검수 시간(시범 센터)'],*b[3],acc),
        '세 칸은 같은 폭·같은 위쪽 선. 관계어는 화살표 위에 짧게. 결론인 대책 칸만 강조색.')
    f=panels('kpi-top',['목표 진척','먼저 할 일(RICE)'],['매출|1,321억 원|+12%','구독 가구|8,200|+18%','첫 주문 전 이탈|48%|−5%p 개선']); b=plan(f)
    add(5,'KPI-TOP','구독이 성장을 이끌고, 남은 과제는 첫 주문 전 이탈입니다',f
        +framework('okr',['지역 1위 신선 구독|3개 시 진출','구독 가구|8,200|12,000|6,000','첫 주문 전환(%)|40|55|35'],*b[1],acc)
        +framework('priority',['결제 단계 축소|5,000|2|80%|1','픽업 예약|3,000|1|90%|1.5','지역 확장|20,000|3|50%|8','추천 알고리즘|8,000|1|40%|3'],*b[2],sub),
        '위 수치 띠는 이 장의 요약, 아래 두 칸은 그 근거. 수치는 셋, 많아도 넷.')
    f=panels('stack',['1년 로드맵','정시율','첫 주문 전 이탈','손익분기']); b=plan(f)
    add(6,'STACK','올해는 구독 개편, 내년은 지역 확장을 검토합니다',f
        +framework('roadmap',['Now|정기 구독 개편: 주기·품목 변경*; 결제 단계 축소','Next|산지 라이브; 기업 구독','Later|지역 확장: 부산·대구 검토'],*b[1],acc)
        +facts(['95%|목표 정시율(현재 91%)'],*b[2],sub)+facts(['24%|목표 이탈률(현재 48%)'],*b[3],sub)
        +facts(['1만 개|월 손익분기 판매량'],*b[4],sub),
        '위의 넓은 칸이 주인공, 아래 세 칸은 같은 크기의 보조 수치.')
    return slides


def portfolio_deck():
    """The `pptkit html init --design portfolio` starter: a fictional designer's twelve-slide portfolio on the editorial
    tokens, built from pptkit html portfolio parts, device frames, a chart, facts and a QR code. Every person, company,
    screen and number in it is made up; the notes say what to replace."""
    import sys
    sys.path.insert(0, str(SYSTEM.parents[2]))
    from pptkit.html_parts import laptop, phone, qr
    from pptkit.html_panels import facts
    from pptkit.html_portfolio import portfolio
    acc='#E64D2D'
    src='가상 인물·가상 회사·가상 화면·가상 수치로 만든 견본입니다. 실제 내용으로 바꾸세요.'
    def link(frag,href):
        return frag.replace('data-pptx="text"',f'data-pptx="text" data-href="{href}"',1)
    slides=[]
    # 1. cover: the person on paper, the work on the accent
    c=r(736,0,544,720,'var(--accent)')
    c+=t('PORTFOLIO 2026',64,42,560,'label')+t('PRODUCT DESIGN · UX · DATA',64,76,560,'caption muted')
    c+=t('김하늘',58,160,620,'cover',tag='h1')
    c+=t('프로덕트 디자이너',64,282,600,'subhead')
    c+=t('사용자가 멈추는 지점을 숫자로 찾고,<br>화면으로 고칩니다.',64,350,620,'body muted')
    c+=r(64,500,608,1,'var(--line)')
    for k,(value,label) in enumerate([('+18%p','가입 완료율 개선'),('40회','사용성 테스트'),('120개','시스템 컴포넌트')]):
        c+=t(value,64+k*208,520,200,'subhead','color:var(--accent-ink)')+t(label,64+k*208,570,200,'caption muted')
    c+=link(t('haneul@example.com',64,640,300,'label'),'mailto:haneul@example.com')
    c+=link(t('github.com/haneul',344,640,300,'label muted'),'https://github.com/haneul')
    c+=laptop(782,196,430,'../assets/ui-dashboard.png','운영 현황 대시보드(가상 서비스)')
    c+=phone(1060,290,330,'../assets/ui-signup-after.png','개편 후 가입 첫 화면(가상 서비스)').replace('<img ','<img data-overlap ')
    slides.append(slide('editorial',c,'표지: 이름, 직무, 하는 일 한 문장, 대표 수치 셋, 대표 작업 화면. 연락처는 PPT 쇼와 PDF에서 누르면 열린다(data-href). '+src))
    # 2. at a glance
    c=folio('01 / AT A GLANCE',2,src)
    c+=t('숫자로 본 작업',64,92,1150,'title',tag='h2')
    c+=portfolio('stats',['40회|사용성 테스트|직접 설계하고 진행','+18%p|가입 완료율 개선|핀테크 A사 가입 개편',
                          '120개|디자인 시스템 컴포넌트|3개 제품에 적용','30건|A/B 테스트 설계|커머스 B사'],64,232,1152,300,acc)
    c+=r(64,540,1152,1,'var(--line)')
    c+=t('핀테크와 커머스에서 가입·결제처럼 돈이 오가는 흐름을 맡아 왔습니다.',64,566,1100,'body')
    slides.append(slide('editorial',c,'한눈에 보기: pptkit html portfolio stats. 채용 담당자가 첫 장에서 기억할 숫자 셋~넷. 맥락(어디서, 무엇으로)을 함께 쓴다.'))
    # 3. about
    c=folio('02 / ABOUT',3,src)
    c+=t('데이터로 흐름을 고치는 디자이너',64,92,1150,'title',tag='h2')
    c+=portfolio('profile',['김하늘|프로덕트 디자이너|사용자가 멈추는 지점을 숫자로 찾고, 화면으로 고칩니다',
                            '연락처|haneul@example.com; github.com/haneul; 010-0000-0000',
                            '강점|사용성 테스트 40회 진행; 디자인 시스템 구축·운영; SQL로 직접 지표 확인',
                            '학력|OO대학교 시각디자인 (2019 졸업); UX 리서치 과정 수료','도구|Figma; Notion; Jira; Miro; Python'],
                 64,190,1152,450,acc)
    slides.append(slide('editorial',c,'자기소개: pptkit html portfolio profile. 강점은 행동과 횟수로, 도구는 실제로 쓰는 것만.'))
    # 4. career
    c=folio('03 / CAREER',4,src)
    c+=t('가입·결제 흐름을 고쳐 왔습니다',64,92,1150,'title',tag='h2')
    c+=portfolio('career',['2023.03–현재|핀테크 A사|프로덕트 디자이너|가입 흐름 개편으로 가입 완료율 +18%p; 디자인 시스템 컴포넌트 120개 정리',
                           '2021.06–2023.02|커머스 B사|UX 디자이너|장바구니 이탈 -12%p; A/B 테스트 30건 설계',
                           '2020.01–2021.05|에이전시 C|주니어 디자이너|공공기관 웹 리뉴얼 6건; 웹 접근성 인증 2건'],64,190,1152,450,acc)
    slides.append(slide('editorial',c,'경력: pptkit html portfolio career. 최근 순, 회사마다 숫자로 된 성과 하나가 오른쪽에 크게 나온다. 총 경력과 재직 기간은 자동 계산.'))
    # 5. skills
    c=folio('04 / SKILLS',5,src)
    c+=t('디자인으로 풀고 데이터로 확인합니다',64,92,1150,'title',tag='h2')
    c+=portfolio('skills',['디자인|Figma|5|디자인 시스템 2개 구축','디자인|프로토타이핑|4|실무 3년, 테스트용 시제품 50개',
                           '디자인|사용성 테스트|4|40회 진행','데이터|SQL|3|대시보드 쿼리 직접 작성','데이터|Python|2|분석 스크립트 학습 중',
                           '협업|Jira|4|스프린트 운영','협업|Notion|5|팀 위키 설계'],64,190,1152,450,acc)
    slides.append(slide('editorial',c,'역량: pptkit html portfolio skills. 수준마다 근거(기간·횟수·결과물)를 붙이고, 모두 최고 수준으로 쓰지 않는다.'))
    # 6. projects
    c=folio('05 / PROJECTS',6,src)
    c+=t('대표 프로젝트 세 가지',64,92,1150,'title',tag='h2')
    c+=portfolio('projects',['운영 대시보드 개편|2023 · 리드 디자이너|조회 시간 -30%|../assets/ui-dashboard.png|example.com/haneul/dashboard',
                             '브랜드 캠페인 비주얼|2022 · 아트 디렉션|캠페인 클릭률 2.1배|../assets/product-loop.png',
                             '가입 흐름 개편|2023 · 리드 디자이너|가입 완료율 +18%p||example.com/haneul/signup'],64,190,1152,450,acc)
    slides.append(slide('editorial',c,'목록: pptkit html portfolio projects. 화면이 있으면 성과 배지가 붙고, 없으면 성과 숫자 타일이 된다. 링크를 주면 눌러서 열린다.'))
    # 7. case divider: dark, one big number
    c=t('CASE 01',64,42,600,'label')
    c+=t('01',58,118,300,'metric','color:var(--accent)')
    c+=t('가입 흐름 개편',64,270,700,'title',tag='h2')
    c+=t('7단계 가입을 3단계로 줄이고,<br>본인 인증은 첫 송금 직전으로 옮겼습니다.',64,350,700,'body muted')
    c+=r(64,520,640,1,'var(--line)')
    for k,(value,label) in enumerate([('+18%p','가입 완료율'),('-42%','첫 송금까지 시간'),('60%','내 기여도')]):
        c+=t(value,64+k*216,544,200,'subhead','color:var(--accent)')+t(label,64+k*216,594,200,'caption muted')
    c+=t('핀테크 A사 · 2023.04–09 · 리드 디자이너',64,675,700,'caption muted')
    c+=phone(904,92,560,'../assets/ui-signup-after.png','개편 후 가입 첫 화면(가상 서비스)')
    slides.append(slide('editorial',c,'사례 간지: 어두운 장 하나로 사례가 시작됨을 알린다. 대표 수치 셋과 대표 화면만.',extra='inverse'))
    # 8. case overview
    c=folio('05 / CASE 01 · OVERVIEW',8,src)
    c+=portfolio('case',['가입 흐름 개편|7단계 가입을 3단계로 줄여 첫 송금까지 걸리는 시간을 단축','기간|2023.04–2023.09 (6개월)',
                         '역할|리드 디자이너','팀|디자이너 2명, 개발자 4명, PM 1명','기여도|60%','도구|Figma; Jira',
                         '문제|가입 완료율 41%; 본인 인증 단계 이탈이 전체 이탈의 절반',
                         '접근|이탈 구간 퍼널 분석; 인증 순서를 송금 직전으로 이동; 사용성 테스트 12회',
                         '결과|가입 완료율 +18%p; 첫 송금까지 시간 -42%; 고객 문의 월 320건 감소',
                         '배운 점|정량 지표로 우선순위를 정하고 정성 테스트로 해법을 검증'],64,96,1152,544,acc)
    slides.append(slide('editorial',c,'사례 개요: pptkit html portfolio case. 팀 프로젝트는 기여도를, 결과는 숫자를 쓴다. 숫자는 크게 따로 보인다.'))
    # 9. before / after
    c=folio('05 / CASE 01 · BEFORE · AFTER',9,src)
    c+=t('인증을 송금 직전으로 옮겼습니다',64,92,1150,'title',tag='h2')
    c+=portfolio('compare',['이전 · 7단계|모든 정보를 가입 때 한 번에|../assets/ui-signup-before.png|본인 인증 단계에서 이탈의 절반; 입력 칸 6개와 필수 동의 4개',
                            '이후 · 3단계|번호 하나로 시작, 인증은 송금 때|../assets/ui-signup-after.png|첫 화면 입력 칸 1개; 약관은 한 번에 동의; 인증은 첫 송금 직전에 한 번',
                            '가입 완료율|41%|59%','첫 화면 입력 칸|6개|1개','첫 송금까지|250초|145초'],64,176,1152,470,acc,'phone')
    slides.append(slide('editorial',c,'전후 비교: pptkit html portfolio compare --frame phone. 변화율은 두 값에서 계산된다. 화면은 실제 작업 화면으로 바꾸고, 기밀은 가린다.'))
    # 10. result
    c=folio('05 / CASE 01 · RESULT',10,src)
    c+=t('가입 완료율 41% → 59%',64,92,1150,'title',tag='h2')
    c+=t('주별 가입 완료율 / %',64,196,700,'label muted')
    c+=chart('portfolio-signup',64,232,760,380,[f'{w}주' for w in range(1,13)],[41,42,40,43,47,51,53,55,56,58,59,59],color=acc,maxvalue=70,unit=10)
    c+=facts(['59%|가입 완료율(이전 41%)','-42%|첫 송금까지 걸린 시간','-320건|월 고객 문의'],880,200,336,420,acc)
    slides.append(slide('editorial',c,'결과: 추세는 차트로, 핵심 수치는 오른쪽에 크게. 수치의 출처와 기간을 발표 노트에 적어 둔다.'))
    # 11. what colleagues said
    c=folio('06 / VOICES',11,src)
    c+=t('함께 일한 사람들의 말',64,92,1150,'title',tag='h2')
    c+=portfolio('quote',['사용자 데이터를 직접 뽑아 와서 회의의 방향을 바꾸는 디자이너입니다. 함께 일하면 결정이 빨라집니다.|박서준|핀테크 A사 PM · 가입 개편 함께 진행',
                          '개발 제약을 먼저 묻고 대안을 두 개씩 들고 옵니다. 구현 단계에서 되돌아간 일이 거의 없었습니다.|이도윤|핀테크 A사 프론트엔드 개발자'],
                 64,196,1152,444,acc)
    slides.append(slide('editorial',c,'추천사: pptkit html portfolio quote. 실제로 받은 말만, 당사자의 허락을 받고 쓴다. 칭찬보다 일하는 방식이 드러나는 말을 고른다.'))
    # 12. contact
    c=t('PORTFOLIO / CONTACT',64,42,1100,'label')
    c+=t('함께 만들 다음 흐름을<br>이야기하고 싶습니다.',58,170,980,'cover',tag='h2')
    c+=r(64,430,1152,1,'var(--line)')
    for k,(label,value,href) in enumerate([('메일','haneul@example.com','mailto:haneul@example.com'),
                                            ('GitHub','github.com/haneul','https://github.com/haneul'),
                                            ('포트폴리오','example.com/haneul','https://example.com/haneul')]):
        c+=t(label,64+k*310,470,280,'label muted')+link(t(value,64+k*310,504,290,'detail'),href)
    c+=qr('https://example.com/haneul',1076,456,140,label='포트폴리오 사이트')
    c+=t('PORTFOLIO / 김하늘',64,675,900,'caption muted')+t('12',1168,675,48,'caption muted','text-align:right')
    slides.append(slide('editorial',c,'마무리: 연락처는 누르면 열리고(PDF 포함), QR은 휴대폰으로 바로 연다. QR 주소를 실제 주소로 바꾼다.',extra='bright'))
    return slides


def main():
    compile_tokens()
    modes={'editorial':editorial(),'product':product(),'strategy':strategy(),'report':report(),'lecture':lecture(),'pitch':pitch(),'portfolio':portfolio_deck()}
    for name,slides in modes.items():
        (SYSTEM/'examples'/f'{name}.html').write_text(document(name,slides),encoding='utf-8')
    components=SYSTEM/'components'
    components.mkdir(exist_ok=True)
    companion=document('working-artifacts',working_artifacts()).replace('</head>',
        '<style>.service{--surface:#14212D;--ink:#FFFFFF;--muted:#BCC9D0;'
        '--accent:#C9F46A;--line:#42515E}</style></head>')
    (components/'working-artifacts.html').write_text(companion,encoding='utf-8')
    (components/'devices.html').write_text(document('devices',devices()),encoding='utf-8')
    (components/'schedule-org.html').write_text(document('schedule-org',schedule_org()),encoding='utf-8')
    (components/'diagrams.html').write_text(document('diagrams',diagrams()),encoding='utf-8')
    framework_slides=frameworks()
    (components/'frameworks.html').write_text(document('frameworks',framework_slides),encoding='utf-8')
    multi=multi_intent()
    (components/'multi-intent.html').write_text(document('multi-intent',multi),encoding='utf-8')
    print(f'Multi-intent examples: {len(multi)} slides')
    print('Diagram examples: 8 slides')
    print(f'Framework examples: {len(framework_slides)} slides')
    print('Schedule and organisation examples: 2 slides')
    print('Device mockup examples: 2 slides')
    print('Studio specimens: '+', '.join(f'{key} {len(value)} slides' for key,value in modes.items()))
    print('Native working-artifact examples: 3 slides')


if __name__=='__main__':main()
