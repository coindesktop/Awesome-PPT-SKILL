# 시각 부품: 목업·장식·화면·사진·이모지·로고·사람·국기

장표에 그림처럼 놓이지만 PowerPoint에서 편집되는 부품의 규칙이다. 요소 공통 규칙은 [HTML 변환 규칙](html-contract.md).

## 기기 목업

```bash
pptkit html device laptop  --left 520 --top 120 --size 560 --screen shots/web.png --alt "운영 대시보드"
pptkit html device phone   --left 1010 --top 230 --size 400 --screen shots/app.png      # size = 높이
pptkit html device browser --left 64 --top 190 --size 700 --screen shots/web.png --url app.example.com
```

출력된 조각(본체·화면·카메라 같은 도형과 스크린숏 그림, 주소 글)을 그대로 붙인다. PPT에서도 기기는 편집형 도형이고
화면만 그림이다. 브라우저 창 높이는 스크린숏 비율을 따른다. 견본: `deck.assets/components/devices.html`
(`assets/ui-dashboard.png`, `ui-mobile.png`은 견본용 가상 서비스 화면이므로 실제 화면으로 바꾼다).

## 손그림 강조 표시

```bash
pptkit html mark circle    --left 100 --top 350 --width 230 --height 90     # 대상 영역을 감싸는 동그라미
pptkit html mark underline --left 178 --top 500 --width 126 --height 30 [--double]   # 글 상자 아래 가장자리를 따라
pptkit html mark highlight --left 60 --top 214 --width 392 --height 44      # 형광펜: 글보다 앞(DOM 위쪽)에 둔다
pptkit html mark arrow --to up-right | box | check | cross   [--color "#1F3A68"] [--stroke 3] [--seed 2]
```

상자는 표시할 대상의 영역이다. 선은 끝이 흔들리고 살짝 휘며, 같은 명령은 같은 선을 낸다(`--seed`로 다른 손).
출력은 `data-pptx="vector"`라 PowerPoint에서 선 색·굵기를 바로 바꾼다. 발표·교육 장표에서 한 장에 한두 개만 쓴다.

## 장식 도형·스티커

```bash
pptkit html deco blob --left 760 --top 120 --width 440 --height 440 [--layers 2]   # 사진·숫자 뒤 부드러운 면
pptkit html deco wave --left 0 --top 560 --width 1280 --height 160 [--flip]        # 장표 아래(위) 물결
pptkit html deco dots|halftone|grid|plus|stripes [--gap 24] [--to right]           # 여백 무늬
pptkit html deco rings|arc|squiggle|sparkle|confetti|corner [--count 3] [--corner tr]
pptkit html sticker burst "NEW" | bubble "이거 되나요?" --tail br | ribbon "BEST 2026" | stamp "승인" | note "질문은 마지막에" | pill "진행 중"
```

색을 주지 않으면 덱의 강조색을 쓰고, 겹 무늬는 그 색을 옅게 쓴다(색종이는 강조색과 이웃 색 3개).
출력은 `data-pptx="vector"` 자유형이라 PowerPoint에서 채움·선·투명도를 바꿀 수 있다.
모든 점이 준 상자 안에 있어 HTML과 PPT의 모양이 같다. 같은 명령은 같은 모양을 내고, `--seed`를 주면 다른 모양이 나온다.
면 장식(blob·wave·dots 등)은 글·사진보다 앞(DOM 위쪽)에 둔다. 스티커는 도형과 글 상자가 따로 편집되고,
딱지·도장·메모지는 기본으로 조금 기울어진다(`--tilt 0`이면 똑바로).
blob과 스티커는 `data-ground`에 바탕색을 적어 두므로, 대비 점검이 그 위 글을 그 색에 대고 잰다.

## 앱 화면

```bash
pptkit html ui chat "-- 오늘 --" "상담사: 접수가 완료됐어요. @오전 9:41" "나: 마감이 언제인가요?" [--title 상담] [--bare]
pptkit html ui notify "예약 알림|내일 오전 10시 상담|준비물: 신분증|지금|calendar"
pptkit html ui mail "본문 문단" "[버튼 글]" --subject "제목" --sender 운영팀 --to 홍길동 --date "3월 2일"
pptkit html ui form "이름|홍길동" "이메일|~example@mail.com" "휴대폰|010-12|!번호를 끝까지 입력해 주세요" "[x] 동의" "[신청하기]" --title "참가 신청"
pptkit html ui post "본문" --author 스튜디오 --handle @studio --time "2시간 전" [--image 사진.png] --likes 1,204 --comments 88
pptkit html ui search "제목|주소|설명" --query "검색어"
pptkit html ui dialog "정말 삭제할까요?" "되돌릴 수 없어요." "[취소]" "[삭제]" [--icon triangle-alert]
pptkit html ui survey "Q. 이해하기 쉬웠나요?" "1-5|전혀 아니다|매우 그렇다|4" "Q. 도움이 된 활동" "(o) 실습" "( ) 발표" "~적어 주세요" "[제출]" --title "만족도 조사"
pptkit html ui ticket "일시|3월 4일(수) 19:00" "장소|본관 302호" --title "오픈 세미나" --code T-0042 [--label 초대권]
pptkit html ui receipt "수강료|2|120,000원" "-조기 할인|-20,000원" "=합계|100,000원" "~감사합니다" --title "신청 내역" --date "3월 2일"
pptkit html ui event "오픈 세미나" "노트북을 가져오세요" "[참석]" "[불참]" --date 2026-03-04 --time "오후 7:00" --place 302호 --people "김민준,이서연"
pptkit html ui kanban "할 일|문구 정리 #기획; 문자 초안 @이서연" "진행 중|설문 확정 #교육" "완료|대관 계약"
pptkit html ui checklist "## 행사 전" "[x] 장소 확정 @운영팀" "[ ] 문자 보내기 ~3/3" --title "행사 준비"
```

