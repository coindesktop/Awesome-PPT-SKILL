# Awesome-PPT-SKILL

**HTML에서 디자인하고, 눈으로 검수한 뒤, 편집 가능한 PowerPoint로 전달하는 스킬 + CLI(`pptkit`).**

- 새 자료는 HTML/CSS로 구도를 만들고 브라우저에서 확인한 뒤 PPT로 변환합니다. 텍스트·기본 도형·표·지원 차트는 네이티브 객체로 남습니다. 전체 장표 이미지로의 자동 대체는 없습니다.
- 사진·제품 화면은 로컬 원본 에셋으로 사용합니다. 설명·라벨·수치는 별도 편집형 요소로 유지합니다. 반복 보고는 기존 `deck.md` 경로를 계속 사용할 수 있습니다.
- 덱 구성은 지어내지 않습니다. 목적(피칭, 고객 제안, 보고, 기획안, 교육)을 묻고, 검증된 구성안(VC 시드, Sequoia, 트랙션 우선, 데모데이, 정부지원사업 PSST 등)을 보여 주고, 사용자가 고른 구성으로 만듭니다.
- 새 자료에는 **PPTKIT Studio**의 세 방향을 적용합니다. 편집형·제품형·전략형은 색뿐 아니라 타이포 비율·정보 밀도·구도·에셋 사용법이 다릅니다. 한국식 개조식 보고서(`report`)와 포트폴리오 시작 파일도 있습니다. 실제 HTML 견본과 토큰·서체·차트 도구를 함께 제공합니다. [디자인 시스템](DESIGN.md)
- 서비스·교육 제안은 **이용자가 실제로 받거나 쓰는 것**부터 찾습니다. 안내지·기록지·검토지·실행 조건표의 편집형 예제 3장을 추가로 제공하며, 운영안의 인원·물량·예산·담당을 맞추는 기준도 스킬에 포함합니다.

**[세 방향의 실제 PPT 견본 보기 →](docs/studio.md)**

[같은 씨앗도서관 운영안을 세 양식으로 비교한 사례](docs/studio/field-checks.md)

[추가 디자인 피드백 없이 만든 온보딩 세 컨셉 원샷 결과](docs/evals/onboarding-one-shot-2026-11-18.md)

## 설치 (Windows · macOS · Linux)

```bash
uv tool install "pptkit[html] @ git+https://github.com/coindesktop/Awesome-PPT-SKILL"
pptkit html setup                                                     # Chromium 설치
pptkit html fonts --install                                           # 동봉 Pretendard(OFL)를 내 계정에 설치, 관리자 권한 불필요
pptkit html selftest                                                  # 모든 부품을 담은 점검용 덱(16장) → 이 PC의 PowerPoint로 렌더
pptkit install-skill                                                  # ~/.claude/skills/ppt
pptkit doctor                                                         # Chromium·PowerPoint/LibreOffice·글꼴·설치된 스킬 버전 점검과 고칠 명령
# Codex: pptkit install-skill --dest ~/.codex/skills/ppt
```

이미 설치했다면 같은 명령에 `--force`를 붙여 다시 설치하고 `pptkit --version`으로 버전을 확인합니다. 예전에 만든 HTML 덱은 `pptkit html migrate deck.html`로 새 버전에 맞춥니다. 버전마다 바뀐 점과
옮겨 오는 방법은 [변경 기록](CHANGELOG.md)에 있습니다.

`selftest`는 `pptkit-selftest/`에 `selftest.pptx`, PowerPoint 렌더 이미지, 장별 확인 목록(`selftest-checklist.md`)을 만듭니다. 흐름도 상자를 끌어 화살표가 따라오는지, QR이 휴대폰으로 읽히는지는 직접 확인합니다.

개발용: `git clone` 후 `./scripts/setup.sh` (의존성, `pip install -e .`, 렌더 확인용 LibreOffice·한국어 폰트).

## HTML 우선 제작

```bash
pptkit html designs
pptkit html init deck.html --design editorial  # product / strategy / portfolio도 선택 가능
# 내용·시각 방향·구도 수정
pptkit html preview deck.html
# 실제 미리보기를 열어 검수
pptkit html build deck.html -o deck.pptx
pptkit html render deck.pptx --pdf   # PNG 검수 + 배포용 PDF
# HTML과 PPT 결과 비교 후 전달
```

회사 템플릿을 써야 하면 `pptkit html template corp.pptx`로 레이아웃·테마 색·서체·로고 영역을 확인합니다.
그다음 장표에 `data-layout="표지"`처럼 레이아웃을 지정하고 `pptkit html build deck.html --template corp.pptx`로 만듭니다.
마스터의 배경·로고·띠가 그대로 남고, 템플릿에 들어 있던 예시 장표는 빠집니다.

