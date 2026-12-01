---
name: ppt
description: >-
  Create and revise PowerPoint decks with HTML-first visual design, browser previews,
  and editable native PowerPoint text, shapes, tables and charts. Use for presentations,
  proposals, reports, pitches, education and edits to .pptx files. Includes pptkit data
  analysis and a separate repeatable Markdown report workflow.
---

# ppt

목표는 **다른 사용자가 별도의 디자인 지시를 하지 않아도 읽기 좋고 편집 가능한 PPT를 얻는 것**이다.
새 자료는 **HTML 디자인 → 브라우저 검수 → 편집형 PPT 변환 → PPT 시각 검수**로 만든다.
구조 검사 통과와 디자인 품질은 다른 결과다. `QA OK`만 보고 완성됐다고 말하지 않는다.

## 작업 경로

- **새 자료·디자인 개선:** [Studio 디자인 시스템](references/studio-system.md)과 [디자인 방법](references/html-first-design.md)을 먼저 읽고 아래 흐름을 따른다.
- **수치만 갱신하는 반복 보고·기존 deck.md 유지:** [Markdown 보고 흐름](references/markdown-workflow.md).
  HTML로 만든 덱이면 `pptkit html refresh`로 바인딩된 숫자를 갱신한다([HTML 변환 규칙](references/html-contract.md)의 자료 바인딩).
- **기존 HTML 수정:** HTML을 수정하고 변환·검수를 반복한다. PPT만 고치고 원본을 방치하지 않는다.
  사용자가 그사이 PowerPoint에서 직접 고쳤을 수 있으니 먼저 `pptkit html changes deck.pptx`를 실행한다.
  나온 글·숫자·위치·장표 변경을 HTML에 옮긴 뒤 다시 빌드한다. `build`는 새 결과에 그 변경이 모두 들어 있을 때만
  기존 PPT를 덮어쓰고, 빠진 항목이 있으면 그 항목만 보여 주고 멈춘다. 사용자가 버려도 된다고 한 경우에만 `--force`를 쓴다.
  바뀐 숫자가 자료(`pivot` 결과)와 다르거나 `↳ 바뀌기 전 숫자가 그대로 있는 곳` 줄이 나오면, 옮기기 전에 사용자에게 확인한다.
- **외부 PPT 일부 수정:** `pptkit map` → `pptkit read` → `pptkit patch`. [편집 문법](references/editing.md).
  기존 구도를 보존하고 수정한 장표를 렌더해 확인한다.

## 준비

```bash
uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"
pptkit html setup
pptkit install-skill
```

개발 중에는 저장소에서 `uv pip install -e ".[html]"`로 설치한다. Chromium은 `html setup`이 준비한다.
PPT 렌더에는 Windows PowerPoint 또는 LibreOffice가 필요하다.
의존성이 없으면 설치 방법과 가능한 검수 범위를 알린다. 전체 장표 이미지로 우회하지 않는다.

## 새 자료 제작

### 1. 전달할 내용을 정한다

요청과 첨부 자료에서 목적, 독자, 핵심 주장, 분량, 발표용/배포용을 파악한다.
결과를 바꿀 만큼 중요한 정보만 묻는다. 샘플 요청이나 위임받은 작업은 가정을 짧게 밝히고 진행한다.
`pptkit profile`의 기존 선호와 `pptkit plan <purpose>`의 구성안을 참고한다.
사용자가 정한 구조를 우선한다. 임시로 추정한 직무·취향을 영구 프로필에 저장하지 않는다.
`brief.yaml`에 목적·독자·요청 행동·분량·문체를 기록하고 `pptkit tone --brief brief.yaml`을 참고한다.
`tone`·`design` 키는 기존 CLI 디자인 이름이다. 자유 문체나 Studio 방향을 그 키에 넣으면 오류가 난다.
Studio 방향은 `studio_design`, 문체 설명은 `writing_style`에 기록한다. 최소 예:

```yaml
purpose: proposal
reader: 운영 승인자
ask: 시범운영 범위와 예산 승인
mode: balanced
formality: neutral
slides: 8
studio_design: product
writing_style: 간결한 한국어 설명체
```

`mode`는 `present` / `handout` / `balanced` 중 선택한다. tone의 기존 테마 추천은 참고용이며 Studio 방향을 덮어쓰지 않는다.
실행 기획안이면 [운영 가능한 제안서](references/practical-proposals.md)를 읽고 대상·일정·물량·예산·담당·예외를 서로 맞춘다.

