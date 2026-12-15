---
name: ppt
description: >-
  Create, revise and hand off PowerPoint decks: HTML-first design built into editable native PowerPoint text,
  shapes, tables and charts, checked in browser and PowerPoint renders. Use for presentations, 발표 자료·장표,
  reports and proposals (보고서·제안서·기획안), pitch decks, lectures and talks (강의안·강연), portfolios, decks made from
  reports, Excel, surveys, memos or web pages, applying feedback to a deck (피드백 반영·수정), speaker notes and scripts
  (발표 대본), company templates or brand systems, and edits to existing .pptx files. Includes pptkit data analysis
  (kpi, pivot, survey) and a Markdown workflow for recurring reports.
---

# ppt

목표는 **사용자가 디자인 지시를 따로 하지 않아도 읽기 좋고 편집할 수 있는 PPT**다.
새 자료는 **HTML 디자인 → 브라우저 검수 → 편집형 PPT 변환 → PPT 시각 검수** 순서로 만든다.
구조 검사 통과와 디자인 품질은 다른 결과다. `QA OK`만 보고 완성됐다고 말하지 않는다.

## 요청별 길잡이

요청에 맞는 줄의 문서만 읽고 첫 명령부터 시작한다. 여러 줄에 걸치면 위에서부터 차례로 따른다. 문서는 `references/`에 있다.

| 요청 | 먼저 읽을 것 | 첫 명령 |
|---|---|---|
| 새 발표 자료(주제·목적만 있음) | [studio-system](references/studio-system.md), [html-first-design](references/html-first-design.md) | `pptkit html designs` → `pptkit html init deck.html --design …` |
| 보고서·지난 발표·엑셀·사진·메모·웹 주소로 만들기 | [source-materials](references/source-materials.md) | `pptkit intake 파일…` → `pptkit structure 파일…` |
| 숫자 표(엑셀·CSV)에서 핵심 찾기 | source-materials의 숫자 표 | `pptkit kpi 파일` → `pptkit html story 파일 --pick 1,3` |
| 설문 응답 파일 | source-materials의 설문 | `pptkit survey 응답.csv` → `--q 번호 --emit bars` |
| 결재용 한국식 보고서 | studio-system | `--design report`, `pptkit html bullets` |
| 교육·워크숍 | studio-system | `--design lecture`, `pptkit html timer 10` |
| 투자·사업 피칭 | studio-system | `--design pitch`, `pptkit html framework tam` |
| 강연·특강·사례 발표 | [talks](references/talks.md) | `pptkit plan talk` → 인터뷰 → `pptkit html script deck.html --minutes 25` |
| 포트폴리오·작업 소개 | [portfolio](references/portfolio.md) | `--design portfolio`, `pptkit repo 폴더` |
| 실행 기획안·운영 제안서 | [practical-proposals](references/practical-proposals.md) | 대상·일정·물량·예산·담당·예외를 맞춘다 |
| 한 장에 여러 메시지 | [multi-intent](references/multi-intent.md) | `pptkit html panels` |
| 회사 디자인 시스템·로고·템플릿 | studio-system의 "이미 있는 디자인 시스템", [templates](references/templates.md) | `pptkit html theme 원본 --deck deck.html [--save]` / `build --template corp.pptx` |
| 기존 HTML 덱 고치기 | 아래 "기존 덱을 고칠 때" | `pptkit html changes deck.pptx` → `pptkit html outline deck.html` |
| 수치만 바뀌는 반복 보고 | [markdown-workflow](references/markdown-workflow.md) | HTML 덱이면 `pptkit html refresh deck.html --data 옛=새` |
| 남이 만든 .pptx 일부 수정 | [editing](references/editing.md) | `pptkit map` → `pptkit read` → `pptkit patch` |
| 발표 노트·대본·말투, 쉬운 말 | [delivery](references/delivery.md) | `pptkit html delivery deck.html --tone …`, `pptkit html plain deck.html --level 0` |
| 받은 피드백 반영(v2, v3 …) | [feedback](references/feedback.md) | `pptkit html comments 검토본.pptx`, `pptkit html diff 이전 새` (.html·.pptx) |
| 움직임 넣기·빼기 | [motion](references/motion.md) | `pptkit html motion deck.html` / `pptkit html still deck.html` |
| 행사장·고객에게 보내기 | talks의 "행사장 점검" | `pptkit html pack deck.html --minutes 25` |