빌드한 PPT를 PowerPoint에서 직접 고쳤다면 `pptkit html changes deck.pptx`가 바뀐 글·숫자·위치를 보여 줍니다.
다시 빌드할 때는 새 결과에 그 변경이 모두 들어 있는지 대조합니다. 빠진 항목이 있으면 덮어쓰지 않고 그 항목만 알려 줍니다.

PPT 렌더는 Windows PowerPoint 또는 다른 OS의 LibreOffice가 필요합니다.
`deck.assets/`에 토큰·CSS·구도 선택 기준·Pretendard·견본 에셋이 복사됩니다.
`deck.assets/components/working-artifacts.html`에는 다른 주제에도 응용할 수 있는 편집형 사용물 예제가 있습니다.
이 파일도 `pptkit html preview`와 `pptkit html build`의 입력으로 사용할 수 있습니다.
`deck.assets/showcase/`에는 씨앗도서관 세 양식의 실제 PPT 미리보기와 출처·가정 기록도 포함됩니다.
PPT를 여는 PC에도 Pretendard를 설치해야 합니다. 글꼴 자동 임베딩은 지원하지 않습니다.
견본의 가상 수치·서비스·생성 비주얼은 실제 내용으로 교체합니다.
HTML 구조 검사는 시각적 품질을 평가하지 않습니다. 실제 렌더 이미지를 확인해야 합니다.
미리보기는 겹침 외에 글자·배경 대비(WCAG AA), 제목 없는 장표, 대체 텍스트 없는 이미지도 알려 줍니다.
장표의 `h1`/`h2`는 PowerPoint 슬라이드 제목이 되어 개요 보기·접근성 검사·PDF 책갈피에 쓰입니다.
텍스트 보존 결과와 편집형 요소 수는 `deck.editable.json`에 기록됩니다.

배포 스킬에 [Studio 사용법](.claude/skills/ppt/references/studio-system.md), [디자인 방법](.claude/skills/ppt/references/html-first-design.md)과
[지원 HTML 규칙](.claude/skills/ppt/references/html-contract.md)(차트·도식·프레임워크·시각 부품은 주제별 문서로 나뉨)을 포함합니다.
[사용물 중심 에셋](.claude/skills/ppt/references/working-artifacts.md)과 [실행 기획 기준](.claude/skills/ppt/references/practical-proposals.md)은 해당 자료를 만들 때 읽습니다.
v1은 1280×720px, 명시적인 `data-pptx` 요소를 받습니다. 임의 웹페이지의 완전한 변환은 지원하지 않습니다.
로컬 개발은 `uv pip install -e ".[html]"`. HTML 없이 기존 보고 기능만 쓰려면 `[html]` 없이 설치할 수 있습니다.

## 기존 Markdown 보고 제작

Claude Code에서 "이 CSV로 본부장 보고용 PPT 8장 만들어줘"처럼 요청하면 `ppt` 스킬이 아래 순서로 진행합니다.

이 경로는 수치를 반복 갱신하는 기존 `deck.md` 보고용입니다. 기존 9종 테마와 `pptkit design show`는 유지합니다.