### 2. 디자인 방향과 에셋을 정한다

Studio의 세 방향 중 목적에 맞는 하나를 선택한다. 편집형 `editorial`은 사진·큰 문장·비대칭,
제품형 `product`는 사용자가 받거나 쓰는 것·사용 흐름·행동, 전략형 `strategy`는 지표·차트·비교·결정이 중심이다.
각 방향은 토큰·정보 밀도·대표 구도가 다르다. 색만 바꾼 같은 덱 세 개를 만들지 않는다.
사용자 브랜드에 맞게 의미 토큰과 에셋을 바꾸되, 구도의 비율과 읽는 순서는 유지한다.

HTML 작성 전에 `design.md`에 독자가 결정할 일, 서체·배경·강조색·정보 밀도,
장표별 주장·근거·구도, 필요한 에셋의 역할·출처·편집 여부를 짧게 기록한다.
사용자 레퍼런스에서는 크기 비율·정렬·여백·이미지 처리 방식을 추출한다.
문구와 브랜딩을 복제하지 않는다. 레퍼런스가 없어도 주제와 독자에 맞춰 방향을 정한다.
판단 기준과 에셋 제작 예시는 [디자인 방법](references/html-first-design.md)에 있다.
먼저 이용자가 실제로 받거나 쓰는 것, 또는 주장을 입증하는 근거를 찾는다.
서비스·교육·프로그램의 대표 비주얼은 [사용물 중심 에셋](references/working-artifacts.md)의 선택 기준을 따른다.
추상적인 장식보다 안내지·기록지·실물·화면처럼 내용을 설명하는 대상을 크게 보여준다.

### 3. HTML을 만든다

```bash
pptkit html designs
pptkit html init deck.html --design editorial
```

생성된 파일은 선택한 디자인 시스템의 6장 견본이다. 함께 복사된 `deck.assets/layouts.json`에서
주장에 맞는 구도를 고르고 견본의 문구·가상 데이터·이미지를 사용자 자료로 바꾼다.
견본의 타이포 비율·여백·대비는 기준으로 삼고 장수·순서는 내용에 맞춰 구성한다.
`deck.assets/components/working-artifacts.html`에는 안내지·기록지, 교육 검토지, 실행 조건표의 편집형 예제 3장이 있다.
필요한 장표의 구조를 가져오고 내용·색·서체는 현재 덱에 맞춘다. 모든 덱에 사용물을 억지로 만들지는 않는다.
브라우저용 Pretendard 서체가 포함된다. PPT를 여는 PC에는 같은 서체를 설치해야 한다(`pptkit html fonts deck.pptx`로 확인, `--install`로 설치. build가 이 PC에 없는 서체를 경고한다).
회사 PPT 템플릿을 써야 하면 먼저 `pptkit html template corp.pptx`를 실행한다. 자주 쓰면
`pptkit profile set template=<경로>`로 저장해 두고, 프로필 보고에 `TEMPLATE` 줄이 보이면 그 템플릿을 쓴다. 레이아웃 이름, 테마 색·서체,
로고·띠처럼 비워 둘 영역, 레이아웃별 PNG가 나온다. 테마 색·서체를 CSS 변수로 옮기고, 각 장표에
`data-layout="표지"`처럼 레이아웃을 지정한다. 레이아웃 PNG는 `section`의 배경 그림으로 넣어 미리보기에서만 쓴다.
각 `section.slide`는 1280×720px 고정 크기다. 공통 색·서체는 CSS 변수로 관리하고,
[HTML 변환 규칙](references/html-contract.md)에 맞춰 `data-pptx`를 표시한다.
HTML/CSS와 로컬 에셋을 직접 작성할 수 있다.

