# AI는 우리 집에 댕냥이가 있는 걸 몰라요

![ai-daengnyang](docs/images/cover.png)

<img src="assets/shots/party-ready.jpg" width="300" alt="고양이 앞에 손님 여섯이 화분을 들고 섰고, 첫 화분을 받을지 묻는 휴대폰 첫 화면">

AI가 권한 화분을 집에 들이기 전에 우리 집 고양이나 개가 심사합니다. 첫 화면에서 바로 첫 화분을 고르고, 다음부터는 **폰을 왼쪽으로 기울여 돌려보내거나 오른쪽으로 기울여 받습니다.** 고를 때마다 우리 아이가 정답을 알려 줍니다. 단추와 밀기로도 됩니다. 화분은 GenRank.com이 주마다 재는 실제 AI 답에서 맨 먼저 나온 식물이고, 정답은 독성 자료와 맞춘 것입니다. 집에 있는 식물, 약, 초콜릿도 이름으로 찾아볼 수 있습니다. 수의사 검수 전입니다.

엮은 것: GenRank.com의 AI 답 + ASPCA·NC State·Merck 독성 자료 + 몸무게별 용량 계산 + 폰 기울기 + 병원 전화 문장. 순위만 봐서는 모르는 "이 추천을 **우리 집에** 들여도 되나"를 가립니다. 동물, 몸무게, 질문에 따라 답이 달라집니다.

배포 주소: https://ai-daengnyang.vercel.app

## 답에서 찾은 것