| 단계 | 명령 | Claude가 읽는 양 |
|---|---|---|
| 사람 파악 (한 번만) | `pptkit profile` / `pptkit style extract old.pptx` | 한 줄 또는 빈 항목 목록 |
| 목적 → 구성안 선택 | `pptkit plan` → `pptkit plan pitch` → `pptkit plan pitch/vc-seed -o deck.md` | 구성안 목록, 뼈대와 내용 질문 |
| 이번 덱 파악 | `brief.yaml` 작성 → `pptkit tone --brief brief.yaml` | 디자인·문체·규칙 3줄 |
| 데이터 | `pptkit data a.csv b.xlsx#시트` / `pptkit pivot ... [--unit "억 원"] [--bridge 2025,2026]` / `pptkit fetch wb ...` | 파일당 요약 약 100토큰, 회사 엑셀의 제목·병합 머리글·소계·각주 자동 정리 |
| 아이콘 | `pptkit icons 매출 [--weight fill]` / HTML `<i data-pptx="icon" data-icon="users" [data-weight="duotone"]>` / deck.md `icon: users` | 선 아이콘 Lucide 2,151개와 면 아이콘 Phosphor 1,512개(채움·듀오톤, MIT), 한국어로 검색, PPT에서는 색을 바꿀 수 있는 곡선 벡터 도형 |
| 지도 | `pptkit pivot ... --rows 지역\|국가 --emit map` / HTML `data-pptx="map"` | 대한민국 17개 시도·서울 25개 자치구·세계 241개국 단계구분도와 지점 버블(도시 1,190곳·위경도), 권역(수도권·아세안·EU 등) 값, PPT에서는 지역별 편집형 도형 그룹 |
| 달력·공휴일 | `pptkit html calendar 2026-09 "9.14-9.18\|교육 주간"` / `gantt --holidays` | 2024~2035 대한민국 공휴일(대체 휴일 포함), 월간 일정표, 간트 공휴일·주말 음영 |
| 기획 프레임워크 46종 | `pptkit html frameworks 목적`으로 고르기 → `pptkit html framework <종류> "내용; 내용"` | SWOT(축·TOWS 전략)·3C(카드·벤)·4P/7P·PEST(LE)·5 Forces(강도)·BMC·린 캔버스(포스트잇)·고객 여정(표정·최대 불편)·OKR(여러 목표·상태 색·시작값 기준 진척)·AS-IS/TO-BE(과제 열)·로직 트리(근거 메모)·KPI 트리(숫자 검산)·리스크 매트릭스(3×3·5×5, 점수 순위, 대응 후 잔여 리스크)·RACI 표(규칙 점검·역할별 업무량)·BCG(이동·매출 비중 점검)·앤소프(투자 배분)·가치 사슬(원가 비중·마진)·피시본(핵심 원인)·포지셔닝 맵(매출 원 크기)·이해관계자 맵(태도·관리 방안)·7S(정렬 점검)·페르소나(성향 막대)·공감 지도·갭 분석(중요도 가중·달성률)·민토 피라미드(SCQ)·의사결정 매트릭스(필수 기준 탈락·가중치 민감도)·균형성과표 전략 지도·Now/Next/Later 로드맵·요금제 비교·골든 서클·가치 제안 캔버스(적합도)·TAM/SAM/SOM(근거 검산)·AARRR 퍼널(전환율·최대 이탈·목표 미달)·효과/노력 매트릭스(RICE 점수)·MoSCoW·시나리오 플래닝·IPA 중요도-만족도·ERRC·전략 캔버스(곡선 차별화 점검)·STP·PDCA·5 Why·파레토(핵심 소수)·손익분기(안전 한계율·민감도)·로직 모델(지표 점검), 칸에 맞는 글 크기, `[상]·[+]` 표시, `--takeaway`·`--source`, CSV·엑셀 입력, 발표용 `--reveal` |
| 한 장에 여러 의도 | `pptkit html panels <구도> --heads …` → 주석 좌표로 `framework`·`facts`·차트 채우기 | 결론+근거(lead)·주+보조(main-side)·나란히(split)·흐름(flow3)·요약(kpi-top)·큰 그림+조각(stack), 칸마다 넘침 없이 들어가는 틀 목록(측정값), 보조 색, 관계어, `pptkit html facts` 큰 숫자 묶음, 의도 과다 점검(`의도` 줄) |
| 포트폴리오 | `pptkit html init my.html --design portfolio` / `pptkit html portfolio stats\|profile\|career\|skills\|projects\|case\|compare\|quote` | 12장 견본(강조색 표지·숫자 요약·소개·경력·역량·목록·어두운 사례 간지·개요·휴대폰 전후 비교·결과·추천사·마무리), 총 경력·재직 기간 자동 계산과 공백·겹침 확인, 회사별 대표 성과 숫자, 근거 붙은 숙련도(모두 최고 수준이면 경고), 기여도 막대와 결과 수치 타일, 전후 지표 변화율 자동 계산, 성과 배지·숫자 타일 프로젝트 카드, 쓴 도구의 로고 칩, [작성 기준](.claude/skills/ppt/references/portfolio.md) |
| 기존 자료로 만들기 | `pptkit intake 보고서.docx 지난발표.pptx 계획.hwpx 보고서.pdf 실적.xlsx 사진/*.jpg` | Word·한글(HWPX)·PDF·PPTX·엑셀·사진·메모를 `materials/`로 꺼냄(개요·그림·표 CSV·지난 발표의 차트 데이터), 그림마다 쓰임(전면 사진·세로 사진·휴대폰·데스크톱 화면·로고·글 그림·저해상도), 쪽 번호가 붙은 수치 문장, 결론부터 짜는 구성안 초안, [작성 기준](.claude/skills/ppt/references/source-materials.md) |
| 웹 페이지·ChatGPT 대화를 자료로 | `pptkit intake https://… ` / `pptkit structure https://chatgpt.com/share/…` | 공개 페이지를 브라우저로 열어 제목·문단·표만(메뉴·광고·바닥글 빼고) `materials/sources/`에, ChatGPT 공유 대화는 `## 나 · n`·`## ChatGPT · n` 차례로, 구조화는 사람이 한 말을 먼저 근거로 쓰고 AI가 정리한 문장은 (AI) 표시 |
| 강연·사례 발표 | `pptkit plan talk` → `pptkit plan talk/experience` | 경험 공유 강연(15단계)·사례 발표(10단계) 이야기 구조와 장마다 물을 인터뷰 질문(2~3개씩), [작성 기준](.claude/skills/ppt/references/talks.md) |
| 발표 대본·시간 | `pptkit html script deck.html --minutes 25` | 장별 노트를 `발표대본.md`로, 말하는 시간(분당 300음절, 노트 앞 `(약 1분)` 우선, 영상 길이 포함)·누적·목표와 차이, 노트 없는 장, 적은 시간과 대본 길이가 어긋난 장 |
| 시연 영상 | HTML `<video data-pptx="video" src="demo.mp4">` | 슬라이드 쇼에서 재생되는 PowerPoint 동영상, 포스터가 없으면 첫 장면을 뽑아 씀 |
| 자료 해석·구조화 | `pptkit structure 보고서.docx 회의록.md 보고서.pdf -o materials` | 문장마다 역할(배경·문제·원인·방안·결과·계획·요청·위험), 수치 사실표(지표·이전→이후·변화 계산·기간·방향·출처, 표는 행·열로), 문서 간 숫자 불일치, 일정·할 일(담당·기한), 여러 문서에 걸친 주제, 스토리라인과 장 구성 초안, 모든 항목에 원문 위치 |
| 사진 배치 | `pptkit html gallery 사진… --captions …` | 2~6장을 장 수·방향에 맞는 구도로(큰 사진 하나 + 작은 사진, 2×2, 3×2, 띠), 칸 모양으로 자른 사본, 흐릿할 사진 알림 |
| 포트폴리오 자료 수집 | `pptkit repo 폴더…` / `pptkit html shot https://…` | 저장소마다 10~20줄로 기간·커밋·내 비율·기술(로고 이름)·규모·배포 주소·결과 후보(문서에서 수치가 든 문장과 파일:줄), 운영 화면을 휴대폰·데스크톱 크기로 캡처(동의 배너 자동 거절) |
| 누르면 열리는 링크 | HTML `<a href>` / `data-href` → `pptkit html render deck.pptx --pdf` | 글 안 링크(글자 색 유지)와 도형·이미지·로고·QR 전체 링크, 슬라이드 쇼와 PDF에서 열림, PDF 크기·링크 수 보고(20MB 넘으면 경고) |
| 깨짐 디테일 점검 | `pptkit html preview`·`build`의 `배치`·`자동 맞춤` 줄 | 넘친 글은 멈추지 않고 글자를 줄이거나 상자를 늘려 맞춤, 작은 칸의 틀·흐름도·순환도·매트릭스는 통째로 축소, 이미지·차트·표 겹침, 가려진 글, 상자 밖 글, 글 위를 지나는 선, 가장자리 여백, 이미지 흐림·찌그러짐·과한 잘림, 의도된 겹침은 `data-overlap` |
| 실무 도식 | `pptkit html diagram process\|funnel\|timeline\|pyramid\|matrix\|cycle "라벨\|설명"` | 단계·깔때기(전환율 자동)·연혁·피라미드·2×2·순환도를 편집형 도형으로, 화살표·마름모 등 기본 도형(`data-shape`) |
| 업무 흐름도 | `pptkit html flow 절차.csv` / HTML `data-pptx="connector"` | 담당별 레인·판단 마름모·반려 되돌림을 자동 배치, 화살표는 상자에 붙은 PowerPoint 연결선이라 상자를 옮기면 따라옴 |
| 애니메이션·전환 | HTML `data-anim`(fade·rise·wipe·fly·zoom·type)·`data-emph`(pulse·grow·spin·teeter·dim)·`data-path`(이동 경로)·`data-exit`, `data-step="2"`·`"2+"`(뒤이어)·`"0"`(열릴 때), `<section data-transition="fade|push|wipe|cover|split|zoom|morph" data-dir data-advance>`, `data-morph` | PowerPoint 프리셋 번호로 기록(애니메이션 창에 제 이름, LibreOffice로 다시 읽어 확인), 한 글자씩·한 단어씩, 지속·지연, 모프 이름 짝, `pptkit html motion deck.html`로 장마다 GIF와 클릭별 장면, 모션 점검(클릭·효과 종류 과다, 화면 밖 경로, 나오기 전 강조), ISO 스키마 검사 통과, [작성 기준](.claude/skills/ppt/references/motion.md) |
| 한글 글꼴 | `pptkit html fonts --list` / `--add 고운바탕 주아 --deck deck.html` / `--install --deck deck.html` | Google Fonts의 OFL 한글 글꼴 12종(명조·고딕·제목·둥근·손글씨), 쓸 때만 내려받아 @font-face와 라이선스까지, PowerPoint가 찾는 정확한 글꼴 이름으로 기록 |
| 사진 | `pptkit html photo 서울 야경 --deck deck.html [--pick 3]` | Openverse(키 없음)의 CC0·퍼블릭 도메인 사진, 한국어 검색어 번역, 번호 붙은 후보 이미지, 고른 사진만 내려받고 `photos/CREDITS.md`에 출처 기록, `--by`면 CC BY와 출처 줄 |
| 손그림 표시 | `pptkit html mark circle\|underline\|highlight\|arrow\|box\|check\|cross` / HTML `data-pptx="vector"` | 동그라미·밑줄·형광펜·화살표를 손으로 그린 선처럼, PPT에서는 색·굵기를 바꾸는 자유형. SVG path는 무엇이든 자유형으로 |
| 장식 도형 | `pptkit html deco blob\|wave\|dots\|halftone\|grid\|plus\|rings\|arc\|squiggle\|stripes\|sparkle\|confetti\|corner` | 덱 강조색으로 그리는 편집형 자유형(투명도 포함), 모든 점이 준 상자 안, 같은 명령은 같은 모양(`--seed`로 다른 모양) |
| 스티커 | `pptkit html sticker burst "NEW"` · `bubble` · `ribbon` · `stamp` · `note` · `pill` (`--tilt`) | 별 딱지·말풍선·리본·도장·메모지·라벨, 글은 따로 편집, 도형과 글이 같은 중심으로 기울어짐 |
| 앱 화면 | `pptkit html ui chat\|notify\|mail\|form\|post\|search\|dialog "…"` | 메신저 대화·푸시 알림·메일·신청 양식(오류 표시)·SNS 게시물·검색 결과·확인 창을 도형·글·아이콘으로, 번들 서체로 글 폭을 재서 말풍선·카드 크기를 맞춤, 브랜드 없는 일반형 |
| 개조식 문단 | `pptkit html bullets "□ 판단" "  ○ 근거" "    - 세부" "※ 주석"` | 기호에 매달린 줄바꿈, 줄을 직접 나눠 HTML·PPT 줄 일치, `**강조**`, 높이 초과 시 필요한 높이 안내. `--design report` 견본 6장 |
| 교육 디자인·타이머 | `pptkit html init 수업.html --design lecture` · `pptkit html timer 10` | 학습 목표·개념 대비·활동(타이머)·클릭 퀴즈·정리 견본 6장(노트는 교육 톤 예시), N분 동안 줄어드는 PowerPoint 애니메이션 막대 |
| 차트 강조·설명 | 차트 JSON `"highlight": "6월"`, `"callouts": {"6월": "최고 12.4"}` | 강조 막대만 계열 색·나머지 옅게, 한 점의 레이블을 굵은 설명으로(다른 값 유지) |
| 딜리버리(발표 노트) | `pptkit html delivery deck.html\|deck.pptx --tone report\|talk\|lecture\|pitch\|review\|meeting` · `pptkit html prompter deck.html --pdf` | 톤 6종 기준으로 노트 점검(화면 읽기·긴 문장·문어체·추측·숫자 과다·약어·핵심·전환·오프닝·클로징·시간), PPT 발표자 보기 노트 서식([핵심] 굵게·[전환]·Q/A 회색), 장 그림과 큰 글씨 노트·누적 시간의 리허설 프롬프터, [작성 기준](.claude/skills/ppt/references/delivery.md) |
| 긴 표 나누기 | 표에 `data-split="630"`, 남길 요소에 `data-repeat` | 넘친 행을 이어지는 장으로(머리글 반복·"(계속)"·마지막 장 3행 이상·쪽 번호와 장 이동 유지) |
| 덱 마감 | `data-field="slide-number"` · `href="#part-2"` · `<section data-section="…">` | PowerPoint 쪽 번호 필드(장을 옮겨도 맞음), 목차에서 장으로 이동(PDF 포함), PowerPoint 구역, 제목이 장마다 6~40px 어긋나면 `일관성` 줄 |
| 목표선 | 차트 JSON `"target": {"value":100,"label":"목표 100"}` | column·line·combo 위 점선 계열(데이터 편집 가능), 이름표는 값과 겹치지 않는 칸 위, 범례 제외 |
| 핵심지표 후보 | `pptkit kpi 매출.xlsx [--val 매출] [--time 월]` | 열 역할(기간·범주·측정값), 최근 값과 직전·처음·전년 대비, 크게 움직인 기간, 비중·집중도·성장 차이·구성 변화(%p), 비율 후보, 후보마다 재현할 `pivot` 명령, 표가 답하지 못하는 질문(단위·덜 끝난 기간) |
| 디자인 시스템 가져오기 | `pptkit html theme corp.pptx\|https://…\|tokens.json\|brand.css --deck deck.html` · `--colors "#0055A4" --font "…"` | 테마·웹·토큰에서 강조·본문·배경·보조·선 색과 서체, 읽히지 않는 색 보정(`보정:` 줄), 반전·강조 장표, 차트·부품의 이전 강조색까지 교체, Studio 구도는 유지 |
| 투자 피칭 | `pptkit html init 피칭.html --design pitch` | 숫자 하나의 표지·문제·해결·시장(TAM/SAM/SOM 검산)·수익 구조·트랙션(목표선·강조)·경쟁(사분면)·팀·로드맵·요청(자금 사용처) 10장, 피칭 톤 노트와 예상 질문 |
| 자료 → 장표 | `pptkit html story 매출.xlsx [--pick 1,3,5] [--deck deck.html]` | kpi 후보를 주장 제목(계산된 문장)·pivot 바인딩 차트·강조와 설명·큰 숫자·노트가 있는 장표로, 새 덱이면 요약 장(장 이동 링크)부터, 차트 중심과 숫자 중심 구도를 번갈아, refresh가 강조를 새 기간으로 옮기고 숫자 설명을 갱신 |
| 지표 카드·스파크라인 | `pptkit html stat --data 매출.xlsx` · `pptkit html spark 12,15,14,19 --kind area` | 값·증감(좋고 나쁨 색, 비용·이탈은 반대)·추세선 카드 줄, 선·면·막대·승패 추세선을 편집형 자유형으로 |
| 로고·브랜드 저장 | `pptkit html theme logo.png --save` | 로고 이미지에서 강조·보조·본문 색, 저장하면 새 덱(init·story)이 그 브랜드로 시작(`--no-brand`, `--forget`) |
| 설문 집계 | `pptkit survey 응답.csv [--names …] [--until 날짜]` · `--q 2 --emit bars\|chart` | Typeform·구글 폼 등 문항별 집계(복수 선택 묶기·하나 선택·척도·서술형 키워드), 이름·연락처 열 제외, 공동 순위, 기간 자르기와 순서 차이 표시, 장표 막대·차트 |
| 쉬운 말 | `pptkit html plain deck.html --level 0\|1\|2` → `--apply deck.plain.tsv` | 청중 수준보다 어려운 말·풀이 없는 약어·영어 표현을 장표와 노트에서 찾고 쉬운 말 표, 글에만 바꿔 넣고 조사 맞춤 |
| 모션 빼기 | `pptkit html still deck.html` · `build --no-motion` | 등장·강조·경로·타이머·장 전환과 노트의 [클릭] 표시 제거 |
| 판 비교 | `pptkit html diff v3.html v4.html -o 수정내역.md --images` | 두 판의 장 맞춤(새·뺀·옮긴 장), 장별 바꾼·더한·뺀 글과 노트·그림·차트·표 변화, 장 번호 무시, 바뀐 장 전후 그림 |
| 덱 한눈에 | `pptkit html outline deck.html [--slide 3] [--text] [--find "문구"]` | 장별 제목·부품 수·자료 바인딩·모션·노트·크기와 줄 번호, 한 장만 보기(SVG 경로·data: 그림 생략), 글만 보기, 문구 위치 찾기. 덱 전체를 읽지 않고 고칠 곳만 읽음 |
| 장 순서 | `pptkit html slides deck.html --order 1,3,2,4- \| --drop 5 \| --dup 3 \| --move 5:2` | 장을 통째로 옮기고 쪽 번호 다시 매김, 복제한 장과 그 차트 자료에 새 id, 쪽을 가리키는 말·뺀 장으로 가는 링크 알림, 이전 판 .bak |
| 고친 습관 | `pptkit html learn deck.pptx [--save]` | 빌드 뒤 PowerPoint에서 두 곳 이상 되풀이한 수정(본문 키움·제목 줄임·문장 줄임·장식 지움·색 바꿈·굵게)을 습관으로, 저장하면 다음 덱의 init·preview·profile이 알림(`--forget`) |
| PPT 메모 | `pptkit html comments 검토본.pptx [-o 피드백.md] [--strip]` | 일반 메모와 Microsoft 365 스레드 메모(답글·해결됨)를 장 제목과 함께 확인 목록으로, 메모 뺀 사본 |
| 전달 묶음 | `pptkit html pack deck.html --minutes 25` | PPT(필요하면 다시 빌드)·PDF·발표대본·글꼴·영상·읽어보기.txt를 폴더와 zip으로, 글꼴·용량·링크·애니메이션·노트·시간 점검 |
| 산점도·버블·레이더·원형 | 차트 JSON `"type":"scatter\|bubble\|radar\|pie"`, `pivot --val x열,y열[,크기열] --emit chart --type scatter` | PowerPoint 네이티브(데이터 편집 가능), 점 이름표, `"cross":[x,y]` 사분면 축, 축 범위·간격을 미리보기와 똑같이 계산, `html refresh`로 점 갱신 |
| 사용물 화면 | `pptkit html ui survey\|ticket\|receipt\|event\|kanban\|checklist "…"` | 설문지(척도·선택·서술)·QR 입장권·톱니 영수증·날짜 블록 일정 카드·칸반·진행률 체크리스트(취소선) |
| 사진 모양 | `pptkit html frame arch\|circle\|pill\|squircle\|blob\|leaf\|hexagon\|diamond\|slant\|wave\|notch\|corner 사진 --deck d.html [--back 16]` | PowerPoint 그림도 같은 윤곽으로 잘림(그림 바꾸기 뒤에도 모양 유지), 덱 폴더 밖 사진은 복사, 뒤 테두리 |
| 사진 색 맞춤 | `pptkit html tone 사진 --deck d.html --mode duotone\|mono\|tint` | 덱 강조색 듀오톤·흑백·색 입히기 사본(원본 유지), `frame --tone`으로 자르면서 |
| 배경 그림 | `pptkit html backdrop mesh\|spotlight\|grain --deck deck.html [--dark]` | 덱 색 빛 번짐·스포트라이트·종이 결 PNG, 색 띠 방지 잡음, 평균색으로 그 위 글의 대비 점검 |
| 회전 | 요소에 `transform:rotate(-8deg)` | PowerPoint 도형 회전으로(글·도형·그림·아이콘·벡터), 크기·기울임·감싸는 요소의 transform은 오류 |
| 부품 목록 | `pptkit html assets [--sheet 폴더]` | 모든 부품의 종류와 예시 명령을 한 화면에, `--sheet`면 장식·스티커·화면·배경 견본 장표 PNG |
| QR 코드 | `pptkit html qr https://... --label "설문 참여"` | 설문·신청 주소를 QR 벡터 도형 하나로(색 변경 가능), 흰 여백 판과 설명 글, PPT 렌더에서 모든 모듈 일치 검증 |
| 인포그래픽 | `pptkit html infographic pictogram 7/10` / `harvey 0 50 100` / `rating 4.5` / `progress 72` | 사람 아이콘 배열(10명 중 7명), 하비 볼, 반 개 단위 별점, 달성률 막대를 편집형 도형으로 |
| 일정·조직도 | `pptkit html gantt plan.csv` / `pptkit html org team.csv` | CSV로 추진 일정(간트)·추진 체계를 편집형 도형으로, 구분별 색·마일스톤·오늘 선 |
| 브랜드 로고 | `pptkit html brand 카카오톡 네이버 python` | Simple Icons 3,476개, 한국어 이름 검색, PPT에서는 브랜드 색 벡터 도형(상표는 각 회사 소유) |
| 사람 일러스트 | `pptkit html person 김민준 이서연 --deck deck.html [--circle] [--face 고민] [--style notionists\|lorelei]` | Open Peeps(CC0) 상반신, 노션 스타일 선화(Notionists·Lorelei, CC0), 이름마다 같은 얼굴, 업무용 차분한 표정 |
| 컬러 이모지 | `pptkit html emoji 축하 성장 --deck deck.html [--style 3d]` | Fluent Emoji 1,586개(MIT) 평면·3D, 한국어 검색(CLDR), 쓰는 것만 투명 PNG로(3D는 쓸 때 한 번 내려받기) |
| 국기 | `pptkit html flag 미국 중국 --deck deck.html` | flag-icons 271개(MIT), 한국어·영어·ISO 이름, 쓰는 국기만 덱에 복사, 원형 가능 |
| 기기 목업 | `pptkit html device phone\|laptop\|browser --screen shot.png` | 휴대폰·노트북·브라우저 틀을 편집형 도형으로, 화면만 그림(둥근 모서리 자르기) |
| 숫자 바인딩 | `pptkit pivot ... --emit chart\|table\|cell` / `pptkit html refresh deck.html --data q3.xlsx=q4.xlsx` | 숫자를 옮겨 적지 않음, 다음 분기 자료로 차트·표·문장 숫자 갱신 |
| 덱 문법 | `pptkit spec progress waterfall` | 쓰는 패턴의 키만 |
| 톤 시안 | `pptkit build deck.md --sample` | 한 줄 |
| 생성·점검 | `pptkit build deck.md` (qa 포함, Windows는 `pptkit qa --com`) | 한 줄, 문제만 |
| 기존 덱 수정 | `pptkit map` → `pptkit read -s 3,5` → `pptkit patch deck.pptx ops.yaml` | 장당 한 줄 + 필요한 장만 |