설문의 척도 칸은 2~11개이고 마지막 숫자가 고른 칸이다. 입장권은 `--code`가 있으면 떼는 쪽에 QR과 번호를 둔다.
영수증의 `-`로 시작하는 품목은 할인(강조색), `=`는 합계 줄, `~`는 아래 문구다. 일정 카드의 요일은 연도가 있는 날짜에서 계산한다.
칸반 카드의 `#태그`는 꼬리표, `@이름`은 담당 머리글자다. 체크리스트의 끝난 일은 취소선과 회색 글이 된다.

받는 사람이 실제로 보는 화면(안내 메시지, 알림, 신청서, 홍보 게시물)을 도형·글·Lucide 아이콘으로 그린다.
스크린숏이 아니어서 PowerPoint에서 문구를 바로 고칠 수 있고, 특정 메신저·SNS의 상표나 화면을 흉내 내지 않는다.
글 폭은 번들 Pretendard로 재서 말풍선·카드를 글에 맞춘다(한글은 띄어쓰기에서 줄바꿈).
알림·검색 설명은 두 줄을 넘으면 …로 줄인다. 화면이 글을 다 담지 못하면 멈추고 필요한 높이를 알려 준다.
휴대폰 틀 안에 넣으려면 `pptkit html device phone`의 화면 자리에 `ui chat --bare`를 같은 크기로 둔다.

## 사진 모양·색 맞춤

```bash
pptkit html frame arch 사진.jpg --deck deck.html --left 80 --top 120 --width 320 [--back 16]   # 아치, 뒤에 옅은 테두리
pptkit html frame circle|pill|squircle|blob|leaf|hexagon|diamond|slant|wave|notch|corner 사진.jpg --deck deck.html
pptkit html frame circle 사진.jpg --deck deck.html --tone duotone       # 자르면서 덱 색으로
pptkit html tone 사진.jpg --deck deck.html --mode duotone|mono|tint [--strength 0.6]
```

frame은 상자 크기에 맞춘 윤곽을 `clip-path: path('…')`로 출력하고, 빌드는 PowerPoint 그림을 같은 윤곽으로 자른다.
그림은 그림으로 남아서 그림 바꾸기를 해도 모양이 유지되고 자르기도 된다. 덱 폴더 밖의 사진은 `deck.assets/photos/`로 복사된다.
사진의 해상도가 상자보다 낮으면 첫 줄 주석이 알린다. 모양 사진은 `object-fit:cover`로 쓰고 `border-radius`와 함께 쓰지 않는다.
tone은 원본을 그대로 두고 덱 색 사본을 `deck.assets/photos/`에 만든다. duotone은 강조색의 어두운 색과 밝은 색 두 가지,
mono는 대비를 조금 높인 흑백, tint는 강조색을 옅게 덮은 사진이다. 출처가 다른 사진을 한 덱에 쓸 때 한 묶음처럼 보이게 한다.
제품·음식처럼 색이 정보인 사진에는 쓰지 않는다.

## 배경 그림

```bash
pptkit html backdrop mesh --deck deck.html          # 강조색과 이웃 색의 부드러운 빛: 표지·간지
pptkit html backdrop spotlight --deck deck.html --dark   # 가운데가 밝은 어두운 바탕: 큰 숫자 하나
pptkit html backdrop grain --deck deck.html         # 종이 결: 글 위주 장표
```

PowerPoint 도형으로는 그릴 수 없는 빛 번짐과 결을 덱 색 PNG(1280×720)로 만들어 `deck.assets/backdrops/`에 저장하고,
장표 맨 앞에 둘 `<img alt="">`를 출력한다. 투영 시 색 띠가 지지 않게 옅은 잡음을 섞는다.
두 가지 색 사이의 단순한 그라데이션은 편집 가능한 `linear-gradient` shape를 쓴다.
이미지의 평균색을 `data-ground`로 붙여, 대비 점검이 그 위 글을 평균색에 대고 잰다(빛이 강한 곳은 눈으로 확인한다).

