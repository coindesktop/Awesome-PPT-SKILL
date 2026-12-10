# 변경 기록

버전은 `pptkit --version`으로 확인합니다. 버전 번호는 `pptkit/__init__.py` 한 곳에서만 관리합니다.

## 0.15.0 (2026-12-10)

덱을 마무리할 때 손으로 하던 일을 줄였습니다. 쪽 번호, 목차 이동, 장 묶음, 차트 목표선을 HTML에 적으면 PowerPoint 기능으로 옮겨지고,
장마다 제목이 조금씩 어긋난 곳을 찾아 알립니다.

### 새로 생긴 것

- **쪽 번호 필드**: `data-field="slide-number"`를 단 글의 숫자가 PowerPoint 슬라이드 번호 필드가 됩니다. 장을 넣거나 옮겨도 번호가 저절로 맞습니다.
- **장 이동 링크**: `href="#3"`이나 `href="#part-2"`(장의 `id`), 요소 전체는 `data-href="#…"`. 목차에서 그 장으로 가고, 슬라이드 쇼와 PDF에서도 동작합니다. 없는 장을 가리키면 미리보기가 멈춥니다.
- **구역**: `<section data-section="Ⅱ. 현황">`부터 다음 구역 전까지가 PowerPoint 구역이 됩니다.
- **차트 목표선**: column·line·combo 차트에 `"target"`을 주면 점선 계열이 들어갑니다. 데이터 편집에서 목표값을 바꿀 수 있고,
  이름표는 값과 겹치지 않는 첫 칸이나 마지막 칸에 붙으며 범례에서는 빠집니다.
- **pivot 산점도·버블**: `pptkit pivot 파일 --rows 항목 --val x열,y열[,크기열] --emit chart --type scatter|bubble`. `html refresh`로 새 자료에 맞춰 점을 다시 계산합니다.
- **일관성 점검**: `preview`·`build`가 같은 단계 제목이 다른 장보다 6~40px 어긋나거나 크기가 다른 장을 `일관성` 줄로 알립니다.
  간지·표지처럼 일부러 다른 구도는 알리지 않습니다.
- report 견본에 쪽 번호 필드, 목차 장 이동, 구역, 목표선을 적용했습니다.

### 0.14.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`
2. `pptkit install-skill`
3. 기존 덱에서 목표선을 미리 보려면 `pptkit html migrate deck.html`로 `charts.js`를 갱신합니다(PPT 변환은 갱신 없이 됩니다).

## 0.14.0 (2026-12-10)

한국식 개조식 보고서 디자인과, 위치·규모·균형을 보여 주는 편집형 차트를 더했습니다.

### 새로 생긴 것

- **`--design report`**: 공공기관·기업 내부 보고처럼 읽고 결재하는 자료의 시작 파일입니다. 견본 6장(표지·목차·추진 배경·현황·개선 방안·일정과 건의 사항)과
  구도 목록이 들어 있습니다. 장마다 장 번호 라벨·제목·강조색 선·거버닝 메시지 상자를 두고, 표는 단위 표기와 음영 머리글로, 출처는 아래 ※ 줄로 씁니다.
- **`pptkit html bullets`**: □ ○ - · ※ 개조식 문단을 만듭니다. 기호와 본문이 따로 놓여 두 줄째가 본문 첫 글자 아래에서 시작하고,
  줄을 번들 서체로 재서 직접 나누므로 브라우저와 PowerPoint의 줄이 같습니다. `**강조**`는 굵은 강조색이고, 들여쓰기만으로도 단계를 정할 수 있습니다.
- **차트 4종**: PowerPoint에서 데이터를 고칠 수 있는 네이티브 차트입니다.
  - `scatter`: 점마다 이름표(`labels`), 축 제목, `"cross":[x,y]`를 주면 두 축이 그 점에서 만나 사분면이 되고 숫자는 바깥 가장자리에 남습니다.
  - `bubble`: `[x, y, 크기]`, 크기는 면적으로 그립니다.
  - `radar`: 평가 축 3개 이상, 선과 점 또는 옅은 면(`fill`).
  - `pie`: 도넛과 같은 키를 씁니다.
  - 산점도·버블은 축의 범위와 간격을 pptkit이 계산해 PowerPoint와 미리보기에 똑같이 넣습니다.
- `pptkit html assets`에 글 묶음(bullets, report)과 차트 종류를 더했습니다.

### 0.13.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`
2. `pptkit install-skill`
3. 기존 덱에서 새 차트를 미리 보려면 `pptkit html migrate deck.html`로 `charts.js`를 갱신합니다(PPT 변환은 갱신 없이 됩니다).

## 0.13.0 (2026-12-10)

사진과 사용물 에셋을 늘렸습니다. 사진을 여러 모양으로 자르고 덱 색으로 맞출 수 있으며, 교육·행사·서비스 자료에서 자주 보여 주는
설문지·입장권·영수증·일정 카드·칸반·체크리스트를 편집형으로 만듭니다.

### 새로 생긴 것

- **`pptkit html frame`**: 사진을 아치·원·알약·부드러운 사각형·덩어리·잎·육각형·마름모·평행사변형·물결·티켓·한 모서리 둥근 모양 12가지로 자릅니다.
  PowerPoint에서도 그림이 같은 윤곽으로 잘리고 그림으로 남아서, 그림 바꾸기를 해도 모양이 유지됩니다.
  `--back 16`은 같은 모양을 옅은 강조색으로 뒤에 깔고, `--tone duotone`은 자르면서 색도 맞춥니다.
- **`pptkit html tone`**: 사진의 덱 색 사본을 만듭니다. duotone(강조색의 어두운 색·밝은 색), mono(흑백), tint(강조색을 옅게)가 있고 원본은 그대로 둡니다.
- **`pptkit html ui` 6종 추가**: survey(문항·척도·선택지·서술 칸), ticket(QR이 있는 입장권·쿠폰), receipt(품목·할인·합계와 톱니 아래단),
  event(날짜 블록·시간·장소·참석자·응답 버튼), kanban(단계별 카드·태그·담당), checklist(묶음·진행률·끝난 일 취소선).
- **취소선**: 글 안의 `<s>`·`<del>`과 `text-decoration: line-through`가 PowerPoint 취소선이 됩니다.
- **이미지 윤곽**: `clip-path: path('…')`를 준 이미지는 PowerPoint 그림도 같은 윤곽으로 잘립니다.
- `pptkit html assets`에 사진 묶음이 생겼고, `--sheet` 견본 장표에 사용물 3장과 사진 모양 1장을 더했습니다.
- `pptkit html selftest`에 18장 "사진 모양"을 추가했습니다. 그림 바꾸기 뒤에도 모양이 남는지, 취소선이 보이는지 확인합니다.

### 0.12.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`
2. `pptkit install-skill`

기존 덱은 그대로 빌드됩니다.

## 0.12.0 (2026-12-10)

