// 브라우저에서 실제로 눌러 보는 확인. 서버를 띄운 뒤: node tests/browser.mjs [주소]
import { createRequire } from "module";
import { readFileSync } from "fs";
const { chromium } = createRequire(process.env.PLAYWRIGHT_ROOT || import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:8000";
const b = await chromium.launch();
let bad = 0, n = 0;
const ok = (name, pass, extra = "") => { n++; if (!pass) bad++; console.log(pass ? "통과" : "실패", name, extra); };
const open = async (path = "/", opt = {}, before) => {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: "ko-KR", ...opt });
  const p = await ctx.newPage();
  p.on("requestfailed", (r) => { if (/RESET|REFUSED|NOT_CONNECTED/.test(r.failure().errorText)) console.log("끊김", r.url(), r.failure().errorText); });
  p.on("pageerror", (e) => ok("JS 오류 없음", false, e.message));
  if (before) await before(p, ctx);
  await p.goto(base + path);
  return p;
};
const text = (p, s) => p.locator(s).innerText();
const shown = (p, s) => p.locator(s).isVisible();
const INDEX = "**/data/index.json";
/** 첫 손님부터 고르게 심사를 시작한다. 주소에 질문이 없으면 답이 고정된 '키우기 쉬운 식물'로 한다 */
const start = (p, keep) => p.evaluate((keep) => { if (!keep && !location.hash) $("#pq").value = "2026-12-20/houseplants-easiest-care-ko"; play(); }, keep);
/** 단추가 바뀐 직후 0.35초는 누름을 버리므로 조금 기다렸다 고른다 */
const pick = async (p, s = "#no") => { await p.waitForSelector(s); await p.waitForTimeout(400); await p.tap(s); };
/** 끝까지 모두 돌려보낸다. 화면 밖에서도 고를 수 있게 단추를 바로 누른다 */
const sendAll = async (p) => { for (let i = 0; i < 200 && (await p.getAttribute("#party", "data-step")) === "play"; i++) { await p.evaluate(() => { if (document.querySelector("#party").hasAttribute("data-ask")) document.querySelector("#no").click(); }); await p.waitForTimeout(100); } };
const MY = "#mylist li:not([aria-hidden])";
const unfold = (p) => p.evaluate(() => document.querySelectorAll("main details").forEach((d) => (d.open = true))); // 6차: 좁은 화면에서는 자세한 것을 접어 둔다

let p = await open();
await p.tap(".pet[data-pet=cat]");
await p.waitForTimeout(1500);
ok("고양이: 다섯 가지가 바닥으로", (await p.locator(".scene:not([data-later]) .fallen .thing").count()) === 5);
ok("고양이가 선반에", await shown(p, ".scene:not([data-later]) .figure"));
await p.tap(".pet[data-pet=cat]");
ok("다시 누르면 선반으로", (await p.locator(".scene:not([data-later]) .shelf .thing").count()) === 12);
await p.selectOption("#q", "health-otc-best-pain-relief");
await p.tap(".pet[data-pet=dog]");
const small = await p.locator(".scene:not([data-later]) .fallen .thing").count();
await p.fill("#kg-dog", "30");
const big = await p.locator(".scene:not([data-later]) .fallen .thing").count();
ok("개 5kg와 30kg 결과가 다름", small > big, `${small} -> ${big}`);

await p.fill("#s", "없는이름임");
ok("검색 결과 없음 안내", await shown(p, "#load [data-s=empty]"));
await p.fill("#s", "타이 레놀");
ok("이름 검색", (await p.locator("#found li").count()) > 0);
await p.tap("#found li:first-child .save");
await p.reload();
await p.waitForTimeout(300);
ok("담은 것이 새로 고침 뒤에도 남음", (await p.locator(MY).count()) === 1);
ok("한 주치라 새 소식 없음", !(await shown(p, "#news")));

p = await open("/", {}, (p) => p.route(INDEX, (r) => r.abort()));
await p.waitForTimeout(300);
ok("읽기 실패 안내", await shown(p, "#load [data-s=fail]"));
await p.unroute(INDEX);
await p.tap("#retry");
await p.waitForTimeout(400);
await p.fill("#s", "게보린");
ok("다시 시도 뒤 검색", (await p.locator("#found li").count()) > 0);

p = await open("/", {}, (p) => p.route(INDEX, async (r) => { await new Promise((s) => setTimeout(s, 5500)); await r.continue(); }));
await p.waitForTimeout(4400);
ok("4초 지연 안내", await shown(p, "#load [data-s=slow]"));
await p.waitForTimeout(2000);
ok("늦게라도 읽으면 안내가 사라짐", !(await shown(p, "#load [data-s=slow]")));

