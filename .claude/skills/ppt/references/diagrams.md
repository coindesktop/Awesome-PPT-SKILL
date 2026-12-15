# 도식·흐름도·일정·인포그래픽

관계와 순서를 보여 주는 생성 부품의 입력과 규칙이다. 요소 공통 규칙은 [HTML 변환 규칙](html-contract.md).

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