본문·기본 도형·관계도는 편집 가능한 요소로 유지한다. 사진·일러스트·화면은 이미지로 넣는다.
아이콘은 이미지 대신 `<i data-pptx="icon" data-icon="이름">`을 쓴다. 이름은 `pptkit icons 매출`처럼 한국어로도 찾는다.
PPT에서 색을 바꿀 수 있는 벡터 도형이 된다. KPI 카드처럼 아이콘이 면으로 보여야 하면 `data-weight="duotone"`이나 `"fill"`(Phosphor)을 쓴다. 한 장 안에서는 선과 면을 섞지 않는다. 장식으로 모든 제목에 붙이지 말고, 항목을 구별하거나 개념을 빨리 읽히게 할 때만 쓴다.
단계·깔때기·연혁·피라미드·2×2 매트릭스·순환도는 `pptkit html diagram <종류> "라벨|설명" ...`이 출력한 조각을 쓴다.
화살표·마름모가 필요하면 shape에 `data-shape="chevron"`처럼 기본 도형을 지정한다.
비율(10명 중 7명)·충족도 비교(하비 볼)·평점·달성률은 `pptkit html infographic pictogram|harvey|rating|progress`를 쓴다.
월간 일정은 `pptkit html calendar 2026-09 "9.14-9.18|교육 주간"`(공휴일 표시), 주 단위 일정은 `gantt --holidays`로 공휴일을 보인다.
업무 절차·결재 흐름은 `pptkit html flow 절차.csv`(단계·담당·다음·종류)를 쓴다. 상자에 붙은 화살표라 PowerPoint에서 옮겨도 이어진다.
직접 그린 도형끼리 화살표가 필요하면 `<div data-pptx="connector" data-from="a" data-to="b">`를 쓴다.
추진 일정과 추진 체계(조직도)는 손으로 배치하지 말고 `pptkit html gantt 일정.csv`, `pptkit html org 조직.csv`가 출력한 조각을 쓴다.
앱·웹 화면은 `pptkit html device phone|laptop|browser --screen 스크린숏`이 출력한 기기 틀 조각에 담는다.
견본 화면(`ui-dashboard.png`, `ui-mobile.png`)은 가상 서비스이므로 실제 화면으로 바꾼다.
시도·권역·나라별 수치는 막대 대신 지도가 나을 때 `pivot --rows 지역 ... --emit map`으로 지도(`data-pptx="map"`)를 쓴다.
행이 시도면 대한민국 시도 지도, 서울 자치구(강남구·마포구…)면 서울 지도, 나라면 세계 지도가 된다(수출국·해외 법인 등).
지점·공장·해외 법인처럼 도시 단위면 같은 명령이 지점 지도(`points`, 값에 비례한 버블)를 낸다. 목록에 없는 곳은 위경도를 준다.
발표에서 숫자·문장 하나를 짚을 때는 `pptkit html mark circle|underline|highlight|arrow`로 손그림 표시를 한두 개만 쓴다.
직접 그린 곡선·장식은 `<i data-pptx="vector"><svg viewBox><path/></svg></i>`로 쓰면 PPT 자유형이 된다.
설문·신청·자료 주소는 `pptkit html qr https://… --label "설문 참여"`로 QR 코드를 넣는다(벡터 도형, 어두운 배경에서도 흰 판으로 읽힘).
연동 서비스·기술 스택 로고는 `pptkit html brand 카카오톡 노션`으로 넣는다(사실 표시에만, 고객사 로고는 동의가 있을 때만).
가상 페르소나·담당자 얼굴은 `pptkit html person 이름 --deck deck.html [--style notionists|lorelei]`로 넣는다(같은 이름은 같은 얼굴, 실제 인물 사진 대용 금지, 노션 스타일 선화는 `--style notionists`).
교육·행사·사내 안내처럼 친근한 장표의 컬러 이모지는 `pptkit html emoji 축하 --deck deck.html [--style 3d]`로 넣는다(보고서에는 선 아이콘, 3D와 평면은 섞지 않음).
나라 이름 옆 국기는 `pptkit html flag 미국 중국 --deck deck.html --left .. --top ..`이 복사·출력한다. 국기를 장식으로 늘어놓지 않는다.
지도는 지역 차이가 주장일 때만 쓰고, 정확한 비교가 주장이면 막대 차트를 쓴다.
이미지에 제목·데이터 라벨을 함께 굳히지 않는다. 변환을 방해하는 장식은 표현을 단순화한다.
수치는 사용자 자료 또는 `pptkit data/pivot/fetch` 결과에서 가져온다. 빈 공간을 채우려고 수치를 만들지 않는다.
회사 엑셀(제목 줄, 병합 머리글, 소계, 각주, △ 음수)도 `pptkit data`가 정리하고 `정리:` 줄로 무엇을 뺐는지 알려 준다.
다른 시트는 `파일.xlsx#시트명`, 단위 변환은 `pivot --unit "억 원"`으로 한다. 직접 나누지 않는다.
차트·표·문장 속 핵심 숫자는 옮겨 적지 말고 `pivot ... --emit chart|table|cell`이 출력한 조각을 붙인다.
조각에는 만든 명령이 `data-pivot`으로 남는다. 다음 달·분기 자료가 오면 `pptkit html refresh deck.html
--data 이전.xlsx=새.xlsx`로 값을 갱신하고, `문장 확인` 줄(부호가 바뀐 숫자, 이전 값이 남은 문장)을 고쳐 쓴 뒤 다시 빌드한다.
출처·단위·기간을 표시한다. 목업과 검증용 가상 자료는 명확히 구분한다.