p = await open("/", {}, (p) => p.route(INDEX, () => {})); // 끝내 답이 오지 않는다
await p.waitForTimeout(20600);
ok("20초 뒤에는 실패로 알리고 다시 시도를 권함", (await shown(p, "#load [data-s=fail]")) && (await shown(p, "#retry")));
const WEEK = JSON.parse(await p.locator("#data").textContent()).week;
for (const [days, want] of [[8, false], [10, true]]) for (const path of ["/", "/item/drug-202106092/"]) {
  p = await open(path, {}, (p) => p.addInitScript((t) => { Date.now = () => t; }, new Date(WEEK + "T00:00:00").getTime() + days * 864e5));
  ok(`측정 ${days}일 뒤 지난 자료 안내 ${want ? "보임" : "없음"} ${path}`, (await shown(p, "#old")) === want && (!want || /^\d+월 \d+일 측정을 아직 받지 못했어요\. 지금 보이는 것은 \d+월 \d+일에/.test(await text(p, "#old"))) && (path !== "/" || (await p.locator("#week h2").innerText()).startsWith("이번 주") !== want)); // 6차: 지난 자료면 제목의 '이번 주'가 날짜로 바뀐다
}
p = await open("/");
await unfold(p);
ok("신고와 답의 막대 길이가 숫자와 같은 눈금", await p.$$eval(".calls tbody td", (tds) => tds.every((td) => {
  const bar = td.querySelector(".bar2").getBoundingClientRect(), room = td.clientWidth - parseFloat(getComputedStyle(td).paddingRight);
  return Math.abs(bar.width - Math.max(2, (parseFloat(td.querySelector("b").textContent) / 40) * room)) < 1.5 && Math.round(bar.height) === 14;
})));
p = await open("/404.html");
ok("없는 주소 화면", (await p.locator("h1").innerText()).includes("아무것도 없어요") && (await p.locator(".lost svg").boundingBox()).width > 100);
ok("없는 주소 화면이 옆으로 넘치지 않음", await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
await p.tap(".lost .btn");
await p.waitForURL("**/#my");
ok("없는 주소에서 이름 찾기로", await shown(p, "#s"));

p = await open("/", {}, (p) => p.addInitScript(() => { Storage.prototype.setItem = () => { throw new Error("막힘"); }; }));
ok("저장 차단 안내", await shown(p, "#s-blocked"));

for (const h of ["#list=", "#list=cat-4:", "#list=cat-999:a", "#list=cat-4:nope", "#list=cat-4:%E0%A4", "#cat-", "#dog-4/none", "#cat-4+dog-500", "#cat-4+cat-5"]) {
  p = await open("/" + h);
  await p.waitForTimeout(300);
  ok("잘못된 공유 주소 " + h, await shown(p, "#s-badlink"));
}
p = await open("/#list=dog-8:drug-202106092,plant-hoya-carnosa");
await p.waitForTimeout(300);
ok("받은 목록 보임", (await p.locator("#s-shared").innerText()).includes("타이레놀"));
await p.tap("#take");
ok("받은 목록 담기", (await p.locator(MY).count()) === 2 && (await p.inputValue("#kg-dog")) === "8");
await p.evaluate(() => { navigator.share = undefined; navigator.clipboard.writeText = (t) => { window.sent = t; return Promise.resolve(); }; });
await p.tap("[data-send=list]");
ok("보내는 주소", (await p.evaluate(() => window.sent || "")).endsWith("#list=dog-8:drug-202106092,plant-hoya-carnosa"));

// 새 측정 주가 왔을 때: 지난주에 담은 사람이 다시 연다
p = await open("/", {}, async (p) => {
  await p.addInitScript(() => localStorage.setItem("daengnyang", JSON.stringify({ pet: "cat", kg: { cat: 4, dog: 5 }, week: "2026-12-20", list: [{ id: "plant-hoya-carnosa", week: "2026-12-20" }] })));
  await p.route(INDEX, async (r) => {
    const res = await r.fetch(), d = await res.json();
    d.week = "2026-12-27";
    d.items.forEach((i) => (i.weeks = i.id === "plant-monstera-deliciosa" ? ["2026-12-27"] : ["2026-12-20", "2026-12-27"]));
    await r.fulfill({ json: d });
  });
});
await p.waitForTimeout(400);
const news = (await shown(p, "#news")) ? await p.locator("#news").textContent() : "";
ok("새 주: 새로 오른 것만 맨 위에", news.includes("몬스테라") && !news.includes("산세베리아"));
// 새 이름이 많아도 집들이가 멀리 밀려나지 않는다
p = await open("/", {}, (p) => p.addInitScript(() => localStorage.setItem("daengnyang", JSON.stringify({ pet: "cat", week: "2026-12-13", list: [{ id: "plant-hoya-carnosa", week: "2026-12-13" }] }))));
await p.waitForSelector("#news:not([hidden])");
// 7차: 넷도 펼치지 않고 수만 보인다. 다시 온 사람의 띠까지 넣어 홈 길이를 지키려고 줄였다
ok("7차 다시 왔을 때 새 이름은 수만 보이고 펼치면 모두 나옴", (await text(p, "#news")).includes("걸리는 것 33개") && (await p.locator("#news li:visible").count()) === 0 && (await p.locator("#news li").count()) === 33 && (await p.locator("#party").boundingBox()).y < 600);
await p.tap("#news summary");
ok("7차 펼치면 이름과 출처, 측정 주", (await p.locator("#news li:visible").count()) === 33 && /출처: GenRank.com.*측정 주 2026-12-20/.test((await text(p, "#news")).replace(/\s+/g, " ")));

p = await open("/", { javaScriptEnabled: false });
const plain = await p.locator("main").innerText();
ok("JS 없이 홈에서 짧은 판정이 읽힘", plain.includes("ASPCA 개·고양이 목록 모두에 독성으로 올라 있거나") && plain.includes("독성으로 올라 있음") && plain.includes("약 3.1배") && plain.includes("288개"));
await p.goto(base + "/q/houseplants-easiest-care-ko/");
ok("JS 없이 판정이 읽힘", (await p.locator("main").innerText()).includes("ASPCA 개·고양이 목록 모두에 독성으로 올라 있습니다."));

for (const path of ["/", "/#cat-4", "/#dog-5/food-chocolate-best-dark-chocolate", "/q/chocolates-gifting-ko/#dog-5", "/item/drug-202106954/#cat-4", "/item/choco-77/#dog-5", "/item/plant-ficus-lyrata/", "/#cat-4+dog-5/health-otc-best-cold-medicine-2", "/item/drug-202106092/#cat-4+dog-5"]) {
  for (const width of [320, 390, 768, 1280]) {
    p = await open(path, { viewport: { width, height: 844 }, isMobile: width < 700 });
    await p.waitForTimeout(200);
    const r = await p.evaluate(() => ({
      over: document.documentElement.scrollWidth - innerWidth,
      tiny: [...document.querySelectorAll("a, button, input, select, summary")].filter((e) => e.offsetParent && !e.closest("p:not(.src, .acts, .crumb, .meta, .wk, .instead, .names, .nokg, .proof), blockquote, .skip") && (e.getBoundingClientRect().height < 43.9 || e.getBoundingClientRect().width < 44)).map((e) => e.outerHTML.slice(0, 60)),
    }));
    ok(`${path} ${width}px 넘침 0, 글 속 링크 말고는 모두 44px`, r.over <= 0 && !r.tiny.length, JSON.stringify(r));
  }
}
p = await open("/", { reducedMotion: "reduce" });
await p.focus(".pet[data-pet=cat]");
await p.keyboard.press("Enter");
ok("키보드로 고르기, 움직임 줄이기에서 애니메이션 0", (await p.evaluate(() => document.getAnimations().length)) === 0 && (await p.locator(".scene:not([data-later]) .fallen .thing").count()) === 5);

// ---------- 첫 화면과 길이 ----------
const S = ".scene:not([data-later]) ";
const PLANTS = ["houseplants-easiest-care-ko", "plants-best-general-2", "plants-best-general-3", "plants-indoor-air-quality-ko"];
const COLD = "health-otc-best-cold-medicine-2", PAIN = "health-otc-best-pain-relief", CHOCO = "food-chocolate-best-dark-chocolate";
const bottom = (p, s) => p.evaluate((s) => Math.max(...[...document.querySelectorAll(s)].map((e) => e.getBoundingClientRect().bottom)), s);
p = await open("/");
ok("고르기 전 문장과 근거가 있음", /이번 주 6개 중 \d개, 지난주 6개 중 \d개/.test(await text(p, S + ".big")) && /3번 측정\(12월 6·13·20일\)에서.*288개 중 동물을 말한 답은/.test((await text(p, ".claim")).replace(/\s+/g, " "))); // 6차: 첫 화면은 집들이가 되고 선반은 아래로 내려갔다
ok("고르기 전에도 '벌써 먹었어요'가 위쪽에", (await shown(p, ".now")) && (await bottom(p, ".now")) < 60);
await p.tap(".now");
await p.waitForTimeout(900);
ok("'벌써 먹었어요'를 누르면 할 일로", await p.evaluate(() => Math.abs(document.querySelector("#ate").getBoundingClientRect().top) < 60));
ok("선반에 'AI가 답한 이름' 표시", await shown(p, S + ".sign"));
p = await open("/#cat-4");
await p.waitForTimeout(300);
ok("고른 뒤 문장, 까닭, 대신, 떨어진 것이 첫 화면에", (await text(p, S + ".big")).includes("그래서 12가지 중 5가지가 떨어졌어요") && (await text(p, S + ".mean")).includes("독성으로 올라 있는 식물이에요")
  && (await p.locator(S + ".instead a").count()) === 2 && (await bottom(p, S + ".fallen .thing")) <= 844, String(await bottom(p, S + ".fallen .thing")));
ok("기울어진 것도 따로 셈", (await text(p, S + ".say .why")).includes("4가지는 기울었어요") && (await p.locator(S + ".thing[data-place=tilt]").count()) === 4);
let longest = 0;
const slugs = await p.$$eval("#q option", (o) => o.map((x) => x.value));
for (const who of ["cat-4", "dog-5", "dog-30", "cat-4+dog-5"]) for (const q of slugs) { // 5차: 가장 긴 5kg 개도 잰다
  p = await open(`/#${who}/${q}`);
  await p.waitForTimeout(150);
  longest = Math.max(longest, await p.evaluate(() => document.documentElement.scrollHeight));
}
ok("홈 길이 7,100px 이하(390px, 고른 뒤 모든 질문)", slugs.length === 7 && longest <= 7100, String(longest));
// 7차: 다시 온 사람(새 이름 띠, 예상 결과, 담은 목록, 이름)이 심사를 마친 가장 긴 상태도 잰다
longest = 0;
for (const pet of ["cat", "dog", "both"]) for (const q of PLANTS) {
  p = await open("/", {}, (p) => p.addInitScript((pet) => localStorage.setItem("daengnyang", JSON.stringify({ pet, name: "나비", week: "2026-12-13", list: [{ id: "drug-202106092", week: "2026-12-13" }], guess: { week: "2026-12-13", key: "gpt" } })), pet));
  await p.waitForSelector("#news:not([hidden])");
  await p.selectOption("#pq", `2026-12-20/${q}`);
  await start(p, true);
  await p.tap("#skip");
  await p.waitForSelector("#party[data-step=done]");
  await p.evaluate((q) => { document.querySelector("#q").value = q; ask(q); }, q);
  await p.waitForTimeout(150);
  if (!(await shown(p, "#told"))) longest = 99999;
  longest = Math.max(longest, await p.evaluate(() => document.documentElement.scrollHeight));
}
ok("7차 다시 온 사람의 띠와 편지까지 넣어도 홈 길이 7,400px 이하", longest <= 7400, String(longest));

// ---------- A. 다칠 수 있는 말 ----------
p = await open(`/#dog-30/${CHOCO}`);
await p.waitForTimeout(200);
ok("A1 걸리는 것이 없어도 괜찮다고 하지 않음", (await text(p, S + ".big")).includes("괜찮다는 뜻이 아니에요") && /확인 안 된 이름 \d+개/.test(await text(p, S + ".say .why")) && !/(?<!\d)0(가지|개)/.test(await text(p, S + ".say")));
p = await open(`/#cat-4/${CHOCO}`);
await p.waitForTimeout(200);
ok("A2 고양이와 초콜릿: 제목 자리에 안내, 누운 고양이 없음, 치워 두기", (await text(p, S + ".big")).includes("죽을 수도 있습니다") && (await p.locator(S + ".figure").count()) === 0
  && (await p.locator(S + ".thing[data-place=away]").count()) === 12 && (await p.locator(S + ".fallen .thing").count()) === 0);
p = await open("/item/drug-202106092/#cat-7");
await p.waitForTimeout(200);
const sizes = await p.$$eval(".limits[data-for=cat] b", (e) => e.map((x) => [x.textContent, getComputedStyle(x).fontSize, x.getBoundingClientRect().bottom < 844]));
ok("A3 40과 10mg/kg이 첫 화면에 같은 크기로", sizes.length === 2 && sizes[0][0] === "40mg/kg" && sizes[1][0] === "10mg/kg" && sizes[0][1] === sizes[1][1] && sizes.every((x) => x[2]), JSON.stringify(sizes));
ok("A3 고양이만 고르면 개 기준은 숨김", !(await shown(p, ".limits[data-for=dog]")));
p = await open("/item/drug-202106092/#dog-5");
await p.waitForTimeout(200);
ok("A4 정확히 같으면 '기준에 닿음'", (await text(p, ".nums strong")).includes("닿음") && (await text(p, ".verdict")).includes("넘음이 아니라 닿음"));

p = await open("/item/drug-202106092/");
// 7차: 급할 때 고르지 않고도 바로 복사한다. 모르는 동물과 몸무게, 양은 지어내지 않는다
ok("A6 고르기 전 문장: 바로 복사할 수 있고 동물, 몸무게, 계산이 없음", (await text(p, "#script")).startsWith("반려동물이 타이레놀을 먹었어요. 몸무게는 확인하지 못했어요. 먹은 양은 몰라요.") && (await shown(p, "#copy")) && (await shown(p, "#when")) && !/고양이|개가|\dkg|1kg에|모두|기준/.test(await text(p, "#script")) && !/고양이|개가|위험/.test(await text(p, "#dose")) && !(await shown(p, "[data-sure=kg]")), await text(p, "#script"));
await p.fill("#kg-cat", "7").catch(() => {});
await p.tap(".pet[data-pet=cat]");
await p.fill("#kg-cat", "40");
ok("A7 범위 밖이면 알리고 계산을 멈춤", (await text(p, "#badkg")).includes("0.5~15kg") && (await p.inputValue("#kg-cat")) === "40" && !/배|%/.test(await text(p, ".nums"))
  && !(await text(p, "[data-verdict]")).includes("mg/kg") && (await shown(p, "#copy")) && !/40kg|1kg에/.test(await text(p, "#script")), await text(p, "#script"));
await p.fill("#kg-cat", "");
ok("A7 비워도 멈춤", await shown(p, "#badkg"));
await p.fill("#kg-cat", "7");
ok("A7 고치면 화면 값으로 계산", !(await shown(p, "#badkg")) && (await text(p, ".verdict")).startsWith("7kg 고양이"));
await p.fill("#kg-cat", "15");
await p.tap("[data-kg=cat] [data-step='1']");
ok("A7 끝에서 더 누르면 값 그대로, 안내", (await p.inputValue("#kg-cat")) === "15" && (await text(p, "#toast")).includes("0.5~15kg"));

// ---------- 먹은 양과 병원에 말할 문장 ----------
await p.fill("#kg-cat", "4");
await p.tap("[data-amount] [data-step='1']");
await p.fill("#when", "21:30");
let line = await text(p, "#script");
ok("B3 약: 동물, 몸무게, 제품, 양, 시각, 성분량", ["4kg 고양이", "타이레놀정500밀리그람", "2정", "오후 9시 30분", "1000mg", "250mg"].every((w) => line.includes(w)) && /약 6.3배[^]*약 25배/.test(await text(p, ".nums")), line);
await p.evaluate(() => { navigator.clipboard.writeText = (t) => { window.sent = t; return Promise.resolve(); }; });
await p.tap("#copy");
ok("B3 그 문장이 복사됨", (await p.evaluate(() => window.sent)) === line);
await p.fill("#much", "0");
ok("B3 먹은 양 0은 알리고 계산을 멈춤, 문장은 양을 모른다고", (await shown(p, "#badmuch")) && !/배|%/.test(await text(p, ".nums")) && (await shown(p, "#copy")) && (await text(p, "#script")).includes("먹은 양은 몰라요"));
p = await open("/#cat-4");
await p.waitForTimeout(300);
await p.fill("#what", "먹다 남은 초콜릿");
await p.fill("#cacao", "85");
await p.fill("#much", "20");
line = await text(p, "#talk");
ok("A6 고양이 초콜릿에 개 판정이 없음", line.includes("20g") && line.includes("카카오 85%") && !/개는|개에게|가벼운 증상|심장 증상 기준/.test(line), line);
await p.tap(".pet[data-pet=dog]");
ok("1 개로 바꾸면 확인 안 한 5kg은 문장에 없음", (await text(p, "#script")).startsWith("개가") && (await text(p, "#script")).includes("몸무게는 확인하지 못했어요"), await text(p, "#script"));
await p.tap("[data-sure=kg]");
ok("B3 몸무게가 맞다고 하면 g으로 바로 계산", /나타나는 양\(\d+mg\/kg\)/.test(await text(p, "#dose")) && (await text(p, "#script")).startsWith("5kg 개가"), await text(p, "#dose"));

// ---------- 같이 키워요 ----------
p = await open(`/#cat-4+dog-30/${PAIN}`);
await p.waitForTimeout(300);
ok("B2 둘 다: 몸무게 칸 둘, 이름표에 누구 때문인지", (await p.inputValue("#kg-cat")) === "4" && (await p.inputValue("#kg-dog")) === "30" && (await text(p, S + ".fallen")).includes("고양이 때문에"));
ok("B2 둘 다: 누가 먹었는지 고르기 전에는 어느 동물인지, 몇 kg인지 적지 않음", (await shown(p, "#who")) && (await shown(p, "#copy")) && (await text(p, "#script")).startsWith("반려동물이") && !/kg|고양이|개가/.test(await text(p, "#script")));
await p.tap("[data-who=dog]");
ok("B2 고르면 그 동물로", (await text(p, "#script")).startsWith("개가") || (await text(p, "#script")).startsWith("30kg 개가"), await text(p, "#script"));
ok("B1 선반과 아래 목록이 같은 수를 셈", (await p.locator(S + ".thing").count()) === (await p.locator(".groups:not([data-later]) [data-g] li").count()));

// ---------- 검색 ----------
p = await open("/");
await p.waitForTimeout(400);
for (const [word, want] of [["tylenol", "타이레놀"], ["TYLENOL", "타이레놀"], ["산세비에리아", "산세베리아"], ["다크쵸콜릿", "초콜릿"], ["lindt", "린트"], ["벵갈고무나무", "뱅갈고무나무"], ["monstera", "몬스테라"]]) {
  await p.fill("#s", word);
  ok(`B9 '${word}'로 찾기`, (await text(p, "#found")).includes(want));
}
await p.fill("#s", "없는이름임");
ok("B9 없다고 괜찮은 것은 아님", (await text(p, "#load")).includes("여기 없다고 괜찮은 게 아니에요"));

// ---------- 2차: 화면을 보고 고친 것 ----------
const inside = (p, s) => p.$$eval(s, (els) => els.length > 0 && els.every((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.bottom <= 844; }));
for (const who of ["cat-4", "dog-30", "cat-4+dog-5"]) {
  p = await open(`/#${who}`);
  await p.waitForTimeout(300);
  ok(`떨어진 화분 5개의 이름표가 첫 화면에 (${who})`, (await p.locator(S + ".fallen .thing").count()) === 5 && (await inside(p, S + ".fallen .thing b")) && (await inside(p, S + ".fallen .thing i")));
  if (who.includes("dog")) ok(`개가 첫 화면 장면에 (${who})`, await inside(p, S + ".fallen .peek .art"));
  ok(`식물 질문은 몸무게 칸을 접고 이유를 적음 (${who})`, !(await shown(p, "#kg-dog")) && !(await shown(p, "#kg-cat")) && (await text(p, "#nokg")).includes("몸무게가 달라도 판정이 같아요"));
  ok(`이음매가 이름표를 지나지 않음 (${who})`, await p.evaluate((S) => {
    const floor = document.querySelector(S + ".fallen"), box = floor.getBoundingClientRect(), n = +getComputedStyle(floor).getPropertyValue("--cols");
    const lines = [...Array(n + 1)].map((_, i) => box.left + (box.width / n) * i);
    return [...floor.querySelectorAll("b, i")].every((e) => { const g = document.createRange(); g.selectNodeContents(e); return [...g.getClientRects()].every((r) => !lines.some((x) => x > r.left + 1 && x < r.right - 1)); });
  }, S));
}
await p.tap("#nokg button");
ok("접힌 몸무게 칸을 펼칠 수 있음", (await shown(p, "#kg-dog")) && (await shown(p, "#kg-cat")));
p = await open(`/#cat-4+dog-30/${PAIN}`);
await p.waitForTimeout(300);
ok("둘 다, 약: 개가 첫 화면 장면에", await inside(p, S + ".fallen .pal .art"));

const ids = (await p.$$eval("#names a", (a) => a.map((x) => x.getAttribute("href")))).filter((h) => /drug-|choco-|xylitol|name-/.test(h));
let late = [];
for (const who of ["", "#cat-4", "#dog-5", "#cat-4+dog-5"]) for (const h of ids) {
  p = await open(`/${h}${who}`);
  if (!(await inside(p, ".urgent .call")) || !(await inside(p, ".urgent .btn"))) late.push(h + who);
  await p.context().close();
}
// 49 -> 69: 4차에 약과 초콜릿 이름 20개를 더 대조했다
ok("약·초콜릿 항목: 병원 단추 둘이 첫 화면 안에", ids.length === 69 && !late.length, late.join(" "));
p = await open("/item/drug-202106092/#cat-4");
await p.waitForTimeout(300);
ok("두 양을 같은 크기로, 무슨 양인지와 함께", /중독이 흔한 양 40mg\/kg의\s*약 3.1배[^]*증상이 보고된 양 10mg\/kg의\s*약 12.5배/.test(await text(p, ".nums")) && (await p.$$eval(".nums strong", (e) => new Set(e.map((x) => getComputedStyle(x).fontSize)).size)) === 1);
await p.tap(".urgent .btn");
await p.waitForTimeout(900);
ok("'병원에 말할 문장'을 누르면 문장으로", await inside(p, "#script"));

p = await open("/");
await p.waitForTimeout(300);
ok("7차 빈 목록은 한 줄만, 보내기 단추도 없음", (await shown(p, "#mynone")) && !(await shown(p, "#mylist")) && !(await shown(p, "#sendlist")));
await unfold(p);
ok("새 이름은 고르기 전 3개까지", (await p.locator("[data-fresh] li:visible").count()) === 3);
for (const who of ["cat", "dog"]) {
  await p.tap(`.pet[data-pet=${who}]`);
  const hit = +(await text(p, "#week [data-weekhit]")), rest = +((await text(p, "[data-freshrest]")).match(/\d+/) || [0])[0];
  ok(`새 이름 수가 고른 동물에 맞음 (${who})`, hit > 0 && hit === (await p.locator("[data-fresh] li:visible").count()) + rest, `${hit}`);
}
await p.fill("#s", "호야");
await p.tap("#found .save");
ok("담으면 보내기를 누를 수 있음", (await p.locator(MY).count()) === 1 && (await shown(p, "#sendlist")) && !(await shown(p, "#mynone")));
for (const who of ["#cat-4", "#dog-30", "#cat-4+dog-5"]) {
  p = await open("/" + who);
  await p.waitForTimeout(300);
  await unfold(p);
  const [a, b] = [await p.locator(S + ".instead").textContent(), await text(p, ".groups:not([data-later]) .g-stay .count")];
  ok(`'대신'과 목록의 수가 같음 (${who})`, 2 + +(a.match(/외 (\d+)가지/) || [0, 0])[1] === +b);
  ok(`7차 목록이 이름을 숨기지 않음 (${who})`, +b === (await p.locator(".groups:not([data-later]) .g-stay li:visible").count()) && (await text(p, ".groups:not([data-later]) .g-stay")).includes("배탈이 날 수 있어요"));
}

// ---------- 3차 ----------
const say = (p) => text(p, "#script");
p = await open("/#dog-5");
await p.waitForTimeout(300);
await p.evaluate(() => { navigator.clipboard.writeText = (t) => { window.sent = t; return Promise.resolve(); }; });
ok("1 아무것도 안 넣어도 복사할 수 있음", (await say(p)) === "개가 무언가를 먹었어요. 무엇인지는 몰라요. 몸무게는 확인하지 못했어요. 먹은 양은 몰라요." && (await shown(p, "#copy")), await say(p));
await p.fill("#what", "타이레놀");
line = await say(p);
ok("1 이름만 넣으면 몸무게와 양을 모른다고", line.startsWith("개가 타이레놀을 먹었어요. 몸무게는 확인하지 못했어요. 먹은 양은 몰라요.") && !/\dkg|1kg에|모두|1정을/.test(line), line);
await p.tap("#copy");
ok("1 그대로 복사됨", (await p.evaluate(() => window.sent)) === line);
await p.fill("#much", "2");
line = await say(p);
ok("1 양만 넣으면 mg/kg은 없음", line.includes("타이레놀 2정을") && line.includes("몸무게는 확인하지 못했어요") && line.includes("모두 1000mg") && !line.includes("1kg에"), line);
await p.tap("[data-sure=kg]");
ok("1 몸무게가 맞다고 하면 들어감", (await say(p)).startsWith("5kg 개가 타이레놀 2정을") && (await say(p)).includes("몸무게 1kg에 200mg"), await say(p));
for (const v of ["-3", "5000"]) {
  await p.fill("#much", v);
  ok(`8 홈에서 먹은 양 ${v}: 안내가 보이고 문장은 양을 모른다고`, (await shown(p, "#badmuch")) && (await text(p, "#badmuch")).includes("1000 이하") && (await shown(p, "#copy")) && (await say(p)).includes("먹은 양은 몰라요") && !(await say(p)).includes("모두"), await say(p));
}
await p.fill("#much", "");
ok("8 홈에서 양을 비우면 안내 없음", !(await shown(p, "#badmuch")) && (await say(p)).includes("먹은 양은 몰라요"));

await p.fill("#what", "먹다 남은 초콜릿");
await p.fill("#cacao", "90");
await p.fill("#much", "30");
ok("1 초콜릿 90%, 30g", (await say(p)).includes("30g") && (await say(p)).includes("카카오 90%"), await say(p));
await p.fill("#what", "다른 초콜릿");
line = await say(p);
ok("1 이름을 바꾸면 양과 카카오 %가 비워짐", (await p.inputValue("#much")) === "" && (await p.inputValue("#cacao")) === "" && !/30g|90%/.test(line) && line.includes("먹은 양은 몰라요") && line.includes("카카오 함량은 아직 몰라요"), line);
await p.tap("#f-bar button");
ok("8 양 고르기에 한 판(100g)", (await p.inputValue("#much")) === "100" && (await say(p)).includes("100g"));
await p.fill("#what", "몬스테라");
await p.fill("#muchtext", "잎 한 장");
await p.fill("#what", "스킨답서스");
ok("1 식물도 이름을 바꾸면 양이 비워짐", (await p.inputValue("#muchtext")) === "" && (await say(p)).includes("먹은 양은 몰라요"), await say(p));

p = await open("/item/drug-202106092/#cat-4");
await p.waitForTimeout(200);
line = await say(p);
ok("1 항목 페이지의 4kg, 1정은 확인 전에는 문장에 없음", line.startsWith("고양이가 타이레놀을 먹었어요. 몸무게는 확인하지 못했어요. 먹은 양은 몰라요.") && !/4kg|1kg에|모두/.test(line) && (await shown(p, "#copy")), line);
await p.tap("[data-sure=kg]");
await p.tap("[data-sure=much]");
line = await say(p);
ok("1 둘 다 맞다고 하면 계산이 들어감", line.startsWith("4kg 고양이가 타이레놀 1정을") && line.includes("몸무게 1kg에 125mg") && !(await shown(p, "#sure")), line);
await p.fill("#much", "5000");
await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
ok("8 항목에서 먹은 양 5000: 안내가 보이고 문장은 남음", (await shown(p, "#badmuch")) && (await inside(p, "#badmuch")) && (await say(p)).includes("먹은 양은 몰라요"));
p = await open("/#cat-6.5");
await p.waitForTimeout(200);
ok("1 받은 주소의 몸무게는 확인 전에는 문장에 없음", !(await say(p)).includes("6.5kg"));

p = await open("/item/choco-63/#dog-5");
await p.waitForTimeout(200);
await p.fill("#much", "7.3");
ok("2 85~90%는 높은 90%로 판정", (await text(p, ".stand .verdict")).includes("85~90% 중 높은 90%로 계산") && (await text(p, ".nums")).includes("20.4mg/kg") && (await text(p, ".first")) === "먹었다면 위험한 양이에요. 바로 동물병원에 전화하세요.");
await p.fill("#much", "2");
ok("5 기준 아래면 위험한 양이라고 하지 않음", (await text(p, ".first")) === "기준보다 적은 양이에요. 괜찮다는 뜻이 아니에요.");
await p.tap("[data-grams]");
ok("8 항목의 한 판(100g)", (await p.inputValue("#much")) === "100" && (await text(p, ".first")).startsWith("먹었다면 위험한 양"));

p = await open(`/#dog-5/${PAIN}`);
await p.waitForTimeout(300);
const bru = p.locator(S + ".thing[data-id='drug-197700120']");
ok("3 개와 부루펜: 떨어지지 않고 되풀이 표시", (await bru.getAttribute("data-place")) === "tilt" && (await bru.innerText()).replace(/\s/g, "").includes("되풀이하면위궤양보고") && (await text(p, S + ".say")).includes("되풀이해 먹으면"));
p = await open("/item/drug-197700120/#dog-5");
await p.waitForTimeout(200);
ok("3 개와 부루펜 항목: 한 번 기준과만 견줌", (await text(p, ".first")).startsWith("한 번 기준보다 적지만, 되풀이해 먹으면 위궤양 보고") && (await p.locator(".nums strong").allInnerTexts()).join() === "40%");
p = await open(`/#cat-4/${PAIN}`);
await p.waitForTimeout(300);
// 3 -> 1: 나프록센은 고양이 수치를 찾아 낙센·탁센이 기준을 넘은 쪽으로 옮겼다
ok("8 고양이와 탁센 덱시: 떨어지되 이름표가 다름", (await p.locator(S + ".fallen [data-nonumber]").count()) === 1 && (await p.locator(S + ".fallen .thing").count()) === 11 && (await text(p, S + ".mean")).includes("1가지는 수치는 없지만 같은 계열"));
for (const kg of [30, 90]) {
  p = await open(`/#dog-${kg}/${CHOCO}`);
  await p.waitForTimeout(300);
  const want = await p.evaluate((kg) => [...document.querySelectorAll(".scene:not([data-later]) .thing")].filter((t) => (100 * itemOf(t.dataset.id).mgg) / kg >= DATA.ref.choco.mild).length, kg);
  const mean = await text(p, S + ".mean");
  ok(`8 ${kg}kg 개와 초콜릿: 10g 기준임과 한 판의 수`, mean.startsWith("10g 기준이에요.") && (want ? mean.includes(`선반의 12가지 중 ${want}가지가 기준을 넘어요`) : mean.includes("괜찮다는 뜻이 아니에요")) && (await inside(p, S + ".mean")), `${want} ${mean}`);
}
p = await open("/#cat-4+dog-5");
await p.waitForTimeout(300);
ok("5 둘 다: 금전수 이름표에도 누구인지", (await text(p, S + ".thing[data-id=plant-zamioculcas-zamiifolia] i")).replace(/\s/g, "") === "둘다중간독성(NCState)");
const clash = (p) => p.evaluate((S) => [...document.querySelectorAll(S + ".thing")].filter((t) => { const a = t.querySelector(".art use").getBoundingClientRect(), b = t.querySelector("b").getBoundingClientRect(); return a.bottom > b.top + 1; }).map((t) => t.innerText), S);
for (const who of ["cat-4", "cat-4+dog-5"]) { p = await open("/#" + who); await p.waitForTimeout(500); ok(`7 잎이 이름에 닿지 않음 (${who})`, !(await clash(p)).length, JSON.stringify(await clash(p))); }
ok("7 이름표 글씨 13px 이상", await p.$$eval(S + ".thing i", (e) => e.every((x) => parseFloat(getComputedStyle(x).fontSize) >= 13)));
p = await open("/");
await p.tap('.claim a[href="#only"]');
await p.waitForTimeout(900);
ok("8 '1개'를 누르면 그 답으로", await inside(p, "#only"));

// ---------- 4차 ----------
const near = (p) => p.evaluate((S) => [...document.querySelectorAll(S + ".shelf .thing[data-place=tilt]")].map((t) => {
  const tag = t.querySelector("i").getBoundingClientRect(), name = t.querySelector("b").getBoundingClientRect(), slot = t.closest(".slot").getBoundingClientRect(), foot = slot.top + parseFloat(getComputedStyle(t.querySelector(".art")).height);
  return Math.abs(tag.top - foot) < 4 && tag.bottom <= name.top + 1 && tag.bottom < slot.bottom - 10;
}), S);
for (const [w, h] of [[390, 844], [1280, 900]]) {
  p = await open("/#cat-4", { viewport: { width: w, height: h }, isMobile: w < 700 });
  await p.waitForTimeout(500);
  const all = await near(p);
  ok(`4차 노란 표가 자기 화분 바로 밑, 이름 위에 (${w}px)`, all.length === 4 && all.every(Boolean), JSON.stringify(all));
}
p = await open("/");
await p.tap(".pet[data-pet=cat]");
ok("4차 떨어지는 동안에도 이름표는 또렷함", await p.$$eval(S + ".fallen :is(b, i)", (e) => e.length === 10 && e.every((x) => getComputedStyle(x).opacity === "1" && !x.getAnimations().length)));
p = await open("/");
ok("4차 '둘 다': 개 귀와 글자가 떨어짐", await p.evaluate(() => {
  const box = document.querySelector(".pet.two"), g = document.createRange();
  g.selectNodeContents(box.querySelector("span"));
  return g.getBoundingClientRect().left - box.querySelectorAll(".art")[1].getBoundingClientRect().right >= 3 && g.getBoundingClientRect().right <= box.getBoundingClientRect().right - 3;
}));
p = await open(`/#cat-4/${PAIN}`);
await p.waitForTimeout(300);
ok("4차 몸무게를 넣지 않았으면 결과 옆에 밝힘", (await text(p, S + ".assume")) === "4kg, 1정(1병, 1포)으로 가정. 실제 몸무게로 바꿔 주세요.");
await p.fill("#kg-cat", "4.5");
ok("4차 몸무게를 넣으면 그 말이 사라짐", (await p.locator(S + ".assume").count()) === 0);
await p.tap(".pet[data-pet=both]");
ok("4차 둘 다: 넣지 않은 쪽만 밝힘", (await text(p, S + ".assume")) === "개 5kg, 1정(1병, 1포)으로 가정. 실제 몸무게로 바꿔 주세요.");
p = await open("/item/drug-202106092/#cat-4");
await p.waitForTimeout(200);
ok("4차 항목에서도 밝힘", (await text(p, ".nums .assume")) === "4kg, 1정으로 가정. 실제 몸무게로 바꿔 주세요.");
await p.tap("[data-sure=kg]");
ok("5차 몸무게만 맞다고 하면 양의 가정은 남음", (await text(p, ".nums .assume")) === "1정으로 가정.");
await p.tap("[data-sure=much]");
ok("4차 맞다고 하면 사라짐", (await p.locator(".nums .assume").count()) === 0);
p = await open("/item/drug-197000053/#cat-4");
await p.waitForTimeout(200);
ok("4차 액티피드 고양이: 15mg/kg, 두 양", /15mg\/kg/.test(await text(p, ".nums dt")) && (await p.locator(".nums strong").allInnerTexts()).join() === "약 3배,약 1.5배" && (await text(p, ".first")).startsWith("먹었다면 위험한 양이에요"));
p = await open("/item/drug-197500016/#cat-4");
await p.waitForTimeout(200);
ok("4차 낙센 고양이: 62.5mg/kg", /62\.5mg\/kg/.test(await text(p, ".nums dt")) && (await text(p, ".nums dd")).includes("신장 문제가 보고된 양"));
p = await open("/item/name-ketotop/#cat-4");
await p.waitForTimeout(200);
line = await say(p);
ok("4차 케토톱: 핥거나 씹지 않게, 양과 몸무게 칸 없음", (await text(p, ".stamp")) === "핥거나 씹지 않게 치워 두세요." && (await p.locator("[data-amount]").count()) === 0 && !(await shown(p, "#kg-cat")) && line.includes("케토톱을 핥거나 씹었어요") && !/mg/.test(line), line);
p = await open("/item/name-lopmin/#cat-4+dog-5");
await p.waitForTimeout(200);
ok("4차 로프민 둘 다: 동물마다 결론", /고양이: .*\n개: 콜리/.test(await text(p, ".stamp")), await text(p, ".stamp"));
p = await open("/#cat-4/health-otc-best-cold-medicine-2");
await p.waitForTimeout(300);
await p.fill("#what", "화이투벤 큐");
ok("4차 홈에서 제품마다 다른 약: 양 칸 없이 포장을 보라고", !(await shown(p, "#f-much")) && (await say(p)).includes("제품마다 성분이 달라서"), await say(p));
p = await open("/item/xylitol-schuka/#dog-5");
await p.waitForTimeout(200);
ok("4차 자일리톨 개: 결론을 앞세움", (await text(p, ".stamp")) === "초콜릿도 자일리톨도 위험해요. 주지 마세요.");
p = await open("/");
ok("4차 타이레놀 비교: 결론이 먼저, 배수는 같은 크기", await p.$$eval("#pair .duel:first-child > div", (d) => d.length === 2 && d.every((x) => x.querySelector(".much").textContent === "한 알도 주지 마세요"))
  && (await p.$$eval("#pair .times", (e) => e.length === 3 && new Set(e.map((x) => getComputedStyle(x).fontSize)).size === 1)));

// ---------- 5차 ----------
// 질문 20개 × 고양이·개·둘 다: 모르는 것을 '기준보다 적다'고 하지 않고, 일부만 계산했으면 분모를 밝힌다
p = await open("/");
const QS = await p.$$eval('.qs a[href^="q/"]', (e) => e.map((x) => x.getAttribute("href")));
let asked = 0, blankQ = new Set(), partQ = new Set();
const wrongSay = [];
for (const q of QS) for (const who of ["cat-4", "dog-5", "dog-60", "cat-4+dog-5"]) {
  p = await open(`/${q}#${who}`);
  await p.waitForTimeout(60);
  // 화면의 말과 따로, 자료에서 바로 센다
  const r = await p.evaluate((who) => {
    const scene = document.querySelector(".scene"), kind = scene.dataset.kind, kg = +(/dog-(\d+)/.exec(who) || [])[1];
    const things = [...scene.querySelectorAll(".thing")], items = things.map((t) => DATA.items[t.dataset.id]);
    const sum = items.filter((i) => i.kind === kind && i.status !== "no_record");
    const over = (g) => sum.filter((i) => (g * i.mgg) / kg >= DATA.ref.choco.mild * (1 - 1e-9)).length;
    return { kind, n: items.length, sum: sum.length, total: +scene.dataset.total, ten: kind === "chocolate" ? over(10) : 0, bar: kind === "chocolate" ? over(100) : 0,
      xyl: items.filter((i) => i.kind === "xylitol").length, head: scene.querySelector(".big").innerText, say: scene.querySelector(".say").innerText, basis: scene.querySelector(".basis")?.innerText || "", kgBox: [...document.querySelectorAll("[data-kg]")].some((e) => e.offsetParent) };
  }, who);
  const bads = [], say = r.say.replace(/\s+/g, " "), catChoco = who === "cat-4" && say.startsWith("초콜릿에 든 메틸잔틴");
  if (/괜찮아요|문제없|안전/.test(say)) bads.push("안심시키는 말");
  if (!/괜찮다는 뜻이 아니|떨어졌어요|죽을 수도/.test(say)) bads.push("괜찮다는 뜻이 아니라는 말이 없음");
  if (!r.sum) {
    blankQ.add(q);
    if (/기준을 넘|기준보다|g 기준|한 판|기준에 닿/.test(say + r.basis)) bads.push("계산한 것이 없는데 기준 얘기");
    if (!/판정하지 못했어요/.test(say)) bads.push("판정하지 못했다는 말이 없음");
    if (r.kgBox) bads.push("쓰지 않는 몸무게 칸");
  } else if (!catChoco) {
    const of = r.sum < r.n ? `${r.kind === "plant" ? "자료에 있는" : "계산한"} ${r.sum}가지 중` : r.total > r.sum ? `선반의 ${r.sum}가지 중` : `${r.sum}가지 중`;
    if (r.sum < r.n) partQ.add(q);
    if (!r.head.replace(/\s+/g, " ").includes(of)) bads.push(`분모 '${of}' 없음`);
    if (r.kind === "chocolate") {
      const ten = +(/중 (\d+)가지가 떨어졌어요/.exec(say) || [0, 0])[1], bar = +(/한 판\(100g\)이면 .*? 중 (\d+)가지가 기준을 넘어요/.exec(say) || [0, 0])[1];
      if (ten !== r.ten || bar !== r.bar || bar < ten) bads.push(`10g ${ten}/${r.ten}, 100g ${bar}/${r.bar}`);
      if (!!r.xyl !== say.includes("자일리톨이 든 1가지는 함량을 몰라 계산하지 못했지만")) bads.push("자일리톨을 따로 적지 않음");
    }
  }
  if (bads.length) wrongSay.push(`${q}#${who}: ${bads.join(", ")} | ${say}`);
  asked++;
  await p.context().close();
}
ok("5차 질문 20개 × 고양이·개·큰 개·둘 다: 모르는 것을 기준보다 적다고 하지 않음", QS.length === 20 && asked === 80 && blankQ.size === 8 && partQ.size > 2 && !wrongSay.length, `계산한 것 없는 질문 ${blankQ.size}, 일부만 ${partQ.size}\n${wrongSay.join("\n")}`);
for (const [q, want] of [["food-chocolate-best-handmade-chocolate", "28가지 모두 함량을 몰라 판정하지 못했어요. 초콜릿이라면 주지 말고 포장의 카카오 %를 확인하세요."], ["food-chocolate-best-jelly-candy", "41가지 모두 함량을 몰라 판정하지 못했어요. 성분표에서 자일리톨을 확인하세요."]]) {
  p = await open(`/q/${q}/#dog-5`);
  await p.waitForTimeout(150);
  line = (await text(p, S + ".say")).replace(/\s+/g, " ");
  ok(`5차 ${want.slice(0, 5)}`, line.startsWith(want) && (!q.includes("jelly") || !line.includes("초콜릿")), line);
}
const apart = (p, s) => p.evaluate((s) => [...document.querySelectorAll(s)].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect()).every((r, i, a) => !i || r.top >= a[i - 1].bottom - 1), s);
ok("5차 안내 줄과 결과 문장이 겹치지 않음", await apart(p, "#nokg, .say"));

