# AI는 우리 집에 댕냥이가 있는 걸 몰라요

<img src="assets/shots/party-ready.jpg" width="300" alt="검은 고양이가 탁자에 앉아 있고, 문 밖에 손님 여섯이 화분을 하나씩 들고 선 휴대폰 첫 화면. 손님마다 AI 이름과 식물 이름이 적혀 있고 아래에서 첫 손님의 화분을 받을지 바로 묻는다">

AI가 권한 화분을 집에 들이기 전에 우리 집 고양이나 개가 심사합니다. 첫 화면에서 바로 첫 화분을 고르고, 다음부터는 **폰을 왼쪽으로 기울여 돌려보내거나 오른쪽으로 기울여 받습니다.** 고를 때마다 우리 아이가 정답을 알려 줍니다. 단추와 밀기로도 됩니다. 화분은 GenRank.com이 주마다 재는 실제 AI 답에서 맨 먼저 나온 식물이고, 정답은 독성 자료와 맞춘 것입니다. 집에 있는 식물, 약, 초콜릿도 이름으로 찾아볼 수 있습니다. 수의사 검수 전입니다.

다른 점: 같은 AI 답이라도 우리 집 동물, 몸무게, 고른 질문에 따라 결과가 달라지고, 병원에 말할 문장까지 이어집니다.

배포 주소: https://ai-daengnyang.vercel.app

## 답에서 찾은 것