부품(아이콘·도식·차트·지도·QR·로고·사람·이모지·사진·장식·스티커·앱 화면·사용물·배경)은 [부품 고르기](references/parts.md)에서 고른다.
전체 목록은 `pptkit html assets` 한 번으로 본다. `data-pptx` 표기는 [HTML 변환 규칙](references/html-contract.md)에 있고,
차트·도식·프레임워크·시각 부품의 세부는 그 문서의 "주제별 규칙" 표에서 해당 문서만 찾아 읽는다.

## 지킬 것

- **숫자:** 사용자 자료나 pptkit 계산(`kpi`·`pivot`·`survey`)에서만 가져온다. 핵심 숫자는 `pivot --emit` 조각으로 붙여 `refresh`로 갱신되게 한다.
  출처·단위·기간을 적는다. 빈 곳을 채우려고 숫자를 만들지 않는다. 자료끼리, 또는 상대가 정리한 숫자와 다르면 쓰기 전에 묻는다.
- **사람과 경험:** 사용자가 말하지 않은 경험·사례·인용을 만들지 않는다. 빈 곳은 질문 두세 개로 묻는다.
  설문 응답자·검토자의 이름, 연락처, 서술형 원문은 장표에 넣지 않는다.
- **부품:** 위 부품들은 손으로 그리거나 임의로 구하지 않고 `pptkit html <부품>`이 출력한 조각을 쓴다. 가상 자료와 목업은 가상이라고 표시한다.
- **편집성:** 글·도형·표·차트는 PowerPoint에서 편집되는 요소로 둔다. 사진·일러스트·화면만 그림이다.
  지원하지 않는 표현은 지원 범위 안에서 다시 설계한다. 전체 장표를 이미지로 넣어 우회하지 않는다.
- **레퍼런스:** 크기 비율·정렬·여백·이미지 처리 방식만 가져온다. 문구와 브랜딩은 복제하지 않는다.
- **묻기:** 결과를 바꿀 만큼 중요한 것만 묻는다. 위임받은 작업은 가정을 짧게 밝히고 진행한다. 사용자가 정한 구조가 우선이다.
  임시로 추정한 직무·취향은 영구 프로필(`pptkit profile`)에 저장하지 않는다.
- **의존성:** Chromium·PowerPoint/LibreOffice가 없으면 설치 방법과 지금 가능한 검수 범위를 알린다(`pptkit doctor`).

## 준비

```bash
uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"
pptkit html setup
pptkit install-skill
pptkit doctor          # 빠진 것과 고칠 명령
```

새 PC에서는 한 번 `pptkit html fonts --install`과 `pptkit html selftest`로 서체와 PowerPoint 변환 결과를 확인한다.
PPT 렌더에는 Windows PowerPoint나 LibreOffice가 필요하다.

## 새 자료를 만드는 순서

### 1. 의도와 내용

목적·독자·요청할 행동·분량·발표용/배포용을 정한다. 가장 먼저 "이 덱을 본 사람이 무엇을 알거나 정해야 하는가"를 한 문장으로 쓰고,
자료는 그 의도의 근거로 읽는다. `pptkit profile`의 선호와 `pptkit plan <purpose>`의 구성안을 참고한다.
`brief.yaml`에 기록하고 `pptkit tone --brief brief.yaml`을 참고한다. `tone`·`design` 키는 예전 CLI 테마 이름이라
Studio 방향과 문체는 `studio_design`·`writing_style`에 적는다(다른 값을 넣으면 오류가 난다).

```yaml
purpose: proposal
reader: 운영 승인자
ask: 시범운영 범위와 예산 승인
mode: balanced          # present / handout / balanced
formality: neutral
slides: 8
studio_design: product
writing_style: 간결한 한국어 설명체
```

### 2. 방향과 에셋

Studio 방향을 하나 고른다. 색만 바꾼 같은 덱을 여러 개 만들지 않는다.

| 방향 | 맞는 자료 |
|---|---|
| `editorial` | 관점·이야기: 사진, 큰 문장, 비대칭 |
| `product` | 사용자가 받거나 쓰는 것, 사용 흐름, 행동 |
| `strategy` | 지표·차트·비교·결정 |
| `report` | 결재용 개조식 보고서(거버닝 메시지, □○-, 단위 표기 표, 건의) |
| `lecture` | 교육·워크숍(학습 목표, 활동과 타이머, 클릭 퀴즈) |
| `pitch` | 투자·사업 피칭(문제·해결·시장·수익·트랙션·경쟁·팀·요청) |
| `portfolio` | 취업·이직 포트폴리오 |