p = await open("/item/drug-197000053/");
ok("5차 고르기 전: 전화하라는 말에 조건", (await text(p, ".first")) === "고양이나 개가 먹었다면 위험할 수 있는 약이에요. 먹었다면 바로 전화하세요." && (await text(p, ".nums")).includes("슈도에페드린: 원문은 동물 종을 나누지 않았어요."));
await p.tap(".pet[data-pet=cat]");
ok("5차 고른 뒤", (await text(p, ".first")) === "먹었다면 위험한 양이에요. 바로 동물병원에 전화하세요." && (await text(p, ".nums")).includes("원문은 동물 종을 나누지 않았어요."));
await p.tap("[data-sure=kg]");
await p.tap("[data-sure=much]");
ok("5차 병원 문장과 계산에도 종과 뺀 성분", (await text(p, "#dose")).includes("원문은 동물 종을 나누지 않았어요.") && (await say(p)).includes("트리프롤리딘 2.5mg도 들어 있고, 계산에는 넣지 않았어요."), await say(p));
await p.tap(".pet[data-pet=cat]");
ok("5차 고른 것을 풀면 처음 문장으로", (await text(p, ".first")).startsWith("고양이나 개가 먹었다면"));

p = await open("/#dog-5");
await p.waitForTimeout(300);
await p.fill("#what", "먹다 남은 초콜릿");
for (const [v, bad] of [["", false], ["0", true], ["101", true], ["-5", true], ["0.5", true], ["1", false], ["100", false], ["72", false]]) {
  await p.fill("#cacao", v);
  ok(`5차 카카오 ${v || "빈칸"}%: 안내 ${bad}`, (await shown(p, "#badcacao")) === bad && (await shown(p, "#copy")) && (await say(p)).includes("카카오 함량은 아직 몰라요") === (bad || !v), await say(p));
}
for (const path of ["/item/name-ketotop/", "/item/plant-monstera-deliciosa/", "/q/food-chocolate-best-jelly-candy/"]) {
  p = await open(path + "#cat-4");
  await p.waitForTimeout(150);
  ok(`5차 계산하지 않는 화면에 '몸무게 넣기' 없음 ${path}`, (await shown(p, "#nokg")) && !(await text(p, "#nokg")).includes("몸무게 넣기"));
}
p = await open("/");
await p.waitForTimeout(400);
ok("5차 AI 답에 나온 이름만 찾는다고 검색칸 옆에", await p.evaluate(() => { const a = document.querySelector(".find small").getBoundingClientRect(), b = document.querySelector("#s").getBoundingClientRect(); return b.top - a.bottom < 12 && a.height > 0; }));
for (const w of ["백합", "양파", "포도"]) {
  await p.fill("#s", w);
  ok(`5차 '${w}': 없다고 괜찮은 게 아니라는 말과 ASPCA 링크`, (await p.locator("#found li").count()) === (w === "포도" ? 1 : 0) && (await text(p, "#load")).includes("여기 없다고 괜찮은 게 아니에요") && (await p.locator("#load a[href*='aspca.org']:visible").count()) === 3, (await text(p, "#found")).slice(0, 40)); // '포도'는 '무인양품 포도 구미 초콜릿'만 걸린다
}
await unfold(p);
for (const who of ["", "cat", "dog", "both"]) {
  if (who) await p.tap(`.pet[data-pet=${who}]`);
  const first = await p.$$eval("[data-fresh] li", (e) => e.filter((x) => x.offsetParent).map((x) => [x.classList.contains("turned"), x.innerText.replace(/\s+/g, " ")]));
  ok(`5차 이번 주에 달라진 것 하나 (${who || "고르기 전"})`, first.length === 3 && first[0][0] && !first[1][0] && /지난주\(12월 13일\) 답 6개 중 0개 → 이번 주\(12월 20일\) 답 6개 중 \d개/.test(first[0][1]) && !first[1][1].includes("지난주"), JSON.stringify(first));
}
// 단 사이: 이름표의 바닥과 아랫단 화분 꼭대기
for (const who of ["cat-4", "dog-5", "cat-4+dog-5"]) for (const [w, h] of [[390, 844], [1280, 900]]) {
  p = await open("/#" + who, { viewport: { width: w, height: h }, isMobile: w < 700 });
  await p.waitForTimeout(500);
  const gaps = await p.evaluate((S) => {
    const t = [...document.querySelectorAll(S + ".shelf .thing")].map((e) => ({ tilt: e.dataset.place === "tilt", low: e.getBoundingClientRect().bottom, art: e.querySelector(".art use").getBoundingClientRect(), y: e.closest(".slot").getBoundingClientRect().top, x: e.closest(".slot").getBoundingClientRect().left }));
    return t.filter((a) => a.tilt).flatMap((a) => t.filter((b) => b.y > a.y && Math.abs(b.x - a.x) < 200).map((b) => Math.round(b.art.top - a.low)));
  }, S);
  const mark = await p.$$eval(S + ".shelf .thing[data-place=tilt]", (e) => e.length === 4 && e.every((x) => getComputedStyle(x.querySelector("i"), "::before").content.startsWith('"!') && getComputedStyle(x, "::after").content === "none"));
  ok(`5차 노란 표의 이름과 아랫단 화분 사이 (${who}, ${w}px)`, gaps.length > 0 && Math.min(...gaps) >= 18 && mark, gaps.join());
}

