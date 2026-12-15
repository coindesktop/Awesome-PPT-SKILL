# 차트와 자료 바인딩

`data-pptx="chart"`의 JSON 규칙과, `pptkit pivot --emit`으로 만든 숫자를 다음 자료로 갱신하는 바인딩이다. 요소 공통 규칙은 [HTML 변환 규칙](html-contract.md).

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