HTML을 쓰기 전에 `design.md`에 독자가 결정할 일, 서체·배경·강조색·정보 밀도, 장별 주장·근거·구도, 에셋의 역할·출처를 짧게 적는다.
대표 비주얼은 추상 장식보다 내용을 설명하는 대상(안내지·기록지·실물·화면)을 크게 보여 준다([사용물 중심 에셋](references/working-artifacts.md)).

### 3. HTML

`pptkit html init deck.html --design …`은 견본(6장, pitch 10장, portfolio 12장)과 `deck.assets/layouts.json`을 만든다.
주장에 맞는 구도를 고르고 견본의 문구·가상 데이터·이미지를 사용자 자료로 바꾼다. 타이포 비율·여백·대비는 견본을 기준으로 하고,
장 수와 순서는 내용에 맞춘다. 각 `section.slide`는 1280×720px이고, 색·서체는 CSS 변수로 관리한다.
제목은 `h1`/`h2`, 이미지에는 `alt`를 단다. 글자 깨짐(한글 글꼴 지정, 없는 기호의 대체 글꼴, 띄어쓰기 줄바꿈)은 `build`가 막는다.

### 4. HTML 검수

`pptkit html preview deck.html`로 표지·핵심 근거·가장 복잡한 장을 먼저 만들어 PNG로 보고, 방향을 다듬은 뒤 나머지를 늘린다.
contact sheet로 구도 반복과 밀도를, 개별 장으로 줄바꿈·작은 글자·정렬·누락을 본다. `겹침`·`대비`·`접근성` 줄은 고치고,
`구도 점검`이 나오면 구도를 바꾸거나 장을 합친다. 줄이 없다고 문제가 없는 것은 아니다. 모든 단계마다 시안 승인을 받지는 않는다.

### 5. PPT 변환과 검수

```bash
pptkit html build deck.html -o deck.pptx [--template corp.pptx]
pptkit html render deck.pptx [--pdf]
```

같은 장의 HTML과 PPT 렌더를 비교해 누락·줄바꿈·깨진 한글·겹침·위계 변화를 고친다. 수정은 HTML에서 하고 다시 빌드한다.
Windows에서는 `pptkit qa deck.pptx --com`으로 실제 글자 높이를 확인한다. `render`가 `서체 없음`을 알리면 그 렌더로 줄바꿈을 판단하지 않는다.
10장이 넘으면 쪽 번호(`data-field="slide-number"`), 목차 링크(`data-href="#part-2"`), 구역(`data-section`)으로 마감하고 `일관성` 줄을 고친다.
렌더를 할 수 없으면 `시각 검수 미완료`라고 전한다. Windows가 아닌 곳의 PDF는 LibreOffice PDF라고 알린다.

### 6. 전달

`.pptx`, 편집 원본 `.html`, 에셋, 미리보기 경로를 주고, 직접 확인한 범위와 남은 제약을 짧게 적는다.
다른 사람의 PC에서 발표하면 `pptkit html pack`으로 PDF·대본·글꼴까지 묶는다.

## 기존 덱을 고칠 때

사용자가 PowerPoint에서 직접 고쳤을 수 있으니 먼저 `pptkit html changes deck.pptx`를 실행하고, 나온 변경을 HTML에 옮긴 뒤 다시 빌드한다.
HTML은 통째로 읽지 않는다. `pptkit html outline deck.html`로 장 목록을 보고 `--slide 3`이나 `--find "문구"`로 고칠 곳만 읽는다.
장 순서·빼기·복제는 `pptkit html slides deck.html --order …|--drop …|--dup …`로 한다.
같은 수정이 여러 곳에서 되풀이되면 `pptkit html learn deck.pptx --save`로 습관을 저장하고, 다음 덱에서 `습관` 줄을 따른다.
`build`는 새 결과에 그 변경이 모두 들어 있을 때만 기존 PPT를 덮어쓰고, 빠진 것이 있으면 그것만 보여 주고 멈춘다.
사용자가 버려도 된다고 한 경우에만 `--force`를 쓴다. 바뀐 숫자가 자료와 다르거나 `↳ 바뀌기 전 숫자가 그대로 있는 곳` 줄이 나오면 옮기기 전에 묻는다.
판을 새로 낼 때는 이전 판을 남기고 [피드백 반영](references/feedback.md)의 순서를 따른다.