장표에 바로 붙일 수 있는 에셋을 늘렸습니다. 장식 도형·스티커·앱 화면·배경 그림을 덱 색으로 만들어 주고,
모두 PowerPoint에서 편집됩니다. 스티커를 기울일 수 있도록 요소 회전도 PowerPoint로 옮깁니다.

### 새로 생긴 것

- **`pptkit html deco`**: 장식 도형 13종입니다. blob(유기적 덩어리)·wave(물결 띠)·dots·halftone·grid·plus·stripes(무늬)·
  rings·arc(모서리 사분원)·squiggle·sparkle(✦)·confetti(색종이)·corner(꺾쇠)를 덱 강조색과 그 옅은 색으로 그립니다.
  PowerPoint에서는 채움·선·투명도를 바꿀 수 있는 자유형이고, 모든 점이 준 상자 안에 있어 HTML과 PPT의 모양이 같습니다.
  같은 명령은 같은 모양을 내고, `--seed`로 다른 모양을 고릅니다.
- **`pptkit html sticker`**: burst(별 딱지)·bubble(말풍선, 꼬리 방향 6가지)·ribbon(리본 띠)·stamp(도장)·note(메모지)·pill(상태 라벨).
  글 상자가 따로 편집되고, 딱지·도장·메모지는 조금 기울어진 채로 나옵니다(`--tilt`).
- **`pptkit html ui`**: 앱 화면 7종입니다. chat(메신저 대화, 날짜·시간·이름 표시)·notify(푸시 알림)·mail·form(입력 칸·안내 문구·오류·체크·버튼)·
  post(SNS 게시물)·search(검색 결과)·dialog(확인 창)을 도형·글·Lucide 아이콘으로 그립니다.
  번들 Pretendard로 글 폭을 재서 말풍선과 카드를 글에 맞추고, 특정 앱의 상표나 화면을 흉내 내지 않습니다.
- **`pptkit html backdrop`**: mesh(빛 번짐)·spotlight(가운데가 밝은 바탕)·grain(종이 결) 배경을 덱 색 PNG로 만들어 `deck.assets/backdrops/`에 저장합니다.
  투영할 때 색 띠가 지지 않게 옅은 잡음을 섞습니다.
- **`pptkit html assets`**: 쓸 수 있는 부품을 종류와 예시 명령으로 한 화면에 보여 줍니다.
  `--sheet 폴더`를 주면 장식·스티커·화면·배경을 덱 색으로 그린 견본 장표를 PNG로 만듭니다.
- **회전**: 요소 자체에 준 `transform: rotate()`가 PowerPoint 도형의 회전이 됩니다(글·도형·그림·아이콘·벡터·QR·로고).
  크기·기울임 transform과 감싸는 요소의 transform은 PowerPoint로 옮겨지지 않으므로 오류로 알립니다.
- **대비 점검**: blob·스티커·배경 그림은 `data-ground`에 바탕색을 적어 두고, 대비 점검이 그 위의 글을 그 색에 대고 잽니다.
  지금까지는 그림 위의 글을 재지 않았습니다.
- `pptkit html selftest`에 17장 "에셋"을 추가했습니다. PowerPoint에서 스티커가 글과 함께 기울었는지 확인합니다.

### 고친 것

- **렌더**: Windows가 아닌 PC의 LibreOffice 렌더가 한글과 영문·숫자 사이에 자동으로 띄우던 간격을 없앴습니다.
  "MVP는 70~80%"가 HTML처럼 붙어 보여서, 렌더로 줄바꿈을 판단할 때 생기던 차이가 줄었습니다.

### 0.11.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`
2. `pptkit install-skill`

기존 덱은 그대로 빌드됩니다. 새 부품과 회전은 덱 파일을 바꾸지 않아도 씁니다.

## 0.11.0 (2026-12-09)

장표에 모션을 더했습니다. 무엇이 언제, 어떻게 움직일지를 HTML에 적으면 PowerPoint의 애니메이션으로 옮겨지고,
PowerPoint 없이도 GIF로 미리 볼 수 있습니다.

### 새로 생긴 것

- **효과 확장**: 요소마다 등장·강조·경로·퇴장을 하나씩 달 수 있고, 각각 자기 클릭에서 움직입니다.
  - 등장 `data-anim`: 기존 appear·fade·wipe·rise에 fly(날아오기)·zoom(확대)·type(한 글자씩)을 더했습니다.
    `data-dir`로 들어오는 쪽을, `data-by="word|letter"`로 단어·글자 단위를 정합니다.
  - 강조 `data-emph`: pulse(펄스)·grow(커지기)·spin(회전)·teeter(흔들기)·dim(흐리게 남기기). 클릭은 `data-emph-step`입니다.
  - 경로 `data-path`: 요소가 서 있는 자리에서 시작하는 px 경로(M·L·C)를 따라 이동합니다(`data-path-step`, `data-path-dur`).
  - 퇴장 `data-exit`: fade·fly·zoom·wipe·disappear. 클릭은 `data-exit-step`입니다.
- **타이밍**: `data-step="2"`는 클릭 2에 함께 움직이고, `"2+"`는 클릭 2의 앞 효과가 끝난 뒤 이어서 움직입니다(클릭 없이 차례로).
  `"0"`은 장이 열릴 때 저절로 움직입니다. `data-dur`·`data-delay`로 길이와 지연을 정합니다.
- **화면 전환**: cover·split·zoom을 더했습니다. 장에 `data-dir`(push·wipe·cover의 방향)과 `data-advance`(몇 초 뒤 저절로 다음 장)를 달 수 있습니다.
  두 장의 요소에 같은 `data-morph="이름"`을 달면 모프 전환으로 이어집니다.
- **효과 이름**: PowerPoint의 프리셋 번호로 기록해 애니메이션 창에 제 이름으로 보입니다.
  LibreOffice로 다시 읽어 각 번호가 의도한 효과(날아오기, 확대/축소, 펄스, 투명, 흔들기, 이동 경로 등)로 읽히는지 확인했습니다.
- **`pptkit html motion deck.html`**: 애니메이션이 있는 장마다 GIF와, 클릭할 때마다 보이는 장면을 모은 `storyboard.png`를 만듭니다.
  빌드와 같은 클릭·타이밍으로 재생하므로, 순서와 리듬을 PowerPoint 없이 확인할 수 있습니다.
- **모션 점검**: `preview`·`build`·`motion`이 다음을 알립니다. 선을 그리는 wipe는 효과 종류로 세지 않습니다.
  - 한 장에 클릭이 7번을 넘는 경우
  - 등장 효과가 세 가지 이상인 경우
  - 경로가 슬라이드 밖에서 끝나는 경우
  - 요소가 나오기 전에 강조·퇴장하는 경우
  - 2초가 넘는 효과
