# 회사 PPT 템플릿

색·서체만 회사에 맞추면 되는 경우(마스터·로고가 필요 없음)는 `pptkit html theme corp.pptx --deck deck.html`이 테마 색·서체를
의미 토큰으로 옮긴다([Studio 디자인 시스템](studio-system.md)의 "이미 있는 디자인 시스템에 맞추기"). 마스터·레이아웃·로고까지 써야 하면 아래를 따른다.

회사 PPT 템플릿을 써야 하면 먼저 `pptkit html template corp.pptx`를 실행한다. 자주 쓰면 `pptkit profile set template=<경로>`로
저장해 두고, 프로필 보고에 `TEMPLATE` 줄이 보이면 그 템플릿을 쓴다.

출력에는 레이아웃 이름, 테마 색·서체, 로고·띠처럼 비워 둘 영역, 레이아웃별 PNG가 나온다.
테마 색·서체를 CSS 변수로 옮기고, 각 장표에 `data-layout="표지"`처럼 레이아웃을 지정한다.
레이아웃 PNG는 `section`의 배경 그림으로 넣어 미리보기에서만 쓴다.

빌드는 `pptkit html build deck.html -o deck.pptx --template corp.pptx`로 한다. 템플릿의 마스터·레이아웃 위에 그리고,
템플릿에 있던 예시 장표는 뺀다. 배경은 레이아웃을 따른다. 4:3 템플릿은 거절하고, 예전 16:9 크기(10×5.63in)는
13.33×7.5in로 맞춘다. 로고·띠와 겹치면 `겹침` 줄이 나온다.