**개업 선물로 좋은 식물을 묻자, 9주 동안 AI 답 66개 중 65개에 금전수가 나왔습니다. 독성을 밝힌 답은 1개입니다.** 그 1개는 11월 1일 GPT의 답이고, 그 뒤 7주 동안 나온 답 50개 중에는 0개입니다. 그 GPT도 7번은 금전수를 다시 말하면서 독성은 밝히지 않았습니다. 매주 쌓인 답을 이어 봐야 보입니다(10-25~12-20). 금전수는 NC State가 중간 독성으로 분류하고 ASPCA도 [독성 식물로 꼽은](docs/limits.md) 식물입니다. 수는 `party.py`의 `gift_fact()`가 세고, 11월까지 주마다의 기록은 `shared/gift.json`, 12월 답 원문은 `shared/genrank*`에 있습니다. ([원문](https://www.genrank.com/ko-kr/q/plants-best-general-2))

식물 질문 4개의 답 72개 중 이름이 나온 70개 모두에 독성 식물이 있었습니다(조심하라고 꺼낸 이름 포함).

<img src="assets/shots/finding.jpg" width="230" alt="답 66개 중 65개에 금전수가 나왔고 독성을 밝힌 답은 1개라는 제목과 9주 기록">

## 고양이와 개가 집사에게 보내는 내용증명

<img src="assets/shots/party-card.jpg" width="230" alt="고양이가 집사에게 보낸 내용증명. 사실, 증거, 요구, 기한이 적혀 있다">

심사가 끝나면 이번엔 사람이 판정받습니다. 독성 화분을 받았으면 **고양이나 개가 집사에게 내용증명을 보냅니다.** 받은 화분이 사실, 9주 기록이 증거, 같은 질문 답의 비독성 식물이 요구, 다음 측정일이 기한입니다. 둘 다 키우면 공동 명의입니다. 약과 초콜릿은 편지로 만들지 않습니다.

그 아래에서 **손님에게 보낼 선물 안내장**도 만듭니다. AI에게 선물을 물어볼 손님도 우리 집에 댕냥이가 있는 걸 모르니, 사 오기 전에 "이건 가져오지 말아 주세요"와 "이런 건 환영해요"(비독성만)를 우리 아이 이름으로 보냅니다. 손님이 자기 AI에 붙여 넣을 말도 들어 있습니다. 고양이가 있으면 [백합 안내](docs/limits.md)를 붙입니다.

## 결과 다음에 할 일, 다시 올 이유

- **할 일**: 같은 답에서 비독성 식물 고르기, 우리 집 목록에 담기, 먹었으면 병원에 말할 문장 복사와 24시 동물병원 찾기, 내용증명 보내기, 손님에게 선물 안내장 보내기.
- **다시 여는 때**: AI에게 식물, 약, 초콜릿을 추천받을 때마다, 그리고 측정마다 새 회가 열릴 때. 다음 회 날짜를 캘린더에 넣고, 내가 맞힌 기록이 폰에 쌓입니다. 다시 열면 새로 걸리는 이름이 맨 위에 뜹니다.

## 휴대폰

<img src="assets/shots/phones.jpg" alt="320x568과 430x932의 시작, 심사, 결과 화면">

갤럭시 노트9 실제 화면([확인한 34가지](docs/device.md))

<img src="assets/shots/galaxy.jpg" alt="노트9 화면 네 장">

| 화면 | 바뀌는 배치 |
|---|---|
| 폭 899px 이하 | 위에서 아래로 제목, 무대, 고르는 칸. 무대가 남는 높이를 모두 쓰고, 큰 단추는 시작·심사·결과에서 같은 자리 |
| 그중 높이 800px 이하 | 심사 중에 제목을 접고, 결과의 여섯 칸을 단추 아래로 내림 |
| 폭 900px 이상 | 왼쪽에 제목과 결과, 오른쪽에 무대 |

390x844 폰에서 실제로 잰 자리입니다(2026-12-20 자료).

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
 714    60  큰 단추: 내게 온 내용증명 보기 (같은 자리)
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

살구색 벽, 초록 문, 노란 바닥에 제목 글꼴은 Jua입니다.

기울이기는 처음 든 각도에서 20도를 넘을 때 고르고, 바로 세워야 다음 손님을 고릅니다. 센서는 심사 중에만 읽고 보내지 않습니다. 320x568부터 430x932까지 일곱 크기에서 잰 단추 자리의 차이는 0px, 옆으로 넘친 폭은 0px입니다([잰 기록](docs/phone.md)).

## 실행

빌드는 Python 3.9 이상의 표준 라이브러리만 씁니다. 테스트에는 pytest, Node.js, Playwright가 필요합니다.

```sh
python3 build.py                                # dist/에 131쪽
python3 tests/serve.py 8000                     # dist/를 여는 서버
python3 -m pytest
node tests/browser.mjs http://localhost:8000    # 실제로 눌러 보는 확인
```

## GenRank.com API와 원문 링크

- `GET https://www.genrank.com/api/v2/questions/{slug}/results?language=ko`, 머리말 `Authorization: Bearer $GENRANK_API_KEY`
- 쓰는 값: `question`, `week_start`, `models[]`, `responses[]`의 `response_text`와 `entities[]`(`name`, `slug`, `rank`)
- 심사하는 화분, 선반의 이름, 새로 나온 이름, 위의 수는 모두 이 API 응답에서 나옵니다. 코드에 적어 둔 이름이 아닙니다. 독성 판정만 `shared/hazards.json`의 자료를 씁니다.
- 화면은 받아 둔 API 응답(`shared/genrank/`의 JSON 20개)으로 만들고, 새 측정이 나오면 다시 받습니다. 예: `shared/genrank/plants-best-general-3.json`의 `responses[]` → `party.py`의 `first_pick()` → 첫 화면의 "Claude 아레카야자".

| 화면의 자료 | 표시되는 글 | 링크가 가는 주소 | 측정 주 |
|---|---|---|---|
| 화분 심사의 여섯 손님 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/plants-best-general-3 | 2026-12-20 |
| 심사한 식물 하나하나 | 아레카야자, 몬스테라 등 이름 | https://www.genrank.com/ko-kr/e/%EB%AA%AC%EC%8A%A4%ED%85%8C%EB%9D%BC | 2026-12-20 |
| 답 72개 중 독성 식물이 있던 70개 | GenRank.com 식물 질문 | https://www.genrank.com/ko-kr/c/animals-plants | 12-06, 12-13, 12-20 |
| 개업 선물 답 66개의 금전수 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/plants-best-general-2 | 10-25부터 12-20까지 9주 |
| 선반의 두통약 이름 | GenRank.com 질문 보기 | https://www.genrank.com/ko-kr/q/health-otc-best-pain-relief | 2026-12-20 |
| 동물을 말한 약 답의 수 | 약 질문 | https://www.genrank.com/ko-kr/c/products-health-otc | 2026-12-20 |

질문을 바꾸면 심사 아래의 링크도 그 질문으로 바뀝니다. 질문 20쪽과 항목 107쪽에도 저마다 원문 링크가 있습니다.

## 빈 결과, 느린 응답, 오류

따옴표 안은 화면에 뜨는 글 그대로입니다. 문구와 띄우는 함수는 [static/messages.js](static/messages.js)에 있습니다. `readOrTell()`이 느림, `!r.ok`, 끊김을 화면에 알립니다.

| 언제 | 화면에 뜨는 글 | 띄우는 곳 | 화면 |
|---|---|---|---|
| 화면을 움직이는 파일을 받지 못함 | "화면을 움직이는 파일을 받지 못했어요. 아래 심사 결과는 그대로 읽을 수 있어요. 다시 시도를 누르면 심사가 열려요."와 "다시 시도" 단추 | `build.py`의 `page()` | <img src="assets/shots/state-broken.jpg" width="150" alt="파일을 받지 못했다는 안내와 다시 시도 단추"> |
| 찾은 이름이 없음 | "여기 없다고 괜찮은 게 아니에요. AI 답에 나온 이름 중에 없을 뿐이에요." 그 옆에 ASPCA 목록 링크 셋 | `messages.js`의 `showState("empty")` | <img src="assets/shots/state-empty.jpg" width="150" alt="없는 이름이라는 안내와 ASPCA 목록 링크"> |
| 4초 넘게 걸림 | "4초가 넘었습니다. 연결이 느린 것 같아요. 계속 읽고 있으니 조금만 기다려 주세요." | `messages.js`의 `readOrTell()` | <img src="assets/shots/state-slow.jpg" width="150" alt="4초가 넘었고 계속 읽고 있다는 안내"> |
| 읽지 못했거나 20초 넘게 답이 없음 | "이름 자료를 읽지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요."와 "다시 시도" 단추 | `messages.js`의 `readOrTell()` | <img src="assets/shots/state-fail.jpg" width="150" alt="이름 자료를 읽지 못했다는 안내와 다시 시도 단추"> |
| GenRank.com API 오류로 갱신이 실패함 | 실패한 날부터 "12월 28일에 GenRank.com API에서 새 측정을 확인하지 못했어요." | `messages.js`의 `showOld()` | 같은 띠 |
| 자료가 9일을 넘김 | "12월 27일 측정을 아직 받지 못했어요. 지금 보이는 것은 12월 20일에 잰 지난 자료예요." 모든 쪽 맨 위 | `messages.js`의 `showOld()` | <img src="assets/shots/state-old.jpg" width="150" alt="지난 자료라는 맨 위 노란 띠"> |
| 기울기 센서가 없거나 사용을 거절함 | "지금은 기울이기를 쓸 수 없어요. 단추로 골라 주세요." | `party.js`의 `noTilt()` | <img src="assets/shots/state-tilt.jpg" width="150" alt="기울이기 대신 단추로 고르라는 안내"> |
| 없는 주소 | "주소가 잘렸거나, 새 측정에서 빠진 이름이라 쪽이 없어졌어요. 쪽이 없다고 괜찮은 이름이라는 뜻은 아니에요." | `build.py`의 `lost_page()` | <img src="assets/shots/state-lost.jpg" width="150" alt="없는 주소라는 안내"> |

API 오류, 30초 넘는 지연, 빈 답이면 `weekly_update.py`가 지난 자료를 그대로 둡니다. 나머지는 [docs/details.md](docs/details.md#상황마다의-안내)에 있습니다.

## 주간 갱신

```sh
GENRANK_API_KEY=... python3 weekly_update.py
```

새 측정 주일 때만 질문 20개를 받아 다시 빌드하고, 실패하면 자료와 `dist/`를 그대로 둡니다. `.github/workflows/weekly.yml`이 매주 월, 화, 수요일에 돌립니다.

## 주소와 검색

홈 1쪽, 카테고리 `/c/<이름>/` 3쪽, 질문 `/q/<slug>/` 20쪽, 항목 `/item/<id>/` 107쪽이 저마다 제목, 설명, 공유 그림, 대표 주소를 가집니다. `sitemap.xml`에 131쪽이 모두 있고, 판정과 출처는 JavaScript 없이도 읽힙니다.

## 한눈에 보는 동작

<img src="docs/tour/tour.gif" alt="고양이와 개가 심사하는 화분 — AI가 권한 식물을 독성 자료와 맞춰, 우리 집에 들여도 되는지 알려 준다" width="960">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/tour/map-dark.png">
  <img src="docs/tour/map-light.png" alt="고양이와 개가 심사하는 화분 — AI가 권한 식물을 독성 자료와 맞춰, 우리 집에 들여도 되는지 알려 준다">
</picture>

## 한계

- 수의사 검수 전입니다. 진단이나 치료 방법은 다루지 않습니다.
- 답에 나온 이름 367개 중 107개만 독성 자료와 대조했습니다. 나머지는 모른다고 적습니다.
- 맨 먼저 나온 식물이 그 AI가 가장 권한 식물이라는 뜻은 아닙니다.

문서: [화면과 파일](docs/details.md), [계산과 한계, 주간 갱신](docs/limits.md), [휴대폰 화면을 잰 기록](docs/phone.md)