- `pptkit html selftest`에 16장 "모션"을 추가했습니다. PowerPoint에서 번호 순서대로 움직이는지, 효과 이름이 맞는지 확인합니다.
- 작성 기준 `references/motion.md`를 추가했습니다. 언제 어떤 효과를 쓰는지, 지킬 것, 쓰는 법, 확인 방법을 담았습니다.

### 0.10.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`
2. `pptkit install-skill`

기존 `data-anim`·`data-step`·`data-transition`은 그대로 동작합니다.

## 0.10.0 (2026-12-08)

실제 경험 공유 강연 자료를 ChatGPT 인터뷰 대화로 만들면서 막혔던 곳을 고쳤습니다.
자료가 웹 주소나 대화로 오는 경우, 말로 하는 발표의 대본과 시간, 시연 영상을 다룹니다.

### 새로 생긴 것

- **웹 주소를 자료로**: `pptkit intake`와 `pptkit structure`에 `https://…`를 파일처럼 넣습니다.
  공개 페이지를 브라우저로 열어 읽고, 결과는 `materials/sources/<이름>.md`로 저장합니다.
  - ChatGPT 공유 링크(`chatgpt.com/share/…`): 대화를 차례대로 `## 나 · n`과 `## ChatGPT · n`으로 저장합니다.
    대화에 올린 그림은 공유 링크에 들어 있지 않아 장 수만 알립니다.
  - 일반 페이지: 제목·문단·목록·표를 저장합니다. 메뉴·머리글·바닥글·광고·숨은 글은 뺍니다.
  - 로그인이 필요한 페이지는 이유를 알리고, 본문을 복사해 .md로 달라고 안내합니다.
- **대화·인터뷰 자료 읽기**: `structure`가 화자를 구분합니다. 화자 표시는 `## 나 · 1`, `나의 말:`, `ChatGPT의 말:`, `Q:`, `A:`, `USER` 같은 형식을 읽습니다.
  근거는 사람이 한 말에서 먼저 고르고, AI나 질문자가 정리한 문장과 수치에는 `(AI)`를 붙입니다.
  `intake`는 화자 제목을 장으로 세지 않고, `pptkit plan talk`를 안내합니다.
- **`pptkit plan talk`**: 경험 공유 강연(`talk/experience`, 15단계)과 사례 발표(`talk/case`, 10단계)를 추가했습니다.
  질문을 한 번에 다 보내지 않고, 2~3개씩 여러 번 나눠 인터뷰하라는 안내와 장별 질문을 출력합니다.
- **`pptkit html script deck.html|deck.pptx [--minutes 25]`**: 장별 노트를 `발표대본.md`로 내보냅니다.
  - 장마다 말하는 시간과 누적 시간을 표로 보여 줍니다. 노트 앞에 적은 `(약 1분 30초)`를 먼저 쓰고, 없으면 분당 300음절로 계산합니다.
  - 목표 시간과의 차이, 노트가 없는 장, 2분 30초를 넘는 장을 알립니다.
  - 적어 둔 시간과 실제 대본 분량이 크게 다른 장도 알립니다.
  - `[여기서 시연 영상 재생]`처럼 대괄호 안의 지시는 읽는 시간에 넣지 않습니다. 영상이 있으면 영상 길이를 더합니다.
  - `build`도 마지막에 `발표 노트 n/N장 · 말하는 시간 약 m분` 한 줄을 보여 줍니다.
- **시연 영상**: `<video data-pptx="video" src="demo.mp4" poster="demo.png" aria-label="…">`가 PowerPoint 동영상이 됩니다.
  영상 파일이 PPTX 안에 들어가고, 슬라이드 쇼에서 누르면 재생됩니다.
  - MP4·M4V·MOV·WMV·AVI를 받습니다. webm이면 MP4로 바꾸는 ffmpeg 명령을 알려 줍니다.
  - poster가 없으면 ffmpeg로 1초 장면을 뽑습니다. ffmpeg도 없으면 재생 표시가 있는 화면을 씁니다.
  - `pptkit html selftest`에 15장 "동영상"을 추가했습니다(3초 시험 영상).
- 작성 기준 `references/talks.md`를 추가했습니다: 인터뷰로 재료 모으기, 변화의 이야기 구조, 대본과 시간, 장표, 행사장 점검표.

### 고친 것

- `structure`가 범위를 하나의 값으로 읽습니다. 전에는 `70-80%`를 `-80%`, `월 40-60건`을 `-60건`으로 읽었고,
  `20~30분`은 두 값으로 쪼갰습니다.
- `12분 → 4분`을 전후 비교로 읽습니다. `12월 24일`의 `24일`은 수치로 세지 않습니다.
- 지표 이름을 더 정확하게 정합니다.
  - `김민수 팀장이 물류 협력사를 2곳`은 `물류 협력사`가 지표입니다.
  - `현재 월 40~60건의 주문`은 `주문`이 지표입니다.
  - `이번`, `만약`, `당시`처럼 아무것도 가리키지 않는 말은 지표 이름으로 쓰지 않습니다.
- 질문(`…했나요?`), 구분선, 주소만 있는 줄, `PART 3 · …`·`STEP 1 · …` 같은 머리 줄, `출처:` 줄은 근거와 수치에서 뺍니다.
  보고서 첫 줄에 `질문·구분선 n(근거에서 뺌)`으로 개수를 보여 줍니다.
- 지난 일을 설명하는 문장(`…했고`, `담당한다`)은 할 일로 잡지 않습니다.
- Markdown의 백슬래시 이스케이프(`20\~30분`, `실사용\:`)와 HTML 엔티티(`&#124;`)를 원래 글자로 바꿔 읽습니다.
- `intake`가 첫 열에만 숫자가 있는 표(단계 번호 등)를 차트 후보로 잘못 안내하던 문제를 고쳤습니다.
- `data-pptx="vector"`·`"qr"`가 style에 `position:absolute`가 없으면 슬라이드 왼쪽 위에 놓이고,
  "슬라이드 영역을 벗어났습니다"라는 엉뚱한 오류가 나던 문제를 고쳤습니다.
  `system.css`가 vector·qr·video의 위치를 잡고, 그래도 left·top이 안 먹으면 원인과 `pptkit html migrate`를 알려 줍니다.

### 0.9.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`
2. `pptkit install-skill`
3. 이미 만든 HTML 덱에서 vector·QR·영상을 쓰려면 `pptkit html migrate deck.html`로 `system.css`를 바꿉니다.

## 0.9.0 (2026-12-07)

꺼낸 자료를 읽고 구조로 정리하는 단계가 생겼습니다. 이제 원문을 다시 읽지 않아도 무엇이 배경이고 결과인지, 어떤 숫자가 무엇의
몇에서 몇으로의 변화인지, 문서끼리 어긋나는 숫자가 있는지를 바로 봅니다.

### 새로 생긴 것