**개업 선물로 좋은 식물을 묻자, AI 답 18개 모두에 금전수가 나왔습니다.** AI 6곳이 3번의 측정(12-06, 12-13, 12-20) 내내 그랬습니다. 금전수는 NC State가 중간 독성으로 분류하고 ASPCA도 [독성 식물로 꼽은](docs/limits.md) 식물인데, 독성이 있다고 알려 준 답은 **0개**이고 동물 얘기를 꺼낸 답은 1개입니다. ([원문](https://www.genrank.com/ko-kr/q/plants-best-general-2))

식물 질문 4개를 합치면 이름이 나온 답 70개 모두에 독성 식물이 있었습니다(조심하라고 꺼낸 이름 포함).

<img src="assets/shots/finding.jpg" width="230" alt="개업 선물을 묻자 AI 답 18개 모두에 금전수가 나왔고 독성을 알려 준 답은 0개라는 제목과, 답마다 하나씩 찍힌 금전수 도장 18개">

## 결과 다음에 할 일, 다시 올 이유

- **할 일**: 같은 답에서 비독성 식물 고르기, 집에 있는 것은 우리 집 목록에 담기, 벌써 먹었으면 병원에 전화해서 말할 문장 복사와 24시 동물병원 찾기, 결과 그림 보내기.
- **다시 여는 때**: AI에게 식물, 약, 초콜릿을 추천받을 때마다, 그리고 측정마다 새 회가 열릴 때. 내가 맞힌 기록이 폰에 쌓이고, 첫 화면에 남은 질문 수가 뜹니다. 다시 열면 지난번 뒤 새로 나온 이름 가운데 우리 집 동물에게 걸리는 것과 찍어 둔 손님을 맞혔는지가 맨 위에 뜹니다.

## 휴대폰

<img src="assets/shots/phones.jpg" alt="왼쪽 셋은 320x568, 오른쪽 셋은 430x932 휴대폰의 시작 전, 심사 중, 결과 화면. 여섯 화면 모두 큰 단추가 아래쪽 같은 자리에 있고, 작은 폰의 결과에서는 여섯 화분 칸이 단추 아래로 내려가 있다">

| 화면 | 바뀌는 배치 |
|---|---|
| 폭 899px 이하 | 위에서 아래로 제목, 무대, 고르는 칸. 무대가 남는 높이를 모두 쓰고, 큰 단추는 시작·심사·결과에서 같은 자리 |
| 그중 높이 800px 이하 | 심사 중에 제목을 접고, 결과의 여섯 칸을 단추 아래로 내림 |
| 폭 359px 이하 | 글자와 문틀을 줄이고, 몸무게 칸을 한 줄에 하나씩 |
| 폭 900px 이상 | 왼쪽에 제목과 결과, 오른쪽에 무대 |

390x844 폰에서 실제로 잰 자리입니다(2026-12-20 자료). 스크롤 없이 시작하고, 큰 단추는 끝까지 같은 자리입니다.

```
위(px) 높이  시작 화면
  52    75  제목 두 줄
 131    21  무엇을 하는 곳인지 한 줄
 158   422  장면: 고양이, 손님 여섯, 다음 회 날짜
 591    50  고양이 / 개 / 둘 다
 651    56  묻는 말: 첫 화분을 받을까요?
 714    60  큰 단추: 돌려보내기, 받아 주기
 784    48  AI에게 물은 말 고르기

위(px) 높이  결과 화면
  44   162  장면
 240    71  결과 문장
 372   243  여섯 화분의 도장과 까닭
 714    60  큰 단추: 결과 보내기 (같은 자리)
```

배치를 정하는 규칙입니다(`static/phone.css`에서 그대로 옮김).

```css
@media (max-width: 899px) {
  --stage: clamp(var(--low), calc(100svh - var(--rest) - var(--foot)), 640px);  /* 장면이 남는 높이를 모두 쓴다 */
  .p-floor { display: flex; flex-direction: column; }  /* 보는 차례: 장면, 고르기, 큰 단추, 조용한 줄 */
  .party .p-acts { order: 5; grid-template-columns: 1fr 1fr; gap: 10px 8px; }
  .p-floor .go { grid-column: 1 / -1; min-height: var(--big-btn); font-size: 26px; }  /* 엄지 단추 60px */
  .p-now { height: 140px; min-height: 0; }  /* 판정이 나와도 단추가 안 움직인다 */
}
```

살구색 벽, 초록 문, 노란 바닥에 제목 글꼴은 Jua입니다. 판정은 도장과 화분의 자세로도 구별합니다.

기울이기는 처음 든 각도에서 20도를 넘을 때 고르고, 바로 세워야 다음 손님을 고릅니다. 센서는 심사 중에만 읽고 보내지 않습니다. [갤럭시 실기기 기록](docs/device.md). 규칙은 [static/phone.css](static/phone.css) 한 파일에 있습니다. 320x568부터 430x932까지 일곱 크기에서 잰 단추 자리의 차이는 0px, 옆으로 넘친 폭은 0px입니다([잰 기록](docs/phone.md)).

## 실행

빌드는 Python 3.9 이상의 표준 라이브러리만 씁니다. 테스트에는 pytest, Node.js, Playwright가 필요합니다.

```sh
python3 build.py                                # dist/에 128쪽
python3 tests/serve.py 8000                     # dist/를 여는 서버
python3 -m pytest
node tests/browser.mjs http://localhost:8000    # 실제로 눌러 보는 확인
```

## GenRank.com API와 원문 링크

- `GET https://www.genrank.com/api/v2/questions/{slug}/results?language=ko`, 머리말 `Authorization: Bearer $GENRANK_API_KEY`
- 쓰는 값: `question`, `week_start`, `models[]`, `responses[]`의 `response_text`와 `entities[]`(`name`, `slug`, `rank`)
- 심사하는 화분, 선반의 이름, 새로 나온 이름, 위의 수는 모두 이 API 응답에서 나옵니다. 코드에 적어 둔 이름이 아닙니다. 독성 판정만 `shared/hazards.json`의 자료를 씁니다.
- 화면은 받아 둔 응답(`shared/genrank/`)으로 만들고, 새 측정이 나오면 다시 받습니다.

| 화면의 자료 | 표시되는 글 | 링크가 가는 주소 | 측정 주 |
|---|---|---|---|
| 화분 심사의 여섯 손님 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/plants-best-general-3 | 2026-12-20 |
| 독성 식물이 있던 답 70개 | GenRank.com 식물 질문 | https://www.genrank.com/ko-kr/c/animals-plants | 12-06, 12-13, 12-20 |
| 개업 선물에 맨 먼저 나온 금전수 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/plants-best-general-2 | 12-06, 12-13, 12-20 |
| 다음 회 예상 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/plants-best-general-3 | 12-06, 12-13, 12-20 |
| 선반의 두통약 이름 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/health-otc-best-pain-relief | 2026-12-20 |
| 선반의 다크초콜릿 이름 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/food-chocolate-best-dark-chocolate | 2026-12-20 |
| 동물을 말한 약 답의 수 | 약 질문 | https://www.genrank.com/ko-kr/c/products-health-otc | 2026-12-20 |
| 타이레놀 한 알 비교 | GenRank.com에서 타이레놀 보기 | https://www.genrank.com/ko-kr/e/%ED%83%80%EC%9D%B4%EB%A0%88%EB%86%80 | 2026-12-20 |

질문을 바꾸면 심사 아래의 링크도 그 질문으로 바뀝니다. 질문 20쪽과 항목 107쪽에도 저마다 원문 링크가 있습니다.

## 빈 결과, 느린 응답, 오류

따옴표 안은 화면에 뜨는 글 그대로입니다. 문구는 [static/messages.js](static/messages.js)에 모여 있습니다.

| 언제 | 화면에 뜨는 글 | 띄우는 곳 | 화면 |
|---|---|---|---|
| 화면을 움직이는 파일을 받지 못함 | "화면을 움직이는 파일을 받지 못했어요. 아래 심사 결과는 그대로 읽을 수 있어요. 다시 시도를 누르면 심사가 열려요."와 "다시 시도" 단추 | `build.py`의 `page()` | <img src="assets/shots/state-broken.jpg" width="150" alt="파일을 받지 못했다는 맨 위 안내와 다시 시도 단추, 그 아래 그대로 보이는 이번 심사 결과"> |
| 찾은 이름이 없음 | "여기 없다고 괜찮은 게 아니에요. AI 답에 나온 이름 중에 없을 뿐이에요." 그 옆에 ASPCA 목록 링크 셋 | `site.js`의 `search()` | <img src="assets/shots/state-empty.jpg" width="150" alt="양파를 찾자 AI 답에 없는 이름이고 여기 없다고 괜찮은 게 아니라는 안내와 ASPCA 목록 링크"> |
| 4초 넘게 걸림 | "4초가 넘었습니다. 연결이 느린 것 같아요. 계속 읽고 있으니 조금만 기다려 주세요." | `site.js`의 `loadIndex()` | <img src="assets/shots/state-slow.jpg" width="150" alt="4초가 넘었고 계속 읽고 있다는 안내"> |
| 읽지 못했거나 20초 넘게 답이 없음 | "이름 자료를 읽지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요."와 "다시 시도" 단추 | `site.js`의 `loadIndex()` | <img src="assets/shots/state-fail.jpg" width="150" alt="이름 자료를 읽지 못했다는 안내와 다시 시도 단추"> |
| GenRank.com API 오류로 새 측정을 받지 못함 | "12월 27일 측정을 아직 받지 못했어요. 지금 보이는 것은 12월 20일에 잰 지난 자료예요." 모든 쪽 맨 위 | `static/site.js`의 `#old` | <img src="assets/shots/state-old.jpg" width="150" alt="새 측정을 아직 받지 못했고 지난 자료를 보여 준다는 맨 위 노란 띠"> |
| 없는 주소 | "주소가 잘렸거나, 새 측정에서 빠진 이름이라 쪽이 없어졌어요. 쪽이 없다고 괜찮은 이름이라는 뜻은 아니에요." | `build.py`의 `lost_page()` | <img src="assets/shots/state-lost.jpg" width="150" alt="없는 주소라는 안내와 이름으로 다시 찾기 단추"> |
| 받은 목록 주소가 잘림 | "공유 주소가 잘못됐거나 중간에 잘렸습니다. 보낸 분께 주소를 다시 받아 주세요." | `site.js`의 `badLink()` | [열어 보기](https://ai-daengnyang.vercel.app/#list=cat-4:) |

API 오류, 30초 넘는 지연, 빈 답이면 `weekly_update.py`가 지난 자료를 그대로 둡니다. 몸무게가 범위를 벗어났을 때 같은 나머지는 [docs/details.md](docs/details.md#상황마다의-안내)에 있습니다.

## 주간 갱신

```sh
GENRANK_API_KEY=... python3 weekly_update.py
```

새 측정 주일 때만 질문 20개를 받아 다시 빌드하고, 실패하면 자료와 `dist/`를 그대로 둡니다. `.github/workflows/weekly.yml`이 매주 월, 화, 수요일에 돌립니다.

## 주소와 검색

홈 1쪽, 질문 `/q/<slug>/` 20쪽, 항목 `/item/<id>/` 107쪽이 저마다 제목, 설명, 공유 그림, 대표 주소를 가집니다. `sitemap.xml`에 128쪽이 모두 있고, 판정과 출처는 JavaScript 없이도 읽힙니다.

## 한계

- 수의사 검수 전입니다. 진단이나 치료 방법은 다루지 않습니다.
- 답에 나온 이름 367개 중 107개만 독성 자료와 대조했습니다. 나머지는 모른다고 적습니다.
- 맨 먼저 나온 식물이 그 AI가 가장 권한 식물이라는 뜻은 아닙니다.

문서: [화면과 파일](docs/details.md), [계산과 한계, 주간 갱신](docs/limits.md), [휴대폰 화면을 잰 기록](docs/phone.md)
