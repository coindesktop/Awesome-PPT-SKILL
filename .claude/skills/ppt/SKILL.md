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
- **발표 노트·대본·말투 조정(딜리버리):** [딜리버리](references/delivery.md)를 읽고 톤(`report`·`talk`·`lecture`·`pitch`·`review`·`meeting`)을
  정한다. `pptkit html delivery deck.html|deck.pptx --tone …`의 지적을 고치고, `pptkit html prompter deck.html --pdf`로 리허설 자료를 만든다.
  청중이 처음 듣는 말이 많으면 `pptkit html plain deck.html --level 0|1|2`로 장표와 노트의 어려운 말을 찾아 쉬운 말로 바꾼다.
  장표 디자인은 바꾸지 않는다.
- **받은 피드백 반영(v2, v3…):** 기관·고객·상사의 피드백 대화를 붙여 주면 [피드백 반영](references/feedback.md)을 읽는다.
  이전 버전을 두고 새 판을 만들고, 붙어 온 설문은 `pptkit survey`로 집계한다.
  "쉬운 말로" 요청은 `pptkit html plain deck.html --level 0`으로, "모션 빼 주세요"는 `pptkit html still`로 처리한다.
  수정 내역·확인할 것·답장 초안을 함께 전달한다.
  - 상대가 .pptx에 메모를 달아 보냈으면 `pptkit html comments 검토본.pptx`로 장별 목록을 먼저 뽑는다.
  - 수정 내역은 `pptkit html diff 이전.html 새.html -o 수정내역.md --images`로 만들고 다듬는다.
  - 행사장·고객에게 보낼 때는 `pptkit html pack deck.html --minutes N`으로 PPT·PDF·대본·글꼴을 묶고, 점검 줄을 확인한다.
- **외부 PPT 일부 수정:** `pptkit map` → `pptkit read` → `pptkit patch`. [편집 문법](references/editing.md).
  기존 구도를 보존하고 수정한 장표를 렌더해 확인한다.

## 준비

```bash
uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"
pptkit html setup
pptkit install-skill
```

새 PC에서는 한 번 `pptkit html fonts --install`과 `pptkit html selftest`로 서체와 PowerPoint 변환 결과를 확인한다.

개발 중에는 저장소에서 `uv pip install -e ".[html]"`로 설치한다. Chromium은 `html setup`이 준비한다.
PPT 렌더에는 Windows PowerPoint 또는 LibreOffice가 필요하다.
의존성이 없으면 설치 방법과 가능한 검수 범위를 알린다. 전체 장표 이미지로 우회하지 않는다.

## 새 자료 제작

### 1. 전달할 내용을 정한다

요청과 첨부 자료에서 목적, 독자, 핵심 주장, 분량, 발표용/배포용을 파악한다.
가장 먼저 이 덱을 본 사람이 무엇을 알거나 정해야 하는지(의도)를 한 문장으로 정하고, 자료는 그 의도의 근거로 읽는다.
숫자 표(엑셀·CSV)가 있으면 `pptkit kpi 파일`로 열의 역할(기간·범주·측정값), 핵심지표 후보(최근 값과 증감, 크게 움직인 때,
비중·집중도·구성 변화, 비율), 표가 답하지 못하는 질문(단위, 덜 끝난 기간)을 먼저 본다. 의도와 이어지는 후보 2~3개를 장표의 주장으로
고르고 숫자는 후보마다 붙은 `pivot` 명령의 결과로 쓴다. 지표를 지어내지 않고, `확인할 것` 줄은 사용자에게 묻는다.
고른 후보는 `pptkit html story 파일 --pick 1,3,5 [--deck deck.html]`로 바로 장표가 된다(주장 제목·바인딩된 차트·강조·큰 숫자·노트).
원인과 제안은 자료에 없으니 확인해서 덧붙인다.
설문 응답 파일(Typeform·구글 폼 등)이면 `pptkit survey 응답.csv`로 문항별 집계(개인 정보 열 제외, 공동 순위)를 먼저 보고,
청중 자신의 응답은 `--q 번호 --emit bars`로 장표에 넣는다.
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