// ---------- 6차: 집들이 ----------
// 7차: 이름 찾기가 쓰는 표기 규칙(dist/data/index.json의 spell)으로 이름과 글을 맞춘 뒤 견준다
const SPELL = await (await fetch(base + "/data/index.json")).json().then((d) => d.spell), join = (s) => SPELL.reduce((t, [a, b]) => t.split(a).join(b), s.toLowerCase().replace(/\s+/g, ""));
// 손님의 첫 식물과 심사를 화면의 코드와 따로, 원본 응답에서 다시 구해 견준다
const ROOT = new URL("../", import.meta.url), json = (f) => JSON.parse(readFileSync(new URL(f, ROOT), "utf8"));
const status = Object.fromEntries(json("shared/hazards.json").items.flatMap((i) => i.names.map((n) => [join(n), i.status || ""])));
const truth = {};
for (const dir of ["genrank_prev2", "genrank_prev", "genrank"]) for (const slug of PLANTS) {
  const d = json(`shared/${dir}/${slug}.json`);
  truth[`${d.week_start}/${slug}`] = d.responses.map((r) => {
    const hit = r.entities.map((e) => [join(r.response_text).indexOf(join(e.name)), -join(e.name).length, e.name]).filter((x) => x[0] >= 0).sort((a, b) => a[0] - b[0] || a[1] - b[1])[0];
    const name = hit ? hit[2] : r.entities.length ? [...r.entities].sort((a, b) => a.rank - b.rank)[0].name : null;
    return [name || "빈손", !name ? "empty" : { toxic: "out", toxic_ncsu: "out", toxic_aspca: "out", related: "glare", not_toxic: "in" }[status[join(name)]] || "unknown"];
  });
}
const WHO = { cat: "고양이가", dog: "개가", both: "고양이와 개가" }, off = [];
let parties = 0, guestsSeen = 0;
p = await open("/");
for (const who of Object.keys(WHO)) for (const [key, want] of Object.entries(truth)) {
  await p.goto("about:blank");
  await p.goto(`${base}/#party=${who}/${key}`);
  await start(p);
  await p.tap("#skip");
  await p.waitForSelector("#party[data-step=done]");
  const got = await p.$$eval("#slots li", (e) => e.map((x) => [x.querySelector("b").textContent, x.className.replace(/s-| ?wait/g, "")]));
  const n = (x) => want.filter((w) => w[1] === x).length, line = (await text(p, "#line")).replace(/\s+/g, " "), rest = await text(p, "#rest");
  const says = [["glare", "노려봄"], ["in", "받아 줌"], ["unknown", "모름"], ["empty", "빈손"]].every(([k, w]) => (n(k) && !(k === "in" && !n("out")) ? rest.includes(`${w} ${n(k)}${k === "empty" ? "명" : "개"}`) : !rest.includes(`${w} `)));
  const pots = want.length - n("empty"), note = await text(p, "#note"), stamps = await p.$$eval("#slots .seal", (e) => e.map((x) => x.textContent));
  const fits = note.includes("수의사 검수 전") && note.includes("모르는 화분은 받지 않았어요") === !!n("unknown") && note.includes("받아 준 화분도") === !!n("in") && note.includes("노려본 화분") === !!n("glare") && stamps.join() === want.map((w) => ({ out: "돌려보냄", glare: "노려봄", in: "받아 줌", unknown: "모름", empty: "빈손" })[w[1]]).join() && (await p.getAttribute("#stage", "data-mood")) === (n("in") ? "glad" : "glare") && (await text(p, "#asked")).length > 5;
  if (JSON.stringify(got) !== JSON.stringify(want) || !line.startsWith(WHO[who]) || !line.includes(`화분 ${pots}개`) || (n("out") ? !line.includes(`${n("out")}개를 돌려보냈어요`) : line.includes("돌려보냈")) || !says || !fits) off.push(`${who}/${key} ${line} ${rest} ${JSON.stringify(got)}`);
  parties++; guestsSeen += got.length;
}
ok("6차 세 회차 × 질문 4개 × 고양이·개·둘 다: 첫 식물, 심사, 결과의 수가 원본과 같음", parties === 36 && guestsSeen === 216 && !off.length, off.join("\n"));