전체 명령: `pptkit -h`. 스킬 문서: [`.claude/skills/ppt/SKILL.md`](.claude/skills/ppt/SKILL.md), 덱 문법: [`deck-spec.md`](.claude/skills/ppt/references/deck-spec.md), 편집 문법: [`editing.md`](.claude/skills/ppt/references/editing.md).

## 들어 있는 것

| 구분 | 내용 |
|---|---|
| 개인화 | Profile(사람) × Brief(이번 덱) → 디자인·문체·밀도·업종 관례. 프로필은 `~/.pptkit/`에 저장되어 다시 묻지 않음 |
| 디자인 | `pptkit/designs/*.md` 9종 + 사용자 DESIGN.md(`~/.pptkit/designs/`), 카드 표현 토큰(채움·외곽선·그림자), `pptkit design show`(토큰 장표가 든 견본), 회사 템플릿 위 렌더링(마스터·로고 유지) |
| 구성안 | `pptkit/storylines.yaml`: 목적 5종 × 구성안 14개, 장표별 내용 질문 |
| 아이콘 | Lucide 선 아이콘 2,151종을 곡선이 살아 있는 편집형 벡터 도형으로(`icon: rocket`, HTML `data-pptx="icon"`), 한국어 검색 |
| 장표 패턴 | 38종: 피칭(pillars, traction, team, pricing, product-shot, funding-ask) 외 구조(표지·목차·섹션·요약·결론), 메시지, 비교(compare, compare-table, before-after, swot, matrix-2x2, logic-tree), 흐름(process, timeline, roadmap, gantt, funnel), 진척(progress, status-table), 자유 표·이미지(table: 마크다운 표·셀 병합, image), 다단계 글머리, 로고·바닥글 표시, 데이터(chart-takeaway, chart-table, chart-pair, pivot, heatmap, kpi-tiles, big-number, market-size) |
| 차트 | column-trend, line-trend, bar-ranked, stacked, stacked-share, waterfall(증감 요인), donut(구성비) (검증된 팔레트, 단일 강조색, 이중 축 없음) |
| 데이터 | CSV/XLSX, KOSIS 다운로드 형식 자동 정리, 피벗(합계·상위 N+기타·가중 평균) |
| 통계 | World Bank(키 없음), KOSIS(사용자 키, 터미널에서 직접 등록), 캐시와 출처 자동 각주 |
| 반복 보고 | `vars:`로 숫자를 데이터에 연결(`$rev`), `latest`/`prev` 기간 단어: 새 달 데이터를 넣고 다시 빌드하면 제목·KPI·차트가 함께 갱신되고 바뀐 숫자를 알려 줌 |
| 편집 | 아무 .pptx나 map/read/patch: 텍스트·위치·차트 데이터·표·일괄 치환·겹침 정리·노트 |
| 점검 | 겹침·넘침·이탈·잔여 placeholder, Windows에서는 PowerPoint로 글자 높이 실측(`--com`) |