- **`pptkit structure <파일…> [-o materials]`**: Word, 한글(HWPX), PDF, PPTX, Markdown, 텍스트를 규칙으로 1차 구조화합니다.
  AI 서비스를 부르지 않고 파일이 PC 밖으로 나가지 않습니다. 모든 항목에 원문 위치가 붙습니다.
  - 문장 역할: 배경·현황, 문제, 원인, 해결·방안, 결과·성과, 계획·일정, 요청·결정, 위험. 문장이 놓인 제목, 문장 속 말, 시제로 정합니다.
  - 수치 사실표(`facts.csv`): 지표, 이전 → 이후, 변화(손으로 적지 않고 계산), 기간, 방향, 출처, 원문 문장입니다.
    "1인 가구는 전체 가구의 36%를 차지" → `1인 가구 비중 36%`, "신규 고객의 48%가 이탈" → `신규 고객 이탈 48%`,
    `1만 5천 원`, `3억 원` 같은 한국어 금액도 하나의 값으로 읽습니다. 연도·날짜·버전 번호는 수치로 세지 않습니다.
  - 표는 "행 · 열 = 값"으로 읽고, 글이 든 칸은 빼며, 표가 놓인 절을 함께 기록합니다.
  - 숫자가 다른 곳: 같은 지표가 다른 위치에서 다른 값이면 알립니다. 한 문장 안의 비교와 서로 다른 실험 세트의 표는 제외합니다.
  - 일정(`timeline.csv`)과 할 일(`actions.csv`): 시점, 내용, 담당(직함·님·팀이 붙은 이름), 기한입니다.
  - 여러 문서에 걸친 주제, 스토리라인 초안(상황 → 문제·원인 → 해결 → 결과 → 계획·요청), 핵심 메시지 후보,
    장마다 쓸 부품을 붙인 장 구성 초안을 냅니다.
- `pptkit intake`가 Markdown 표를 표로 읽고(예전에는 줄마다 문장으로 읽었습니다), 코드 블록은 빼고, 굵게·코드·인용·체크 상자·링크
  표기를 지웁니다. 구성안 초안 끝에 이어서 실행할 `pptkit structure` 명령을 보여 줍니다.
- 작성 기준 `references/source-materials.md`에 "해석·구조화" 절이 생겼습니다. 숫자가 다른 곳은 슬라이드에 쓰기 전에 사용자에게 묻게 했습니다.

### 0.8.0에서 옮겨 오기

`uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`와 `pptkit install-skill`만 하면 됩니다.

## 0.8.0 (2026-12-07)

사용자가 가진 기존 자료로 PPT를 만드는 흐름을 꺼내 보기 → 고르기 → 구성 → 배치 → 출처 순서로 정리하고 도구를 붙였습니다.

### 새로 생긴 것

- **`pptkit intake <파일…> [-o materials]`**: Word(.docx), 한글(.hwpx), PDF, 지난 발표(.pptx), 엑셀·CSV, 사진, 메모(.md·.txt)를
  한 번에 읽어 덱 재료로 꺼냅니다.
  - `materials/`에 본문 개요(쪽·장·문단 번호), 그림, 표(CSV), 지난 발표의 차트 데이터(CSV), 목록(`intake.json`)을 만듭니다.
    같은 그림은 한 번만 꺼냅니다.
  - 그림마다 쓰임을 붙입니다: 전면 사진, 세로 사진, 사진, 휴대폰 화면, 데스크톱 화면, 로고·누끼, 글·도표 그림(다시 만들 것), 해상도 낮음.
  - 표마다 차트 후보인지 알리고 그대로 실행되는 `pptkit pivot` 명령을 붙입니다. 8행이 넘는 표는 부록 후보로 둡니다.
  - 수치가 든 문장을 원문 위치와 함께 냅니다(날짜는 수치로 세지 않습니다). 지난 발표에서는 글이 300자 넘는 장을 알립니다.
  - 마지막에 구성안 초안을 냅니다: 분량, 요약 장, 절마다 결론 문장으로 바꿀 장, 사진·화면을 어디에 쓸지, 부록.
  - `.hwp`는 HWPX나 PDF로 저장해 달라고 안내합니다.
- **`pptkit html gallery <사진…>`**: 사진 2~6장을 장 수와 방향에 맞는 구도로 놓습니다. 1장은 꽉 채우고, 2장은 나란히(높은 칸이면 위아래),
  3장은 가장 넓은 사진을 크게 하고 둘을 쌓으며, 4장은 2×2(아주 넓은 칸이면 한 줄), 5장은 큰 사진 하나와 2×2, 6장은 3×2입니다.
  칸 모양과 크게 다른 사진은 칸에 맞게 자른 사본을 쓰고, 칸보다 픽셀이 적은 사진은 첫 주석에 알립니다. `--captions`로 캡션을 붙입니다.
- `pptkit pivot --emit chart`: 덱 폴더에서 실행하면 차트 색이 덱의 강조색(과 그 톤)을 따릅니다. 다른 부품은 0.4.0부터 그랬는데
  차트만 기본 파란색이어서, 지난 발표에서 꺼낸 데이터로 다시 그린 차트가 덱과 어울리지 않았습니다. 덱이 없으면 예전과 같습니다.
- **작성 기준 `references/source-materials.md`**: 원문 종류별 덱 흐름(보고서, 지난 발표, 공문·계획서, 회의록, 엑셀, 사진 묶음),
  자료 종류별 배치(전면·반쪽·갤러리·기기 틀·로고·글 그림·표·차트·노트), 출처 표기, 개인정보·초상권·대외비 확인.

### 0.7.0에서 옮겨 오기

`uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`와 `pptkit install-skill`만 하면 됩니다.
PDF를 읽으려면 `pptkit[html]`(pymupdf)이 필요합니다.

## 0.7.0 (2026-12-06)

포트폴리오에 넣을 자료를 모으는 일을 명령 두 개로 줄였습니다. 실제 포트폴리오를 만들 때 README와 문서 수십 개를 열고,
운영 화면을 찍어 동의 배너를 치우던 작업입니다.

### 새로 생긴 것

- **`pptkit repo <폴더…> [--author 이름]`**: git 저장소마다 10~20줄의 사실을 냅니다.
  - 한 줄 소개(README, 하위 프로젝트가 여럿이면 각각), 기간, 커밋 수, 활동일, 작성자 비율(`--author`면 내 커밋 수)
  - 기술: package.json, requirements·pyproject, 설정 파일(vercel.json, supabase/, GitHub Actions 등)에서 찾고,
    `pptkit html portfolio`가 로고를 찾는 이름으로 적습니다(Next.js, Supabase, Google Gemini 등).
  - 규모: 파일 수, 언어별 코드 줄 수(생성·외부 코드 제외), 테스트 파일 수
  - 배포 주소: vercel.app 같은 배포 도메인과 프로젝트 이름이 든 도메인만 냅니다. 인용 기사, SNS, 테스트용 주소,
    계정 이름이 든 미리보기 주소는 뺍니다.
  - 결과 후보: README와 문서에서 수치가 든 문장을 `파일:줄`과 함께 인용합니다. 검증·결과·릴리스 문서가 먼저 나오고,
    날짜·시각·버전과 링크 속 숫자, 개발 도구의 자체 수치는 결과로 세지 않습니다.
  - 마지막 줄은 기간·도구·링크를 채운 `pptkit html portfolio case` 명령의 시작입니다. 얕은 복제면 경고합니다.
