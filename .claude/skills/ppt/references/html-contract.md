# 편집형 HTML 변환 규칙 v1

`pptkit html`의 실제 지원 범위다. 일반 웹페이지를 임의로 완벽하게 변환하는 도구는 아니다.
디자인은 HTML/CSS로 조정하되 전달할 요소를 명시한다.

```html
<section class="slide">
  <div data-pptx="shape" style="position:absolute;left:64px;top:120px;width:8px;height:240px;background:#315EF5"></div>
  <h1 data-pptx="text" style="position:absolute;left:96px;top:120px;width:1080px;font-size:48px">이 장의 핵심 주장</h1>
  <p data-pptx="text" style="position:absolute;left:96px;top:220px;width:1020px;font-size:28px">근거를 보여주는 <strong>중요한 문구</strong></p>
  <aside data-notes>화면에는 표시하지 않는 발표자 노트</aside>
</section>
```

공통 CSS는 `*{box-sizing:border-box}`, `.slide{width:1280px;height:720px;position:relative;overflow:hidden}`,
`[data-notes]{display:none}`를 포함한다. 여러 `section.slide`를 순서대로 둔다.
장표마다 처음 나오는 `h1`/`h2` text 요소(또는 `data-title`을 붙인 요소)가 PowerPoint의 슬라이드 제목이 된다.
개요 보기·접근성 검사·PDF 책갈피·`pptkit map`이 이 제목을 쓴다. 모양은 HTML 그대로다. 차트에는 종류·항목·계열·자료로
대체 텍스트를 만들고, JSON에 `"alt"`를 주면 그 문장을 쓴다.
컨테이너·flex·grid를 사용할 수 있지만 슬라이드를 transform으로 축소하지 않는다.
요소는 독립적으로 표시하고 DOM 순서대로 그린다.

| 표시 | 지원 내용 | 주의 |
|---|---|---|
| `data-pptx="text"` | text box. 서체·크기·굵기·색·정렬·줄간격·자간·padding, 밑줄(`u`)·취소선(`s`·`del`·`line-through`) | 내부는 span/b/strong/i/em/u/s/del/a/br만. 블록 단락은 별도 요소 `data-in="도형 id"`를 주면 글이 그 도형 안에 들어가 PowerPoint에서 도형과 함께 움직인다(세로 가운데) |
| `data-pptx="shape"` | 단색 면, 실선 테두리, 같은 반경의 둥근 사각형, 원·타원, 바깥 그림자 하나, `data-shape` 기본 도형(chevron·arrow·arrow-right·arrow-down·diamond·triangle·trapezoid·funnel·hexagon·pie-25·pie-50·pie-75·star·star-half, 뾰족한 깊이는 CSS 변수 `--tip`) | 색면·테두리·`box-shadow`는 이 요소에. 자식 글자는 별도 text. `linear-gradient` 하나(각도·`to right` 등, 색은 rgba)는 그라데이션 채우기가 된다: 사진 위 제목은 사진 다음에 `linear-gradient(90deg, rgba(10,20,30,.88) 0%, rgba(10,20,30,0) 75%)` 덮개를 깔고 그 위에 흰 글을 둔다 |
| `data-pptx="image"` | 로컬 img 또는 base64 이미지, object-fit:contain/cover/fill | 중앙 크롭을 native crop으로 반영. 다른 object-position은 미지원. 네 모서리가 같은 `border-radius`는 그림을 둥근 사각형으로, `50%`는 원으로 자른다(그림은 그대로). 이미지 속 글자는 편집 불가. `alt`는 대체 텍스트, `alt=""`는 장식 표시. 빌드는 사진을 화면 크기의 2배 해상도로 줄이고(JPEG 85·PNG 최적화) 휴대폰 사진의 회전 정보를 픽셀에 반영한다. 인쇄용 원본이 필요하면 `data-keep`. `clip-path: path('…')`(요소 px 기준)를 주면 PowerPoint 그림도 같은 윤곽으로 잘린다(`pptkit html frame`) |
| `data-pptx="table"` | table → native table | `colspan`·`rowspan` 병합 셀 지원. 글자·색·폭·높이·padding·정렬·세로 정렬·테두리 반영 |
| `data-pptx="icon"` | `<i data-pptx="icon" data-icon="users">` → 곡선이 살아 있는 벡터 도형 하나(Lucide 2,151개) | 크기는 width/height(정사각형으로 가운데 맞춤), 색은 CSS `color`, 선 굵기는 `data-stroke`(기본 2). `pptkit icons 매출`처럼 찾는다. 글 옆 아이콘은 장식으로 표시되고, 혼자 뜻을 전하면 `aria-label`을 쓴다. `data-weight="fill"`(채움)·`"duotone"`(20% 옅은 면 + 윤곽)을 주면 Phosphor 1,512개(MIT) 면 아이콘이 되고 PPT에서는 채운 자유형(듀오톤은 2개 그룹)이다. 이름은 `pptkit icons 원화 --weight fill`로 찾고, `pptkit html icon 매출 --weight duotone`은 SVG를 담은 조각을 출력한다 |
| `data-pptx="map"` | 단계구분도 → 지역별 편집형 도형·이름·범례를 묶은 그룹. `korea-sido`(17개 시도), `seoul-gu`(서울 25개 자치구, geoBoundaries CC BY 3.0: 출처 표시) 또는 `world`(241개국, Equal Earth, 남극 제외) | data-source로 JSON 지정: `{"map":"korea-sido","values":{"서울":120,"영남권":40},"unit":"억 원","source":"…"}`. 시도는 서울·서울특별시·서울시·KR-11, 나라는 미국·US·USA·United States 모두 됨. 권역 이름은 소속 지역을 같은 값으로 칠함(지역 값이 우선): 수도권·충청권·호남권·영남권·동남권·대경권·비수도권 / 도심권·동북권·서북권·서남권·동남권·강남3구·한강 이남·한강 이북 / 아시아·유럽·북미·중남미·아프리카·오세아니아·아세안·EU·중동·G7·중화권. 지도 옆에 자리가 있으면 범례는 지도 밖 오른쪽에 선다. 세계 지도는 값이 있는 나라에만 이름을 달고, 자리가 없으면 범례에 맡긴다. 선택 키: `colors`[연한, 진한], `steps`(기본 5, 0이면 연속), `scale`(quantile 기본·equal), `labels`(both·name·value·none), `labelSize`, `legend:false`. 작은 시도 이름은 지시선과 함께 밖으로 나간다. 울릉도·독도는 오른쪽 위 상자, 서해5도 등 먼 섬은 생략 |
| `data-pptx="connector"` | `<div data-pptx="connector" data-from="a" data-to="b"></div>` → 두 도형에 붙은 PowerPoint 연결선(직선·꺾은선). 상자를 옮기면 화살표가 따라간다 | id는 같은 장의 요소. 방향은 자동(오른쪽→왼쪽, 아래→위), `data-from-side`·`data-to-side`(top·left·bottom·right)로 지정. `data-mid`는 가운데 꺾인 구간의 위치(px), `data-gap`은 U자 여유(기본 24), `data-width`(기본 1.5), `data-arrow`(end·both·none), `data-dash`, 색은 CSS `color`. 사각형·둥근 사각형·마름모에만 붙고 원 등은 떨어진 선이 된다. 브라우저에서는 `connectors.js`가 그린다 |
| `data-pptx="vector"` | `<i data-pptx="vector"><svg viewBox="…"><path d="…"/></svg></i>` → path마다 PowerPoint 자유형(곡선 유지). 선 색·굵기·끝 모양·점선, 채움 색·투명도(`fill-opacity`) 반영. path가 여럿이면 요소 이름의 그룹 | svg 안에는 path만(원·사각형도 path로), transform 미지원. viewBox는 상자에 맞춰 가운데 정렬된다. 기본은 장식 표시, 뜻이 있으면 `aria-label` |
| `data-pptx="qr"` | `<i data-pptx="qr" data-qr="https://…">` → QR 코드 한 개를 벡터 도형 하나로(모듈 격자 그대로, 색 변경 가능) | `pptkit html qr 주소 --label "설문 참여"`가 흰 여백 판과 설명 글까지 출력한다. 색은 CSS `color`(진한 색 유지), 오류 정정은 `data-error`(l·m·q·h, 기본 m). 인코더는 segno(BSD-3-Clause). 모듈 한 칸이 2.5px보다 작으면 경고 주석을 단다 |
| `data-pptx="video"` | `<video data-pptx="video" src="demo.mp4" poster="demo.png">` → PowerPoint 동영상(파일 포함, 슬라이드 쇼에서 클릭하면 재생) | MP4·M4V·MOV·WMV·AVI(MP4 H.264 권장, webm은 변환 명령을 알려 준다). poster가 없으면 ffmpeg로 1초 장면, ffmpeg도 없으면 재생 표시가 있는 어두운 화면. `aria-label`은 대체 텍스트. 길이는 `pptkit html script`가 대본 시간에 더한다 |
| `data-pptx="chart"` | JSON → native chart (종류는 아래 표) | data-source로 JSON script id 지정. 같은 데이터로 HTML 시안 작성 |

## 차트

아래 값은 **변환 문법 설명용 가상 데이터**다. 실제 자료는 사용자 데이터 또는 pptkit 계산값을 쓴다.

```html
<div data-pptx="chart" data-source="chart-data" style="position:absolute;left:64px;top:210px;width:800px;height:350px">
  <!-- 같은 JSON으로 HTML 차트를 그린다. 내부는 native chart로 교체된다. -->
</div>
<script id="chart-data" type="application/json">
{"type":"column","categories":["A","B"],"series":[{"name":"검증용","values":[10,20],"color":"315EF5"}],"source":"변환 문법 설명용 가상 데이터","font":"Malgun Gothic"}
</script>
```