## 예제

[`docs/gallery.md`](docs/gallery.md): 목적·디자인별 예제 10종의 미리보기와 원본(deck.md·CSV·pptx).

![매출 보고 예제](docs/gallery/sales-report.jpg)

## 검증

- 테스트: `python tests/test_pptkit.py`
- HTML 변환·편집성: `python -m pytest tests/test_html_deck.py -q`
- 디자인 전이 평가 시나리오: [`evals/html-first.json`](evals/html-first.json). 같은 대화의 사용자 선호 기록과 독립 평가를 구분합니다.
- 평가: [`evals/evals.json`](evals/evals.json) 19개 시나리오(가상 자료는 [`evals/make_route_fixtures.py`](evals/make_route_fixtures.py) 등이 만듭니다), 채점 [`evals/grade.py`](evals/grade.py), 결과 [`docs/evals/`](docs/evals/)

## 문서

- 변경 기록과 업그레이드: [`CHANGELOG.md`](CHANGELOG.md)
- 기획: [`docs/plan/01-spec.md`](docs/plan/01-spec.md), [장표 패턴](docs/plan/02-slide-patterns.md), [통계 연결](docs/plan/03-data-sources.md), [개인화](docs/plan/04-personalization.md)
- 조사: [`docs/research/landscape.md`](docs/research/landscape.md), 레퍼런스: [`references/`](references/README.md)

## 저장소 구성

```
pptkit/                CLI (render, patterns_p1, edit, qa, data, persona, style, sources) + designs/ + catalog.yaml
.claude/skills/ppt/    배포되는 스킬 (pptkit install-skill 이 복사)
examples/              예제 덱 12종: 보고(매출·월간·분기 검토·마케팅·인사·프로젝트), 제안(신사업·고객), 피칭(VC·PSST), 교육, 패턴 모음
evals/                 평가 시나리오, 가상 데이터, 채점기
references/            참고한 MIT 스킬·DESIGN.md 원본 (비활성)
.claude/skills/        개발 세션용 스킬들 (ppt 외에는 개발 보조용)
```