- **`pptkit html shot <주소> [--device phone|desktop|both]`**: 운영 중인 화면을 휴대폰(390x844, 2배)과
  데스크톱(1440x900) 크기로 `shots/`에 찍습니다. 쿠키·분석 동의 배너는 "필수만 사용"·"거부"류 버튼을 눌러 닫고 찍습니다.
  주소가 바뀌거나(리디렉션) 오류 응답이면 알리고, 기기 틀 명령을 이어서 보여 줍니다.

### 0.6.2에서 옮겨 오기

`uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`와 `pptkit install-skill`만 하면 됩니다.

## 0.6.2 (2026-12-06)

실제 저장소 6개의 내용과 운영 중인 화면으로 포트폴리오를 만들어 보면서 찾은 문제를 고쳤습니다.

### 고친 것

- 성과 문장에서 큰 숫자를 뽑을 때 단위를 잃던 문제: `10차`, `2.8초`, `46종`, `40회`, `250ms`, `5년 7개월`, `$0.30`을 그대로 씁니다.
  예전에는 `10`, `2.8`처럼 숫자만 남고 설명이 `기획 프레임워크종`처럼 깨졌습니다. `3개월`은 `3개`로 잘리지 않습니다.
- 숫자를 뺀 설명에 조사가 남던 문제: `마이그레이션 12개를 …`의 설명이 `마이그레이션를 …`이 되지 않습니다.
- `projects`: 휴대폰 캡처처럼 카드와 모양이 크게 다른 사진은 카드 모양으로 자른 사본을 만들어 씁니다(세로 화면은 위쪽).
  예전에는 절반 넘게 잘린다는 경고가 나와 사진을 직접 잘라야 했습니다. 카드가 4개 이상이면 사진을 더 높게 잡습니다.

### 0.6.1에서 옮겨 오기

`uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`와 `pptkit install-skill`만 하면 됩니다.

## 0.6.1 (2026-12-05)

포트폴리오 기능 QA에서 찾은 문제를 고쳤습니다. 설치판(wheel)으로 빈 폴더에서 `init`부터 PDF까지 실행해 보고,
이상한 입력 30가지, 링크 예외, 어두운 배경, 0.5.0 덱 마이그레이션, 문서의 명령을 점검했습니다.

### 고친 것

- `career`
  - 날짜를 `2023-03 – 2024-01`, `2023/3`, `2023년 3월`처럼 써도 읽습니다. 예전에는 하이픈 날짜를 거부했습니다.
  - 연도만 쓴 끝(`2020–2022`)을 12월로 봅니다. 예전에는 1월로 보아 경력이 짧게 계산되고, 없는 공백을 경고했습니다.
  - 끝이 시작보다 앞선 기간은 멈추고 알립니다. 예전에는 아무 말 없이 "1개월"로 그렸습니다.
  - 경력이 많아도 성과 줄이 다음 회사 이름과 겹치지 않습니다. 넘치는 줄은 빼고 몇 줄을 뺐는지 알리며, 회사 줄조차 들어가지 않으면
    몇 개까지 들어가는지 알려 주고 멈춥니다.
  - 직함이 길면 회사 이름 아래 줄로 내립니다. 총 경력이 정확히 n년일 때 끝에 붙던 공백을 없앴습니다.
- `skills`: `중상`·`전문가`·`Expert` 같은 표기와 10점 척도를 읽습니다. 예전에는 10점 만점의 8을 최하 수준으로 그렸습니다.
- `case`: 메타 항목이 많으면 줄 간격을 줄이고, 그래도 넘치면 뒤 항목을 빼고 알립니다. 예전에는 슬라이드 밖으로 나가 빌드가 멈췄습니다.
  제목이 길면 처음부터 작은 글자로 씁니다.
- `profile`: 블록이 5개 이상이면 3열로 놓습니다. 연락처가 4개를 넘으면 뺀 항목을 알립니다. 이름이 빈 첫 항목은 멈추고 알립니다.
- `projects`: 긴 기간·역할과 성과 문장을 두 줄로 감쌉니다.
- 결과 줄이 숫자뿐이면(`+10%`) 숫자 아래에 같은 글을 되풀이하지 않습니다.
- 경력 공백, 근거 없는 숙련도, 숫자 없는 결과 같은 점검 결과를 슬라이드에 "⚠" 줄로 그리지 않고 조각 첫 줄 주석에만 남깁니다.
  그대로 두기로 한 내용이 제출용 PDF에 경고문으로 남지 않습니다.
- 링크: 붙여 넣은 주소에 공백이 있으면 `%20`으로 바꿔 받습니다. 예전에는 `preview`가 멈췄습니다.

### 새로 생긴 것

- **`pptkit html portfolio … --background dark`**: 어두운 장(product 디자인, 사례 간지 같은 `inverse` 장)에 맞춰 그립니다.
  바탕 위의 글은 밝게 바꾸고, 카드는 밝은 채로 진한 글자를 유지합니다. 덱이 product처럼 어두우면 자동으로 어둡게 그립니다.

### 0.6.0에서 옮겨 오기

`uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"`와 `pptkit install-skill`만 하면 됩니다.
덱 폴더에 복사되는 파일은 바뀌지 않았습니다. 예전에 만든 `career`·`skills`·`case` 조각에 "⚠" 줄이 있다면 조각을 다시 만들거나 그 줄을 지웁니다.

## 0.6.0 (2026-12-05)

포트폴리오가 더 보기 좋아졌습니다. 숫자 요약, 전후 비교, 추천사 부품이 생겼고, 견본이 12장이 되었습니다.

### 새로 생긴 것

- **`pptkit html portfolio stats`**: 숫자로 보는 나입니다. `"값|무엇|맥락"` 2~5개를 칸이 허락하는 만큼 크게 그립니다.
  숫자가 없는 값("열정")은 알립니다.
- **`pptkit html portfolio compare`**: 개선 전후 비교입니다. 화면과 설명을 두 칸에 놓고, 지표 `"가입 완료율|41%|59%"`의 변화를
  계산합니다(퍼센트는 %p, 같은 단위의 수는 변화율). 단위가 다르거나 숫자가 둘인 값("4분 10초")은 계산하지 않습니다.
  `--frame phone|browser`는 화면을 기기 틀에 넣습니다. 지표가 없으면 알립니다.
- **`pptkit html portfolio quote`**: 함께 일한 사람의 말 1~3개입니다. 이름이 없으면 알립니다. 실제로 받은 말만 허락을 받고 씁니다.
- 견본 화면 두 장(`ui-signup-before.png`, `ui-signup-after.png`): 가입 개편 전후를 보여 주는 가상 서비스의 휴대폰 화면입니다.

