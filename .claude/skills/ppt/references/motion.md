# 모션(애니메이션·화면 전환)

발표·교육·강연 장표를 움직이게 만들 때 읽는다. 배포용 자료(보고서, 제출용 PDF)에는 모션을 쓰지 않는다.
모션은 장식이 아니라 말하는 순서다. 모든 효과는 "지금 이걸 보세요"라는 신호이므로, 말과 맞지 않는 움직임은 빼는 편이 낫다.

## 1. 언제 무엇을

| 하고 싶은 것 | 쓰는 것 | 예 |
|---|---|---|
| 말하는 순서대로 하나씩 보여 주기 | 등장 `fade`(기본) · `rise` | 목록, 단계, 근거 세 가지 |
| 한 묶음을 클릭 한 번에 차례로 | 같은 클릭 + 뒤이어 `data-step="2+"` | 카드 세 장이 0.2초 간격으로 |
| 흐름·방향이 있는 것 | 등장 `wipe`(`data-dir`) · `fly` | 타임라인, 화살표, 곡선이 그려지듯 |
| 반전·공개(펀치라인) | 등장 `zoom` | "결과는… 3위", 큰 숫자 |
| 인용·한 줄 생각 | 등장 `type`(한 글자씩) · `data-by="word"` | “우리가 정말 풀어야 할 문제는 뭘까?” |
| 이미 보인 것을 다시 짚기 | 강조 `pulse` · `grow` | 핵심 숫자, 스티커 |
| 앞에서 말한 것은 물러나게 | 강조 `dim` | 다음 항목을 말할 때 이전 항목을 흐리게 |
| 질문이 사라지고 답이 나오기 | 퇴장 `fade` · `zoom` 뒤 등장 | 기대 → 현실 |
| 한 점이 길을 따라 이동 | 경로 `data-path` | 곡선 위 "지금 여기" 표시가 이동 |
| 장이 바뀌어도 같은 것이 이어지기 | 전환 `morph` + 두 장에 같은 `data-morph` 이름 | 사진이 작아지며 다음 장의 자리로 |
| 장 넘김 | 전환 `fade`(기본) · `push` | 장(PART)이 바뀔 때만 `push` |

장난스러운 효과(`spin`, `teeter`)는 강연의 웃음 포인트 한두 곳에만 쓴다. 보고·제안에서는 쓰지 않는다.

## 2. 지킬 것

- 한 장의 클릭은 7번 이하로 한다. 함께 나올 것은 같은 step으로 묶고, 차례로 나올 것은 `3+`로 잇는다.
- 한 장의 등장 효과는 한두 가지로 맞춘다. 장마다 효과를 바꾸지 않는다.
- 효과 길이는 0.3~0.8초(기본값)가 알맞고, 2초가 넘으면 느리다. 경로 이동만 1.5~2.5초까지 쓴다.
- 제목은 움직이지 않는다. 장이 열리면 제목이 먼저 보여야 듣는 사람이 무엇에 대한 장인지 안다.
- 강조·퇴장·경로는 그 요소가 나온 뒤의 클릭에 둔다.
- 발표 노트의 대본에 클릭 지점을 적는다: `[클릭] 그리고 결과는…`.

## 3. 쓰는 법

```html
<section class="slide" data-transition="fade">                 <!-- fade · push · wipe · cover · split · zoom · morph -->
<p data-pptx="text" data-anim="fade" data-step="1">첫째</p>
<p data-pptx="text" data-anim="fade" data-step="1+" data-delay="200">둘째(첫째 뒤에 0.2초 쉬고)</p>
<div data-pptx="shape" data-anim="fly" data-dir="left" data-step="2">왼쪽에서 날아옴</div>
<p data-pptx="text" data-anim="type" data-step="3">“한 글자씩”</p>
<div data-pptx="shape" data-emph="pulse" data-emph-step="4">이미 보이는 스티커를 한 번 짚기</div>
<div data-pptx="shape" data-anim="zoom" data-step="0"
     data-path="M0 0 C200 -120 600 -120 800 0" data-path-step="5">장이 열리면 나타나고, 5번째 클릭에 곡선을 따라 이동</div>
<div data-pptx="shape" data-exit="fade" data-exit-step="6">사라짐</div>
```

- 클릭(`data-step`): 같은 숫자는 함께 나오고, `2+`는 클릭 2의 앞 효과가 끝난 뒤 이어진다. `0`은 클릭 없이 장이 열릴 때 나온다.
  숫자가 없으면 등장마다 클릭 하나씩, DOM 순서대로다.
- 등장 `data-anim`: appear · fade · wipe · rise · fly · zoom · type.
  `data-dir`은 들어오는 쪽(left · right · up 위 · down 아래)이고, 퇴장에서는 나가는 쪽이다.
  `data-by="word|letter"`는 글을 한 단어씩, 한 글자씩 보인다.
- 강조 `data-emph`: pulse(살짝 빛나며 커졌다 돌아옴) · grow(15% 커진 채로) · spin · teeter(좌우로 흔들림) · dim(흐리게 남음).
  클릭은 `data-emph-step`이다.