### 4. HTML을 눈으로 검수한다

```bash
pptkit html preview deck.html
```

표지·핵심 근거·가장 복잡한 장표를 먼저 만든 뒤 실제 PNG를 열어 본다. 방향을 다듬고 나머지를 확장한다.
사용자 선택이 필요한 경우만 의견을 묻는다. 모든 작업에 별도 시안 승인을 강제하지 않는다.
전체 contact sheet로 구도 반복과 정보 밀도를 보고, 개별 장표로 한글 줄바꿈·작은 글자·정렬·누락을 본다.
`겹침`·`대비`·`접근성` 줄은 고친다. `구도 점검` 줄이 나오면 해당 장의 구도를 바꾸거나 합친다.
줄이 없어도 문제가 없다는 보장은 아니다. 장표 제목은 `h1`/`h2`로 쓰고 이미지에는 `alt`를 단다.
주장, 먼저 보이는 요소, 이를 뒷받침하는 근거가 명확해야 한다. DOM 검사만으로 이 단계를 대신하지 않는다.

### 5. 편집 가능한 PPT로 변환한다

```bash
pptkit html build deck.html -o deck.pptx [--template corp.pptx]
pptkit html render deck.pptx
```

`--template`을 주면 템플릿의 마스터·레이아웃 위에 그리고, 템플릿에 있던 예시 장표는 뺀다. 배경은 레이아웃을 따른다.
4:3 템플릿은 거절하고, 예전 16:9 크기(10×5.63in)는 13.33×7.5in로 맞춘다. 로고·띠와 겹치면 `겹침` 줄이 나온다.

텍스트는 text box, 단색 면·선·원은 native shape, 표는 native table이다.
지원되는 데이터 차트(막대·선·누적·100% 누적·도넛)는 embedded workbook을 가진 native chart다.
병합 셀이 있는 표와 카드의 바깥 그림자도 native로 바뀐다.
미지원 표현은 오류로 알리며 전체 장표 이미지로 대체하지 않는다.
`deck.editable.json`의 텍스트 보존 결과와 이미지 개수를 확인한다.

### 6. PPT 결과까지 확인하고 전달한다

- 같은 장표의 HTML과 PPT 렌더를 비교한다. 누락·줄바꿈·깨진 한글·겹침·시각적 위계 변화를 고친다.
- 요구한 편집성이 남았는지 확인한다. 벡터 그림과 데이터 편집 가능한 차트는 구분한다.
- Windows에서는 `pptkit qa deck.pptx --com`으로 실제 글자 높이도 확인한다. 다른 OS의 `pptkit qa`는 번들 서체 파일로
  글자 폭을 재는 추정치다. `render`가 `서체 없음`을 알리면 그 렌더로 줄바꿈을 판단하지 않는다.
- 여백 경고는 시각적으로 판단한다. 여백을 없애려고 불필요한 내용을 추가하지 않는다.
- 수정은 HTML에 반영하고 다시 변환·렌더한다. 미지원 표현은 지원 범위 안에서 재설계한다.
- 렌더를 실행할 수 없으면 `시각 검수 미완료`라고 전달한다.
- 배포용 PDF가 필요하면 `pptkit html render deck.pptx --pdf`로 함께 만든다. Windows가 아니면 LibreOffice PDF라고 알린다.

최종 `.pptx`, 편집 원본 `.html`, 사용 에셋, 미리보기 경로를 제공한다.
직접 확인한 범위와 실제 남은 제약을 짧게 적는다.

사용자 선호와 업무 맥락을 존중한다. 모든 자료를 같은 색·사진 스타일로 만들지 않는다.
HTML은 디자인 원본이며, 같은 원본을 재변환하면 수정 사항이 반영되어야 한다.
정확성·시각적 전달력·편집성을 각각 확인한다.
