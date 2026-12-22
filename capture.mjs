// 실제 화면을 찍어 assets/에 넣는다. 사용: node capture.mjs [주소=http://localhost:8000]
// Playwright가 있는 node_modules 위치는 PLAYWRIGHT_ROOT로 바꾼다.
import { createRequire } from "module";
import { readFileSync } from "fs";
const { chromium } = createRequire(process.env.PLAYWRIGHT_ROOT || import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:8000";
const jpg = (path) => ({ path, type: "jpeg", quality: 82 });
const b = await chromium.launch();

const phone = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "ko-KR" })).newPage();
await phone.goto(base + "/");
await phone.screenshot(jpg("assets/shots/phone-before.jpg"));
await phone.tap(".pet[data-pet=cat]");
await phone.waitForTimeout(2200);
await phone.screenshot(jpg("assets/shots/phone-after.jpg"));

// 상태 안내 네 가지. 상황을 일부러 만들어 찍는다
const INDEX = "**/data/index.json", shot = (name) => phone.screenshot(jpg(`assets/shots/state-${name}.jpg`));
const find = () => phone.evaluate(() => { document.documentElement.style.scrollBehavior = "auto"; scrollTo(0, document.querySelector("#my").offsetTop); });
await phone.evaluate(() => localStorage.clear());
await phone.route(INDEX, (r) => r.abort());
await phone.goto(base + "/?fail");
await phone.waitForTimeout(400); await find(); await shot("fail");
await phone.unroute(INDEX);
await phone.route(INDEX, () => {});
await phone.goto(base + "/?slow");
await phone.waitForTimeout(4400); await find(); await shot("slow");
await phone.unroute(INDEX);
await phone.goto(base + "/?empty");
await phone.fill("#s", "양파"); await phone.waitForTimeout(300); await find(); await shot("empty");
await phone.goto(base + "/404.html"); await shot("lost");
await phone.addInitScript((t) => { Date.now = () => t; }, Date.now() + 30 * 864e5);
await phone.goto(base + "/?old"); await phone.waitForTimeout(300); await shot("old");

const desk = await (await b.newContext({ viewport: { width: 1280, height: 900 }, locale: "ko-KR" })).newPage();
await desk.goto(base + "/#cat-4");
await desk.waitForTimeout(400);
await desk.screenshot(jpg("assets/shots/desktop-after.jpg"));

const og = await (await b.newContext({ viewport: { width: 1200, height: 630 }, locale: "ko-KR" })).newPage();
const paths = [...readFileSync("dist/sitemap.xml", "utf8").matchAll(/<loc>https?:\/\/[^/]+\/(.*?)<\/loc>/g)].map((m) => m[1].match(/(q|item)\/[^/]+\/$/)?.[0] || "");
for (const p of paths) {
  const [kind, id] = p.split("/");
  await og.goto("about:blank");
  await og.goto(`${base}/${p}#cat-4`);
  await og.waitForTimeout(550);
  await og.screenshot(jpg(`assets/og/${p ? `${kind}-${id}` : "home"}.jpg`));
}
console.log(`og ${paths.length}장, 화면 8장`);
await b.close();