## 컬러 이모지

```bash
pptkit html emoji 축하 성장                                   # 후보 보기: party-popper 🎉 파티 · …
pptkit html emoji 축하 1등 아이디어 --deck deck.html --left 120 --top 300 --size 96 --across
```

Fluent Emoji Flat(Microsoft, MIT) 1,586개를 SVG로 묶어 두었다. 한국어 이름·키워드는 유니코드 CLDR 주석이고, 업무에 자주 쓰는
단어(축하·성장·목표·1등·회의·교육·보안 …)는 대표 이모지를 먼저 고른다. `--deck`을 주면 고른 이모지만 표시 크기의 3배 투명 PNG로
렌더해 `deck.assets/emoji/`(없으면 덱 옆 `emoji/`)에 두고 `img` 조각을 출력한다. 대체 텍스트는 한국어 이름이다.
교육·행사·사내 안내처럼 친근한 장표에 쓰고, 임원 보고·제안서에는 선 아이콘(`data-pptx="icon"`)을 쓴다.
`--style 3d`는 같은 이모지의 입체판(Fluent Emoji 3D, MIT, 256px PNG)을 쓴다. 3D 그림은 패키지에 넣지 않고, 고정한 커밋에서 쓰는 것만 한 번 내려받아 `emoji/<이름>-3d.png`로 둔다(GitHub, 막히면 jsDelivr). 인터넷이 안 되면 기본(flat)을 쓴다. 한 덱 안에서는 3D와 평면을 섞지 않는다.

## 브랜드 로고

```bash
pptkit html brand --find 카카오톡 "google cloud"                       # 후보 보기
pptkit html brand 카카오톡 네이버 노션 --left 100 --top 200 --size 72 --gap 110 [--down] [--mono "#1B2430"]
```

Simple Icons 3,476개(모음은 CC0, 일부 아이콘은 자체 라이선스)를 묶어 두었다. 출력은 `<i data-pptx="brand">` 안에 SVG가 든 조각이라
스크립트 없이 미리보기가 되고, PPT에서는 브랜드 색으로 채운 벡터 도형 하나가 된다. `--mono`는 모든 로고를 한 색으로(어두운 띠 위면 #FFFFFF).
로고는 각 회사의 상표다. 연동·도입·기술 스택처럼 사실을 밝히는 데만 쓰고, 고객사 로고는 동의를 받은 경우만 쓴다.
Slack·Microsoft·AWS처럼 회사 요청으로 빠진 로고는 없다고 알려 준다. 겹치는 경로를 쓰는 일부 로고는 PowerPoint에서 겹친 부분이 비어 보일 수 있다.

## 사람 일러스트

```bash
pptkit html person 김민준 이서연 박도윤 --deck deck.html --left 64 --top 160 --size 180 --across [--circle] [--face 고민]
```

Open Peeps(Pablo Stanley, CC0) 상반신을 이름으로 만든다. 같은 이름은 항상 같은 사람이라 페르소나·담당자를 여러 장에서 일관되게 쓴다.
표정은 웃음(기본)·활짝·차분·설명·고민·피곤·진지·놀람·단호·만족·당황·의심. `--head`(short2·bun·long·grayShort 등),
`--skin 1-5`, `--hair`, `--clothing "#164F46"`(덱 강조색), `--glasses none|glasses..glasses5`로 고정할 수 있다.
`--circle`은 옅은 원 위에 원형으로 자른다. 실제 인물 사진이 아니라는 점을 장표에서 오해하지 않게 쓴다(가상 페르소나 등).
`--style notionists`(노션 스타일 흑백 선화, Zoish, CC0)나 `--style lorelei`(Lisa Wischofsky, CC0)를 주면 선화 얼굴이 된다. 이 두 스타일은 보고 장표에 맞는 차분한 입 모양만 고르고(`--face any`면 전부), `--glasses`·`--beard`(variant01.. 또는 none), lorelei는 `--hair "#hex"`를 고정할 수 있다. 스타트업·서비스 소개처럼 가벼운 장표에는 선화, 교육·안내에는 Open Peeps가 어울린다.

## 국기

```bash
pptkit html flag 중국 미국 베트남 --deck deck.html --left 64 --top 170 --size 48 [--gap 12] [--across] [--round]
```

flag-icons(MIT) 271개를 PNG로 묶어 두었다. 덱이 쓰는 국기만 `deck.assets/flags/`(없으면 덱 옆 `flags/`)로 복사하고
`img` 조각을 출력한다. 이름은 세계 지도와 같은 별칭(미국·US·USA·United States)에 EU·유엔·잉글랜드를 더해 찾는다.
흰 바탕 국기도 경계가 보이도록 1px 테두리 도형을 뒤에 둔다. `--round`는 1:1 국기를 원으로 자른다.