Studio의 방향 중 목적에 맞는 하나를 선택한다. 편집형 `editorial`은 사진·큰 문장·비대칭,
제품형 `product`는 사용자가 받거나 쓰는 것·사용 흐름·행동, 전략형 `strategy`는 지표·차트·비교·결정이 중심이다.
교육·워크숍은 `lecture`(학습 목표, 활동과 타이머, 클릭 퀴즈, 교육 톤 노트)로 시작한다.
투자 유치·사업 피칭은 `pitch`(문제·해결·시장 TAM/SAM/SOM·수익 구조·트랙션·경쟁·팀·로드맵·요청 10장, 피칭 톤 노트)로 시작한다.
공공기관·기업 내부 결재처럼 읽고 승인하는 한국식 보고서는 `report`(거버닝 메시지, □○- 개조식, 단위 표기 표, 건의 사항)로 시작하고
개조식 문단은 `pptkit html bullets`로 만든다.
각 방향은 토큰·정보 밀도·대표 구도가 다르다. 색만 바꾼 같은 덱 세 개를 만들지 않는다.
사용자 브랜드에 맞게 의미 토큰과 에셋을 바꾸되, 구도의 비율과 읽는 순서는 유지한다.
회사·서비스에 이미 디자인 시스템이 있으면(PPT 테마, 웹사이트, Figma·토큰 JSON, 브랜드 CSS, 색 몇 개) 손으로 옮기지 말고
`pptkit html theme 원본 --deck deck.html`로 가져온다(로고 이미지만 있어도 된다). 강조·본문·배경·보조·선 색과 서체를 정하고, 읽히지 않는 색은 보정해
`보정:` 줄로 알린다(사용자에게 그대로 전한다). 차트와 부품이 적어 둔 이전 강조색도 바꾼다. 마스터·로고까지 필요하면 `build --template`.
같은 회사 자료를 계속 만들면 `--save`로 저장해 두고, 이후 `html init`·`story`의 새 덱은 그 브랜드로 시작한다(`pptkit profile`의 `BRAND` 줄).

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