출처는 화면에도 표시한다. 데이터 편집은 유지되지만 브라우저 차트의 임의 CSS까지 옮기지는 않는다.
축·라벨·색은 PPT 렌더에서 검수한다. waterfall은 기존 Markdown 경로를 사용하거나 지원 제약을 설명한다.

| `type` | 용도 | 비고 |
|---|---|---|
| `column` / `bar` / `line` | 기간 추이, 항목 순위 | `bar`는 첫 항목이 위에 온다 |
| `stacked-column` / `stacked-bar` | 합계와 구성을 함께 | 값 라벨은 각 조각 가운데 |
| `percent-column` / `percent-bar` | 항목별 구성비 | 값을 비율(%)로 바꿔 저장한다. 축과 라벨이 % |
| `doughnut` | 한 합계의 구성(6개 이하) | 계열 하나만. 라벨은 비율, `showPercent: false`면 값. `hole`(기본 60), `legend: right` |
| `combo` | 금액과 비율을 한 장에(매출 막대 + 성장률 꺾은선) | 꺾은선이 될 계열에 `"as":"line"`, 오른쪽 보조 축이면 `"axis":"right"`와 `"numberFormat":"0.0\"%\""`. 꺾은선 라벨은 바탕색 상자 위에 놓인다. 단위가 같으면 보조 축 없이 쓴다 |
| `waterfall` | 증감 요인(전년 이익 → 요인별 증감 → 올해 이익) | 계열 하나에 `[시작, 증감…, null]`. 첫 칸과 `totals` 칸은 합계, null 합계는 누계. 증가 초록·감소 빨강·합계 남색(`"colors":{"up","down","total"}`), 감소 부호는 `"negativeSign":"△"`로 바꾼다. 누계가 0 아래로 가면 막대 차트를 쓴다. PPT에서는 모든 버전에서 편집되는 누적 세로 막대(투명 바닥 계열)다 |
| `area` / `stacked-area` | 추세의 크기·누적 구성 | 값 라벨은 기본으로 끈다(`showValues: true`로 켬). 여러 계열의 `area`는 앞 계열을 가리므로 `stacked-area`를 우선 |
| 목표선 `target` | column·line·combo 위의 기준값(목표·처리 가능량·손익분기) | `"target": 100` 또는 `{"value":100,"label":"목표 100","color":"#…"}`. 점선 계열 하나로 들어가 데이터 편집에서 값을 바꾼다. column은 막대+선 혼합이 된다. 이름은 첫 칸·마지막 칸 중 값이 선 아래로 더 떨어진 칸 위에(둘 다 넘으면 선 아래), 범례에서는 뺀다 |
| 강조 `highlight` | 막대 하나(둘)에 눈을 모은다 | `"highlight": "6월"` 또는 `["6월","7월"]`. 그 막대만 계열 색, 나머지는 옅은 같은 색. column·bar·combo의 막대에 |
| 설명 `callouts` | 한 값의 뜻을 차트 위에 | `"callouts": {"6월": "최고 12.4"}`. 그 점의 레이블이 굵은 설명이 되고 다른 값은 그대로다. 꺾은선은 `showValues:false`여도 설명은 보인다 |
| `pie` | 둘~넷으로 나뉜 한 합계 | `doughnut`과 같은 키. 조각이 다섯 개를 넘으면 막대로 |
| `scatter` | 두 지표로 본 위치(포지셔닝·상관) | `categories` 없이 계열마다 `"points":[[x,y],…]`와 점 이름 `"labels"`. `xLabel`·`yLabel`(축 제목), `xFormat`·`yFormat`, `xMin`·`xMax`·`xStep`(y도 같음). `"cross":[x,y]`이면 두 축이 그 점에서 만나 사분면이 되고 숫자는 바깥 가장자리에 남는다 |
| `bubble` | 위치에 규모까지(시장 크기·매출) | `points`가 `[x,y,크기]`, 크기는 면적으로 그린다(가장 큰 거품이 그림 영역 짧은 변의 1/4). `bubbleScale`(기본 100), `bubbleOpacity`(기본 0.75), `labelsInside` |
| `radar` | 여러 기준의 균형 비교(역량·평가 5점) | `categories`가 축(3개 이상), 계열마다 선과 점. `"fill":true`면 옅은 면(`fillOpacity` 0.22), `maxValue`·`majorUnit`로 눈금을 맞춘다 |

막대 하나만 강조하려면 계열에 `colors`(항목 수만큼의 색 배열)를 준다. 값 라벨 형식은 `labelFormat`(엑셀 서식,
예: `"0.0"`)과 `valueSuffix`(예: `"%"`, `"억"`), 축 형식은 `numberFormat`이다. 도넛·여러 계열 차트의 색 순서는
`colors`(차트 단위)로 정하고, 조각 사이 선은 `surface`(배경색)로 맞춘다. 브라우저 미리보기도 같은 위치에 값 라벨을
그리므로 HTML 단계에서 라벨 겹침을 확인할 수 있다. 이중 축 차트는 지원하지 않는다. 증감률은 별도 표·라벨로 보인다.
산점도·버블은 축의 범위와 간격을 pptkit이 정해 PowerPoint와 미리보기에 똑같이 넣는다(4~6칸, 값이 0에서 멀지 않으면 0부터).
사분면 이름(예: 고성장·저점유)은 차트 위에 편집형 글로 얹는다.
자료에서 바로 만들려면 `pptkit pivot 사업부.xlsx --rows 사업부 --val 성장률,점유율[,매출] --emit chart --type scatter|bubble`
(항목마다 한 점, `--val`의 첫 열이 x·둘째 열이 y·셋째 열이 크기). `pptkit html refresh`로 다음 분기 자료에 맞춰 점을 다시 계산한다. 점이 2~3개뿐이면 `pptkit html diagram matrix`가 더 읽기 쉽다.

```html
<!-- 카드: 바깥 그림자 하나는 PowerPoint 그림자로 바뀐다 -->
<div data-pptx="shape" style="left:80px;top:200px;width:340px;height:260px;background:#fff;
  border-radius:20px;box-shadow:0 8px 24px rgba(17,24,39,.12)"></div>
<!-- 병합 머리글이 있는 표 -->
<table data-pptx="table" style="left:64px;top:150px;width:1150px">
  <tr><th rowspan="2">구분</th><th colspan="2">2025</th><th colspan="2">2026</th></tr>
  <tr><th>3분기</th><th>누계</th><th>3분기</th><th>누계</th></tr>
  <tr><td>매출</td><td>286</td><td>842</td><td>319</td><td>961</td></tr>
</table>
```
그림으로 바꾸고 데이터 편집이 된다고 말하지 않는다.

Studio는 로컬 Chart.js와 `charts.js`로 같은 JSON의 브라우저 차트를 그린다.
`font`, `fontSize`, `labelColor`, `gridColor`, `maxValue`, `majorUnit`, `numberFormat`, `showValues`로
PPT의 폰트·축·라벨을 조정한다. 자동 제목은 끄고 별도의 편집형 텍스트로 제목과 단위를 표시한다.
`window.pptkitReady`가 있으면 렌더 완료를 기다린 후 측정한다.

## 중단하는 표현

gradient·background image·filter·mask·clip-path(이미지의 `path()`와 `data-shape` 도형 제외)·z-index·pseudo-element, 크기·기울임 transform과 감싸는 요소의 transform,
shape 이외 요소의 box-shadow, inset·spread·여러 겹 그림자,
직접 SVG/canvas/video/iframe, 표시 없는 본문은 오류로 처리한다.
본문을 이미지로 바꾸지 않는다. 사진은 img, 관계도는 기본 도형, 복잡한 장식은 단순한 구도로 바꾼다.
텍스트 `letter-spacing`은 native 자간으로 지원한다. `text-transform`·`white-space` 변경은 미지원이다.
문구와 br을 직접 작성한다.
전체 장표 이미지로의 자동 대체는 없다.

로컬 CSS·폰트를 사용한다. 원격 HTTP 리소스는 브라우저에서 차단하므로 필요한 파일을 먼저 저장한다.
사용자가 제공한 HTML은 스크립트를 확인하고 신뢰할 수 있는 로컬 자료로 정리한다.

## 기기 목업

```bash
pptkit html device laptop  --left 520 --top 120 --size 560 --screen shots/web.png --alt "운영 대시보드"
pptkit html device phone   --left 1010 --top 230 --size 400 --screen shots/app.png      # size = 높이
pptkit html device browser --left 64 --top 190 --size 700 --screen shots/web.png --url app.example.com
```

출력된 조각(본체·화면·카메라 같은 도형과 스크린숏 그림, 주소 글)을 그대로 붙인다. PPT에서도 기기는 편집형 도형이고
화면만 그림이다. 브라우저 창 높이는 스크린숏 비율을 따른다. 견본: `deck.assets/components/devices.html`
(`assets/ui-dashboard.png`, `ui-mobile.png`은 견본용 가상 서비스 화면이므로 실제 화면으로 바꾼다).

## 실무 도식