- 경로 `data-path`: 요소가 서 있는 자리를 `M0 0`으로 한 px 좌표의 M·L·C 경로다. 클릭은 `data-path-step`, 길이는 `data-path-dur`(기본 2000ms)다.
- 퇴장 `data-exit`: fade · fly · zoom · wipe · disappear. 클릭은 `data-exit-step`이다.
- 길이 `data-dur`, 지연 `data-delay`(ms)는 등장에 적용된다.
- 장 `data-transition`에 `data-dir="left"`(push·wipe·cover 방향)와 `data-advance="4"`(4초 뒤 저절로 다음 장)를 함께 쓸 수 있다.
- 모프: 두 장의 요소에 같은 `data-morph="이름"`을 달고, 뒤 장에 `data-transition="morph"`를 단다.
  PowerPoint 2019·365에서 위치·크기·색이 이어지고, 이전 버전은 서서히 전환된다.

## 4. 확인

```bash
pptkit html motion deck.html          # 장마다 GIF + 클릭별 장면(storyboard.png) + 모션 점검
pptkit html build deck.html           # "애니메이션 클릭 N번"과 모션 점검 줄
```

- GIF로 순서, 리듬, 클릭마다 보이는 것을 확인한다. 가속·감속은 PowerPoint와 조금 다르므로, 마지막 다듬기는 슬라이드 쇼에서 한다.
- `모션 점검` 줄은 고친다: 클릭 과다, 효과 종류 과다, 슬라이드 밖에서 끝나는 경로, 나오기 전의 강조·퇴장, 2초 넘는 효과.
- 모션을 빼 달라고 하면(발표장 노트북 하나를 같이 쓰는 경우, 인쇄·녹화, 차분한 발표) `pptkit html still deck.html`을 쓴다.
  등장·강조·경로·타이머·장 전환과 노트의 `[클릭]` 표시를 지운다(`.bak`을 남긴다). HTML은 그대로 두고 PPT만 멈춘 판을 만들려면 `pptkit html build deck.html --no-motion`.
  클릭마다 바뀌던 장(사라지는 효과로 같은 자리를 바꾸던 장)은 `preview`에서 겹침이 없는지 본다.
- 새 PC에서는 `pptkit html selftest`의 16장(모션)을 슬라이드 쇼로 넘겨 보며 효과 이름과 동작이 맞는지 확인한다.

## 5. 표기: 애니메이션·화면 전환

```html
<section class="slide" data-transition="fade" data-dir="left" data-advance="4">  <!-- fade · push · wipe · cover · split · zoom · morph -->
<p data-pptx="text" data-anim="fade" data-step="1">…</p>          <!-- appear · fade · wipe · rise · fly · zoom · type -->
<p data-pptx="text" data-anim="fade" data-step="1+" data-delay="200">…</p>   <!-- 1+: 클릭 1의 앞 효과 뒤에 -->
<div data-pptx="shape" data-emph="pulse" data-emph-step="2" …>     <!-- pulse · grow · spin · teeter · dim -->
<div data-pptx="shape" data-path="M0 0 L300 0" data-path-step="3" …>  <!-- 서 있는 자리 기준 px 경로 -->
<div data-pptx="shape" data-exit="fade" data-exit-step="4" …>       <!-- fade · fly · zoom · wipe · disappear -->
<div data-pptx="shape" data-morph="photo" …>                        <!-- 다음 장의 같은 이름과 모프로 이어짐 -->
```

요소마다 등장·강조·경로·퇴장을 하나씩 달 수 있고, 각각 자기 클릭(`data-step`·`data-emph-step`·`data-path-step`·`data-exit-step`)에서
움직인다. 같은 숫자는 함께, `2+`는 클릭 2의 앞 효과가 끝난 뒤, `0`은 장이 열릴 때다. 숫자가 없으면 DOM 순서대로 하나씩이다.
`data-dir`(left · right · up · down)은 들어오는 쪽(퇴장은 나가는 쪽), `data-by="word|letter"`는 글을 단어·글자 단위로,
`data-dur`·`data-delay`는 등장의 길이·지연(ms)이다. 도형 안 글(`data-in`)은 그 도형과 한 효과로 묶인다.
효과는 PowerPoint의 프리셋 번호로 기록되어 애니메이션 창에 제 이름으로 보인다(LibreOffice로 다시 읽어 확인).
모프는 두 장의 같은 `data-morph` 이름을 잇는다(PowerPoint 2019·365, 이전 버전은 서서히 전환).
PNG 미리보기에는 움직임이 없으니 `pptkit html motion deck.html`의 GIF와 클릭별 장면으로 확인한다.
언제 무엇을 쓰는지와 지킬 것은 [모션](motion.md). 발표·교육 장표에만 쓰고, 배포용 자료에는 쓰지 않는다.

## 6. 표기: 활동 타이머

```bash
pptkit html timer 10 --top 600 --label "활동 10분 · 둘씩 짝" --done "시간이 끝났습니다" [--start open]
```

슬라이드 쇼에서 첫 클릭(또는 장이 열릴 때)부터 10분 동안 막대가 오른쪽부터 줄어들고, 다 줄면 `--done` 문구가 나타난다.
PowerPoint의 닦아내기 나가기 효과라 편집기에서 시간을 바꿀 수 있다. `data-timer`를 단 요소만 효과 길이를 60분까지 받고,
모션 미리보기(GIF)에서는 3초로 줄여 보여 준다.
