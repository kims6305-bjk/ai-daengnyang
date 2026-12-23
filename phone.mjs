// 폰 크기 일곱 가지에서 화면을 재고 docs/phone.md를 쓴다. 사용: node phone.mjs [주소=http://localhost:8000]
import { createRequire } from "module";
import { mkdirSync, writeFileSync } from "fs";
const { chromium } = createRequire(process.env.PLAYWRIGHT_ROOT || import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:8000", b = await chromium.launch();
const PAGES = ["/", "/item/drug-202106092/", "/q/plants-best-general-2/"];
// 390x664는 390x844 폰에서 주소창과 아래 막대가 보일 때쯤의 높이다
const SIZES = [[320, 568], [360, 740], [375, 667], [390, 664], [390, 844], [412, 915], [430, 932]];
const rows = [], hands = [], bad = [];
let week = "";
for (const [w, h] of SIZES) {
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
  // 화분 심사: 세 단계에서 큰 단추의 자리와 높이, 맨 아래 단추와 화면 끝 사이, 시작 전 장면의 높이
  await p.goto(base + "/", { waitUntil: "networkidle" });
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(200);
  const tops = [], tall = [], foot = [], at = (s) => p.evaluate((s) => { const r = document.querySelector(s).getBoundingClientRect(); return { top: r.top, bottom: r.bottom, height: r.height }; }, s);
  const step = async (big, low) => { const a = await at(big); tops.push(Math.round(a.top)); tall.push(Math.round(a.height)); foot.push(Math.round(h - (await at(low)).bottom)); };
  await step("#no", "#pq");
  const scene = ((await at("#stage")).height / h) * 100;
  await p.evaluate(() => { play(); }); await p.waitForTimeout(150); await step("#no", "#skip");
  await p.tap("#skip"); await p.waitForSelector("#party[data-step=done]"); await p.waitForTimeout(300); await step("#card", "#toguess");
  const move = Math.max(...tops) - Math.min(...tops);
  hands.push(`| ${w}x${h} | ${tops.join(" / ")} | ${move} | ${Math.min(...tall)} | ${foot.join(" / ")} | ${scene.toFixed(0)}% |`);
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
  rows.push(`| ${w}x${h} | ${over} | ${Math.round(tap)} | ${font} | ${slugs.length}개 중 ${inside}개 |`);
  if (over > 0 || tap < 43.5 || font < 13 || move > 2 || Math.min(...tall) < 52 || Math.min(...foot) < 12 || (h === 844 && scene < 45)) bad.push(w);
  await p.close();
}
await b.close();
mkdirSync("docs", { recursive: true });
writeFileSync("docs/phone.md", `# 휴대폰 화면을 잰 기록

\`node phone.mjs\`가 실제 브라우저로 재서 이 파일을 씁니다. 측정 주 ${week} 자료, 쪽 ${PAGES.length}개(홈, 타이레놀, 개업 선물 식물)입니다. 크기를 맞춘 Chromium에서 쟀고, 실제 갤럭시에서 확인한 것은 [device.md](device.md)에 따로 있습니다.

## 엄지 자리

| 화면 크기 | 시작의 돌려보내기 / 심사 중 돌려보내기 / 내용증명 보기의 위 끝(px) | 자리 차이(px) | 큰 단추 높이(px) | 맨 아래 단추와 화면 끝 사이(px) | 시작 전 장면이 화면 높이에서 차지하는 몫 |
|---|---|---|---|---|---|
${hands.join("\n")}

자리 차이가 2px를 넘거나, 큰 단추가 52px보다 낮거나, 아래가 12px보다 좁거나, 390x844에서 장면이 45%보다 낮으면 이 명령이 실패합니다. 홈 막대가 있는 폰에서는 아래를 그만큼 더 띄웁니다. 390x664는 390x844 폰에서 주소창이 보일 때쯤의 높이입니다.

## 넘침과 글자

| 화면 크기 | 옆으로 넘친 폭(px) | 가장 낮은 단추(px) | 가장 작은 글자(px) | 선반: 결과와 떨어진 이름이 한 화면에 |
|---|---|---|---|---|
${rows.join("\n")}

단추 높이는 문장 안에 든 글자 링크를 빼고 쟀습니다. 하나라도 넘치거나, 단추가 44px보다 낮거나, 글자가 13px보다 작으면 실패합니다. 마지막 칸은 홈의 선반에서 고양이를 고른 뒤 질문마다 확인했습니다. 낮은 폰에서는 떨어진 것이 많으면 조금 내려야 보입니다.

규칙은 [static/phone.css](../static/phone.css) 한 파일에 있습니다. 맨 위에 어떤 화면에서 무엇이 바뀌는지 적었습니다.
`);
console.log([...hands, ...rows].join("\n"));
if (bad.length) { console.log("실패", bad); process.exit(1); }