```bash
pptkit html diagram process  "조사|현황과 문제 정의" "설계|대안 비교" "구축|개발과 연동" "확산|전사 적용" --top 230
pptkit html diagram funnel   "방문|12,000" "회원가입|3,200" "결제|640"          # 단계별·전체 전환율을 계산해 적는다
pptkit html diagram timeline "2019|창업" "2023|해외 진출|베트남·일본 법인" "2026|1,321억 원"
pptkit html diagram pyramid  "비전|…" "전략|…" "실행|…"
pptkit html diagram matrix   "결제 흐름 개선|82|78" "추천 기능|78|30" --x-label "실행 용이성" --y-label "효과" --quadrants "검토,우선 추진,보류,빠른 개선"
pptkit html diagram cycle    "계획|목표 설정" "실행|과제 추진" "점검|분기 리뷰" "개선|반영"
```

발표용: `--reveal`이면 칸·행·가지가 읽는 순서대로 한 클릭씩 나타나고 시사점 띠가 마지막 클릭이다(`data-anim`·`data-step`이 붙은 조각). 표로 정리된 자료는 인자 대신 파일 하나를 준다: `pptkit html framework risk 리스크.csv`(첫 행은 머리글, 행마다 `|`로 이은 항목. `raci`·`decision`은 머리글 행이 역할·기준, `journey`는 2~6열의 머리글이 행 이름, `bsc`는 관점·목표·지표·목표값·연결 열). xlsx도 된다.

숫자를 읽는 틀: `risk`는 점수(가능성×영향) 높은 순으로 번호를 매기고 15점 이상 점은 빨강·10점 이상은 주황, `gap`은 차이가 큰 항목부터 놓고 맨 위에 `최대 차이`, `okr`은 목표 띠에 결과들의 평균 진척(핵심 결과에 `|시작값`을 주면 현재/목표가 아니라 시작에서 나아간 만큼(현재−시작)/(목표−시작), 목표에 `↓`면 낮을수록 좋음, 목표당 핵심 결과가 2~5개가 아니면 ⚠), `raci`는 맨 아래 `역할별 업무량`(R·A 개수)을 단다. `kpitree`는 값(조·억·만·천·%·%p)을 읽어 자식의 곱(×)·합(+)이 부모와 5% 넘게 어긋나면 그 마디 아래 `⚠ 하위 계산과 N% 차이`를 적고, 조각 첫 줄 주석이 `numbers add up` 또는 `numbers check: 마디`로 결과를 알린다. 숫자가 맞지 않으면 원자료부터 확인한다.

공통 옵션은 `--left --top --width --height --accent`다. 항목은 `"라벨|설명"`(funnel은 `"라벨|값"`, matrix는 `"이름|가로 0-100|세로 0-100"`).
안쪽 라벨은 색면 밝기에 따라 흰색이나 진한 색이 된다. 출력은 `data-shape` 도형과 글 상자뿐이라 PowerPoint에서 바로 고친다.
견본: `deck.assets/components/diagrams.html`.

## 기획 프레임워크

```bash
pptkit html framework swot "전국 120개 매장; 재구매율 62%" "앱 이탈률 48%" "1인 가구 증가" "대형 플랫폼 진출"
pptkit html framework bmc "파트너" "활동" "자원" "가치 제안" "관계" "채널" "고객" "비용" "수익"   # 9칸 순서대로
pptkit html framework journey "인지|검색|SNS|1|가격 없음|가격 표시" "가입|가입|앱|-1.5|단계 많음|간소화" ...
pptkit html framework okr "지역 1위 신선 구독|수도권 밖 확장" "구독 가구|8200|12000|6000|성장팀" "불량률(%)|0.9|0.5↓|1.4"
```

변형: `swot`은 도움/해·내부/외부 축이 붙고(`--plain`이면 없음), `tows`는 SWOT에서 SO·WO·ST·WT 전략(전략 4개 또는 S·W·O·T 요인 4개 + 전략 4개), `3c`에 넷째 항목을 주면 세 원이 겹치는 벤 다이어그램과 가운데 핵심 성공 요인, `4p`에 7개를 주면 서비스업 7P, `5forces`는 칸 첫 줄의 `[상]·[중]·[하]`가 힘의 강도(배지·화살표 굵기), `bmc`·`lean`에 `--notes`면 포스트잇, `journey`는 감정 지점마다 표정 아이콘과 가장 낮은 곳의 `최대 불편`, `okr`는 `"O:목표|이유"`로 목표를 더하고 결과에 `|담당`, 낮을수록 좋은 결과는 목표에 `↓`(`불량률|1.2|0.8↓`), 진척 0.7 이상 정상·0.4 이상 주의·그 아래 위험 색이다. 모든 카드의 줄 앞 `[상]·[중]·[하]`는 영향도, `[+]·[-]`는 기회·위협, `[!]`는 경고 표시가 된다.

공통 옵션 `--takeaway "문장"`은 틀 아래(카드는 남는 공간)에 시사점 띠를, `--source "출처"`는 맨 아래 자료 줄을 넣는다. 줄 끝 `*`는 그 줄을 굵게(▶), 칸 제목 끝 `*`(`"가치 제안*|…"`)는 그 칸을 강조 테두리로 표시한다. 더 깊게: `tows` 요인은 S1·O2처럼 번호가 붙어 전략에서 가리킬 수 있고, `4p --4c`는 카드마다 고객 관점(고객 가치·고객 비용·편의성·소통)을, `5forces`는 다섯 힘이 모두 평가되면 가운데에 산업 매력도(높음·보통·낮음)를, `journey`는 첫 항목 `"#행동|채널|감정|고충|아이디어"`로 행 이름을 바꾼다. `asis`는 `"구분|현재|과제|개선|효과"`면 가운데 개선 과제 열이, `tree` 잎은 `"경로|근거 수치"`로 아래 메모가 붙고, `risk`는 값이 모두 3 이하(또는 상·중·하)면 3×3, `raci`는 업무마다 A 하나·R 하나 이상이 아니면 ⚠로 알리고, `bcg`에 `|이전 성장률|이전 점유율`을 더하면 이전 위치에서 이동 선이 그려진다.

어떤 틀을 쓸지는 `pptkit html frameworks 목적`이 고르고 바로 실행되는 예시 명령을 보여 준다. 그 밖의 틀(항목 형식):