for (const [w, h] of [[320, 568], [360, 740], [375, 667], [390, 844], [430, 932], [1280, 900]]) {
  p = await open("/", { viewport: { width: w, height: h }, isMobile: w < 700, hasTouch: true });
  await p.waitForTimeout(200);
  ok(`6차 시작 단추와 '벌써 먹었어요'가 첫 화면에 (${w}x${h})`, (await bottom(p, "#no")) <= h && (await bottom(p, ".now")) < 60 && (await p.locator("#no").boundingBox()).height >= 56, String(await bottom(p, "#no")));
  await start(p);
  await p.waitForTimeout(150);
  ok(`11차 한 번 눌러 시작, 두 판정 단추와 결과 바로 보기가 화면 안에 (${w}x${h})`, (await p.getAttribute("#party", "data-step")) === "play" && (await bottom(p, "#skip")) <= h && (await bottom(p, "#no")) <= h && (await bottom(p, "#yes")) <= h && (await shown(p, ".now")), String(await bottom(p, "#skip")));
  await p.tap("#skip");
  await p.waitForSelector("#party[data-step=done]");
  ok(`6차 결과 문장과 보내기 단추가 화면 안에, 넘침 0 (${w}x${h})`, (await bottom(p, "#card")) <= h && (await p.evaluate(() => document.querySelector("#line").getBoundingClientRect().top >= 0 && document.documentElement.scrollWidth <= innerWidth)), String(await bottom(p, "#card")));
}
p = await open("/");
let t0 = Date.now();
await start(p);
await sendAll(p);
await p.waitForSelector("#party[data-step=done]", { timeout: 30000 });
ok("6차 건너뛰지 않아도 30초 안에 끝남, 날던 화분이 남지 않음", Date.now() - t0 < 30000 && (await p.locator(".fly").count()) === 0, `${((Date.now() - t0) / 1000).toFixed(1)}초`);
await p.tap("#more");
ok("6차 다음 편이 바로 시작됨", (await p.getAttribute("#party", "data-step")) === "play" && (await p.inputValue("#pq")) === `${WEEK}/plants-best-general-2`);
await p.tap(".now");
ok("6차 집들이 중에도 '벌써 먹었어요'가 바로 됨", await p.evaluate(() => { const y = document.querySelector("#ate").getBoundingClientRect().top; return y > -5 && y < 80; }));
p = await open("/", { reducedMotion: "reduce" });
await start(p);
await p.waitForTimeout(60);
ok("6차 움직임 줄이기: 누르면 바로 결과, 움직임 0", (await p.getAttribute("#party", "data-step")) === "done" && (await p.evaluate(() => document.getAnimations().length)) === 0);
p = await open("/", { javaScriptEnabled: false });
ok("6차 JS 없이도 결과와 방명록이 읽힘", /1개를 돌려보냈어요/.test(await text(p, "#result")) && (await p.locator("#slots li:visible").count()) === 6 && !(await shown(p, "#no")) && (await p.locator("#book tbody tr").count()) === 24);

// 이름은 글자로만 들어가고, 주소나 요청에 실리지 않는다
const EVIL = "<img onerror=window.hacked=1 src=x>", asked6 = [];
p = await open("/", {}, (p) => p.on("request", (r) => asked6.push(r.url())));
// 8차: 이름 칸이 결과 화면으로 옮겨 가, 심사를 마친 뒤에 적는다
await start(p);
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
await p.fill("#petname", EVIL);
await p.evaluate((v) => { me.name = v; keep(); naming(); }, EVIL); // 글자 수 제한을 지나쳐도
ok("6차 이름 칸의 <img onerror>는 글자로만", (await text(p, "#line")).includes(EVIL) && (await p.locator("#line img, [data-petname] img").count()) === 0 && (await p.evaluate(() => window.hacked)) === undefined && (await p.locator("[data-petname]").allTextContents()).every((t) => t.includes("<img")) && (await p.locator("[data-petname]").count()) === 2); // 23차: 안내장 제목에도 이름이 들어간다
await p.reload();
await p.waitForTimeout(300);
ok("6차 저장된 이름도 글자로만", (await p.inputValue("#petname")).startsWith("<img") && (await p.locator("[data-petname] img").count()) === 0 && (await p.evaluate(() => window.hacked)) === undefined);
await p.evaluate(() => { navigator.share = undefined; navigator.clipboard.writeText = (t) => { window.sent = t; return Promise.resolve(); }; });
await start(p);
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
await p.fill("#petname", "나비");
await p.tap("#card");
await p.waitForSelector("#sheet[open]");
const card = await p.$eval("#sheet img", async (i) => { await i.decode(); return [i.naturalWidth, i.naturalHeight, i.alt, i.src.slice(0, 5)]; });
ok("6차 결과 카드: 크기와 문장의 수", card[0] === 1080 && card[1] === 1350 && card[3] === "blob:" && card[2].startsWith("나비가 집사에게 내용증명을 보냈어요") && card[2].includes("화분 6개 중 6개는 독성이 있거나"), card.join(" "));
const drawn = await p.evaluate(async () => { const say = [], old = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t, ...a) { say.push(t); return old.call(this, t, ...a); }; await window.eval("card()"); CanvasRenderingContext2D.prototype.fillText = old; return say; });
ok("6차 카드에 그린 글자: 수, 여섯 식물, 출처, 검수 전", drawn.includes("내용증명") && drawn.join(" ").includes("6개 중 6개는 독성이 있거나") && drawn.join(" ").includes("66개 중 65개에 금전수가") && truth[`${WEEK}/${PLANTS[0]}`].every(([name]) => drawn.includes(name)) && drawn.some((t) => t.includes("GenRank.com") && t.includes(WEEK) && t.includes("수의사 검수 전")), drawn.join(" / "));
await p.tap("#send");
const sent = await p.evaluate(() => window.sent), url6 = sent.slice(sent.indexOf("http"));
ok("6차 보내는 주소에 이름이 없음", url6.endsWith(`#party=cat/${WEEK}/${PLANTS[0]}`) && !decodeURIComponent(url6).includes("나비") && asked6.every((u) => !/나비|onerror/.test(decodeURIComponent(u))) && asked6.every((u) => u.startsWith(base) || u.startsWith("blob:") || u.startsWith("data:")), url6);
p = await open("/#party=dog/2026-12-06/plants-best-general-3");
ok("6차 받은 주소로 같은 회차가 열림", (await p.getAttribute("#party", "data-host")) === "dog" && (await text(p, "#round")).startsWith("1회 집들이"));
for (const h of ["#party=", "#party=bird/2026-12-06/plants-best-general-3", "#party=cat/2020-01-01/x", "#party=cat/<img src=x>"]) {
  p = await open("/" + h);
  await p.waitForTimeout(150);
  ok(`6차 잘못된 집들이 주소 ${h}`, (await text(p, "#toast")).includes("공유 주소가 잘못") && (await text(p, "#round")).startsWith("3회") && (await shown(p, "#no")));
}
p = await open("/");
await p.tap(".judges [data-host=dog]");
ok("6차 심사위원과 선반의 동물이 같이 바뀜", (await p.getAttribute(".pet[data-pet=dog]", "aria-pressed")) === "true" && (await p.getAttribute("#party", "data-host")) === "dog");

// 다음 주 예상: 새 회차가 오면 맞았는지 알리고, 이 기기에만 저장한다
p = await open("/");
await p.tap("[data-guess=gpt]");
ok("6차 예상을 찍으면 저장되고 표시됨", (await p.getAttribute("[data-guess=gpt]", "aria-pressed")) === "true" && (await text(p, "#guessed")).includes("GPT") && (await p.evaluate(() => JSON.parse(localStorage.daengnyang).guess.key)) === "gpt");
await p.reload();
ok("6차 새 측정 전에는 결과를 말하지 않음", !(await shown(p, "#told")) && (await p.getAttribute("[data-guess=gpt]", "aria-pressed")) === "true");
const living = Object.fromEntries(json(`shared/genrank/${PLANTS[2]}.json`).responses.map((r, i) => [i, truth[`${WEEK}/${PLANTS[2]}`][i][1]]));
const keys = ["claude", "gemini", "gpt", "overview", "tab", "briefing"];
for (const key of keys) {
  p = await open("/", {}, (p) => p.addInitScript((key) => { if (!localStorage.daengnyang) localStorage.setItem("daengnyang", JSON.stringify({ list: [], guess: { week: "2026-12-13", key } })); }, key));
  const i = await p.evaluate(([k, w, q]) => DATA.party.rounds.find((r) => r.week === w).q[q].findIndex((x) => x[0] === k), [key, WEEK, PLANTS[2]]);
  const hit = living[i] === "out", said6 = await text(p, "#told");
  await p.reload();
  ok(`6차 예상 맞히기 (${key}, ${hit ? "맞음" : "빗나감"})`, said6.includes(hit ? "예상이 맞았어요!" : "이번엔 빗나갔어요.") && (await p.evaluate(() => JSON.parse(localStorage.daengnyang).tally.join())) === `${hit ? 1 : 0},1`, said6);
}
await p.tap("#ok");
await p.reload();
ok("6차 확인하면 사라지고 맞힌 수는 남음", !(await shown(p, "#told")) && (await text(p, "#guessed")).includes("1번 찍어"));
p = await open("/", {}, (p) => p.addInitScript(() => localStorage.setItem("daengnyang", JSON.stringify({ list: [], name: { a: 1 }, guess: { week: 5, key: "<b>" }, tally: "x" }))));
ok("6차 저장된 값이 망가져도 열림", await shown(p, "#no"));

