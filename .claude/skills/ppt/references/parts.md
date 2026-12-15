# 부품 고르기

장표에 필요한 것이 생기면 이 표에서 부품을 고른다. 손으로 좌표를 잡아 그리지 말고 명령이 출력한 조각을 HTML에 붙인다.
조각은 모두 PowerPoint에서 편집되는 도형·글·차트·그림이 된다. 옵션과 세부 규칙은 [HTML 변환 규칙](html-contract.md)의 "주제별 규칙" 표에서 해당 문서(차트와 자료·기획 프레임워크·도식·시각 부품·모션)만 찾아 읽는다.

| 필요한 것 | 쓰는 것 | 지킬 것 |
|---|---|---|
| 항목을 구별하는 기호 | `<i data-pptx="icon" data-icon="users">` (선, Lucide). 이름은 `pptkit icons 매출` | 장식으로 모든 제목에 붙이지 않는다 |
| KPI 카드처럼 면으로 보이는 기호 | 같은 태그에 `data-weight="duotone"`·`"fill"` (Phosphor). `pptkit icons 원화 --weight fill` | 한 장 안에서 선과 면을 섞지 않는다 |
| 기획 프레임워크(46종) | `pptkit html frameworks 목적`(예: `우선순위`, `시장 규모`, `경쟁`, `swot`)으로 틀을 고르고, 출력된 예시 명령에서 항목만 바꿔 `pptkit html framework <종류> ...`를 실행한다. 표 자료는 `리스크.csv`처럼 파일 하나, 발표에서 칸씩 보이려면 `--reveal`. 세부 형식은 계약의 기획 프레임워크 절 | 틀을 채우는 것이 목적이 아니다: 칸마다 근거 있는 내용 2~4줄, 남는 아래 공간(`free below from top`)에 시사점 한 줄. 조각 첫 줄 주석의 `numbers check`·`check`는 고치고 넘어간다 |
| 한 장에 의도 여럿(주장+근거, 비교, 흐름, 요약) | `pptkit html panels`로 구도 목록 → `pptkit html panels main-side --heads "…" "…"`, 주석의 좌표로 `framework`·`facts`·차트를 채움. `pptkit html facts "48%|첫 주문 전 이탈"`은 큰 숫자 묶음 | 주인공 하나만 강조색, 보조는 출력된 secondary accent. 판단 기준은 [여러 의도](multi-intent.md) |
| 포트폴리오(숫자 요약·소개·경력·역량·목록·사례·전후 비교·추천사) | `pptkit html init my.html --design portfolio`로 12장 견본을 받고, `pptkit html portfolio stats\|profile\|career\|skills\|projects\|case\|compare\|quote "…"`로 장을 채운다(`pptkit html portfolio`는 종류와 예시) | 성과는 숫자로, 팀 사례는 기여도, 숙련도는 근거와 함께. 주석의 `check`는 고친다. 판단 기준은 [포트폴리오](portfolio.md) |
| 사용자가 준 기존 자료(보고서·지난 발표·엑셀·사진·메모) | `pptkit intake 파일…`로 개요·그림·표·차트 데이터를 `materials/`에 꺼내고, `pptkit structure 파일…`로 문장 역할·수치 사실표·숫자 불일치·일정·할 일·스토리라인을 본다 | 원문 순서가 아니라 결론부터. 판단 기준은 [기존 자료로 만들기](source-materials.md) |
| 웹 페이지·ChatGPT 공유 대화 | `pptkit intake https://…`(본문·표를 `materials/sources/`에), 대화는 `## 나 · n`·`## ChatGPT · n`으로 | 공개 페이지만. 대화에 올린 그림은 링크에 없다. (AI) 문장은 사람의 말과 대조 |
| 시연 영상 | `<video data-pptx="video" src="demo.mp4" poster="demo.png" aria-label="…">` → 슬라이드 쇼에서 재생되는 동영상 | MP4(H.264). 포스터를 안 주면 첫 장면. 파일이 PPTX에 들어가니 100MB 넘으면 줄인다 |
| 발표 대본·시간 | 장마다 `<aside data-notes>(약 1분) …</aside>`, `pptkit html script deck.html --minutes 25` | 분당 300음절. 적은 시간과 대본 길이가 어긋난 장을 고친다 |
| 사진 여러 장(행사·현장·사례) | `pptkit html gallery 사진…`(2~6장, 장 수·방향에 맞는 구도, `--captions`) | 이야기에 필요한 사진만. 강조할 사진을 가장 넓은 것으로 |
| 포트폴리오 자료(프로젝트 사실·화면) | `pptkit repo 폴더…`로 기간·커밋·기술·규모·주소·결과 후보(파일:줄)를 뽑고, `pptkit html shot https://…`로 운영 화면을 찍는다 | 결과 후보는 인용이다. 원문을 확인하고 숫자를 바꾸지 않는다. 본인 작업이나 허락받은 화면만 |
| 쪽 번호·목차 이동·장 묶음 | 쪽 번호 글에 `data-field="slide-number"`, 목차 글에 `data-href="#part-2"`(또는 `#3`), 장에 `id`와 `data-section="Ⅱ. 현황"` | 장을 옮겨도 번호가 맞고, 목차를 누르면 그 장으로 간다(PDF 포함). 10장이 넘는 보고서·교육 자료에 |
| 한 장에 안 들어가는 긴 표(붙임·부록) | 표에 `data-split="630"`, 이어지는 장에도 둘 출처 줄 등에 `data-repeat` | 이어지는 장에 머리글·(계속)이 붙는다. 본문은 요약 표로 |
| 발표 노트(프롬프터)의 말투·흐름 | `pptkit html delivery deck.html --tone …`, `pptkit html prompter deck.html --pdf` | [딜리버리](delivery.md) 기준. 화면을 읽지 않고, 장마다 [핵심]·[전환] |
| 교육·워크숍의 활동 시간 | `pptkit html timer 10 --label "활동 10분"` | 활동 장에만. 시작은 첫 클릭 |
| 차트에서 한 값 짚기 | 차트 JSON `"highlight": "6월"`, `"callouts": {"6월": "최고"}` | 한 차트에 강조 하나, 설명 한둘 |
| 막대·선 위의 목표·기준값 | 차트 JSON에 `"target": {"value":100,"label":"목표 100"}` | 목표가 주장의 기준일 때만. 값은 사용자 자료에서 |
| 누르면 열리는 주소(연락처·데모·저장소) | 글 안은 `<a href="https://…">`, 요소 전체는 `data-href="mailto:…"` | 슬라이드 쇼와 `render --pdf`의 PDF에서 열린다. https·http·mailto·tel만 |
| 단계·깔때기·연혁·피라미드·2×2·순환 | `pptkit html diagram <종류> "라벨\|설명" ...` | 화살표·마름모 하나는 shape에 `data-shape="chevron"` 등 |
| 10명 중 7명·하비 볼·평점·달성률 | `pptkit html infographic pictogram\|harvey\|rating\|progress` | |
| 업무 절차·결재 흐름 | `pptkit html flow 절차.csv` (단계·담당·다음·종류) | 화살표는 상자에 붙어 PowerPoint에서 옮겨도 이어진다 |
| 직접 그린 도형 사이의 화살표 | `<div data-pptx="connector" data-from="a" data-to="b">` | 사각형·둥근 사각형·마름모에만 붙는다 |
| 추진 일정·추진 체계 | `pptkit html gantt 일정.csv [--holidays]`, `pptkit html org 조직.csv` | |
| 월간 일정 | `pptkit html calendar 2026-09 "9.14-9.18\|교육 주간"` | 공휴일이 표시된다 |
| 앱·웹 화면 | `pptkit html device phone\|laptop\|browser --screen 스크린숏` | 견본 화면(`ui-dashboard.png`, `ui-mobile.png`)은 가상 서비스이므로 바꾼다 |
| 시도·자치구·나라별 수치 | `pivot --rows 지역 ... --emit map` (`data-pptx="map"`) | 지역 차이가 주장일 때만. 정확한 비교가 주장이면 막대 차트 |
| 지점·공장·해외 법인 | 같은 명령이 도시 단위면 지점 지도(버블) | 목록에 없는 곳은 위경도를 준다 |
| 발표에서 하나씩 보여 주기·움직이기 | 등장 `data-anim`(fade·rise·wipe·fly·zoom·type)과 `data-step`(`2+`는 뒤이어, `0`은 열릴 때), 강조 `data-emph`(pulse·grow·dim), 경로 `data-path`, 퇴장 `data-exit`, 장에 `data-transition`(fade·push·morph)과 `data-morph` 이름. 확인은 `pptkit html motion deck.html`(GIF·클릭별 장면) | 발표·교육용에만. 한 장 클릭 7번 이하, 효과 한두 가지. 기준은 [모션](motion.md) |
| 표지·간지 사진 | `pptkit html photo 서울 야경 --deck deck.html` → 후보 이미지(`photo-candidates.png`)를 열어 보고 `--pick 번호 --width 1280 --height 720`으로 넣기. 영어 검색어도 된다 | CC0·퍼블릭 도메인만(출처 표시 불필요), `--by`면 CC BY와 장표 속 출처 줄. 쓴 사진은 `photos/CREDITS.md`에 기록된다. 실제 제품·사람·장소를 주장하는 근거로 쓰지 않는다 |
| Pretendard 말고 다른 한글 글꼴 | `pptkit html fonts --list` → `pptkit html fonts --add 고운바탕 --deck deck.html`, head에 `deck.assets/fonts/fonts.css` 링크 | 본문은 Pretendard로 두고 제목·인용·손글씨 한마디에만 쓴다. PPT를 여는 PC마다 `fonts --install --deck deck.html` 필요 |
| 사진 위 제목(표지·간지) | 사진 `img` 다음에 `linear-gradient` 덮개 shape, 그 위에 흰 글 | 덮개가 글 쪽만 어둡게. 대비 줄이 나오면 덮개를 진하게 |
| 숫자·문장 하나 짚기 | `pptkit html mark circle\|underline\|highlight\|arrow\|box\|check\|cross` | 한 장에 한두 개. 형광펜은 글보다 앞(DOM 위쪽)에 |
| 한국식 보고서의 □ ○ - 개조식 문단 | `pptkit html bullets "□ 판단" "  ○ 근거" "    - 세부" "※ 주석"` (`--design report` 견본) | 한 줄에 한 뜻. 숫자는 `**강조**`. □가 셋을 넘으면 장을 나눈다 |
| 두 지표의 위치·규모·균형 | 차트 `type`: `scatter`(사분면 `cross`), `bubble`(크기), `radar`(평가 축), `pie` | 점마다 `labels`로 이름을 단다. 점이 2~3개면 `diagram matrix` |
| 시장 규모(TAM·SAM·SOM) | `pptkit html framework tam "TAM\|12조 원\|정의" "SAM\|1.8조 원\|정의\|420만 가구 × 연 43만 원" "SOM\|540억 원\|정의\|SAM × 3%"` (`--design pitch` 4장) | 곱셈 근거를 다시 계산해 규모와 다르면 알린다. 숫자는 공개 통계와 출처로
| 회사 색·서체로 덱 전체 바꾸기 | `pptkit html theme corp.pptx\|https://…\|tokens.json\|brand.css --deck deck.html` | 부품을 하나씩 칠하지 않는다. 테마를 먼저 가져온 뒤 부품을 뽑으면 부품도 그 강조색을 쓴다
| 숫자 옆·표 칸의 작은 추세 | `pptkit html spark 12,15,14,19 --kind line\|area\|bar\|winloss [--dot max] [--band 4,7]` | 축·라벨 없이 모양만. 정확한 값이 주장이면 차트로
| 지표 카드 줄(값·증감·추세) | `pptkit html stat --data 매출.xlsx` 또는 `"해지율\|3.1%\|-0.4%p\|4.2,3.9,3.5,3.1"` | 카드는 넷까지. 줄어야 좋은 지표(비용·반품·이탈·대기)는 내려가면 초록
| 자료에서 근거 장표 여러 장 | `pptkit kpi 파일` → `pptkit html story 파일 --pick 1,3,5 [--deck deck.html]` | 제목은 사실, 원인·제안은 확인해 덧붙인다
| 설문 결과(청중이 고른 것) | `pptkit survey 응답.csv --q 2 --emit bars --top 4 --labels "짧은 이름,…"` 또는 `--emit chart` | 응답 수·복수 선택 여부를 출처 줄에. 이름·서술형 원문은 쓰지 않는다
| 판 사이 수정 내역 | `pptkit html diff 이전.html 새.html -o 수정내역.md --images` | 피드백 항목 순서로 다시 묶어 전달한다
| 검토자가 PPT에 단 메모 | `pptkit html comments 검토본.pptx` (보내는 판: `--strip`) | 고칠 곳은 HTML에서 고친다
| 행사장·고객에게 보낼 묶음 | `pptkit html pack deck.html --minutes 25` | 읽어보기.txt의 점검 줄을 확인한다
| 어떤 부품이 있는지 한눈에 | `pptkit html assets`(종류와 예시 명령), `--sheet 폴더`면 장식·스티커·화면·배경 견본 장표 PNG | 사용자에게 고르게 할 때 견본 장표를 보여 준다 |
| 빈 여백·사진 뒤의 장식 | `pptkit html deco blob\|wave\|dots\|halftone\|grid\|plus\|rings\|arc\|squiggle\|stripes\|sparkle\|confetti\|corner` | 장식은 한 장에 한두 개, 내용보다 앞(DOM 위쪽)에. confetti·sparkle은 축하·성과 장표에만 |
| 딱지·말풍선·리본·도장·메모지·라벨 | `pptkit html sticker burst "NEW"`, `bubble "한마디" --tail br`, `ribbon`, `stamp "승인"`, `note`, `pill "진행 중"` (`--tilt` 기울기) | 가볍게 만들 때 쓰는 요소다. 보고서에는 pill(상태 표시)만 |
| 사용자가 받는 메시지·알림·메일·신청서·게시물·검색 결과·확인 창 | `pptkit html ui chat\|notify\|mail\|form\|post\|search\|dialog "…"` | 실제 문구로 채운다. 특정 앱의 상표·화면을 흉내 내지 않는다. 휴대폰 틀은 `device phone` + `ui chat --bare` |
| 설문지·입장권·영수증·일정 안내·칸반·체크리스트 | `pptkit html ui survey\|ticket\|receipt\|event\|kanban\|checklist "…"` | 사용자가 실제로 채우거나 받는 문서를 보여 줄 때. 가짜 수치로 칸을 채우지 않는다 |
| 사진을 아치·원·덩어리 등 모양으로 | `pptkit html frame arch\|circle\|blob\|… 사진.jpg --deck deck.html [--back 16] [--tone duotone]` | 한 장에 한 가지 모양. 인물·공간 사진에 어울린다 |
| 출처가 다른 사진을 한 묶음처럼 | `pptkit html tone 사진.jpg --deck deck.html --mode duotone\|mono\|tint` | 원본은 그대로 남는다. 제품·음식처럼 색이 정보인 사진에는 쓰지 않는다 |
| 표지·간지의 부드러운 색 배경 | `pptkit html backdrop mesh\|spotlight\|grain --deck deck.html [--dark]` | 장표 맨 앞에. 글 색을 배경에 맞추고 대비 줄을 고친다 |
| 기울인 스티커·메모·사진 | 요소 자체에 `transform:rotate(-6deg)` → PowerPoint 회전 | 감싸는 div가 아니라 요소마다. 크기 조절·기울임 transform은 안 된다 |
| 직접 그린 곡선·장식 | `<i data-pptx="vector"><svg viewBox><path/></svg></i>` | svg 안에는 path만 |
| 설문·신청·자료 주소 | `pptkit html qr https://… --label "설문 참여"` | 흰 판이 있어 어두운 배경에서도 읽힌다 |
| 연동 서비스·기술 스택 로고 | `pptkit html brand 카카오톡 노션` | 사실 표시에만. 고객사 로고는 동의가 있을 때만 |
| 가상 페르소나·담당자 얼굴 | `pptkit html person 이름 --deck deck.html [--style notionists\|lorelei]` | 같은 이름은 같은 얼굴. 실제 인물 사진 대용 금지 |
| 친근한 장표의 컬러 이모지 | `pptkit html emoji 축하 --deck deck.html [--style 3d]` | 교육·행사·사내 안내에만. 보고서에는 선 아이콘. 3D와 평면을 섞지 않는다 |
| 나라 이름 옆 국기 | `pptkit html flag 미국 중국 --deck deck.html` | 장식으로 늘어놓지 않는다 |

