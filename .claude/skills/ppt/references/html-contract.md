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

## 주제별 규칙

이 문서는 모든 덱에 해당하는 요소 규칙이다. 부품·차트의 세부 규칙은 필요할 때 해당 문서만 읽는다.

| 주제 | 문서 |
|---|---|
| 차트 종류·목표선·강조·설명, `pivot --emit` 바인딩과 `refresh` | [차트와 자료](charts-data.md) |
| 기획 프레임워크 46종(SWOT·BMC·TAM/SAM/SOM …) | [기획 프레임워크](frameworks.md) |
| 단계·깔때기·피라미드·순환도, 업무 흐름도, 간트·조직도, 인포그래픽 | [도식](diagrams.md) |
| 기기 목업, 장식·스티커, 앱 화면, 사진 모양, 배경, 이모지, 로고, 사람, 국기, 손그림 표시 | [시각 부품](visuals.md) |
| 애니메이션·화면 전환·활동 타이머 | [모션](motion.md) |
| 회사 PPT 템플릿 | [회사 템플릿](templates.md) |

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