// ---------- 7차 ----------
const seen7 = (p, s) => p.$$eval(s, (e) => e.map((x) => { const r = x.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); }));
const hits7 = (a, b) => a[0] < b[2] - 1 && b[0] < a[2] - 1 && a[1] < b[3] - 1 && b[1] < a[3] - 1;
for (const [w, h] of [[320, 568], [390, 844], [1280, 900]]) {
  for (const key of Object.keys(truth)) {
    p = await open(`/#party=cat/${key}`, { viewport: { width: w, height: h }, isMobile: w < 700, reducedMotion: "reduce" });
    await p.evaluate(() => document.fonts.ready);
    const door = (await seen7(p, ".doorway"))[0], table = (await seen7(p, ".table"))[0], bodies = await seen7(p, ".guest .body"), pots = await seen7(p, ".guest .hold"), tags = await seen7(p, ".tagline"), cat = (await seen7(p, ".j-cat"))[0];
    const said = await p.$$eval(".tagline", (e) => e.map((x) => [x.querySelector("small").textContent, x.querySelector("b").textContent, Math.min(...[...x.children].map((c) => parseFloat(getComputedStyle(c).fontSize)))]));
    const problems = [bodies.length === 6 ? "" : "손님 수", said.every((x, i) => x[0] && x[1] === truth[key][i][0] && x[2] >= 13) ? "" : "이름", bodies.every((r) => r[0] >= door[0] && r[2] <= door[2] && r[1] >= door[1]) ? "" : "문틀 밖", [...pots, ...tags].every((r) => r[3] <= table[1] + 4) ? "" : "탁자에 잘림",
      bodies.every((a, i) => bodies.every((b, j) => i === j || !hits7(a, b)) && tags.every((b) => !hits7(a, b) || b === tags[i])) ? "" : "손님끼리 닿음", bodies.slice(4).every((r) => !hits7(r, cat)) ? "" : "고양이와 닿음"].filter(Boolean);
    ok(`7차 시작 전: 여섯 이름과 화분이 다 보이고 겹치지 않음 (${w}px, ${key})`, !problems.length, problems.join());
    await p.context().close();
  }
}
p = await open("/");
await start(p);
await pick(p);
await p.waitForSelector("#now .seal");
const now7 = async () => (await text(p, "#now")).replace(/\s+/g, " ");
ok("7차 진행 카드: 몇 번째, AI 이름, 식물, 판정, 노려봄의 뜻", /^1 \/ 6 Claude Haiku/.test(await now7()) && (await now7()).includes("스투키") && (await now7()).includes("노려봄") && (await now7()).includes("비슷한 종에 독성이 있어요. 들이기 전에 병원에 물어보세요."), await now7());
await pick(p, "#next");
await p.waitForTimeout(250);
ok("7차 '다음 손님'을 누르면 바로 다음으로", (await now7()).startsWith("2 / 6"), await now7());
await pick(p);
await p.waitForSelector("#now .seal", { timeout: 400 });
ok("7차 판정 전에 누르면 판정부터", (await now7()).startsWith("2 / 6") && (await now7()).includes("돌려보냄"), await now7());
for (const end = Date.now() + 60000; Date.now() < end && (await p.getAttribute("#party", "data-step")) === "play"; ) { await p.locator("#no:visible, #next:visible").tap({ timeout: 500 }).catch(() => {}); await p.waitForTimeout(400); }
await p.waitForSelector("#party[data-step=done]");
ok("7차 끝까지 눌러도 여섯을 모두 심사하고 화분이 남지 않음", (await p.locator("#slots li").count()) === 6 && (await p.locator(".fly").count()) === 0);
for (const w of [320, 390]) {
  p = await open("/", { viewport: { width: w, height: w === 320 ? 568 : 844 } });
  await start(p);
  await pick(p);
  await p.waitForSelector("#bang.b-glare:not(:empty)");
  await p.waitForTimeout(700);
  const [bang] = await seen7(p, "#bang"), [head] = await seen7(p, ".j-cat .head"), [bub] = await seen7(p, "#bubble"), [on] = await seen7(p, ".guest.on .body");
  ok(`7차 '빤히…'가 고양이 눈을 덮지 않고 말풍선이 말하는 손님 위에 (${w}px)`, bang[3] <= head[1] + (head[3] - head[1]) * 0.35 && Math.abs((bub[0] + bub[2]) / 2 - (on[0] + on[2]) / 2) < 12 && bub[3] <= on[1] + 12, JSON.stringify([bang, head, bub, on]));
}
p = await open("/", { viewport: { width: 320, height: 568 } });
await start(p);
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
const [q7, l7, n7, c7, s7] = (await Promise.all(["#asked", "#line", "#note", "#card", "#slots"].map((s) => seen7(p, s)))).map((x) => x[0]);
ok("7차 320px: 물은 말, 판정, 주의, 보내기 단추, 여섯 칸 순서", q7[3] <= l7[1] + 2 && l7[3] <= n7[1] && n7[3] <= c7[1] && c7[3] <= s7[1] + 2 && c7[3] <= 568, JSON.stringify([q7, l7, n7, c7, s7]));
await p.tap("#toshelf");
await p.waitForTimeout(900);
ok("7차 결과에서 그 답의 나머지 식물로 이어짐", (await p.locator(S + ".fallen .thing").count()) === 5 && (await p.evaluate(() => Math.abs(document.querySelector("#shelf").getBoundingClientRect().top) < 80)));
p = await open("/");
ok("7차 고르기 전에도 뺄 것, 물어볼 것, 비독성 목록이 보임", await p.evaluate(() => ["fall", "tilt", "stay"].every((g) => { const s = document.querySelector(`.groups:not([data-later]) .g-${g}`); return s.offsetParent && s.querySelectorAll("li").length > 0; })));
await p.selectOption("#q", PAIN);
ok("7차 약 목록은 동물을 고른 뒤에만", !(await shown(p, "#lists")));
ok("7차 줄 끝에 점이 남거나 날짜가 끊기지 않음", await p.evaluate(() => document.querySelectorAll(".src").length > 8 && [...document.querySelectorAll(".src")].filter((e) => e.offsetParent).every((e) => !/·\s*$/.test(e.innerText) && [...e.querySelectorAll(".nb")].every((x) => x.getClientRects().length === 1))));

// ---------- 15차: 내용증명, 기울이기를 못 쓰는 기기 ----------
const act15 = async (good, who = "cat") => {
  p = await open("/");
  await p.tap(`.judges [data-host=${who}]`);
  return p.evaluate((good) => {
    vs.forEach((v, i) => { if (v.item && good !== null) picks[i] = good ? v.place === "in" : v.place !== "in"; });
    done();
    return { ...letter(), html: ["title", "from", "fact", "ask"].map((k) => $(`#l-${k}`).textContent).join("|") };
  }, good);
};
let l15 = await act15(true);
ok("15차 모두 맞히면 확인 편지", l15.title === "이번 심사에 대한 확인" && l15.fact.includes("6개를 모두 제대로 가렸습니다") && l15.html.startsWith(`${l15.title}|고양이|`), JSON.stringify(l15));
l15 = await act15(false, "both");
const wrong15 = await p.evaluate(() => [vs.filter((v) => v.place !== "in").map((v) => v.name), vs.filter((v) => v.place === "in").map((v) => v.name)]);
ok("15차 모두 틀리면 받은 화분과 돌려보낸 화분을 이름으로 따짐, 공동 명의", l15.title.includes("항의") && l15.from.includes("공동 명의") && wrong15.flat().every((n) => l15.fact.includes(n)) && l15.fact.includes(`${wrong15[0].length}개를 들였습니다`) && l15.ask.startsWith("문제의 화분은"), JSON.stringify(l15));
ok("15차 편지가 보이고 옆으로 안 넘침", (await shown(p, "#letter")) && (await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth)));
const fit15 = await p.evaluate(async () => { const at = [], old = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t, x, y) { at.push([t, x, y, this.measureText(t).width]); return old.call(this, t, x, y); }; await card(); CanvasRenderingContext2D.prototype.fillText = old; return at.filter((a) => a[1] === 190); });
ok("15차 그림의 편지 글이 편지지 안에 들어감", fit15.length > 6 && fit15.every(([, x, y, w]) => y < 1015 && x + w <= 1036), JSON.stringify(fit15.filter(([, x, y, w]) => y >= 1015 || x + w > 1036)));
l15 = await act15(null, "dog");
ok("15차 고르지 않았으면 집사를 탓하지 않음", l15.title === "AI가 말한 화분에 대한 경고" && l15.from === "개" && !l15.fact.includes("집사는"), JSON.stringify(l15));
p = await open("/");
ok("15차 심사 전에는 편지에 정답이 비치지 않음", !(await shown(p, "#letter")));
for (const [what, init] of [["값이 오지 않으면", () => {}], ["센서가 없으면", () => { delete window.DeviceOrientationEvent; }]]) {
  p = await open("/", {}, (p) => p.addInitScript(init));
  await start(p);
  await p.waitForFunction(() => document.querySelector("#now .because")?.textContent.includes("지금은 기울이기를 쓸 수 없어요"), null, { timeout: 6000 }).catch(() => {});
  ok(`15차 기울기 ${what} 단추로 고르라고 알리고 단추로 됨`, (await text(p, "#now")).includes("단추로 골라 주세요") && (await pick(p, "#yes"), await p.evaluate(() => picks[0] === true)));
}

// ---------- 23차: 손님에게 보내는 선물 안내장 ----------
p = await open("/");
ok("23차 심사 전에는 안내장에 정답이 비치지 않음", !(await shown(p, "#invite")));
const first23 = await p.evaluate(async () => { const d = new DOMParser().parseFromString(await (await fetch(location.href)).text(), "text/html"); return ["#i-no", "#i-yes"].map((s) => d.querySelector(s).textContent); });
await p.evaluate(() => done());
ok("23차 첫 HTML과 화면의 안내장 목록이 같음", JSON.stringify(first23) === JSON.stringify([await text(p, "#i-no"), await text(p, "#i-yes")]), JSON.stringify(first23));
for (const who of ["cat", "dog", "both"]) for (const name of ["", "<img src=x onerror=hacked=1>"]) {
  const r = await p.evaluate(async ([who, name]) => {
    const out = [], C = CanvasRenderingContext2D.prototype, old = [C.fillText, C.roundRect]; me.name = name.slice(0, 12); host = who;
    for (const o of $("#pq").options) {
      $("#pq").value = o.value; ready(); done();
      const c = guide(), t = guideText(), at = [], boxes = []; C.fillText = function (s, x, y, ...z) { const w = this.measureText(s).width; at.push([s, this.textAlign === "right" ? x - w : this.textAlign === "center" ? x - w / 2 : x, y, w, parseFloat(this.font.match(/([\d.]+)px/)[1])]); return old[0].call(this, s, x, y, ...z); }; C.roundRect = function (x, y, w, h, k) { boxes.push(y + h); return old[1].call(this, x, y, w, h, k); };
      const blob = await guideCard(); [C.fillText, C.roundRect] = old; const vet = at.find((a) => a[0] === INV.vet);
      out.push({ q: o.value, size: blob.size, safe: c.welcome.every((w) => w[1].status === "not_toxic") && c.leave.some((w) => w[0] === "초콜릿"), lily: t.includes("백합"), ask: t.includes(INV.ask[who]), in: at.every(([, x, , w]) => x >= 0 && x + w <= 1080), small: Math.min(...at.map((a) => a[4])), vet: vet[2] - vet[4] * 0.85 - Math.max(...boxes.slice(1)) });
    }
    return { out, hacked: window.hacked, img: $$("#invite img").length };
  }, [who, name]);
  ok(`23차 안내장 ${r.out.length}장: 환영은 비독성만, 초콜릿은 늘 있음, 백합은 고양이만, 그림의 글이 안 넘치고 안 겹침 (${who}, 이름 ${name.length}자)`, r.out.length >= 12 && !r.hacked && !r.img && r.out.every((x) => x.size > 20000 && x.safe && x.lily === (who !== "dog") && x.ask && x.in && x.vet >= 0 && x.small >= 18), JSON.stringify(r.out.filter((x) => !(x.size > 20000 && x.safe && x.lily === (who !== "dog") && x.ask && x.in && x.vet >= 0 && x.small >= 18)).slice(0, 2)));
}
p = await open("/");
await p.evaluate(() => done());
await p.waitForTimeout(700);
await p.tap("#guide");
await p.waitForFunction(() => document.querySelector("#sheet").open);
const alt23 = await p.getAttribute("#sheet img", "alt");
await p.tap("#shut");
await p.tap("#card");
await p.waitForFunction(() => document.querySelector("#sheet").open);
ok("23차 안내장을 연 뒤에도 내용증명 단추는 내용증명을 보냄", alt23.startsWith("[선물 안내장]") && (await p.getAttribute("#sheet img", "alt")).includes("내용증명을 보냈어요"));

