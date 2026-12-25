// 실제 화면을 찍어 assets/에 넣는다. 사용: node capture.mjs [주소=http://localhost:8000]
// Playwright가 있는 node_modules 위치는 PLAYWRIGHT_ROOT로 바꾼다.
import { createRequire } from "module";
import { readFileSync } from "fs";
const { chromium } = createRequire(process.env.PLAYWRIGHT_ROOT || import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:8000";
const jpg = (path) => ({ path, type: "jpeg", quality: 82 });
const b = await chromium.launch();

const phone = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "ko-KR" })).newPage();
// 자리에 닿은 것을 보고 찍는다. 못 닿으면 실패한다
const top = async (page, s) => { await jump(page, s); await page.waitForTimeout(300); await page.waitForFunction((s) => { const y = document.querySelector(s).getBoundingClientRect().top; return Math.abs(y - 44) < 3 || scrollY + innerHeight >= document.documentElement.scrollHeight - 2; }, s, { timeout: 5000 }); };
const jump = (page, s) => page.evaluate((s) => { document.documentElement.style.scrollBehavior = "auto"; scrollTo(0, document.querySelector(s).getBoundingClientRect().top + scrollY - 44); }, s);
const ready = async (page, path) => { await page.goto("about:blank"); await page.goto(base + path); await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(300); };
// 화분 심사: 시작 전, 탁 치는 순간, 결과, 결과 카드, 선물이 쌓인 방, 예상이 맞았을 때
await ready(phone, "/");
await phone.screenshot(jpg("assets/shots/party-ready.jpg"));
// 심사를 끝내면 휴대폰에서는 이 칸이 접힌다(phone.css). 그 전에 찍는다
await top(phone, ".g9");
await phone.screenshot(jpg("assets/shots/finding.jpg"));
await ready(phone, "/");
await phone.evaluate(() => { $("#pq").value = `${DATA.party.rounds.slice(-1)[0].week}/houseplants-easiest-care-ko`; ready(); });
await phone.waitForTimeout(500); await phone.tap("#no"); await phone.waitForFunction(() => document.querySelector("#now .nth")?.textContent.startsWith("2")); await phone.waitForTimeout(1500); await phone.tap("#no");
await phone.waitForSelector("#bang.b-out:not(:empty)");
await phone.waitForTimeout(330);
await phone.screenshot(jpg("assets/shots/party-play.jpg"));
await phone.tap("#skip");
await phone.waitForSelector("#party[data-step=done]");
await phone.waitForTimeout(500);
await phone.screenshot(jpg("assets/shots/party-done.jpg"));
await phone.evaluate(() => { vs.forEach((v, i) => (picks[i] = true)); naming(); });
await phone.tap("#card");
await phone.waitForSelector("#sheet[open]");
await phone.waitForTimeout(400);
await phone.screenshot(jpg("assets/shots/party-card.jpg"));
await phone.tap("#shut");
await phone.waitForFunction(() => !document.querySelector("#sheet").open);
await phone.waitForTimeout(400);
await top(phone, "#nest");
await phone.screenshot(jpg("assets/shots/nest.jpg"));
await phone.evaluate(() => localStorage.setItem("daengnyang", JSON.stringify({ list: [], name: "나비", guess: { week: DATA.party.rounds.slice(-2)[0].week, key: "gpt" } })));
await ready(phone, "/");
await phone.screenshot(jpg("assets/shots/guess.jpg"));
await phone.evaluate(() => localStorage.clear());

await ready(phone, "/");
await phone.tap(".pet[data-pet=cat]");
await phone.waitForTimeout(1500);
await top(phone, "#shelf");
await phone.waitForTimeout(700);
await phone.screenshot(jpg("assets/shots/phone-after.jpg"));

await phone.selectOption("#q", "health-otc-best-pain-relief");
await phone.waitForTimeout(1500);
await top(phone, "#shelf");
await phone.waitForTimeout(300);
await phone.screenshot(jpg("assets/shots/phone-pills.jpg"));
await phone.evaluate(() => (document.querySelector("#said details").open = true));
await top(phone, ".calls");
await phone.screenshot(jpg("assets/shots/phone-calls.jpg"));
// 지난 측정 주에 목록을 담아 둔 사람이 다시 왔을 때
await phone.evaluate(() => { const me = JSON.parse(localStorage.getItem("daengnyang")); localStorage.setItem("daengnyang", JSON.stringify({ ...me, week: DATA.prev, list: [{ id: "drug-202106092", week: DATA.prev }] })); });
await phone.goto(base + "/?again");
await phone.waitForSelector("#news:not([hidden])");
await phone.screenshot(jpg("assets/shots/phone-again.jpg"));

