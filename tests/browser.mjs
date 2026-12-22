// 브라우저에서 실제로 눌러 보는 확인. 서버를 띄운 뒤: node tests/browser.mjs [주소]
import { createRequire } from "module";
const { chromium } = createRequire(process.env.PLAYWRIGHT_ROOT || import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:8000";
const b = await chromium.launch();
let bad = 0, n = 0;
const ok = (name, pass, extra = "") => { n++; if (!pass) bad++; console.log(pass ? "통과" : "실패", name, extra); };
const open = async (path = "/", opt = {}, before) => {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: "ko-KR", ...opt });
  const p = await ctx.newPage();
  p.on("pageerror", (e) => ok("JS 오류 없음", false, e.message));
  if (before) await before(p, ctx);
  await p.goto(base + path);
  return p;
};
const shown = (p, s) => p.locator(s).isVisible();
const INDEX = "**/data/index.json";
const MY = "#mylist li:not([aria-hidden])";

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
  ok(`측정 ${days}일 뒤 지난 자료 안내 ${want ? "보임" : "없음"} ${path}`, (await shown(p, "#old")) === want && (path !== "/" || (await shown(p, "#wk")) !== want));
}
p = await open("/");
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
const news = (await shown(p, "#news")) ? await p.locator("#news").innerText() : "";
ok("새 주: 새로 오른 것만 맨 위에", news.includes("몬스테라") && !news.includes("산세베리아"));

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
const COLD = "health-otc-best-cold-medicine-2", PAIN = "health-otc-best-pain-relief", CHOCO = "food-chocolate-best-dark-chocolate";
const text = (p, s) => p.locator(s).innerText();
const bottom = (p, s) => p.evaluate((s) => Math.max(...[...document.querySelectorAll(s)].map((e) => e.getBoundingClientRect().bottom)), s);
p = await open("/");
ok("고르기 전 문장이 첫 화면에", /이번 주 6개 중 \d개, 지난주 6개 중 \d개/.test(await text(p, S + ".big")) && /3번 측정\(12월 6·13·20일\)에서.*288개 중 동물을 말한 답은/.test((await text(p, ".claim")).replace(/\s+/g, " ")) && (await bottom(p, S + ".shelf .thing")) < 844);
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
ok("홈 길이 7,000px 이하(390px, 고른 뒤 모든 질문)", slugs.length === 5 && longest <= 7000, String(longest));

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
ok("A6 고르기 전에는 문장 없음", (await shown(p, "#nopet")) && !(await shown(p, "#script")) && !(await shown(p, "#copy")));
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
ok("B2 둘 다: 누가 먹었는지 고르기 전에는 문장 없음", (await shown(p, "#who")) && !(await shown(p, "#copy")));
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
ok("빈 목록에는 빈 선반, 보내기는 못 누름", (await p.locator("#mylist .trace").count()) === 4 && (await p.locator("#sendlist").isDisabled()));
ok("새 이름은 고르기 전 3개까지", (await p.locator("[data-fresh] li:visible").count()) === 3);
for (const who of ["cat", "dog"]) {
  await p.tap(`.pet[data-pet=${who}]`);
  const hit = +(await text(p, "#week [data-weekhit]")), rest = +((await text(p, "[data-freshrest]")).match(/\d+/) || [0])[0];
  ok(`새 이름 수가 고른 동물에 맞음 (${who})`, hit > 0 && hit === (await p.locator("[data-fresh] li:visible").count()) + rest && (await text(p, "#wk")).includes(`${hit}개`), `${hit}`);
}
await p.fill("#s", "호야");
await p.tap("#found .save");
ok("담으면 보내기를 누를 수 있음", (await p.locator(MY).count()) === 1 && !(await p.locator("#sendlist").isDisabled()));
for (const who of ["#cat-4", "#dog-30", "#cat-4+dog-5"]) {
  p = await open("/" + who);
  await p.waitForTimeout(300);
  const [a, b] = [await text(p, S + ".instead"), await text(p, ".groups:not([data-later]) .g-stay .count")];
  ok(`'대신'과 목록의 수가 같음 (${who})`, 2 + +(a.match(/외 (\d+)가지/) || [0, 0])[1] === +b);
  ok(`'외 1가지'로 하나만 숨기지 않음 (${who})`, !(await p.$$eval(".over", (e) => e.some((x) => !x.hidden && x.textContent === "외 1가지"))));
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

console.log(`${n}개 중 ${n - bad}개 통과`);
await b.close();
process.exit(bad ? 1 : 0);