| 종류 | 항목 | 비고 |
|---|---|---|
| `asis` | `"구분\|현재\|개선[\|효과]"` 행마다 | 회색 AS-IS → 강조색 TO-BE, 효과는 오른쪽 배지 |
| `tree` | `"뿌리 > 가지 > 잎"` 경로마다(뿌리는 하나, 5단계까지) | 로직·이슈 트리. 이름 끝 `*`는 강조. 연결선은 상자에 붙는다 |
| `kpitree` | `"경로\|값\|증감\|연산"` (연산은 그 마디의 자식을 잇는 ×·+) | 증감 `+`는 초록, `-`는 빨강 |
| `risk` | `"리스크\|가능성 1-5\|영향 1-5[\|대응[\|담당][\|대응 후 가능성,영향]]"` | 5×5 색 칸에 번호, 오른쪽 목록과 점수. 대응 후 위치를 주면 빈 원과 점선으로 잔여 리스크를 그리고 `20점 → 6점`, 맨 아래 `대응 후 노출 점수 42 → 22 (−48%)` |
| `raci` | 첫 행 `"구분\|역할…"`, 다음 `"업무\|R\|A\|C\|I…"` | PowerPoint 표. R 강조·A 진하게·C 옅게·I 회색 |
| `bcg` | `"사업\|성장률(%)\|상대 점유율(배)\|매출"` | 점유율은 로그 축(왼쪽이 높음), 원 넓이는 매출. 아래에 사분면별 매출 비중, 캐시카우가 없거나 스타 없이 물음표만 여럿이거나 개 매출이 30% 넘으면 ⚠ |
| `ansoff` | 4개: 시장 침투, 제품 개발, 시장 개발, 다각화. 제목에 `(40%)`면 성장 투자 배분 | 다각화로 갈수록 진해짐(위험 낮음·중간·높음). 배분은 칸마다 막대, 합이 100%가 아니거나 다각화가 30% 넘으면 ⚠ |
| `valuechain` | 9개: 지원 4(기업 인프라·인적 자원·기술 개발·조달) + 본원 5. 제목에 `(12%)`면 원가 비중 | 오른쪽에 마진 화살표. 원가 비중을 주면 활동마다 막대, 가장 큰 활동에 `최대`, 화살표에 마진(100% − 원가 합), 합이 100% 넘으면 ⚠ |
| `fishbone` | 첫 항목은 문제, 다음 `"범주\|원인; 원인"`(사람·방법·설비·재료·측정·환경). 원인 끝 `*`는 핵심 원인 | 뼈는 자유형 선, 범주 이름에 원인 수 `사람 (3)`. 핵심 원인이 있는 뼈는 빨강, 머리 아래에 `핵심 원인` 목록 |
| `positioning` | 첫 항목 `"왼쪽\|오른쪽\|아래\|위[\|원 크기의 뜻]"`, 다음 `"이름\|x\|y[\|크기][\|x,y]"`(-5~5, 0~10 점수도 5를 가운데로 읽는다). 우리는 이름 끝 `*`, `x,y`로 목표 위치 | 목표까지 점선. 크기(매출·점유율)를 주면 원 넓이가 크기에 비례하고 `원 넓이 = 매출`. 이름은 원·점선과 겹치지 않는 쪽에 |
| `stakeholder` | `"이름\|영향력 1-10\|관심도 1-10[\|태도 +·0·-][\|관리 방안]"` | 집중 관리·만족 유지·정보 공유·모니터링. 태도는 점 색(지지 초록·중립 회색·반대 빨강), 영향력 큰 반대는 `⚠ … 개별 설득 계획 필요`. 관리 방안을 주면 오른쪽에 집중 관리부터 목록 |
| `7s` | 7개: 공유 가치, 전략, 구조, 시스템, 스타일, 인력, 기술(`"이름\|짧은 설명"`) | 하드 요소 진하게, 모두 선으로 연결. 제목이나 설명 끝 `!`는 정렬 안 된 요소: 빨간 테두리, 공유 가치·전략과의 선이 붉게, 왼쪽 위에 손볼 요소 |
| `persona` | `"이름\|나이·직업\|한마디"` 다음 `"목표\|…"` `"불편\|…"` `"행동\|…"` `"채널\|…"`(4칸까지), `"가격 민감\|품질 중시\|70"`은 성향 막대 | 이니셜 원, 칸마다 아이콘 |
| `empathy` | 6개: 생각·감정, 보는 것, 듣는 것, 말·행동, 고충, 얻는 것 (+ 이름) | 가운데 사람 |
| `gap` | `"항목\|현재\|목표[\|단위][\|중요도]"` (낮을수록 좋으면 목표에 `↓`) | 현재 막대, 목표 눈금, 차이와 달성률. 중요도를 주면 차이 × 중요도 순으로 놓고 맨 위에 `우선 개선` |
| `minto` | `"핵심 메시지 > 근거 > 세부"` 경로(4단계까지). 앞에 `"S: 상황"` `"C: 문제"` `"Q: 질문"`(상황:·문제:·질문:도 된다) | 위에서 아래로, 연결선은 상자에 붙는다. SCQ는 왼쪽 띠가 되고 질문에서 결론으로 화살표. 근거가 하나뿐인 묶음은 주석 `check: 근거 하나뿐` |
| `decision` | 첫 행 `"대안\|기준:가중치\|…"`, 다음 `"대안명\|점수\|…"`(높을수록 좋음, 비용은 쌀수록 높은 점수). `기준:필수`는 통과 여부(O·X, 통과·미충족) | PowerPoint 표. 가중 점수 순으로 놓고 1위에 `추천`. 필수 기준을 못 넘은 대안은 회색 `탈락`으로 맨 아래, 점수·민감도에서 빠진다. 가중치 하나를 ±10%p 바꿨을 때 1위가 바뀌는지(민감도)와 1·2위 차이가 근소한지 아래 줄에 적는다 |
| `bsc` | `"관점 > 목표\|지표\|목표값[\|이어지는 목표, …]"` (관점: 재무·고객·프로세스·학습) | 전략 지도. 아래에서 위로 화살표가 상자에 붙고, 관점을 건너뛰는 연결은 상자 바깥 통로로 돈다. 지표 없는 목표는 `⚠ 지표 없음` |
| `roadmap` | 열마다 `"Now\|과제: 설명; 과제"`(2~5열, 열 이름 생략 시 Now·Next·Later) | 가까운 열일수록 진하게, 아래에 확정→탐색 막대. 카드 앞 `[상]`은 우선순위 배지 |
| `pricing` | `"이름\|가격\|대상\|기능; 기능; -빠진 기능"` (2~4개, 이름 끝 `*`는 추천) | 추천 요금제는 높고 테두리·배지. 모든 요금제에 있는 기능은 카드에서 빼서 아래 한 줄로 |
| `golden` | 3개: Why, How, What | 안쪽 원부터 나타나고 오른쪽 설명 줄이 원과 같은 색 |
| `vpc` | 6개: 고객 업무, 고충, 기대 이익, 제품·서비스, 고충 해소, 이익 창출 (+ 고객 이름) | 고충은 P1…, 이익은 G1…로 번호가 붙는다. 해소·창출 칸에 `P2 …`처럼 적으면 아래에 `적합도: 고충 3개 중 2개 해소(P1 남음)` |
| `tam` | 3개 `"이름\|규모\|정의[\|산출 근거]"` (TAM, SAM, SOM 순서) | 원은 고정 비율, 오른쪽 줄에 윗단계 대비 %. 근거를 곱셈(`420만 가구 × 연 43만 원`, `SAM × 3%`)으로 적으면 다시 계산해 5% 넘게 어긋나면 ⚠. 규모가 줄지 않거나 SOM이 SAM의 20%를 넘으면 알린다 |
| `aarrr` | `"단계\|사용자 수[\|설명][\|목표 전환율]"` 2~7개(수만 주면 획득·활성화·유지·추천·수익) | 막대 폭이 수에 비례하고, 단계마다 전환율, 가장 낮은 곳에 `최대 이탈`, 목표보다 낮으면 `목표 50% 미달`, 아래에 전체 전환 |
| `priority` | `"과제\|효과\|노력"` (1~5 또는 1~10), 또는 RICE `"과제\|도달\|영향 0.25~3\|확신 %\|노력 인월"` | 효과·노력 2×2. 빠른 성과 → 핵심 과제 → 틈새 과제 → 보류 순으로 번호를 매기고 오른쪽 목록에 사분면을 적는다. RICE면 점수(도달×영향×확신÷노력) 순 막대, 확신 50% 미만은 ⚠ |
| `moscow` | 열마다 `"Must\|과제: 설명; 과제"` (2~4열, 이름 생략 시 Must·Should·Could·Won't) | 로드맵과 같은 카드. Won't는 회색, 아래에 Must 비율(60% 넘으면 경고) |
| `ipa` | `"항목\|중요도\|만족도"` 3~12개(설문 평균 등 척도 자유) | 평균에서 나눈 2×2. 중요한데 만족이 낮은 `집중 개선`부터 차이(중요도−만족도) 순, 현상 유지·점진 개선·과잉 투자. 맨 아래 집중 개선 항목 |
| `errc` | 4개: 제거, 감소, 증가, 창조(각각 `"요인; 요인"`) | 블루오션 그리드. 왼쪽 열은 원가(제거·감소), 오른쪽 열은 가치(증가·창조). 빈 칸은 ⚠ |
| `canvas` | 첫 항목 `"요인\|요인\|…"`(3개 이상), 다음 `"이름\|점수\|…"`(1~5 또는 1~10, 우리는 이름 끝 `*`) | 전략 캔버스(가치 곡선). 아래 줄에 경쟁 평균보다 높인 요인·덜어낸 요인과 평균 차이, 곡선이 거의 같으면 ⚠ |
| `stp` | `"세그먼트\|규모\|매력도 1-5[\|특징]"`(표적은 이름 끝 `*`), `"P: 포지셔닝 문장"` | 세분화 막대(규모 비례)·표적 카드(전체 대비 몫)·포지셔닝 문장. 표적이 없거나 더 매력적인 세그먼트를 뺐으면 ⚠ |
| `pdca` | 4개: Plan, Do, Check, Act(`"내용; 내용"`, 제목 끝 `*`는 지금 단계), 앞에 `"#주제"` | 시계 방향 순환 화살표(상자에 붙음), 가운데 주제, 지금 단계에 `지금 여기` |
| `5why` | 문제, `"왜?"`의 답 2~5개, `"대책: …"` | 아래로 이어지는 사슬, 마지막 답은 `근본 원인`, 옆에 대책. 왜가 셋 미만이거나 대책이 없으면 ⚠ |
| `pareto` | `"원인\|건수"` 3개 이상(기타는 늘 마지막) | 건수순 막대, 누적 비율 선, 80% 선. 80%까지의 핵심 소수는 강조색, 오른쪽에 목록과 요약. 기타가 15% 넘으면 ⚠ |
| `breakeven` | `"고정비\|1.2억"`, `"단가\|2만 원"`, `"변동비\|8천 원"`[, `"판매량\|1.4만 개"`] | 매출선·총비용선·고정비선과 손익분기점, 오른쪽에 손익분기 판매량·매출, 공헌이익률, 예상 이익, 안전 한계율. 판매량이 손익분기보다 적으면 ⚠. 아래 줄에 민감도: 단가 −10%·변동비 +10%·고정비 +10%일 때 손익분기 판매량 변화 |
| `logic` | 5개: 투입, 활동, 산출, 성과, 영향(`"내용; 내용"`, `지표: …` 줄은 측정 지표), 여섯째는 전제·외부 요인 | 정부 과제·사업 계획의 로직 모델. 지표는 아래 줄, 성과·영향에 지표가 없으면 빨간 `지표 없음` |
| `scenario` | `"가로축\|왼쪽\|오른쪽"`, `"세로축\|아래\|위"`, 시나리오 4개(왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래) | 이름 끝 `*`는 기준 시나리오, 이름 속 `(40%)`는 확률이며 합이 100%가 아니면 ⚠ |

공통 옵션은 `--left --top --width --height --accent`다. `--accent`를 빼면 덱의 강조색(`--deck`, 또는 지금 폴더의 덱 하나), 개인화 brand 색, 남색 순으로 정하고 첫 주석 끝에 `accent #… (출처)`를 적는다. 패널·facts·흐름도·도식·조직도·달력·아이콘도 같다. 칸마다 글 크기는 들어가는 가장 큰 크기(카드 20~12px)로 정한다. 틀이 넘침 없이 들어간다고 측정된 크기(`pptkit/panel_fit.json`)보다 작은 영역을 주면, 들어가는 크기로 그린 뒤 위치·크기·글자를 함께 줄여 넣고 첫 줄 주석에 `scaled N%`를 적는다(85% 아래면 `preview`의 `의도` 줄이 알린다). SWOT·3C·4P·PEST 카드는 내용만큼만 높아지고 조각 첫 줄 주석에 남는 공간의 시작 위치를 적는다. 5 Forces 화살표는 상자에 붙은 연결선, 고객 여정의 감정 곡선은 자유형이다. 견본: `components/frameworks.html` 49장.

## 업무 흐름도

```bash
pptkit html flow flow.csv --top 170 --height 470 [--accent "#164F46"]
pptkit html flow "신청|신청자" "검토?|팀장|승인:결재, 반려:신청" "결재|본부장"     # 단계|담당|다음|종류
```

CSV 열은 단계(필수), 담당·다음·종류(선택)다. 담당마다 가로 레인이 생기고 단계는 목록 순서대로 왼쪽에서 오른쪽으로
놓인다. 다음이 비면 다음 행으로 이어진다. `조건:단계`를 쉼표로 나열하면 판단 분기가 되고, 조건 글이 화살표 옆에 붙는다.
종류는 시작·끝(둥근 막대), 판단(마름모, 이름이 ?로 끝나도 판단), 그 밖은 작업 상자다. 앞 단계로 돌아가는 화살표(반려·보완)는
상자 아래나 위로 돌아간다. 화살표는 모두 상자에 붙은 연결선이고 단계 이름은 상자 안 글이라, PowerPoint에서 상자를
옮기거나 글을 고쳐도 흐름이 유지된다. 단계 열이 칸 폭 96px보다 좁아지면 오류로 알린다. 견본: `components/diagrams.html` 8장.

## 애니메이션·화면 전환

```html
<section class="slide" data-transition="fade" data-dir="left" data-advance="4">  <!-- fade · push · wipe · cover · split · zoom · morph -->
<p data-pptx="text" data-anim="fade" data-step="1">…</p>          <!-- appear · fade · wipe · rise · fly · zoom · type -->
<p data-pptx="text" data-anim="fade" data-step="1+" data-delay="200">…</p>   <!-- 1+: 클릭 1의 앞 효과 뒤에 -->
<div data-pptx="shape" data-emph="pulse" data-emph-step="2" …>     <!-- pulse · grow · spin · teeter · dim -->
<div data-pptx="shape" data-path="M0 0 L300 0" data-path-step="3" …>  <!-- 서 있는 자리 기준 px 경로 -->
<div data-pptx="shape" data-exit="fade" data-exit-step="4" …>       <!-- fade · fly · zoom · wipe · disappear -->
<div data-pptx="shape" data-morph="photo" …>                        <!-- 다음 장의 같은 이름과 모프로 이어짐 -->
```

요소마다 등장·강조·경로·퇴장을 하나씩 달 수 있고, 각각 자기 클릭(`data-step`·`data-emph-step`·`data-path-step`·`data-exit-step`)에서
움직인다. 같은 숫자는 함께, `2+`는 클릭 2의 앞 효과가 끝난 뒤, `0`은 장이 열릴 때다. 숫자가 없으면 DOM 순서대로 하나씩이다.
`data-dir`(left · right · up · down)은 들어오는 쪽(퇴장은 나가는 쪽), `data-by="word|letter"`는 글을 단어·글자 단위로,
`data-dur`·`data-delay`는 등장의 길이·지연(ms)이다. 도형 안 글(`data-in`)은 그 도형과 한 효과로 묶인다.
효과는 PowerPoint의 프리셋 번호로 기록되어 애니메이션 창에 제 이름으로 보인다(LibreOffice로 다시 읽어 확인).
모프는 두 장의 같은 `data-morph` 이름을 잇는다(PowerPoint 2019·365, 이전 버전은 서서히 전환).
PNG 미리보기에는 움직임이 없으니 `pptkit html motion deck.html`의 GIF와 클릭별 장면으로 확인한다.
언제 무엇을 쓰는지와 지킬 것은 [모션](motion.md). 발표·교육 장표에만 쓰고, 배포용 자료에는 쓰지 않는다.

## 활동 타이머

```bash
pptkit html timer 10 --top 600 --label "활동 10분 · 둘씩 짝" --done "시간이 끝났습니다" [--start open]
```

슬라이드 쇼에서 첫 클릭(또는 장이 열릴 때)부터 10분 동안 막대가 오른쪽부터 줄어들고, 다 줄면 `--done` 문구가 나타난다.
PowerPoint의 닦아내기 나가기 효과라 편집기에서 시간을 바꿀 수 있다. `data-timer`를 단 요소만 효과 길이를 60분까지 받고,
모션 미리보기(GIF)에서는 3초로 줄여 보여 준다.

## 링크

```html
<p data-pptx="text">작업 모음: <a href="https://example.com/work" style="color:var(--accent-ink)">example.com/work</a></p>
<p data-pptx="text" data-href="mailto:me@example.com">me@example.com</p>   <!-- 글 상자 전체 -->
<img data-pptx="image" data-href="https://example.com/case" …>             <!-- 도형·이미지·로고·QR·아이콘 -->
```

글 안의 `<a href>`는 그 글자만 누르면 열리는 PowerPoint 하이퍼링크가 된다. 색은 HTML에 쓴 색 그대로다(PowerPoint 2019·365,
이전 버전은 테마의 파란색). 밑줄이 필요하면 CSS로 준다. `data-href`는 요소 전체를 누르면 열리게 하고 글자 모양을 바꾸지 않는다.
주소는 `https://`·`http://`·`mailto:`·`tel:`만 받는다(그 밖은 `preview`에서 멈춘다). 붙여 넣은 주소의 공백은 `%20`으로 바꿔 받는다. 슬라이드 쇼와 `render --pdf`로 만든 PDF에서
열리고, PDF 줄에 링크 수가 나온다. 포트폴리오·제안서처럼 PDF로 제출하는 자료의 연락처·데모·저장소 주소에 쓴다.

장 이동: `href="#3"`(3번째 장) 또는 `href="#part-2"`(그 `id`를 가진 `section`)는 PowerPoint의 '슬라이드로 이동' 동작이 된다.
`data-href="#1"`도 같다. 목차의 장 제목, "목차로" 단추에 쓴다. 슬라이드 쇼와 PDF에서 그 장으로 간다.
없는 장을 가리키면 `preview`가 멈춘다. 링크 글자는 `style="color:inherit;text-decoration:none"`로 본문과 같게 둘 수 있다.

## 긴 표 나누기

```html
<table data-pptx="table" data-split="630" …>…</table>      <!-- 행이 630px 아래로 내려가면 다음 장으로 -->
<p data-pptx="text" data-repeat …>※ 자료: …</p>              <!-- 이어지는 장에도 남길 요소 -->
```

`data-split`을 단 표가 그 값(장 위에서부터 px, 기본 640)을 넘으면, `preview`와 `build`가 넘친 행을 장을 복사해 이어 붙인다.
이어지는 장에는 제목(뒤에 " (계속)"), 머리글 행, `data-repeat`를 단 요소, 쪽 번호만 남는다. 마지막 장에 3행보다 적게 남지 않게 나누고,
세로 병합이 걸친 행 사이에서는 자르지 않는다. HTML 파일은 그대로이고 결과에 `표 나눔` 줄이 나온다. 숫자 장 이동(`#3`)은 나누기 전의 장을
가리키도록 고정된다. 붙임·부록의 긴 목록에 쓰고, 본문 표는 요약해 한 장에 담는다.

## 쪽 번호·구역

```html
<p data-pptx="text" data-field="slide-number" class="caption muted" style="left:1104px;top:676px;width:112px;text-align:right">- 3 -</p>
<section class="slide report" id="part-2" data-section="Ⅱ. 현황 및 문제점">…</section>
```

`data-field="slide-number"` 글의 첫 숫자는 PowerPoint의 슬라이드 번호 필드가 된다. 장을 넣거나 옮기면 번호가 저절로 바뀐다.
HTML에는 지금 쪽 번호를 그대로 쓴다(앞뒤 글자는 유지된다). `data-section`을 단 장부터 다음 구역 전까지가 PowerPoint 구역이 된다.
첫 장에 구역이 없으면 '기본 구역'으로 묶는다. 슬라이드 정렬 보기와 탐색 창에서 장 묶음으로 보이므로 장이 많은 보고서·교육 자료에 쓴다.

## 손그림 강조 표시

```bash
pptkit html mark circle    --left 100 --top 350 --width 230 --height 90     # 대상 영역을 감싸는 동그라미
pptkit html mark underline --left 178 --top 500 --width 126 --height 30 [--double]   # 글 상자 아래 가장자리를 따라
pptkit html mark highlight --left 60 --top 214 --width 392 --height 44      # 형광펜: 글보다 앞(DOM 위쪽)에 둔다
pptkit html mark arrow --to up-right | box | check | cross   [--color "#1F3A68"] [--stroke 3] [--seed 2]
```

상자는 표시할 대상의 영역이다. 선은 끝이 흔들리고 살짝 휘며, 같은 명령은 같은 선을 낸다(`--seed`로 다른 손).
출력은 `data-pptx="vector"`라 PowerPoint에서 선 색·굵기를 바로 바꾼다. 발표·교육 장표에서 한 장에 한두 개만 쓴다.

## 개조식 문단

```bash
pptkit html bullets "□ 문의량은 늘었지만 인력은 그대로임" "  ○ 월 문의 **12,400건**(전년 대비 +21%)" \
                    "    - 전화·메일·채팅이 따로 접수됨" "※ 자료: 상담 기록" --left 64 --top 226 --width 1152 --height 420 [--size 20]
pptkit html bullets 본문.txt --top 226 --height 420     # 한 줄에 한 문단, 기호나 들여쓰기(두 칸에 한 단계)로 단계
```

단계는 기호(□ ○ - · 와 ※)로 정하고, 기호가 없으면 들여쓰기로 정해 기호를 붙인다. 문단마다 기호 글 상자와 본문 글 상자가
나란히 놓여, 두 줄째가 기호 아래가 아니라 본문 첫 글자 아래에서 시작한다. 줄은 번들 Pretendard로 재서 띄어쓰기에서 나누고
`<br>`로 고정하므로, 브라우저와 PowerPoint의 줄이 같고 다음 문단이 바로 아래에서 시작한다. `**강조**`는 굵은 강조색이다.
□는 2px 크고 굵게, -는 1px 작게, ※는 바로 위 문단 아래에 작은 회색으로 놓인다. `--height`를 넘으면 필요한 높이를 알리고 멈춘다.

## 회전

`data-pptx` 요소 자체에 준 `transform: rotate(-8deg)`는 PowerPoint 도형의 회전이 된다(시계 방향, 가운데 기준).
글·도형·그림·아이콘·벡터·QR·로고에 쓸 수 있고, 표·차트·지도·연결선·동영상은 회전하지 않는다.
요소를 감싸는 div에 준 transform, `scale()`·`skew()`는 PowerPoint로 옮겨지지 않으므로 오류로 멈춘다.
스티커와 메모지처럼 도형과 글을 함께 기울일 때는 두 요소의 상자 중심을 맞춘다(`pptkit html sticker`가 맞춰 출력한다).

## 장식 도형·스티커

```bash
pptkit html deco blob --left 760 --top 120 --width 440 --height 440 [--layers 2]   # 사진·숫자 뒤 부드러운 면
pptkit html deco wave --left 0 --top 560 --width 1280 --height 160 [--flip]        # 장표 아래(위) 물결
pptkit html deco dots|halftone|grid|plus|stripes [--gap 24] [--to right]           # 여백 무늬
pptkit html deco rings|arc|squiggle|sparkle|confetti|corner [--count 3] [--corner tr]
pptkit html sticker burst "NEW" | bubble "이거 되나요?" --tail br | ribbon "BEST 2026" | stamp "승인" | note "질문은 마지막에" | pill "진행 중"
```

색을 주지 않으면 덱의 강조색을 쓰고, 겹 무늬는 그 색을 옅게 쓴다(색종이는 강조색과 이웃 색 3개).
출력은 `data-pptx="vector"` 자유형이라 PowerPoint에서 채움·선·투명도를 바꿀 수 있다.
모든 점이 준 상자 안에 있어 HTML과 PPT의 모양이 같다. 같은 명령은 같은 모양을 내고, `--seed`를 주면 다른 모양이 나온다.
면 장식(blob·wave·dots 등)은 글·사진보다 앞(DOM 위쪽)에 둔다. 스티커는 도형과 글 상자가 따로 편집되고,
딱지·도장·메모지는 기본으로 조금 기울어진다(`--tilt 0`이면 똑바로).
blob과 스티커는 `data-ground`에 바탕색을 적어 두므로, 대비 점검이 그 위 글을 그 색에 대고 잰다.

## 앱 화면

```bash
pptkit html ui chat "-- 오늘 --" "상담사: 접수가 완료됐어요. @오전 9:41" "나: 마감이 언제인가요?" [--title 상담] [--bare]
pptkit html ui notify "예약 알림|내일 오전 10시 상담|준비물: 신분증|지금|calendar"
pptkit html ui mail "본문 문단" "[버튼 글]" --subject "제목" --sender 운영팀 --to 홍길동 --date "3월 2일"
pptkit html ui form "이름|홍길동" "이메일|~example@mail.com" "휴대폰|010-12|!번호를 끝까지 입력해 주세요" "[x] 동의" "[신청하기]" --title "참가 신청"
pptkit html ui post "본문" --author 스튜디오 --handle @studio --time "2시간 전" [--image 사진.png] --likes 1,204 --comments 88
pptkit html ui search "제목|주소|설명" --query "검색어"
pptkit html ui dialog "정말 삭제할까요?" "되돌릴 수 없어요." "[취소]" "[삭제]" [--icon triangle-alert]
pptkit html ui survey "Q. 이해하기 쉬웠나요?" "1-5|전혀 아니다|매우 그렇다|4" "Q. 도움이 된 활동" "(o) 실습" "( ) 발표" "~적어 주세요" "[제출]" --title "만족도 조사"
pptkit html ui ticket "일시|3월 4일(수) 19:00" "장소|본관 302호" --title "오픈 세미나" --code T-0042 [--label 초대권]
pptkit html ui receipt "수강료|2|120,000원" "-조기 할인|-20,000원" "=합계|100,000원" "~감사합니다" --title "신청 내역" --date "3월 2일"
pptkit html ui event "오픈 세미나" "노트북을 가져오세요" "[참석]" "[불참]" --date 2026-03-04 --time "오후 7:00" --place 302호 --people "김민준,이서연"
pptkit html ui kanban "할 일|문구 정리 #기획; 문자 초안 @이서연" "진행 중|설문 확정 #교육" "완료|대관 계약"
pptkit html ui checklist "## 행사 전" "[x] 장소 확정 @운영팀" "[ ] 문자 보내기 ~3/3" --title "행사 준비"
```

설문의 척도 칸은 2~11개이고 마지막 숫자가 고른 칸이다. 입장권은 `--code`가 있으면 떼는 쪽에 QR과 번호를 둔다.
영수증의 `-`로 시작하는 품목은 할인(강조색), `=`는 합계 줄, `~`는 아래 문구다. 일정 카드의 요일은 연도가 있는 날짜에서 계산한다.
칸반 카드의 `#태그`는 꼬리표, `@이름`은 담당 머리글자다. 체크리스트의 끝난 일은 취소선과 회색 글이 된다.

받는 사람이 실제로 보는 화면(안내 메시지, 알림, 신청서, 홍보 게시물)을 도형·글·Lucide 아이콘으로 그린다.
스크린숏이 아니어서 PowerPoint에서 문구를 바로 고칠 수 있고, 특정 메신저·SNS의 상표나 화면을 흉내 내지 않는다.
글 폭은 번들 Pretendard로 재서 말풍선·카드를 글에 맞춘다(한글은 띄어쓰기에서 줄바꿈).
알림·검색 설명은 두 줄을 넘으면 …로 줄인다. 화면이 글을 다 담지 못하면 멈추고 필요한 높이를 알려 준다.
휴대폰 틀 안에 넣으려면 `pptkit html device phone`의 화면 자리에 `ui chat --bare`를 같은 크기로 둔다.

## 사진 모양·색 맞춤

```bash
pptkit html frame arch 사진.jpg --deck deck.html --left 80 --top 120 --width 320 [--back 16]   # 아치, 뒤에 옅은 테두리
pptkit html frame circle|pill|squircle|blob|leaf|hexagon|diamond|slant|wave|notch|corner 사진.jpg --deck deck.html
pptkit html frame circle 사진.jpg --deck deck.html --tone duotone       # 자르면서 덱 색으로
pptkit html tone 사진.jpg --deck deck.html --mode duotone|mono|tint [--strength 0.6]
```

frame은 상자 크기에 맞춘 윤곽을 `clip-path: path('…')`로 출력하고, 빌드는 PowerPoint 그림을 같은 윤곽으로 자른다.
그림은 그림으로 남아서 그림 바꾸기를 해도 모양이 유지되고 자르기도 된다. 덱 폴더 밖의 사진은 `deck.assets/photos/`로 복사된다.
사진의 해상도가 상자보다 낮으면 첫 줄 주석이 알린다. 모양 사진은 `object-fit:cover`로 쓰고 `border-radius`와 함께 쓰지 않는다.
tone은 원본을 그대로 두고 덱 색 사본을 `deck.assets/photos/`에 만든다. duotone은 강조색의 어두운 색과 밝은 색 두 가지,
mono는 대비를 조금 높인 흑백, tint는 강조색을 옅게 덮은 사진이다. 출처가 다른 사진을 한 덱에 쓸 때 한 묶음처럼 보이게 한다.
제품·음식처럼 색이 정보인 사진에는 쓰지 않는다.

## 배경 그림

```bash
pptkit html backdrop mesh --deck deck.html          # 강조색과 이웃 색의 부드러운 빛: 표지·간지
pptkit html backdrop spotlight --deck deck.html --dark   # 가운데가 밝은 어두운 바탕: 큰 숫자 하나
pptkit html backdrop grain --deck deck.html         # 종이 결: 글 위주 장표
```

PowerPoint 도형으로는 그릴 수 없는 빛 번짐과 결을 덱 색 PNG(1280×720)로 만들어 `deck.assets/backdrops/`에 저장하고,
장표 맨 앞에 둘 `<img alt="">`를 출력한다. 투영 시 색 띠가 지지 않게 옅은 잡음을 섞는다.
두 가지 색 사이의 단순한 그라데이션은 편집 가능한 `linear-gradient` shape를 쓴다.
이미지의 평균색을 `data-ground`로 붙여, 대비 점검이 그 위 글을 평균색에 대고 잰다(빛이 강한 곳은 눈으로 확인한다).

## 인포그래픽 부품

```bash
pptkit html infographic pictogram 7/10 --size 52 --label "재방문 이용자 70%"     # 72%도 받는다, --icon user-round, --cols 10
pptkit html infographic harvey 0 25 50 75 100 --size 36                         # 하비 볼, 25 단위로 반올림
pptkit html infographic rating 4.5 --of 5 --size 36                             # 반 개 단위 별점과 "4.5 / 5"
pptkit html infographic progress 72 --width 560 --label "목표 달성률"            # 트랙·채움 막대와 퍼센트
```

공통 옵션은 `--left --top --accent`다. 사람 아이콘은 Lucide 아이콘이라 PPT에서 하나씩 색을 바꿀 수 있다.
하비 볼은 PowerPoint 원형(pie) 도형, 별은 별 도형이고 반쪽 별만 사용자 지정 도형이다.
비교표 안에 하비 볼을 넣을 때는 칸마다 `harvey 값 --left .. --top ..`을 출력해 붙인다.

## 추진 일정·조직도

```bash
pptkit html gantt plan.csv --left 64 --top 176 --width 1152 --height 470 [--today 2027-03-20] [--unit week|month|quarter] [--accent "#164F46"]
pptkit html org team.csv --left 64 --top 178 --width 1152 --height 470 [--accent "#164F46"]
pptkit html calendar 2026-09 "9.1|하반기 착수" "9.14-9.18|교육 주간" [--today 2026-09-10]
```

- `gantt`: 열 이름은 과제·시작·종료(필수), 담당·구분·마일스톤(선택)이다. 날짜는 2027-03-15, 2027.3.15, 2027-03, 2027년 3월을
  읽는다. 월만 쓰면 시작은 1일, 종료는 말일이다. 기간 길이로 주·월·분기 칸을 고르고, 구분마다 머리줄과 색을 준다.
  시작=종료이거나 마일스톤 칸이 Y면 마름모와 날짜로 그린다.
- `gantt --holidays`: 대한민국 공휴일(대체 휴일 포함)을 옅은 붉은 띠로, 주 단위면 주말도 옅은 회색으로 깐다.
  `--start`/`--end`로 기간을 좁히면 막대는 그 기간 안으로 잘리고 기간 밖 마일스톤은 빠진다.
- `calendar 2026-09 "9.1|착수" "9.14-9.18|교육 주간"`: 월간 일정표. 일요일·공휴일은 빨강, 토요일은 파랑, 공휴일 이름을 적고
  `--today`(기본 오늘)를 강조한다. 일정은 주마다 막대로 나뉘고 겹치면 줄을 나눠 높이를 맞춘다.
  공휴일 자료는 2024~2035년(`holidays` 패키지로 계산)이고, 앞으로의 선거일·임시공휴일은 `(예정)`이거나 빠질 수 있다.
- `org`: 이름·상위(필수), 직책(선택). 상위가 빈 칸인 하나가 맨 위, 그 아래가 가로로 놓이는 분과·팀, 그 아래는 세로로 쌓는다.
  상위에 적힌 이름이 목록에 없거나 맨 위가 둘 이상이면 멈춘다.
- 출력은 도형·글 상자뿐이라 PowerPoint에서 막대 길이·이름을 바로 고칠 수 있다. 일정이 바뀌면 CSV를 고쳐 다시 출력한다.
  견본: `deck.assets/components/schedule-org.html`.

## 컬러 이모지

```bash
pptkit html emoji 축하 성장                                   # 후보 보기: party-popper 🎉 파티 · …
pptkit html emoji 축하 1등 아이디어 --deck deck.html --left 120 --top 300 --size 96 --across
```

Fluent Emoji Flat(Microsoft, MIT) 1,586개를 SVG로 묶어 두었다. 한국어 이름·키워드는 유니코드 CLDR 주석이고, 업무에 자주 쓰는
단어(축하·성장·목표·1등·회의·교육·보안 …)는 대표 이모지를 먼저 고른다. `--deck`을 주면 고른 이모지만 표시 크기의 3배 투명 PNG로
렌더해 `deck.assets/emoji/`(없으면 덱 옆 `emoji/`)에 두고 `img` 조각을 출력한다. 대체 텍스트는 한국어 이름이다.
교육·행사·사내 안내처럼 친근한 장표에 쓰고, 임원 보고·제안서에는 선 아이콘(`data-pptx="icon"`)을 쓴다.
`--style 3d`는 같은 이모지의 입체판(Fluent Emoji 3D, MIT, 256px PNG)을 쓴다. 3D 그림은 패키지에 넣지 않고, 고정한 커밋에서 쓰는 것만 한 번 내려받아 `emoji/<이름>-3d.png`로 둔다(GitHub, 막히면 jsDelivr). 인터넷이 안 되면 기본(flat)을 쓴다. 한 덱 안에서는 3D와 평면을 섞지 않는다.

## 브랜드 로고

```bash
pptkit html brand --find 카카오톡 "google cloud"                       # 후보 보기
pptkit html brand 카카오톡 네이버 노션 --left 100 --top 200 --size 72 --gap 110 [--down] [--mono "#1B2430"]
```

Simple Icons 3,476개(모음은 CC0, 일부 아이콘은 자체 라이선스)를 묶어 두었다. 출력은 `<i data-pptx="brand">` 안에 SVG가 든 조각이라
스크립트 없이 미리보기가 되고, PPT에서는 브랜드 색으로 채운 벡터 도형 하나가 된다. `--mono`는 모든 로고를 한 색으로(어두운 띠 위면 #FFFFFF).
로고는 각 회사의 상표다. 연동·도입·기술 스택처럼 사실을 밝히는 데만 쓰고, 고객사 로고는 동의를 받은 경우만 쓴다.
Slack·Microsoft·AWS처럼 회사 요청으로 빠진 로고는 없다고 알려 준다. 겹치는 경로를 쓰는 일부 로고는 PowerPoint에서 겹친 부분이 비어 보일 수 있다.

## 사람 일러스트

```bash
pptkit html person 김민준 이서연 박도윤 --deck deck.html --left 64 --top 160 --size 180 --across [--circle] [--face 고민]
```

Open Peeps(Pablo Stanley, CC0) 상반신을 이름으로 만든다. 같은 이름은 항상 같은 사람이라 페르소나·담당자를 여러 장에서 일관되게 쓴다.
표정은 웃음(기본)·활짝·차분·설명·고민·피곤·진지·놀람·단호·만족·당황·의심. `--head`(short2·bun·long·grayShort 등),
`--skin 1-5`, `--hair`, `--clothing "#164F46"`(덱 강조색), `--glasses none|glasses..glasses5`로 고정할 수 있다.
`--circle`은 옅은 원 위에 원형으로 자른다. 실제 인물 사진이 아니라는 점을 장표에서 오해하지 않게 쓴다(가상 페르소나 등).
`--style notionists`(노션 스타일 흑백 선화, Zoish, CC0)나 `--style lorelei`(Lisa Wischofsky, CC0)를 주면 선화 얼굴이 된다. 이 두 스타일은 보고 장표에 맞는 차분한 입 모양만 고르고(`--face any`면 전부), `--glasses`·`--beard`(variant01.. 또는 none), lorelei는 `--hair "#hex"`를 고정할 수 있다. 스타트업·서비스 소개처럼 가벼운 장표에는 선화, 교육·안내에는 Open Peeps가 어울린다.

## 국기

```bash
pptkit html flag 중국 미국 베트남 --deck deck.html --left 64 --top 170 --size 48 [--gap 12] [--across] [--round]
```

flag-icons(MIT) 271개를 PNG로 묶어 두었다. 덱이 쓰는 국기만 `deck.assets/flags/`(없으면 덱 옆 `flags/`)로 복사하고
`img` 조각을 출력한다. 이름은 세계 지도와 같은 별칭(미국·US·USA·United States)에 EU·유엔·잉글랜드를 더해 찾는다.
흰 바탕 국기도 경계가 보이도록 1px 테두리 도형을 뒤에 둔다. `--round`는 1:1 국기를 원으로 자른다.

## 자료 바인딩

숫자를 옮겨 적지 않는다. `pptkit pivot`이 HTML 조각을 바로 출력한다.

```bash
pptkit pivot sales.xlsx --rows 권역 --cols year --val 3분기 --unit "억 원" --emit chart --id region [--type line]
pptkit pivot sales.xlsx --rows 지역 --cols year --val 3분기 --where 권역=영남 --emit table --id tb-region
pptkit pivot sales.xlsx --rows 권역 --cols year --val 3분기 --pct growth --emit cell --cell 영남,2026
pptkit pivot sales.xlsx --rows 지역 --val 3분기 --where year=2026 --unit "억 원" --emit map --id sales-map
```

- `chart`: `<script type="application/json" data-pivot="…">` 한 줄과 배치할 `div` 예시. 행이 항목, 열이 계열이다
  (`--type line`이면 시간이 항목 축). 색·글자 크기 같은 키는 JSON에 더해도 갱신 때 남는다.
- `table`: 머리글·합계 행이 있는 `data-pptx="table"`. 셀에 준 색·폭·정렬은 갱신 때 같은 위치의 셀이 이어받는다.
- 지점(버블): 지도 JSON에 `"points": {"평택": 420, "부산": 110}` 또는 `[{"name":"브로츠와프 공장","lat":51.11,"lon":17.03,"value":3}]`.
  이름은 ① 좌표 ② 그 지도의 지역(시도·구·나라) ③ 도시 목록(한국 70곳: Natural Earth 28곳+주요 시 시청 근삿값, 세계 1,123곳: 수도·주요 도시,
  호치민·LA 같은 다른 표기 포함) 순서로 찾는다. 값이 있으면 버블 크기가 값에 비례하고, 이름표는 짙은 바탕을 피해 놓인다.
  `values`와 함께 쓰면 색칠 위에 주황 점으로, 지점만 있으면 옅은 바탕에 점과 이름만 그린다. `pointColor`, `pointValues:false`로 바꾼다.
- `map`: 행이 시도·자치구·나라(또는 권역)인 결과를 지도 JSON으로 낸다. 행이 도시면 `points`로 낸다(지점·공장·해외 법인). 행 이름을 보고 한국·서울·세계 지도를 고른다.
  서울 자치구 지도를 쓰면 장표 출처에 "geoBoundaries(CC BY 3.0)"를 함께 적는다. `--where year=2026`처럼 한 시점을 고른다. 시도가 아닌 행(합계·기타)은
  빠지고 주석으로 알려 준다. 갱신하면 값만 바뀐다.
- `cell`: 문장 속 숫자 `<span data-pivot="…" data-cell="영남,2026">17.4</span>`. 단위·%는 span 밖에 쓴다.
  열이 하나인 결과(`--per`, `--minus`, `--cols` 없음)는 `--cell 서울`처럼 행만 쓴다. 열을 빼면 마지막 열을 쓴다.
- `pptkit html refresh deck.html --data q3.xlsx=q4.xlsx [--dry-run]`: 모든 `data-pivot`을 다시 계산해 값만 바꾼다.
  기록된 파일 경로도 새 파일로 바뀌어 다음 갱신에는 `--data`가 필요 없다. 이전 HTML은 `deck.html.bak`에 남는다.
  `문장 확인`에는 부호가 바뀐 숫자(늘었다/줄었다 문장을 다시 쓸 것)와, 바인딩 밖 문장에 남은 이전 자료 값이 나온다.
  경로는 HTML 폴더 기준으로도 찾는다.

## 회사 템플릿

```bash
pptkit html template corp.pptx          # 레이아웃·테마 색·서체·비워 둘 영역 + corp.template/layout-NN.png
pptkit html preview deck.html --template corp.pptx
pptkit html build deck.html --template corp.pptx
```

```html
<section class="slide" data-layout="표지" style="background:#fff url(corp.template/layout-01.png) center/cover">
```

- `data-layout`: 레이아웃 이름 또는 `html template`이 보여 준 번호. 없으면 빈 화면 레이아웃(없으면 개체 틀이 가장 적은 것).
- 레이아웃 그림 배경은 `data-layout`이 있는 `section`에만 허용되며 미리보기용이다. PPT에서는 레이아웃이 배경이 된다.
  배경색은 계속 불투명 단색으로 지정한다(템플릿 없이 빌드할 때 쓰인다).
- 장표의 개체 틀은 지운다. 모든 글은 HTML의 text box로 들어간다.
- 비워 둘 영역은 레이아웃과 마스터가 그리는 로고·띠·바닥글이다. 그 위에 글·표·차트·이미지를 두면 `겹침` 줄이 나온다.
- 어두운 배경색 장표는 `템플릿` 줄로 알린다. 템플릿에서는 레이아웃 배경이 쓰여 밝은 글자가 안 보일 수 있다.

## 명령과 결과

```bash
pptkit html init deck.html
pptkit html preview deck.html
pptkit html build deck.html -o deck.pptx
pptkit html render deck.pptx
pptkit qa deck.pptx --com
```

- `preview`: 구조 검사 + HTML PNG + contact sheet. 표·차트·이미지가 글과 겹치거나 글끼리 일부 겹치면 `겹침` 줄로,
  연속된 두 장의 큰 요소가 같은 자리에 같은 종류로 놓였거나 같은 종류의 근거(표·차트·이미지)가 3장 이상 이어지면
  `구도 점검` 줄로 알린다. 글은 상자가 아니라 실제 글자 범위로 판단한다. 디자인은 직접 확인한다.
  글자와 그 아래 색(먼저 그려진 색면, 표 셀, 장표 배경)의 대비가 WCAG AA(본문 4.5:1, 24px 이상 또는 굵은 18.66px 이상
  3:1)에 못 미치면 `대비` 줄로 알린다. 빔프로젝터에서는 더 흐려지므로 고친다. 사진 위 글자는 판단하지 않는다.
  제목 없는 장표와 `alt`가 없는 이미지는 `접근성` 줄로 알린다.
- `build`: native 요소 생성 + 저장된 텍스트 대조. 실패하면 기존 PPT를 대체하지 않는다.
- `deck.editable.json`: 요소 수와 텍스트 보존 결과. `visual_review: pending`은 의도적이다. 파일 해시와 장표별 글·위치·
  표 셀·차트 값도 함께 기록한다.
- `changes deck.pptx`: 빌드 이후 PowerPoint에서 바뀐 글(바뀐 부분과 앞뒤 문맥), 표 셀, 차트 값, 4px 넘는 이동,
  추가·삭제된 도형과 장표를 보여 준다. 중간에 넣은 장표는 새 장표 하나로 잡는다. 숫자를 바꿨는데 바뀌기 전 숫자가
  다른 글·표에 남아 있으면 `↳` 줄로 위치를 알려 준다. 글자 조각의 크기·굵기·색 변경(`서식` 줄)과 도형 채우기 색
  변경(`채우기` 줄)도 잡는다. HTML에는 `<span style="color:#C00000">17.4%</span>`처럼 옮긴다. 서체 종류·기울임·
  밑줄·표 셀 서식은 잡지 않는다.
- `build`는 기존 PPT가 빌드 후 고쳐졌으면 새 결과를 먼저 만들어 대조한다. PowerPoint 변경이 모두 들어 있으면
  덮어쓰고, 빠진 항목이 있으면 그 항목만 보여 주고 기존 파일을 그대로 둔다. 새 글 상자는 글이 들어 있으면 반영된
  것으로 보고, 이동은 6px 안의 위치까지 맞아야 한다. 버려도 되면 `--force`를 준다.
  pptkit 기록이 없는 같은 이름의 파일도 `--force` 없이는 덮어쓰지 않는다.
- `preview`는 PPT 쪽에서 만들 수 없는 차트 종류나 빠진 키(categories·series·source)를 바로 오류로 알린다.
- 글이 상자를 넘치면 멈추지 않고 고친다: 글자를 조금씩 줄이고(원래의 60%, 10px까지), 그래도 넘치면 상자를 아래로 늘린다(원래 높이의 3배 또는 +60px, 슬라이드 안까지). 고친 곳은 `자동 맞춤` 줄로 알리므로 글을 줄이거나 상자를 키워 원래 크기로 되돌린다. 그 한도를 넘는 넘침(작성 실수)만 오류로 멈춘다. 자동 맞춤을 원하지 않는 글에는 `data-nofit`을 붙인다.
- 예전 pptkit으로 만든 덱은 `<deck>.assets/`의 런타임 사본이 낡아 새 규칙(한글 줄바꿈 등)이 닿지 않는다. `preview`·`build`가 `갱신` 줄로 알리면 `pptkit html migrate deck.html`(목록만: `--dry-run`, 색·크기 토큰까지: `--tokens`)을 실행한다. 바뀐 파일은 `.pptkit-backup/`에 남는다.
- `preview`·`build`의 `배치` 줄은 늦게 눈에 띄는 깨짐을 알린다: 이미지·차트·표·지도·로고·아이콘끼리 겹침, 뒤에 그린 그림이나 불투명한 상자에 가려지는 글(PowerPoint도 HTML 순서대로 쌓는다), 놓인 상자 밖으로 나간 글, 글 위로 지나가는 선(축·눈금·연결선, 글 밑에 칩을 깔면 괜찮다), 슬라이드 끝에서 16px 안쪽의 내용, 원본보다 1.25배 넘게 늘린 이미지(흐림), `object-fit: fill`로 찌그러진 이미지, 절반 넘게 잘린 `cover` 이미지. 일부러 겹친 요소(사진 위 배지, 노트북 위 휴대폰)는 `data-overlap`을 붙인다.
- `render`: Windows PowerPoint 또는 다른 OS의 LibreOffice로 PNG 생성. 미적 통과를 뜻하지 않는다.
  `--pdf [경로]`를 주면 같은 렌더러로 배포용 PDF도 만든다. 슬라이드 제목이 PDF 책갈피가 된다.
  LibreOffice 렌더는 덱 옆의 `*.assets/fonts`(또는 `--fonts <폴더>`)를 이번 렌더에만 등록한다. 덱이 쓰는 서체가
  없으면 `서체 없음` 줄로 알리고, 그 렌더의 줄바꿈·폭은 실제와 다를 수 있다. LibreOffice는 한글과 숫자·영문 사이에
  자동 간격을 넣어 "24 시간"처럼 보일 수 있다. 이 간격은 파일에 없는 렌더러 동작이다.
- 글자: `section.slide`는 `word-break:keep-all`이라 한글이 낱말 가운데가 아니라 띄어쓰기에서 줄을 바꾸고, PPT 문단도 같은 규칙(`eaLnBrk="0"`)을 받는다. 한글이 든 런은 `lang="ko-KR"`, 한글 글꼴(ea)은 CSS 글꼴 목록에서 한글이 있는 첫 글꼴(`Inter, Pretendard`면 영문 Inter·한글 Pretendard)이다. 런의 글꼴에 없는 글자는 따로 떼어 Windows 글꼴로 지정한다: 이모지 Segoe UI Emoji, 한자 Malgun Gothic, 그 밖의 기호(✔ ☐ 등) Segoe UI Symbol. `build`가 `글꼴에 없는 글자 →` 줄로 알린다. 차트도 한국어·한글 글꼴로, 비어 있는 테마 한글 글꼴은 덱 글꼴로 채워 PowerPoint에서 새로 친 글도 같다. Pretendard가 가진 글자 범위는 `system/fonts/coverage.json`(scripts/build_font_coverage.py로 생성).
- HTML은 그대로 유지한다. HTML 수정 후 재변환하며 이전 감사용 사본을 몰래 재사용하지 않는다.
