// 폰 크기 여섯 가지에서 화면을 재고 docs/phone.md를 쓴다. 사용: node phone.mjs [주소=http://localhost:8000]
import { createRequire } from "module";
import { mkdirSync, writeFileSync } from "fs";
const { chromium } = createRequire(process.env.PLAYWRIGHT_ROOT || import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:8000", b = await chromium.launch();
const PAGES = ["/", "/item/drug-202106092/", "/q/plants-best-general-2/"];
const rows = [], bad = [];
let week = "";
for (const [w, h] of [[320, 568], [360, 740], [375, 667], [390, 844], [412, 915], [430, 932]]) {
  const p = await b.newPage({ viewport: { width: w, height: h }, isMobile: true, hasTouch: true, locale: "ko-KR" });
  let over = 0, tap = 999, font = 999;
  for (const path of PAGES) {
    await p.goto(base + path, { waitUntil: "networkidle" });
    const r = await p.evaluate(() => {
      const seen = (e) => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.visibility !== "hidden" && r.width > 1 && r.height > 1 && !e.closest("[hidden],svg,.skip"); };
      // 문장 안에 든 글자 링크는 줄 높이를 따르므로 따로 선 것만 잰다
      const taps = [...document.querySelectorAll("a,button,input,select,summary")].filter((e) => seen(e) && getComputedStyle(e).display !== "inline");
      const texts = [...document.querySelectorAll("body *")].filter((e) => seen(e) && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()));
      return { over: document.documentElement.scrollWidth - innerWidth, tap: Math.min(...taps.map((e) => e.getBoundingClientRect().height)), font: Math.min(...texts.map((e) => parseFloat(getComputedStyle(e).fontSize))) };
    });
    over = Math.max(over, r.over); tap = Math.min(tap, r.tap); font = Math.min(font, r.font);
  }
  // 화분 심사: 시작 단추, 다음 손님과 결과 바로 보기, 결과를 보내는 단추가 내리지 않고 보이는지
  await p.goto(base + "/", { waitUntil: "networkidle" });
  const low = (s) => p.evaluate((s) => Math.round(document.querySelector(s).getBoundingClientRect().bottom), s);
  const steps = [await low("#open")];
  await p.tap("#open"); await p.waitForTimeout(150); steps.push(Math.max(await low("#next"), await low("#skip")));
  await p.tap("#skip"); await p.waitForSelector("#party[data-step=done]"); steps.push(await low("#card"));
  const r2 = await p.evaluate(() => ({ over: document.documentElement.scrollWidth - innerWidth, font: Math.min(...[...document.querySelectorAll("#party *")].filter((e) => e.offsetParent && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())).map((e) => parseFloat(getComputedStyle(e).fontSize))) }));
  over = Math.max(over, r2.over); font = Math.min(font, r2.font);
  await p.goto("about:blank");
  await p.goto(base + "/", { waitUntil: "networkidle" });
  week = JSON.parse(await p.locator("#data").textContent()).week;
  await p.tap('[data-pet="cat"]');
  const slugs = await p.$$eval("#q option", (o) => o.map((x) => x.value));
  let inside = 0;
  for (const q of slugs) {
    await p.evaluate(() => document.querySelector("#shelf").scrollIntoView({ behavior: "instant" }));
    await p.selectOption("#q", q);
    await p.waitForTimeout(1500);
    const r = await p.evaluate((q) => {
      const s = document.querySelector(`.scene[data-q="${q}"]`), names = [...s.querySelectorAll(".fallen b")].map((e) => e.getBoundingClientRect().bottom);
      return { over: document.documentElement.scrollWidth - innerWidth, both: s.querySelector(".big").getBoundingClientRect().top >= 0 && Math.max(0, ...names) <= innerHeight };
    }, q);
    over = Math.max(over, r.over); inside += r.both;
  }
  rows.push(`| ${w}x${h} | ${over} | ${Math.round(tap)} | ${font} | ${steps.join(" / ")} | ${slugs.length}개 중 ${inside}개 |`);
  if (over > 0 || tap < 43.5 || font < 13 || Math.max(...steps) > h) bad.push(w);
  await p.close();
}
await b.close();
const css = `| 폭 | 바뀌는 것 |
|---|---|
| 359px 이하 | 제목과 이름표, 문틀을 줄임. 선반의 동물 단추는 글자만. 몸무게 칸은 한 줄에 하나. 위 메뉴는 두 개만 |
| 359px 이하이거나, 폰인데 높이 760px 이하 | 질문 고르기와 주의를 시작 단추 아래로 내림. 심사 중에는 제목을 접음. 결과는 판정, 주의, 보내기 단추, 여섯 칸 순서 |
| 899px 이하 | 화분 심사는 위에서 아래로 제목, 무대, 노란 바닥. 결과에서는 제목을 접음. 자세한 표와 목록은 접어 둠. 선반은 네 칸이고, 동물을 고르면 제목과 고르는 칸이 줄어 결과가 올라옴 |
| 900px 이상 | 화분 심사는 왼쪽에 제목과 노란 바닥, 오른쪽에 600px 무대. 접어 둔 것을 펼침. 선반은 왼쪽에 고르는 칸과 결과 문장, 오른쪽에 여섯 칸과 바닥 |
| 화면 높이 | 무대 높이는 \`clamp(230px, 100svh - 428px, 440px)\`이고 손님과 심사위원의 크기도 여기서 나옴. 낮은 폰에서는 무대가 줄어 시작 단추가 화면 안에 남음. 결과에서는 \`100svh - 602px\`로 더 줄여 보내기 단추까지 보임. 다시 온 사람에게 알림 띠가 있으면 그 높이만큼 더 줄임 |`;
mkdirSync("docs", { recursive: true });
writeFileSync("docs/phone.md", `# 휴대폰 화면을 잰 기록

\`node phone.mjs\`가 실제 브라우저로 재서 이 파일을 씁니다. 측정 주 ${week} 자료, 쪽 ${PAGES.length}개(홈, 타이레놀, 개업 선물 식물)입니다. 실제 기기가 아니라 크기를 맞춘 Chromium에서 쟀습니다.

| 화면 크기 | 옆으로 넘친 폭(px) | 가장 낮은 단추(px) | 가장 작은 글자(px) | 시작 / 다음 손님·결과 바로 보기 / 결과 보내기 단추의 아래 끝(px) | 선반: 결과와 떨어진 이름이 한 화면에 |
|---|---|---|---|---|---|
${rows.join("\n")}

단추 높이는 문장 안에 든 글자 링크를 빼고 쟀습니다. 단추의 아래 끝이 화면 높이보다 작으면 내리지 않아도 보입니다. 하나라도 넘치거나, 단추가 44px보다 낮거나, 글자가 13px보다 작으면 이 명령이 실패합니다. 마지막 칸은 홈의 선반으로 내려가 고양이를 고른 뒤 질문마다 확인했습니다. 화면이 낮은 폰에서는 떨어진 것이 많으면 조금 내려야 보입니다.

## 화면 크기별 규칙

\`static/party.css\`(화분 심사와 방)와 \`static/style.css\`(나머지)에 있습니다.

${css}
`);
console.log(rows.join("\n"));
if (bad.length) { console.log("실패", bad); process.exit(1); }
