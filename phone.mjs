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
  await p.goto(base + "/", { waitUntil: "networkidle" });
  week = JSON.parse(await p.locator("#data").textContent()).week;
  await p.tap('[data-pet="cat"]');
  const slugs = await p.$$eval("#q option", (o) => o.map((x) => x.value));
  let inside = 0;
  for (const q of slugs) {
    await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await p.selectOption("#q", q);
    await p.waitForTimeout(1500);
    const r = await p.evaluate((q) => {
      const s = document.querySelector(`.scene[data-q="${q}"]`), names = [...s.querySelectorAll(".fallen b")].map((e) => e.getBoundingClientRect().bottom);
      return { over: document.documentElement.scrollWidth - innerWidth, both: s.querySelector(".big").getBoundingClientRect().top >= 0 && Math.max(0, ...names) <= innerHeight };
    }, q);
    over = Math.max(over, r.over); inside += r.both;
  }
  rows.push(`| ${w}x${h} | ${over} | ${Math.round(tap)} | ${font} | ${slugs.length}개 중 ${inside}개 |`);
  if (over > 0 || tap < 43.5 || font < 12) bad.push(w);
  await p.close();
}
await b.close();
const css = `| 폭 | 바뀌는 것 |
|---|---|
| 359px 이하 | 동물 단추의 그림을 빼고 글자만 가운데. 몸무게 칸은 한 줄에 하나. 위 메뉴는 두 개만 |
| 899px 이하 | 선반 네 칸. 동물을 고르면 제목과 고르는 칸이 줄어 결과가 올라옴 |
| 900px 이상 | 왼쪽에 고르는 칸과 결과 문장, 오른쪽에 선반 여섯 칸과 바닥 |`;
mkdirSync("docs", { recursive: true });
writeFileSync("docs/phone.md", `# 휴대폰 화면을 잰 기록

\`node phone.mjs\`가 실제 브라우저로 재서 이 파일을 씁니다. 측정 주 ${week} 자료, 쪽 ${PAGES.length}개(홈, 타이레놀, 개업 선물 식물)입니다. 실제 기기가 아니라 크기를 맞춘 Chromium에서 쟀습니다.

| 화면 크기 | 옆으로 넘친 폭(px) | 가장 낮은 단추(px) | 가장 작은 글자(px) | 결과 문장과 떨어진 이름이 한 화면에 |
|---|---|---|---|---|
${rows.join("\n")}

단추 높이는 문장 안에 든 글자 링크를 빼고 쟀습니다. 마지막 칸은 홈에서 고양이를 고른 뒤 질문마다 확인했습니다. 화면이 낮은 폰에서는 떨어진 것이 많으면 조금 내려야 보입니다.

## 화면 크기별 규칙

\`static/style.css\`에 있습니다.

${css}
`);
console.log(rows.join("\n"));
if (bad.length) { console.log("실패", bad); process.exit(1); }