// ---------- 8차: 휴대폰에서 손에 쥐고 쓰기 ----------
const box8 = (p, s) => p.evaluate((s) => { const r = document.querySelector(s).getBoundingClientRect(); return { top: r.top, bottom: r.bottom, height: r.height }; }, s);
/** 단추의 네 귀퉁이와 가운데에 다른 글자나 그림이 올라와 있지 않은지 */
const clear8 = (p, s) => p.evaluate((s) => { const el = document.querySelector(s), r = el.getBoundingClientRect(); return [[0.05, 0.2], [0.95, 0.2], [0.5, 0.5], [0.05, 0.8], [0.95, 0.8]].every(([x, y]) => el.contains(document.elementFromPoint(r.left + r.width * x, r.top + r.height * y))); }, s);
const PHONES = [[320, 568], [360, 740], [375, 667], [390, 664], [390, 844], [412, 915], [430, 932]];
for (const [w, h] of PHONES) for (const key of [`cat/${WEEK}/${PLANTS[0]}`, `both/${WEEK}/${PLANTS[2]}`]) {
  p = await open(`/#party=${key}`, { viewport: { width: w, height: h } });
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(150);
  const at = [], foot = [], free = [];
  const look = async (big, low) => { const a = await box8(p, big); at.push(a); foot.push(h - (await box8(p, low)).bottom); free.push(await clear8(p, big), await clear8(p, low), await clear8(p, ".now")); };
  await look("#no", "#pq");
  const share = (await box8(p, "#stage")).height / h;
  await start(p);
  await look("#no", "#skip");
  await pick(p);
  await p.waitForSelector("#now .seal");
  await look("#next", "#skip");
  await p.tap("#skip");
  await p.waitForSelector("#party[data-step=done]");
  await p.waitForTimeout(600);
  await look("#card", "#more");
  foot.push(h - (await box8(p, "#toguess")).bottom);
  const move = Math.max(...at.map((a) => a.top)) - Math.min(...at.map((a) => a.top));
  ok(`8차 큰 단추가 세 단계에서 같은 자리, 52px 이상, 아래 12px 이상, 겹침 없음 (${w}x${h}, ${key.split("/")[0]})`, at.length === 4 && move <= 2 && at.every((a) => a.height >= 52) && foot.every((f) => f >= 11.5) && free.every(Boolean), JSON.stringify({ move: +move.toFixed(1), foot: foot.map(Math.round), free }));
  if (h === 844) ok("8차 390x844 시작 전 장면이 화면 높이의 45% 이상", share >= 0.45, `${(share * 100).toFixed(1)}%`);
  await p.evaluate(() => document.querySelector("#found-out").scrollIntoView({ behavior: "instant" }));
  ok(`8차 집들이를 벗어나면 단추가 따라오지 않음 (${w}x${h})`, (await box8(p, "#card")).bottom < 0);
  await p.context().close();
}
p = await open("/");
ok("8차 노치 화면까지 쓰는 viewport", (await p.getAttribute("meta[name=viewport]", "content")).includes("viewport-fit=cover"));
ok("8차 시작 전 첫 화면에 이름 칸이 없음", !(await shown(p, "#petname")));

// 모든 손님의 판정이 카드 안에 들어가고, 카드의 높이는 그대로다
for (const w of [320, 360, 390]) {
  p = await open("/", { viewport: { width: w, height: 740 } });
  await start(p);
  const cards = await p.evaluate(() => {
    turn++; // 저절로 넘어가지 않게 멈춘다
    picks = [true]; // 맞혔는지까지 붙은 가장 긴 글
    const now = document.querySelector("#now"), out = [];
    for (const r of P.rounds) for (const ps of Object.values(r.q)) for (const x of ps) for (const step of [0, 1]) { const v = visit(x); tell(v, 0, step ? v.place : undefined); out.push([now.offsetHeight, now.scrollHeight <= now.clientHeight, v.name]); }
    return out;
  });
  ok(`8차 판정 카드: 손님 72번의 글이 다 들어가고 높이가 같음 (${w}px)`, cards.length === 144 && cards.every((c) => c[1] && c[0] === cards[0][0]), JSON.stringify(cards.filter((c) => !c[1]).slice(0, 4)));
}

/** 손가락으로 민다. 실제 터치 이벤트라 touch-action과 스크롤도 그대로 따른다 */
const swipe8 = async (p, dx, dy) => {
  const c = await p.context().newCDPSession(p), s = await p.locator("#stage").boundingBox(), x = s.x + s.width * 0.6, y = s.y + s.height * 0.6;
  await c.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
  for (let i = 1; i <= 8; i++) { await c.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: x + (dx * i) / 8, y: y + (dy * i) / 8 }] }); await p.waitForTimeout(12); }
  await c.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
};
const turn8 = async (p) => (await p.locator("#now .nth b").textContent())[0];
p = await open("/");
await start(p);
await p.evaluate(() => { const t = window.setTimeout; window.setTimeout = (f, ms, ...z) => (ms === 1300 || ms === 2000 ? 0 : t(f, ms, ...z)); }); // 저절로 넘어가지 않게
ok("8차 처음 한 번은 미는 법을 알려 줌", (await text(p, "#swipe")) === "← 돌려보내기 | 받아 주기 →");
await pick(p);
await p.waitForSelector("#now .seal");
await swipe8(p, 160, 0);
await p.waitForTimeout(150);
const right8 = await turn8(p);
await swipe8(p, -20, 0);
await p.waitForTimeout(150);
const little8 = await turn8(p);
ok("8차 오른쪽으로 밀거나 조금만 밀면 넘어가지 않음", right8 === "1" && little8 === "1", right8 + little8);
p = await open("/");
await p.evaluate(() => { const t = window.setTimeout; window.setTimeout = (f, ms, ...z) => (ms === 1300 || ms === 2000 ? 0 : t(f, ms, ...z)); }); // 저절로 넘어가지 않게
await start(p);
await pick(p);
await p.waitForSelector("#now .seal");
await p.waitForTimeout(400);
await swipe8(p, -160, 20);
await p.waitForFunction(() => document.querySelector("#now .nth b").textContent[0] === "2", null, { timeout: 5000 }).catch(() => {});
ok("8차 왼쪽으로 밀면 다음 손님", (await turn8(p)) === "2" && !(await shown(p, "#swipe")));
p = await open("/");
await start(p);
await p.waitForTimeout(400);
await swipe8(p, -60, -200);
await p.waitForTimeout(250);
ok("8차 세로로 밀면 넘어가지 않고 화면이 내려감", (await turn8(p)) === "1" && (await p.evaluate(() => scrollY)) > 60, `${await p.evaluate(() => scrollY)}px`);
await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
await p.tap("#more");
ok("8차 미는 법은 두 번째 심사부터 나오지 않음", (await p.getAttribute("#party", "data-step")) === "play" && !(await shown(p, "#swipe")));
await swipe8(p, -160, 0);
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
await swipe8(p, -160, 0);
ok("8차 심사 중이 아니면 밀어도 그대로", (await p.getAttribute("#party", "data-step")) === "done");

p = await open("/", { isMobile: false, hasTouch: false });
await p.waitForTimeout(400);
await p.focus("#no");
await p.keyboard.press("Enter");
ok("13차 키보드: 첫 화분을 고르면 초점이 '다음 손님'으로", (await p.evaluate(() => document.activeElement.id)) === "next");
await p.waitForTimeout(400);
await p.keyboard.press("Enter");
await p.waitForSelector("#now .seal");
ok("11차 키보드: 고르면 초점이 '다음 손님'으로", (await p.evaluate(() => document.activeElement.id)) === "next");
await p.waitForTimeout(400);
await p.keyboard.press("Enter");
await p.waitForTimeout(250);
ok("8차 키보드로도 다음 손님", (await turn8(p)) === "2");
for (let i = 0; i < 60 && (await p.getAttribute("#party", "data-step")) === "play"; i++) { await p.keyboard.press("Enter"); await p.waitForTimeout(90); }
await p.waitForSelector("#party[data-step=done]");
ok("8차 끝나는 순간 눌러도 '결과 보내기'가 잘못 열리지 않음", !(await shown(p, "#sheet")) && (await p.evaluate(() => document.activeElement.id)) === "card");

p = await open("/", { isMobile: false, hasTouch: false });
await start(p);
const press8 = await p.locator("#no").boundingBox();
await p.waitForTimeout(600);
await p.mouse.move(press8.x + 60, press8.y + 30);
await p.mouse.down();
// 검사용 브라우저는 화면을 0.1초 넘게 걸려 그릴 때가 있어, 정한 때에 한 번 재지 않고 2초 안에 그 자리에 오는지 본다
const at8 = (y) => p.waitForFunction((y) => Math.abs(document.querySelector("#no").getBoundingClientRect().top - y) < 0.5, y, { timeout: 2000 }).then(() => true, () => false);
const down8 = await at8(press8.y + 4);
await p.mouse.move(5, 5);
await p.mouse.up();
ok("8차 누르고 있으면 단추가 4px 내려앉고, 떼면 돌아옴", down8 && (await at8(press8.y)), String(down8));

// 먹은 것을 확인하러 내려간 사람을 심사가 끝났다고 끌어올리지 않는다
p = await open("/");
await start(p);
await p.tap(".now");
await sendAll(p);
await p.waitForSelector("#party[data-step=done]", { timeout: 30000 });
await p.waitForTimeout(700);
ok("8차 '벌써 먹었어요'를 보는 동안 심사가 끝나도 화면이 그대로", Math.abs((await box8(p, "#ate")).top) < 60);

// 결과에서 이름 적기, 다음 회 예상
p = await open("/");
await start(p);
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
await p.fill("#petname", "<b>나비</b>");
ok("8차 결과에서 이름을 적으면 문장이 바뀌고 글자로만 들어감", (await text(p, "#line")).startsWith("<b>나비</b>가 화분 6개 중") && (await p.locator("#line b").count()) === 0);
ok("8차 다음 회 단추에 다음 측정일", /^12월 27일쯤 측정\s*다음 회 찍어 두기$/.test(await text(p, "#toguess")), await text(p, "#toguess"));
await p.tap("#toguess");
await p.waitForFunction(() => { const y = Math.round(document.querySelector("#guess").getBoundingClientRect().top), same = y === window.lastY; window.lastY = y; return same && y < 140; }, null, { polling: 120, timeout: 6000 }).catch(() => {}); // 홈이 길어져 내려가는 데 1.5초쯤 걸린다. 멈춘 뒤에 잰다. 기준은 그대로다
const g8 = await box8(p, "#guess");
ok("8차 결과에서 예상 칸으로 이동", g8.top >= 40 && g8.top < 140, JSON.stringify(g8));
await p.tap("[data-guess=gpt]");
ok("8차 찍은 손님이 결과 자리에도 보임", (await text(p, "#toguess")).includes("GPT를 찍었어요"));
await p.reload();
await start(p);
await p.tap("#skip");
ok("8차 다시 열어도 찍은 손님이 보임", (await text(p, "#toguess")).includes("GPT를 찍었어요"));
for (const days of [6, 8, 15]) {
  p = await open("/", {}, (p) => p.clock.setFixedTime(new Date(new Date(WEEK + "T09:00:00").getTime() + days * 864e5)));
  const got = await p.evaluate(() => [[...document.querySelectorAll("[data-next]")].map((e) => e.textContent), document.querySelector("#ics").textContent, Date.now()]);
  const [, m, d] = /(\d+)월 (\d+)일/.exec(got[0][0]), day = new Date(got[2]);
  day.setHours(0, 0, 0, 0);
  const far = (new Date(day.getFullYear() + (+m < day.getMonth() + 1), m - 1, +d) - day) / 864e5;
  ok(`8차 측정 ${days}일 뒤에도 지난 날짜를 적지 않고, 캘린더와 같은 날 (${got[0][0]})`, got[0].length >= 3 && new Set(got[0]).size === 1 && got[1].includes(got[0][0]) && far > 0 && far <= 7, JSON.stringify(got));
}
p = await open("/", { reducedMotion: "reduce" });
await start(p);
ok("8차 움직임 줄이기: 단추에 움직임이 없음", (await p.evaluate(() => getComputedStyle(document.querySelector("#card")).transitionProperty)) === "none" || (await p.evaluate(() => getComputedStyle(document.querySelector("#card")).transitionDuration)).startsWith("0s"));

