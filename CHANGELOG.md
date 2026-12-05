# 변경 기록

버전은 `pptkit --version`으로 확인합니다. 버전 번호는 `pptkit/__init__.py` 한 곳에서만 관리합니다.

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