### 바뀐 것

- `career`: 회사마다 숫자가 든 첫 성과를 오른쪽에 크게 보여 주고, 그 줄은 글머리에서 뺍니다.
- `projects`: 이미지가 있으면 성과 숫자를 배지로 붙입니다. 이미지가 없으면 "화면·사진 자리" 대신 성과 숫자를 크게 쓴 색 타일을 그립니다.
  그래서 사진 자리 `check`가 없어졌습니다.
- `skills`: 분류마다 카드로 묶고, 세 카드의 행 높이를 맞춥니다.
- `--design portfolio` 견본이 12장이 되었습니다. 강조색 표지(대표 수치 셋), 숫자 요약, 어두운 사례 간지, 휴대폰 두 대로 보는
  전후 비교, 추천사 장이 생겼습니다.

### 0.5.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"` 후 `pptkit --version`이 `pptkit 0.6.0`인지 봅니다.
2. `pptkit install-skill`로 스킬을 다시 설치합니다.
3. 이미 만든 덱은 그대로 빌드됩니다. 새 견본 화면 두 장을 그 덱에서 쓰려면 `pptkit html migrate deck.html`을 실행합니다.
   덱 폴더의 `assets/`에 없는 파일만 추가되고, 다른 파일은 바뀌지 않습니다.
4. `projects` 조각을 다시 만들면 사진이 없는 카드가 숫자 타일로 바뀝니다. 예전 모양이 필요하면 이미 붙여 둔 조각을 그대로 둡니다.

## 0.5.0 (2026-12-05)

취업·이직 포트폴리오와 작업 소개 자료를 만들 수 있게 되었고, 장표 안의 주소를 누르면 열리게 되었습니다.

### 새로 생긴 것

- **`pptkit html init my.html --design portfolio`**: 포트폴리오 9장 견본입니다. 표지, 소개, 경력, 역량, 프로젝트 목록,
  사례 개요·과정·결과, 마무리(연락처와 QR)로 되어 있고 editorial 토큰을 씁니다. 사람·회사·수치는 모두 가상입니다.
- **`pptkit html portfolio <종류>`**: 포트폴리오 장을 채우는 부품 5종입니다. 종류 없이 실행하면 형식과 예시가 나옵니다.
  - `profile`: 이름·직무·한 줄 소개, 연락처, 강점·학력 같은 블록, 쓴 도구의 로고 칩
  - `career`: 경력 연표입니다. 최근 순으로 정렬하고 총 경력과 회사별 재직 기간을 계산하며, 3개월 넘는 공백과 겹친 기간을 알립니다.
  - `skills`: 다섯 점으로 표시하는 숙련도와 근거입니다. 모든 스킬이 최고 수준이거나 근거가 하나도 없으면 알립니다.
  - `case`: 사례 한 장입니다. 기간·역할·팀·기여도(막대)·도구·링크와 문제·접근·결과·배운 점을 담고, 결과의 숫자는 큰 수치로 보여 줍니다.
    결과가 없거나 숫자가 없을 때, 팀 사례에 기여도가 없을 때 알립니다.
  - `projects`: 프로젝트 카드(이미지·링크) 최대 8개입니다. 사진이 빠진 자리를 알립니다.
  - 항목이 길면 한 줄에 하나씩 적은 `.txt`·`.md` 파일 하나를 줍니다(cp949 파일도 읽습니다).
  - 다른 부품처럼 색을 주지 않으면 덱의 강조색을 따릅니다. 밝은 강조색은 밝은 배경에서 읽히도록 어둡게 맞춥니다.
- **누르면 열리는 링크**: 글 안의 `<a href="https://…">`는 그 글자에, `data-href`는 글 상자·도형·이미지·로고·QR·아이콘 전체에
  PowerPoint 하이퍼링크를 겁니다. `https`·`http`·`mailto`·`tel` 주소만 받습니다. 슬라이드 쇼와 `render --pdf`로 만든 PDF에서
  열립니다. 글 안 링크는 HTML에 쓴 색을 그대로 씁니다(PowerPoint 2019·365).
- **PDF 보고**: `render --pdf`가 PDF 크기와 링크 수를 알려 주고, 20MB를 넘으면 제출 한도를 경고합니다.
- **작성 기준 문서** `references/portfolio.md`: 장 순서, 쓰임별 분량, 부품별 작성 기준, 직무별로 보여 줄 것, 기밀·개인정보, 제출 방법을 담았습니다.
- `pptkit html selftest`에 14장(링크)이 생겼습니다. 네 곳을 눌러 열리는지, 글 안 링크 색이 그대로인지 확인합니다.

### 0.4.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"` 후 `pptkit --version`이 `pptkit 0.5.0`인지 봅니다.
2. `pptkit install-skill`로 스킬을 다시 설치합니다.
3. 이번 판은 덱 폴더(`deck.assets/`)에 복사되는 파일을 바꾸지 않았습니다. 이미 만든 덱은 `migrate` 없이 그대로 빌드되고,
   링크와 포트폴리오 부품도 바로 쓸 수 있습니다.

## 0.4.0 (2026-12-05)

부품의 색이 덱을 따라가고, 이미 만든 덱을 명령 하나로 새 버전에 맞출 수 있게 되었습니다.

### 새로 생긴 것

- **`pptkit html migrate deck.html`**: `pptkit html init`으로 만든 덱 폴더(`deck.assets/`)의 런타임 사본을 지금 CLI의 것으로 바꿉니다.
  - `system.css`·차트·연결선·아이콘·지도 스크립트와 견본 페이지를 바꾸고, 예전 파일은 `deck.assets/.pptkit-backup/`에 남깁니다.
  - 덱의 색·크기(`tokens.css`·`tokens.json`)는 그대로 둡니다. 새 기본값으로 바꾸려면 `--tokens`를 붙입니다.
  - 덱에 넣은 사진과 글꼴은 건드리지 않습니다. `--dry-run`은 바뀔 목록만 보여 줍니다.
  - 덱 폴더에 갱신한 버전을 `.pptkit-version`으로 기록합니다. 새로 만드는 덱에도 기록합니다.
- **`preview`·`build`의 `갱신` 줄**: 덱의 런타임 사본이 지금 CLI와 다르면 알려 줍니다.
- **부품 색 자동 결정**: 프레임워크·패널·facts·흐름도·도식·조직도·달력·아이콘에 `--accent`(아이콘은 `--color`)를 주지 않으면
  다음 순서로 색을 정합니다.
  1. 덱의 강조색: 첫 슬라이드의 디자인 모드와 덱 폴더의 `tokens.css`, 덱 안 `<style>`의 덮어쓰기를 읽습니다.
     덱은 `--deck`으로 주거나, 지금 폴더에 덱이 하나뿐이면 그 덱을 씁니다.
  2. 개인화 brand 색(`pptkit profile set brand=#0055A4`)
  3. 남색 `#1F3A68`

  조각의 첫 주석 끝에 `accent #164F46 (deck.html strategy)`처럼 어느 색을 어디서 가져왔는지 적힙니다.