생성된 파일은 선택한 디자인 시스템의 6장 견본이다(pitch는 10장, portfolio는 12장). 함께 복사된 `deck.assets/layouts.json`에서
주장에 맞는 구도를 고르고 견본의 문구·가상 데이터·이미지를 사용자 자료로 바꾼다.
견본의 타이포 비율·여백·대비는 기준으로 삼고 장수·순서는 내용에 맞춰 구성한다.
`deck.assets/components/working-artifacts.html`에는 안내지·기록지, 교육 검토지, 실행 조건표의 편집형 예제 3장이 있다.
필요한 장표의 구조를 가져오고 내용·색·서체는 현재 덱에 맞춘다. 모든 덱에 사용물을 억지로 만들지는 않는다.
PPT를 여는 PC에는 덱과 같은 Pretendard가 있어야 한다. `build`가 이 PC에 없는 서체를 경고하면 `pptkit html fonts --install`.
글자 깨짐은 `build`가 막는다: 한글 런은 한국어(ko-KR)·한글 글꼴로, 글꼴에 없는 이모지·한자·기호는 Windows 글꼴로 따로 지정해 `글꼴에 없는 글자 →` 줄로 알리고, 한글은 띄어쓰기에서 줄을 바꾼다(`word-break:keep-all`). 파일은 UTF-8로 쓰고, cp949로 저장된 CSV·md도 읽는다.
회사 PPT 템플릿을 써야 하면 [회사 템플릿](references/templates.md)을 따른다.
한 장에 하고 싶은 말이 여럿이면 [여러 의도](references/multi-intent.md)로 나눌지 합칠지 정하고 `pptkit html panels`로 구도를 잡는다.
사용자가 보고서·지난 발표·엑셀·사진·메모를 주고 이걸로 만들어 달라고 하면 [기존 자료로 만들기](references/source-materials.md)를 읽고 `pptkit intake 파일…`로 먼저 꺼내고 `pptkit structure 파일…`로 문장 역할·수치 사실·숫자 불일치·일정·할 일·스토리라인을 본다(파일을 하나씩 열어 읽지 않는다). 숫자가 다른 곳은 쓰기 전에 사용자에게 묻는다. 공개 웹 페이지나 ChatGPT 공유 링크도 주소 그대로 넣는다(대화는 사람이 한 말과 AI의 말을 나눠 읽는다).
강연·선배 특강·사례 발표처럼 말로 하는 이야기면 [강연](references/talks.md)을 읽고 `pptkit plan talk`의 질문으로 2~3개씩 인터뷰한다. 대본은 장마다 노트에 쓰고 `pptkit html script deck.html --minutes 25`로 시간을 맞춘다. 시연은 `<video data-pptx="video">` 영상으로 넣는다.
발표용 장표를 움직이게 하려면 [모션](references/motion.md)을 읽고 `data-anim`·`data-emph`·`data-path`·`data-exit`와 클릭 순서를 정한 뒤 `pptkit html motion deck.html`의 GIF와 클릭별 장면으로 확인한다.
취업·이직 포트폴리오나 작업 소개 자료면 [포트폴리오](references/portfolio.md)를 읽고 `--design portfolio`로 시작해 `pptkit html portfolio` 부품으로 채운다. 프로젝트가 저장소에 있으면 README·문서를 다 읽지 말고 `pptkit repo 폴더…`의 요약과 결과 후보(파일:줄)부터 보고, 화면은 `pptkit html shot`으로 찍는다.
각 `section.slide`는 1280×720px 고정 크기다. 공통 색·서체는 CSS 변수로 관리하고,
[HTML 변환 규칙](references/html-contract.md)에 맞춰 `data-pptx`를 표시한다.

본문·기본 도형·관계도는 편집 가능한 요소로 유지한다. 사진·일러스트·화면은 이미지로 넣는다.
아이콘·도식·흐름도·일정·지도·QR·로고·사람·이모지·사진·사진 모양·장식·스티커·앱 화면·사용물·배경은 손으로 그리거나 임의로 구하지 말고 `pptkit html <부품>`이 출력한 조각을 쓴다.
무엇을 언제 쓰는지는 [부품 고르기](references/parts.md)에서 고른다. 전체 목록은 `pptkit html assets` 한 번으로 보고,
사용자가 모양을 골라야 하면 `pptkit html assets --sheet 폴더`의 견본 장표를 보여 준다.
수치는 사용자 자료 또는 `pptkit data/pivot/fetch` 결과에서 가져오고, 핵심 숫자는 `pivot --emit`이 출력한 조각을 붙인다
(다음 분기 갱신은 `pptkit html refresh`). 빈 공간을 채우려고 수치를 만들지 않는다.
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

텍스트는 text box, 단색 면·선·원은 native shape, 표는 native table이다.
지원되는 데이터 차트(막대·선·누적·100% 누적·도넛·막대+꺾은선 혼합·영역·증감 폭포)는 embedded workbook을 가진 native chart다.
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
- 10장이 넘는 자료는 쪽 번호를 `data-field="slide-number"`로, 목차를 장 이동 링크(`data-href="#part-2"`)로, 장 묶음을 `data-section`으로 마감한다.
  `일관성` 줄(제목이 장마다 조금씩 어긋남)은 고친다.

최종 `.pptx`, 편집 원본 `.html`, 사용 에셋, 미리보기 경로를 제공한다.
직접 확인한 범위와 실제 남은 제약을 짧게 적는다.

사용자 선호와 업무 맥락을 존중한다. 모든 자료를 같은 색·사진 스타일로 만들지 않는다.
HTML은 디자인 원본이며, 같은 원본을 재변환하면 수정 사항이 반영되어야 한다.
정확성·시각적 전달력·편집성을 각각 확인한다.