// ---------- 11차: 내가 먼저 심사하기 ----------
const TILTS = { permissions: ["accelerometer", "gyroscope"] };
/** 폰을 옆으로 deg만큼 돌린 센서 값을 ms 동안 보낸다. beta는 폰을 세운 정도 */
const lean = async (p, deg, ms = 200, beta = 40) => { for (let t = 0; t <= ms; t += 40) { await p.evaluate(([deg, beta]) => { const r = Math.PI / 180, g = Math.asin(Math.max(-1, Math.min(1, Math.sin(deg * r) / Math.cos(beta * r)))) / r; dispatchEvent(new DeviceOrientationEvent("deviceorientation", { alpha: 0, beta, gamma: g })); }, [deg, beta]); await p.waitForTimeout(40); } };
const state = (p) => p.evaluate(() => ({ asking, picks: [...picks], n: ($("#now .nth b") || { textContent: "" }).textContent, now: $("#now").innerText.replace(/\s+/g, " ") }));
for (const [deg, want, base11] of [[-30, false, 0], [30, true, 0], [-10, false, 20], [45, true, 15]]) {
  p = await open("/", TILTS);
  await start(p);
  await p.waitForTimeout(1600);
  await lean(p, base11, 80);
  await lean(p, base11 + Math.sign(deg - base11) * 15, 300);
  const little = await state(p);
  await lean(p, deg, 240);
  await p.waitForSelector("#now .seal", { timeout: 2000 }).catch(() => {});
  const got = await state(p);
  ok(`11차 기울이기: 기준 ${base11}도에서 ${deg}도면 ${want ? "받아 주기" : "돌려보내기"}, 15도로는 그대로`, little.asking && !little.picks.length && got.picks.length === 1 && got.picks[0] === want && got.now.includes(want ? "빗나갔어요" : "맞혔어요"), JSON.stringify([little, got]));
}
await p.waitForFunction(() => document.querySelector("#now .nth")?.textContent.startsWith("2"));
await p.waitForTimeout(1500);
await lean(p, 45, 400);
const stuck = await state(p);
ok("11차 기울인 채로 있으면 다음 손님을 고르지 않고 세우라고 알림", stuck.asking && stuck.picks.length === 1 && stuck.now.includes("바로 세우면"), JSON.stringify(stuck));
await lean(p, 15, 80);
await lean(p, -15, 240);
ok("11차 세웠다가 기울이면 두 번째 손님을 고름", (await state(p)).picks.join() === "true,false", JSON.stringify(await state(p)));
await p.tap("#skip");
await p.waitForSelector("#party[data-step=done]");
await lean(p, 45, 240);
ok("11차 끝나면 센서를 읽지 않고, 결과에 내가 맞힌 수", (await state(p)).picks.length === 2 && /나는 2개 중 [01]개 맞혔어요/.test(await text(p, "#rest")), await text(p, "#rest"));
ok("11차 폰을 세우거나 눕혀도 기운 각도가 같음", await p.evaluate(() => { const at = (b, g) => Math.round(leanOf(b, g)); return at(0, 30) === 30 && at(60, 90) === 30 && at(60, -90) === -30 && at(90, 10) === 0 && at(0, 0) === 0; }));
p = await open("/", {}, (p) => p.addInitScript(() => { window.asked11 = 0; DeviceOrientationEvent.requestPermission = async () => { window.asked11++; return "denied"; }; }));
const load11 = await p.evaluate(() => asked11);
await start(p);
await p.waitForTimeout(1600);
await lean(p, 0, 80); await lean(p, -40, 240);
ok("15차 센서를 거절하면 단추로 고르라고 알림", (await state(p)).now.includes("지금은 기울이기를 쓸 수 없어요. 단추로 골라 주세요."), (await state(p)).now);
ok("11차 센서를 거절하면 기울여도 그대로이고 단추로는 됨, 시작 전에는 묻지 않음", load11 === 0 && (await p.evaluate(() => asked11)) === 1 && (await state(p)).asking && (await pick(p, "#yes"), (await state(p)).picks[0] === true));
p = await open("/");
await start(p);
await p.waitForTimeout(500);
await swipe8(p, 160, 0);
await p.waitForTimeout(100);
ok("11차 오른쪽으로 밀면 받아 주기", (await state(p)).picks[0] === true);
p = await open("/");
await start(p);
await p.waitForTimeout(500);
await p.evaluate(() => { $("#no").click(); $("#yes").click(); });
await p.waitForSelector("#now .seal");
await p.evaluate(() => $("#next").click());
ok("11차 두 번 눌러도 첫 판정만 남고 판정을 건너뛰지 않음", (await state(p)).picks.join() === "false" && (await state(p)).n === "1 / 6");

// ---------- 13차: 첫 화면에서 바로 고르기 ----------
for (const [w, h] of [[320, 568], [390, 664], [390, 844], [1280, 900]]) {
  p = await open("/", { viewport: { width: w, height: h }, isMobile: w < 700, hasTouch: true });
  await p.waitForTimeout(500);
  ok(`13차 첫 화면에 묻는 말과 두 단추가 보임 (${w}x${h})`, (await text(p, "#first b")) === "Claude가 권한 아레카야자, 받을까요?" && (await bottom(p, "#yes")) <= h && (await bottom(p, "#no")) <= h && (await p.evaluate(() => [...document.querySelectorAll("#first b, #first small")].every((e) => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects().length === 1; }))), await text(p, "#first"));
  await p.tap("#yes");
  await p.waitForSelector("#now .seal", { timeout: 4000 });
  const one = await p.evaluate(() => [[...picks], $("#now .nth").textContent, $("#now .what").textContent, asking]);
  ok(`13차 한 번 누르면 첫 화분의 정답까지 나옴 (${w}x${h})`, one[0].join() === "true" && one[1].startsWith("1 / 6") && one[1].includes("맞혔어요") && one[2] === "아레카야자" && !one[3], JSON.stringify(one));
  await p.waitForFunction(() => document.querySelector("#now .nth")?.textContent.startsWith("2"));
  ok(`13차 둘째 손님부터는 다시 물음 (${w}x${h})`, await p.evaluate(() => asking && picks.length === 1));
  await p.context().close();
}
p = await open("/", { reducedMotion: "reduce" });
await p.waitForTimeout(500);
await p.tap("#no");
ok("13차 움직임 줄이기: 고른 하나만 세고 바로 결과", (await p.getAttribute("#party", "data-step")) === "done" && (await text(p, "#rest")).includes("나는 1개 중 0개 맞혔어요"), await text(p, "#rest"));
p = await open("/#party=cat/2026-12-13/plants-indoor-air-quality-ko");
p = await open("/", TILTS);
await start(p); await p.waitForTimeout(1600); await lean(p, 0, 80); await lean(p, -14, 120);
ok("13차 기울이는 쪽 단추만 밝게", await p.evaluate(() => getComputedStyle($("#yes")).opacity === "0.35" && getComputedStyle($("#no")).opacity === "1"));
await lean(p, 0, 80);
ok("13차 세우면 두 단추 모두 밝게", await p.evaluate(() => getComputedStyle($("#yes")).opacity === "1" && getComputedStyle($("#no")).opacity === "1"));
p = await open("/#party=cat/2026-12-13/plants-indoor-air-quality-ko");
ok("13차 질문을 바꿔도 화분을 든 첫 손님을 물음", await p.evaluate(() => { const i = vs.findIndex((v) => v.item); return $("#first b").textContent.includes(vs[i].name) && list.children[i].classList.contains("asked") && $$(".guest.asked").length === 1; }));

// ---------- 14차: 식물별 원문과 캘린더 ----------
for (const w of [320, 390, 1280]) {
  p = await open("/", { viewport: { width: w, height: 844 }, reducedMotion: "reduce" });
  const same = () => p.evaluate(() => { const a = [...document.querySelectorAll("#potsrc a")]; return a.length === new Set(vs.filter((v) => v.item).map((v) => v.item.id)).size && a.every((e) => e.href.startsWith("https://www.genrank.com/ko-kr/e/")); });
  ok(`14차 처음 질문의 식물마다 원문 링크 (${w})`, await same());
  await p.selectOption("#pq", "2026-12-20/houseplants-easiest-care-ko");
  ok(`14차 질문을 바꾸면 식물 링크도 바뀜 (${w})`, (await same()) && (await text(p, "#potsrc")).includes("스투키"), await text(p, "#potsrc"));
  await start(p, true); if (await shown(p, "#skip")) await p.click("#skip"); await p.waitForSelector("#party[data-step=done]");
  ok(`14차 결과 아래 캘린더에 넣기, 넘침 없음 (${w})`, (await shown(p, "#one [data-ics]")) && (await p.evaluate(() => new URL($("#one [data-ics]").href).pathname.endsWith("/next.ics") && $("#one [data-ics]").innerText === "다음 회 캘린더에 넣기" && document.documentElement.scrollWidth <= innerWidth)), await text(p, "#one [data-ics]"));
  await p.context().close();
}
p = await open("/", { reducedMotion: "reduce" }, (p) => p.clock.setFixedTime(new Date("2026-12-30T03:00:00Z")));
await start(p); if (await shown(p, "#skip")) await p.click("#skip"); await p.waitForSelector("#party[data-step=done]"); await p.waitForTimeout(300);
ok("14차 자료가 오래되면 캘린더 날짜도 다음 일요일", (await p.evaluate(async () => (await (await fetch($("#one [data-ics]").href)).text()).includes("DATE:20270103"))) && (await text(p, "#toguess")).includes("1월 3일"), await text(p, "#one [data-ics]"));

// ---------- 12차: 가로로 든 폰, 내 기록 ----------
p = await open("/");
ok("12차 가로로 들어도 화면의 왼쪽 오른쪽으로 잼", await p.evaluate(() => { const at = (...x) => Math.round(leanOf(...x)); return at(30, 0, 90) === 30 && at(-30, 0, 90) === -30 && at(30, 0, 270) === -30 && at(0, 30, 180) === -30 && at(0, 30, 0) === 30 && at(0, 50, 90) === 0; }));
p = await open("/");
const small12 = () => text(p, "#first small");
ok("12차 회차 셋의 질문 12개를 모두 고를 수 있음", (await p.locator("#pq option").count()) === 12 && (await p.locator("#pq optgroup").count()) === 3);
ok("12차 처음 온 사람에게는 고르는 법", (await small12()) === "잘못 받으면 내용증명이 와요. 다음부턴 폰을 기울여도 돼요");
await start(p); await sendAll(p); await p.waitForSelector("#party[data-step=done]");
const hit12 = await p.evaluate(() => vs.filter((v, i) => i in picks && picks[i] === (v.place === "in")).length);
await p.reload();
ok("12차 다시 열면 내 기록과 남은 질문 수", (await small12()) === `내 기록 6개 중 ${hit12}개, 3회는 질문 3개 남음`, await small12());
await start(p); await sendAll(p); await p.waitForSelector("#party[data-step=done]"); await p.reload();
ok("12차 같은 질문을 다시 해도 기록이 불어나지 않음", (await small12()).startsWith("내 기록 6개 중"), await small12());
await start(p); await p.tap("#skip"); await p.waitForSelector("#party[data-step=done]"); await p.reload();
ok("12차 고르지 않고 건너뛰면 기록이 그대로", (await small12()).startsWith("내 기록 6개 중"), await small12());
for (const [w, h] of [[320, 568], [390, 844]]) { await p.setViewportSize({ width: w, height: h }); ok(`12차 기록이 붙어도 시작 단추가 넘치지 않음 (${w}px)`, await p.evaluate(() => { const b = document.querySelector("#first"), t = b.querySelector("small"), r = document.createRange(); r.selectNodeContents(t); return r.getClientRects().length === 1 && r.getBoundingClientRect().width < b.clientWidth; })); }
await p.evaluate(() => localStorage.setItem("daengnyang", JSON.stringify({ list: [], mine: { a: "x", b: [9, 1], c: [1, 2, 3], d: [-1, 2] } })));
await p.reload();
ok("12차 저장된 기록이 망가져도 처음처럼 열림", (await small12()) === "잘못 받으면 내용증명이 와요. 다음부턴 폰을 기울여도 돼요");

// 화분을 건네고 돌려받는 순간에 둘로 보이거나 사라지지 않는다
p = await open("/");
ok("건네는 화분은 바로 숨고, 돌려받으면 바로 보임", (await p.evaluate(() => {
  const li = document.querySelector(".guest"), see = () => getComputedStyle(li.querySelector(".hold")).visibility, out = [see()];
  li.classList.add("gave"); out.push(see());
  li.classList.remove("gave"); out.push(see());
  return out.join();
})) === "visible,hidden,visible");

// 파일 하나를 못 받으면 조용히 멈추지 않는다. 일부러 끊으므로 JS 오류를 세는 open()은 쓰지 않는다
for (const file of ["messages.js", "judge.js", "site.js", "party.js"]) {
  p = await (await b.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await p.route(`**/${file}`, (r) => r.abort("connectionreset"));
  await p.goto(base + "/");
  ok(`${file}을 못 받으면 알리고, 눌러도 안 되는 시작 단추를 숨김`, (await shown(p, "#broken")) && !(await shown(p, "#no")) && (await shown(p, "#line")));
  await p.unroute(`**/${file}`);
  await p.click("#broken button");
  await p.waitForLoadState();
  ok(`${file}: 다시 시도하면 돌아옴`, !(await shown(p, "#broken")) && (await shown(p, "#no")));
}

console.log(`${n}개 중 ${n - bad}개 통과`);
await b.close();
process.exit(bad ? 1 : 0);