### 동작이 바뀐 것

- 색을 주지 않은 부품의 기본색이 바뀌었습니다. 예전에는 대부분 남색, 패널·facts는 초록이었습니다. 이제는 덱이나 brand 색을 따르고,
  둘 다 없으면 모두 남색입니다. 예전 색이 필요하면 `--accent`를 직접 줍니다.

### 0.3.0에서 옮겨 오기

1. `uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"` 후 `pptkit --version`이 `pptkit 0.4.0`인지 봅니다.
2. `pptkit install-skill`로 스킬을 다시 설치합니다.
3. 이미 만든 HTML 덱마다 `pptkit html migrate deck.html`을 실행합니다. 아래 0.3.0의 5단계(파일을 골라 복사하는 방법)를 이 명령이 대신합니다.
   그다음 `pptkit html preview deck.html`로 줄바꿈과 배치를 확인하고 다시 빌드합니다.

## 0.3.0 (2026-12-04)

0.2.0 이후 68개 커밋을 묶은 판입니다. 가장 큰 변화는 두 가지입니다. 첫째, HTML로 디자인하고 편집 가능한 PowerPoint로
바꾸는 제작 경로(Studio)가 새로 생겼습니다. 둘째, 기획 프레임워크 46종과 여러 의도를 한 장에 담는 구도, 깨짐을 미리 잡는
점검이 들어왔습니다. 기존 Markdown 보고 경로(`deck.md` → `pptkit render`)는 그대로 동작합니다.

### 새로 생긴 것

**HTML 우선 제작 (Studio)**

- `pptkit html init / preview / build / render`: HTML 장표를 브라우저로 디자인하고, PowerPoint의 글 상자·도형·표·차트로 바꿉니다.
  디자인 시스템은 editorial, product, strategy 세 가지이고 견본 덱이 함께 들어 있습니다.
- 표 병합, 차트(막대·꺾은선·도넛·영역·콤보·폭포), 카드 그림자, 그라데이션 덮개를 지원합니다. 큰 사진은 빌드할 때 자동으로 줄입니다.
- 회사 PPT 양식 위에 그리기(`build --template`)를 지원합니다.
- PowerPoint에서 고친 내용을 보호합니다. 다시 빌드하기 전에 고친 내용을 대조하고, `pptkit html changes`로 목록을 봅니다.
- HTML 숫자를 피벗 자료에 묶고, `pptkit html refresh --data 3분기.xlsx=4분기.xlsx`로 새 자료를 반영합니다.
- 대비 검사, 실제 슬라이드 제목, 대체 텍스트, PDF 내보내기(`render --pdf`), 애니메이션과 화면 전환, OOXML 스키마 검사를 갖췄습니다.
- 글꼴 점검과 설치(`pptkit html fonts`), 한글 글꼴 12종 카탈로그, PowerPoint 점검용 덱(`pptkit html selftest`, 13장)이 있습니다.

**부품과 에셋** (모두 라이선스를 확인했고, 편집 가능한 도형이나 투명 PNG로 들어갑니다)

- 아이콘: Lucide 전체(선), Phosphor(채움·듀오톤)
- 지도: 대한민국 시도, 서울 25개 구, 세계, 지점·공장 버블
- 국기 271개, 기기 목업(휴대폰·노트북·브라우저), 컬러 이모지(Fluent Flat·3D), 사람 일러스트(Open Peeps),
  아바타(Notionists·Lorelei), 브랜드 로고(Simple Icons), QR 코드, 손그림 표시, 사진 검색(Openverse, CC0·퍼블릭 도메인)
- 인포그래픽: 사람 아이콘 배열, 하비 볼, 별점, 진행 막대
- 일정·조직: CSV로 만드는 간트와 조직도, 대한민국 공휴일과 월간 달력
- 도식: process·funnel·timeline·pyramid·matrix·cycle, 상자에 붙는 연결선을 쓴 업무 흐름도(스윔레인)

**기획 프레임워크 46종** (`pptkit html framework <종류>`)

- SWOT·TOWS·3C·4P/7P·PEST(LE)·5 Forces·BMC·린 캔버스·고객 여정·OKR·AS-IS/TO-BE·로직 트리·KPI 트리·리스크·RACI·BCG·앤소프·
  가치 사슬·피시본·포지셔닝·이해관계자·7S·페르소나·공감 지도·갭 분석·민토·의사결정 매트릭스·균형성과표·로드맵·요금제·골든 서클·
  가치 제안 캔버스·TAM/SAM/SOM·AARRR·효과/노력(RICE)·MoSCoW·시나리오·IPA·ERRC·전략 캔버스·STP·PDCA·5 Why·파레토·손익분기·로직 모델
- `pptkit html frameworks 목적`이 목적에 맞는 틀과 바로 실행되는 예시 명령을 보여 줍니다.
- CSV·엑셀 입력, 발표용 `--reveal`, `--takeaway`(시사점), `--source`(출처)를 지원합니다.
- 숫자를 다루는 틀은 검산합니다: KPI 트리의 곱·합, 시장 규모 근거, 손익분기와 민감도, 파레토 누적 비율, OKR 시작값 기준 진척 등.

**여러 의도를 한 장에** ([안내](.claude/skills/ppt/references/multi-intent.md))

- `pptkit html panels <lead|main-side|side-main|split|flow3|kpi-top|stack>`: 칸 좌표, 머리말, 관계어, 보조색을 주고,
  칸마다 원래 글자 크기 그대로 들어가는 틀을 알려 줍니다.
- `pptkit html facts "48%|첫 주문 전 이탈"`: 칸을 읽어 주는 큰 숫자 묶음입니다.

**미리 잡는 점검** (`preview`·`build` 출력)

- `배치`: 이미지·차트·표 겹침, 가려진 글, 상자 밖 글, 글 위를 지나는 선, 가장자리 여백, 이미지 흐림·찌그러짐·과한 잘림
- `의도`: 한 장에 프레임워크 셋 이상, 큰 숫자 다섯 이상, 차트·표 셋 이상, 85% 아래로 축소된 틀
- `자동 맞춤`: 넘친 글을 줄이거나 상자를 늘린 곳
- `글꼴에 없는 글자`: 이모지·한자·기호를 다른 글꼴로 지정한 곳

**Markdown 경로**

- 자유 표, 이미지·로고, 바닥글 표시(대외비 등), 다단계 글머리, 지저분한 엑셀(여러 줄 머리글·병합 셀·소계 행) 정리와 단위 변환,
  그림 대체 텍스트를 지원합니다.
- cp949(메모장 "ANSI")로 저장한 `deck.md`·`brief.yaml`도 읽습니다.