// 기울이기를 거절했을 때
{
  const p = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "ko-KR" })).newPage();
  await p.addInitScript(() => { DeviceOrientationEvent.requestPermission = async () => "denied"; });
  await ready(p, "/");
  await p.tap("#no");
  await p.waitForFunction(() => document.querySelector("#now .nth")?.textContent.startsWith("2") && document.querySelector("#now .because").textContent.includes("기울이기를 쓸 수 없"));
  await p.waitForTimeout(700);
  await p.screenshot(jpg("assets/shots/state-tilt.jpg"));
}
// 상태 안내 다섯 가지. 상황을 일부러 만들어 찍는다
const INDEX = "**/data/index.json", shot = (name) => phone.screenshot(jpg(`assets/shots/state-${name}.jpg`));
const find = () => phone.evaluate(() => { document.documentElement.style.scrollBehavior = "auto"; scrollTo(0, document.querySelector("#my").offsetTop - 44); });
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

// 작은 폰과 큰 폰의 시작 전, 심사 중, 결과를 한 장에 나란히 둔다
const six = [];
for (const [width, height] of [[320, 568], [430, 932]]) {
  const p = await (await b.newContext({ viewport: { width, height }, deviceScaleFactor: 1.5, isMobile: true, hasTouch: true, locale: "ko-KR" })).newPage();
  const add = async () => six.push([width, (await p.screenshot({ type: "png" })).toString("base64")]);
  await ready(p, "/"); await add();
  await p.waitForTimeout(400); await p.tap("#no"); await p.waitForSelector("#now .seal"); await p.waitForTimeout(400); await p.tap("#next");
  await p.waitForFunction(() => document.querySelector("#now .nth")?.textContent.startsWith("2"));
  await p.waitForTimeout(1500); await add();
  await p.tap("#skip"); await p.waitForSelector("#party[data-step=done]"); await p.waitForTimeout(600); await add();
}
const wall = await b.newPage({ viewport: { width: 2402, height: 980 } });
await wall.setContent(`<body style="margin:0;padding:24px;box-sizing:border-box;display:flex;align-items:flex-end;gap:16px;background:#dfe5e0">${six.map(([w, d], i) => `<img style="flex:none;width:${w}px;border-radius:18px;${i === 3 ? "margin-left:24px" : ""}" src="data:image/png;base64,${d}">`).join("")}`);
await wall.waitForTimeout(200);
await wall.screenshot(jpg("assets/shots/phones.jpg"));

const desk = await (await b.newContext({ viewport: { width: 1280, height: 900 }, locale: "ko-KR" })).newPage();
await ready(desk, "/");
await desk.evaluate(() => { $("#pq").value = `${DATA.party.rounds.slice(-1)[0].week}/houseplants-easiest-care-ko`; ready(); }); await desk.waitForTimeout(400); await desk.click("#no");
await desk.click("#skip");
await desk.waitForTimeout(500);
await desk.screenshot(jpg("assets/shots/desktop.jpg"));

const og = await (await b.newContext({ viewport: { width: 1200, height: 630 }, locale: "ko-KR" })).newPage();
const paths = [...readFileSync("dist/sitemap.xml", "utf8").matchAll(/<loc>https?:\/\/[^/]+\/(.*?)<\/loc>/g)].map((m) => m[1].match(/(q|item|c)\/[^/]+\/$/)?.[0] || "");
for (const p of paths) {
  const [kind, id] = p.split("/");
  await og.goto("about:blank");
  await og.goto(`${base}/${p}${p ? "#cat-4" : ""}`);
  if (!p) { await og.evaluate(() => { $("#pq").value = `${DATA.party.rounds.slice(-1)[0].week}/houseplants-easiest-care-ko`; ready(); }); await og.waitForTimeout(400); await og.click("#no"); await og.click("#skip"); await og.evaluate(() => { document.querySelector("#round").style.visibility = "hidden"; return document.fonts.ready; }); }
  await og.waitForTimeout(550);
  await og.screenshot(jpg(`assets/og/${p ? `${kind}-${id}` : "home"}.jpg`));
}
console.log(`og ${paths.length}장, 화면 18장`);
await b.close();