이미지에 제목·데이터 라벨을 함께 굳히지 않는다. 변환을 방해하는 장식은 표현을 단순화한다.

## 숫자와 자료

- 회사 엑셀(제목 줄, 병합 머리글, 소계, 각주, △ 음수)도 `pptkit data`가 정리하고 `정리:` 줄로 무엇을 뺐는지 알려 준다.
- 다른 시트는 `파일.xlsx#시트명`, 단위 변환은 `pivot --unit "억 원"`으로 한다. 직접 나누지 않는다.
- 차트·표·문장 속 핵심 숫자는 옮겨 적지 말고 `pivot ... --emit chart|table|cell`이 출력한 조각을 붙인다. 조각에는 만든 명령이
  `data-pivot`으로 남는다. 다음 달·분기 자료가 오면 `pptkit html refresh deck.html --data 이전.xlsx=새.xlsx`로 값을 갱신하고,
  `문장 확인` 줄(부호가 바뀐 숫자, 이전 값이 남은 문장)을 고쳐 쓴 뒤 다시 빌드한다.
- 이익·현금의 증감 요인은 `"type":"waterfall"`(시작·증감·끝)을 쓴다.
- 금액과 비율을 한 장에 보이려면 `"type":"combo"`(막대 + `"as":"line"`, `"axis":"right"`)를 쓴다.