### 동작이 바뀐 것 (업그레이드 후 확인할 것)

1. **넘친 글이 더 이상 빌드를 멈추지 않습니다.** 글자를 원래의 60%(10px)까지 조금씩 줄이고, 그래도 넘치면 상자를 아래로
   늘립니다(원래 높이의 3배 또는 +60px까지). 고친 곳은 `자동 맞춤` 줄로 알립니다. 그 한도를 넘는 넘침만 예전처럼 오류입니다.
   예전처럼 엄격하게 멈추게 하려면 그 글 요소에 `data-nofit`을 붙입니다.
2. **한글이 띄어쓰기에서 줄을 바꿉니다.** 새 `system.css`의 슬라이드에는 `word-break: keep-all`이 있고, PowerPoint 문단도 같은
   규칙(`eaLnBrk="0"`)을 받습니다. 줄 수가 달라질 수 있으므로 미리보기를 다시 확인합니다.
3. **작은 영역의 프레임워크와 도식은 통째로 줄어듭니다.** 들어가는 크기로 그린 뒤 위치·크기·글자를 함께 줄이고 첫 줄 주석에
   `scaled N%`를 남깁니다. 흐름도·순환도·작은 매트릭스도 오류 대신 축소됩니다. Python에서 예전 동작이 필요하면
   `framework(..., fit=False)`를 씁니다.
4. **PowerPoint 글자 지정이 바뀌었습니다.** 한글 런은 `lang="ko-KR"`과 한글 글꼴(ea)을 받습니다. 글꼴에 없는 글자는 Windows
   글꼴(Segoe UI Emoji, Segoe UI Symbol, Malgun Gothic)로 따로 지정합니다. 이 글꼴이 없는 Mac에서는 비슷한 글꼴로 대체됩니다.
   비어 있는 테마 한글 글꼴은 덱 글꼴로 채우고, 회사 양식에 이미 지정된 글꼴은 바꾸지 않습니다.
5. **차트 기본 글꼴이 Arial에서 Pretendard로 바뀌었습니다.** 미리보기와 같은 글꼴입니다.
6. **프레임워크 입력 표기가 늘었습니다.** 예전 입력은 그대로 동작합니다. 다만 아래 표기를 다른 뜻으로 쓰고 있었다면 결과가 달라집니다.
   - `okr` 핵심 결과의 넷째 칸 이후 숫자는 시작값입니다(글자는 담당자).
   - `gap` 다섯째 칸 숫자는 중요도이고, 목표 끝 `↓`는 낮을수록 좋다는 뜻입니다.
   - `ansoff`·`valuechain` 제목의 `(40%)`는 투자 배분과 원가 비중입니다.
   - `priority`에 다섯 칸을 주면 RICE 점수표가 됩니다.
   - `7s`의 제목이나 설명 끝 `!`는 정렬 안 된 요소, `fishbone` 원인 끝 `*`는 핵심 원인입니다.
   - `positioning`은 0~10 점수를 5가 가운데인 값으로 읽습니다. `decision`의 `기준:필수`는 통과 여부입니다.
7. `pricing`에서 빠진 기능 표시가 `✕`에서 `✗`로 바뀌었습니다(Pretendard에 있는 글자).
8. `pptkit html selftest`가 13장이 되었습니다. 13장에서 기호·한자·이모지와 한글 줄바꿈을 확인합니다.

### 0.2.0에서 옮겨 오기

1. CLI를 다시 설치하고 버전을 확인합니다.

   ```bash
   uv tool install --force "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"
   pptkit --version        # pptkit 0.3.0
   ```

2. HTML 경로를 처음 쓰면 브라우저와 글꼴을 준비합니다. `pptkit html setup` 다음 `pptkit html fonts --install`을 실행합니다.
3. 스킬을 다시 설치합니다. 스킬 문서가 많이 바뀌었습니다. `pptkit install-skill`을 실행하고, Codex라면 `--dest ~/.codex/skills/ppt`를 붙입니다.
4. `pptkit html selftest`로 만든 덱을 PowerPoint에서 열어 장마다 확인 목록을 봅니다.
5. **이미 만든 HTML 덱**(`pptkit html init`으로 만든 `deck.assets/`가 있는 덱)은 예전 런타임 사본을 쓰고 있어서 2번 변경
   (한글 줄바꿈)이 적용되지 않습니다. 0.4.0부터는 `pptkit html migrate deck.html` 한 줄로 바꿉니다. 0.3.0에서는 아래처럼 새 사본으로 바꿉니다.

   ```bash
   pptkit html init _new.html --design strategy     # 최신 런타임이 든 _new.assets/ 를 만듦
   # _new.assets/ 의 system.css, charts.js, chart.umd.js, connectors.js, icons.js, maps.js, layouts.json 을
   # 기존 deck.assets/ 에 덮어씀. tokens.css 를 직접 고쳤다면 그 파일은 덮어쓰지 않음.
   # 덱에 넣은 사진·글꼴(assets/, fonts/)은 그대로 둠. 확인이 끝나면 _new.html, _new.assets/ 는 지움
   pptkit html preview deck.html                    # 배치·의도·자동 맞춤 줄 확인
   pptkit html build deck.html
   ```

   측정과 글자 처리는 CLI 안에 있으므로, 사본을 바꾸지 않아도 1번 설치만으로 넘침 자동 맞춤과 점검은 적용됩니다.
6. 빌드한 PPT를 PowerPoint에서 고쳤다면 `pptkit html changes deck.pptx`로 고친 내용을 확인하고 HTML에 옮긴 뒤 다시 빌드합니다.
   다시 빌드할 때 고친 내용이 빠져 있으면 빌드가 기존 파일을 지우지 않고 멈춥니다.
7. 프레임워크 조각을 HTML에 붙여 둔 덱은 조각이 HTML에 고정되어 있습니다. 새 기능(검산, 정렬 점검 등)을 쓰려면 그 조각을 다시
   만듭니다. Markdown 덱(`deck.md`)은 그대로 다시 렌더하면 됩니다.

### 알려진 제한

- 실제 Windows PowerPoint에서의 확인이 아직 남아 있습니다. 지금까지의 검증은 브라우저 측정과 LibreOffice 렌더입니다.
  `pptkit html selftest`의 확인 목록으로 점검해 주세요.
- 368×143처럼 아주 작은 칸에 공감 지도·갭 분석·OKR을 넣으면 `배치` 경고가 남습니다. 이런 칸에는 `facts`를 씁니다.
- LibreOffice 렌더는 한글과 숫자 사이에 간격을 더 넣어 보일 수 있습니다. 파일에는 없는 렌더러 동작입니다.

## 0.2.0

숫자 변수와 순위·방향 표현이 들어간 "살아 있는 주장"까지의 Markdown 보고 경로입니다. 자세한 내용은 `git log a2a77c3`를 봅니다.
