// 고르기, 다시 나누기, 저장만 맡는다. 내용은 전부 HTML에 이미 있다.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const UP = document.documentElement.dataset.up;
const DATA = JSON.parse($("#data").textContent);
const DEFAULT_KG = { cat: 4, dog: 5 };
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

let index = null; // data/index.json. 홈에서 검색과 우리 집 목록에 쓴다
const itemOf = (id) => DATA.items[id] || (index && index.items.find((i) => i.id === id));
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const inRange = (a, kg) => Number.isFinite(kg) && kg >= RANGE[a][0] && kg <= RANGE[a][1];

function toast(text) {
  $("#toast").textContent = text;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => ($("#toast").textContent = ""), 3500);
}

// ---------- 저장 ----------
let canStore = true;
let me = { pet: null, kg: { ...DEFAULT_KG }, sure: {}, week: null, list: [], name: "", guess: null, tally: null, mine: {} };
try {
  const old = JSON.parse(localStorage.getItem("daengnyang") || "null");
  if (old && Array.isArray(old.list)) {
    me = { ...me, ...old, kg: { ...DEFAULT_KG }, sure: {} };
    me.name = typeof old.name === "string" ? old.name.slice(0, 12) : "";
    if (!old.guess || typeof old.guess.week !== "string") me.guess = null;
    if (!Array.isArray(old.tally)) me.tally = null;
    me.mine = Object.fromEntries(Object.entries(old.mine || {}).filter(([, x]) => Array.isArray(x) && x.length === 2 && x.every((n) => Number.isInteger(n) && n >= 0) && x[0] <= x[1]));
    for (const a in PET) if (old.kg && inRange(a, old.kg[a])) { me.kg[a] = old.kg[a]; me.sure[a] = !!(old.sure && old.sure[a]); }
  }
  localStorage.setItem("daengnyang", JSON.stringify(me));
} catch (e) { canStore = false; }

function keep() {
  try { localStorage.setItem("daengnyang", JSON.stringify(me)); } catch (e) { canStore = false; }
  if ($("#s-blocked")) $("#s-blocked").hidden = canStore;
}

// ---------- 지금 고른 것 ----------
const wrong = {}; // 범위를 벗어난 몸무게를 넣은 동물. 고칠 때까지 계산하지 않는다
let ate = null; // 둘 다 키울 때 먹은 동물
let sureMuch = false; // 먹은 양을 사람이 직접 넣었거나 맞다고 했는지. 몸무게는 me.sure에 적는다
const chosen = () => (!me.pet ? [] : me.pet === "both" ? ["cat", "dog"] : [me.pet]);
/** 계산에 쓸 [동물, 몸무게]. 고르지 않았거나 몸무게가 틀렸으면 null. */
const pets = () => { const c = chosen(); return c.length && !c.some((a) => wrong[a]) ? c.map((a) => [a, me.kg[a]]) : null; };
const label = (ps) => ps.map(([a, kg]) => `${num(kg)}kg ${PET[a]}`).join("와 ");
const basis = () => pets() || Object.entries(DEFAULT_KG);

/** 먹은 양 칸의 값. 비었거나 말이 안 되면 null. */
function amount() {
  const n = $("#much").value === "" ? NaN : +$("#much").value;
  return n > 0 && n <= 1000 ? n : null;
}
const pageAmount = () => ($("[data-amount]") ? amount() : undefined);

function toggleSave(id) {
  const has = me.list.some((x) => x.id === id);
  me.list = has ? me.list.filter((x) => x.id !== id) : [...me.list, { id, week: DATA.week }];
  me.week = me.week || DATA.week;
  keep();
  toast(has ? "우리 집 목록에서 뺐습니다." : canStore ? "우리 집 목록에 담았습니다." : MSG.unsaved.say);
  saveButtons();
  renderMy();
}

function saveButtons() {
  $$("[data-save]").forEach((b) => {
    if (b.closest("#mylist")) return;
    const on = me.list.some((x) => x.id === b.dataset.save);
    b.setAttribute("aria-pressed", on);
    b.textContent = on ? "담음, 누르면 빼기" : "우리 집에 있어요";
  });
}

// ---------- 선반과 바닥 ----------
const art = (name, cls) => `<svg class="art ${cls || ""}" viewBox="${$("#a-" + name).getAttribute("viewBox")}" aria-hidden="true"><use href="#a-${name}"/></svg>`;

/** 사람이 넣거나 맞다고 하지 않은 몸무게와 양으로 계산했으면 결과 옆에 밝힌다. much는 미리 채워 둔 약의 양. */
function assumed(ps, much) {
  const guess = ps.filter(([a]) => !me.pet || !me.sure[a]), kgs = guess.map(([a, kg]) => `${ps.length > 1 ? `${PET[a]} ` : ""}${num(kg)}kg`);
  if (!guess.length && !much) return "";
  const text = much ? `${josa([...kgs, much].join(", "), "으로/로")} 가정.` : `${kgs.join(", ")}은 임시값이에요.`;
  return `<p class="assume">${text}${guess.length ? " 실제 몸무게로 바꿔 주세요." : ""}</p>`;
}

/** 선반 위의 결과 문장. 계산한 이름이 하나도 없으면 기준 얘기를 하지 않고, 일부만 계산했으면 몇 가지 중인지 밝힌다. */
function headline(scene, seen, ps) {
  const n = (f) => seen.filter(f).length, kind = scene.dataset.kind, c = DATA.ref.choco, total = +scene.dataset.total, left = +scene.dataset.unchecked;
  const mixed = scene.hasAttribute("data-mixed"), cat = ps.some(([a]) => a === "cat"), choco = kind === "chocolate" && !mixed;
  const rest = left ? `${kind === "plant" ? "자료에 없어 " : ""}확인 안 된 이름 ${left}개는 판정하지 못했어요.` : "", vet = "<b>수의사 검수 전.</b>";
  if (choco && cat && ps.length === 1) return `<p class="big long">${esc(c.head)}</p><p class="why">${vet} ${esc(c.rest)} ${rest}</p>`;

  // 몸무게로 계산했거나 식물 목록에서 찾은 것만 분모에 넣는다. 함량을 모르는 자일리톨, 파스 같은 것은 따로 적는다
  const counted = (x) => x.item.kind === kind && x.j.place !== "unknown", sum = n(counted), fell = n((x) => counted(x) && x.j.place === "fall");
  const at = (level) => n((x) => x.j.place !== "fall" && x.j.level === level), tilt = n((x) => x.j.place === "tilt"), [varies, lick, mild] = ["varies", "lick", "mild"].map(at);
  const xyl = n((x) => x.item.kind === "xylitol" && x.j.place === "fall"), named = n((x) => x.j.level === "named");
  const notes = [
    xyl && `이름에 자일리톨이 든 ${xyl}가지는 함량을 몰라 계산하지 못했지만, 개에게 위험해 떨어뜨렸어요.`,
    named && `이름에 마카다미아가 든 ${named}가지는 함량을 몰라 계산하지 못했지만, 개에게 위험해 떨어뜨렸어요.`,
    varies && `${varies}가지는 제품에 따라 위험한 성분이 들어 있어요. 포장을 확인하세요.`,
    lick && `${lick}가지는 핥거나 씹지 않게 치워 두세요.`,
    mild && `${mild}가지는 대체로 가벼운 배탈로 적혀 있지만 괜찮다는 뜻이 아니에요.`].filter(Boolean);
  const chocoWhy = !choco ? "" : cat ? "고양이에게도 주지 마세요. 기준 수치를 확인하지 못했을 뿐이에요." : fell ? "" : esc(c.head);
  const show = (big, mean, why, much) => `<p class="big${big.includes("<em>") ? "" : " long"}">${big}</p>${much === undefined ? "" : assumed(ps, much)}${mean ? `<p class="mean">${mean}</p>` : ""}<p class="why">${vet} ${why.filter(Boolean).join(" ")}</p>`;

  if (!sum) {
    if (notes.length) return show(notes[0], notes.slice(1).join(" "), ["몸무게로 계산한 이름은 없어요. 괜찮다는 뜻이 아니에요.", rest, chocoWhy]);
    const todo = mixed ? "성분표에서 자일리톨을 확인하세요." : choco ? `초콜릿이라면 주지 말고 포장의 카카오 %를 확인하세요.${scene.hasAttribute("data-candy") ? " 캔디라면 성분표에서 자일리톨을 확인하세요." : ""}`
      : "포장의 성분을 확인하고, 닿지 않는 곳에 치워 두세요.";
    return show(`${total}가지 모두 ${kind === "chocolate" ? "함량을 몰라" : "성분을 대조하지 못해"} 판정하지 못했어요.`, todo, ["괜찮다는 뜻이 아니에요.", chocoWhy]);
  }

  const of = sum < seen.length ? `${kind === "plant" ? "자료에 있는" : "계산한"} ${sum}가지` : total > sum ? `선반의 ${sum}가지` : `${sum}가지`;
  const why = [];
  let mean = "";
  if (kind === "plant") {
    const aspca = n((x) => x.item.status.startsWith("toxic") && x.item.status !== "toxic_ncsu"), ncsu = n((x) => x.item.status === "toxic_ncsu");
    if (fell) mean = "독성으로 올라 있는 식물이에요.";
    if (fell) why.push(`${[aspca && `ASPCA 독성 ${aspca}가지`, ncsu && `NC State 중간 독성 ${ncsu}가지`].filter(Boolean).join(", ")}.`);
    if (tilt) why.push(`${tilt}가지는 기울었어요, 비슷한 종에 독성이 있어요.`);
  } else if (kind === "medicine") {
    const none = n((x) => x.j.place === "fall" && x.j.noNumber), over = fell - none;
    mean = [over && `${over}가지는 하나만 먹어도 기준에 닿거나 증상 보고가 있어요.`, none && `${none}가지는 수치는 없지만 같은 계열이라 위험할 수 있어요.`].filter(Boolean).join(" ");
    if (tilt) why.push(`${tilt}가지는 한 번 기준보다 적지만, 되풀이해 먹으면 위궤양 같은 보고가 있어요.`);
  } else {
    // 10g만 보면 큰 개에게는 걸리는 것이 없다. 한 판을 먹었을 때의 수를, 같은 이름들에서 같은 규칙으로 세어 늘 함께 적는다
    const kg = ps.find(([a]) => a === "dog")[1], bar = n((x) => counted(x) && judge(x.item, "dog", kg, DATA.ref, CHOCO_BAR).place === "fall");
    mean = `${CHOCO_G}g 기준이에요. ${bar ? `한 판(${CHOCO_BAR}g)이면 ${of} 중 ${bar}가지가 기준을 넘어요.` : `${josa(of, "은/는")} 한 판(${CHOCO_BAR}g)도 기준보다 적지만, 괜찮다는 뜻이 아니에요.`}`;
  }
  // 떨어진 것이 없으면 아래의 말을 앞으로 올린다
  if (fell || mean) why.push(...notes); else mean = notes.shift() || "", why.push(...notes);
  why.push(chocoWhy, rest);
  if (!fell && !left) why.push("이름은 모두 대조했지만, 더 많이 먹으면 달라져요.");
  return show(fell ? `그래서 ${of} 중 <em>${fell}가지가 떨어졌어요</em>` : `${of} 중에서는 기준을 넘는 것을 찾지 못했어요. 괜찮다는 뜻이 아니에요.`,
    mean, why, kind === "plant" ? undefined : kind === "medicine" && ps.some(([a]) => !me.sure[a]) ? "1정(1병, 1포)" : "");
}

// 좁은 선반에서 '독성'만 다음 줄에 남아 확정처럼 읽히지 않게, 짧게 쓰고 끊기는 자리를 정한다
const SHORT = [["둘 다 ", "둘\u00a0다 "], ["비슷한 종에 독성", "비슷한 종에\u00a0독성"], ["비독성으로 올라 있음", "비독성 (ASPCA)"], ["위궤양 보고", "위궤양\u00a0보고"], ["중간 독성(NC State)", "중간 독성 (NC\u00a0State)"],
  ["한 번 기준보다 적지만, 되풀이해 먹으면", "되풀이하면"], ["기준 수치는 없지만 같은 계열이라 위험할 수 있음", "수치는 없지만 같은 계열"],
  ["제품에 따라 위험한 성분, 포장 확인", "제품마다 달라요, 포장\u00a0확인"], ["핥거나 씹지 않게 치워 두기", "핥거나 씹지 않게 치워\u00a0두기"], ["대체로 가벼운 배탈, 괜찮다는 뜻 아님", "대체로 가벼운\u00a0배탈"], ["기준 수치 미확인, 치워 두기", "수치 미확인, 치워\u00a0두기"]];
const shelfTag = (j) => SHORT.reduce((t, [a, b]) => t.replace(a, b), j.tag);

function drawScene(scene, animate) {
  const shelf = $(".shelf", scene), floor = $(".fallen", scene), slots = $$(".slot", shelf);
  const things = $$(".thing", scene), ps = pets(), say = $(".say", scene), hint = $(".hint", scene);
  const before = new Map(things.map((t) => [t, $(".art", t).getBoundingClientRect()]));
  things.forEach((t) => { t.home = t.home || t.parentElement; });
  $$(".figure, .trace", scene).forEach((f) => f.remove());
  scene.style.removeProperty("--cols");
  floor.innerHTML = "";
  scene.first = scene.first || say.innerHTML;
  slots.forEach((s) => s.classList.remove("bare", "low", "gap"));
  let fell = 0;
  const seen = [], falling = [];
  things.sort((a, b) => slots.indexOf(a.home) - slots.indexOf(b.home)).forEach((t) => {
    const item = itemOf(t.dataset.id), j = ps && judgeAll(item, ps, DATA.ref), was = t.dataset.place;
    if (j) seen.push({ item, j });
    t.dataset.place = j ? j.place : "";
    t.toggleAttribute("data-nonumber", !!j && j.place === "fall" && j.noNumber);
    $("i", t).textContent = (j && shelfTag(j)) || t.dataset.n;
    if (!j || j.place !== "fall") { t.home.append(t); return; }
    const li = document.createElement("li");
    li.style.setProperty("--lie", [84, -80, 97, -94][fell % 4] + "deg");
    li.append(t);
    floor.append(li);
    if (animate && !calm && was !== "fall") falling.push([t, fell]);
    fell++;
  });

  $(".instead", scene).hidden = !ps;
  hint.hidden = !!ps;
  scene.toggleAttribute("data-on", !!ps);
  if (!ps) {
    say.innerHTML = scene.first;
    hint.textContent = me.pet ? "몸무게를 고치면 다시 나눠요." : "누가 있는지 고르면 선반이 달라져요.";
    return;
  }
  say.innerHTML = headline(scene, seen, ps);

  // 고양이가 선반에 눕는 것은 떨어뜨린 것이 있을 때뿐이다. 초콜릿이거나 떨어진 것이 없으면 바닥에서 노려본다
  const cols = getComputedStyle(shelf).gridTemplateColumns.split(" ").length, size = things.length;
  const empty = (i) => slots[i] && slots[i].offsetParent && !$(".thing", slots[i]);
  const pair = slots.findIndex((s, k) => k < size && empty(k) && empty(k + 1) && k % cols < cols - 1);
  const faces = [];
  ps.forEach(([a]) => {
    if (a === "cat" && fell && pair >= 0 && scene.dataset.kind !== "chocolate") {
      slots[pair].insertAdjacentHTML("beforeend", art("catlie", "figure"));
      if (animate && !calm) $(".figure", shelf).animate([{ transform: "translateY(-26px)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 260, easing: "ease-out" });
    } else faces.push(a);
  });
  // 바닥에서 보는 얼굴. 첫 줄이 꽉 차면 한 칸을 더 만들고, 두 줄이면 첫 줄 끝에 앉혀 첫 화면에서 보이게 한다
  const wide = parseInt(getComputedStyle(floor).getPropertyValue("--cols"));
  if (fell === wide && faces.length) scene.style.setProperty("--cols", wide + 1);
  faces.forEach((a) => {
    const li = document.createElement("li"), sit = fell > wide, room = fell === wide ? 1 : wide - fell;
    li.className = sit ? "pal" : "peek";
    li.ariaHidden = "true";
    li.innerHTML = art(sit ? a : a + "peek");
    li.style.setProperty("--span", sit ? 1 : fell ? Math.max(1, Math.min(2, Math.floor(room / faces.length))) : Math.floor(wide / faces.length));
    floor.insertBefore(li, sit ? floor.children[wide - 1] : null);
  });
  // 줄이 통째로 비면 접는다. 첫 줄은 남긴다
  for (let k = cols; k < slots.length; k += cols) {
    const row = slots.slice(k, k + cols);
    if (row.every((s) => !s.firstElementChild)) row.forEach((s) => s.classList.add("bare"));
  }
  for (let k = 0; k < slots.length; k += cols) {
    const row = slots.slice(k, k + cols);
    if (!row.some((s) => $(".thing", s))) row.forEach((s) => s.classList.add("low"));
    // 노란 표가 있는 줄은 아랫단과 더 띄운다. 마지막 단 아래는 바닥이라 띄우지 않는다
    else if (row.some((s) => $(".thing[data-place=tilt]", s)) && slots.slice(k + cols).some((s) => $(".thing", s))) row.forEach((s) => s.classList.add("gap"));
  }
  // 떨어진 자리에는 화분에서 쏟아진 흙이나 상자가 있던 자국이 남는다
  slots.slice(0, size).forEach((s, i) => {
    const lying = pair >= 0 && $(".figure", shelf) && (i === pair || i === pair + 1);
    if (!$(".thing", s) && !lying) s.insertAdjacentHTML("beforeend", art(scene.dataset.kind === "plant" ? "soil" : "dust", "trace"));
  });
  falling.forEach(([t, n]) => drop(t, before.get(t), n));
  if (animate) follow(scene);
}

/** 폰에서 바닥의 이름표가 첫 화면 바로 아래로 밀리면 그만큼만 따라 내려간다. 결과 문장이 가려질 만큼 멀면 두지 않는다. */
function follow(scene) {
  const names = $$(".fallen b", scene).map((b) => b.getBoundingClientRect().bottom);
  const under = Math.max(0, ...names) - innerHeight;
  if (under > 0 && under < 110) scrollBy({ top: under + 6 });
}

function drop(thing, from, n) {
  const pic = $(".art", thing), to = pic.getBoundingClientRect();
  const dx = from.left + from.width / 2 - to.left - to.width / 2, dy = from.bottom - to.bottom;
  const end = getComputedStyle(pic).transform, delay = 160 + n * 95;
  pic.animate([
    { transform: `translate(${dx}px,${dy}px)`, easing: "ease-in" },
    { transform: `translate(${dx}px,${dy - 6}px) rotate(14deg)`, offset: 0.2, easing: "cubic-bezier(.5,0,.9,.6)" },
    { transform: end, offset: 0.72, easing: "ease-out" },
    { transform: `translateY(-14px) ${end}`, offset: 0.85, easing: "ease-in" },
    { transform: end },
  ], { duration: 720, delay, fill: "backwards" });
  // 이름표는 움직이지 않고 처음부터 또렷하게 둔다
}

// ---------- 아래 목록 ----------
function verdictHTML(item) {
  const n = pageAmount();
  if ((me.pet && !pets()) || n === null) return "<p>위의 숫자를 고치면 다시 계산합니다.</p>";
  return judgeAll(item, basis(), DATA.ref, n).lines.map((x) => `<p>${esc(x)}</p>`).join("");
}

/** 원문이 개와 고양이를 나누지 않은 수치에 붙이는 말. build.py의 species()와 같다. */
const species = (item) => Object.keys(item.mg || {}).filter((m) => DATA.ref.mg[m].sp).map((m) => `${m}: ${DATA.ref.mg[m].sp}`).join(" ");

/** 먹은 양을 자료의 양마다 같은 크기로 견준 줄. build.py의 limits()와 같은 모양이다. */
function numbers(item, ps, n) {
  const leads = ps.filter(([a, kg]) => against(item, a, kg, DATA.ref, n).length).map(([a, kg]) => [a, judge(item, a, kg, DATA.ref, n).lead]);
  const one = leads.length === ps.length && new Set(leads.map((x) => x[1])).size === 1;
  const first = !leads.length ? "" : !me.pet ? `<p class="first">${before(item)}</p>` : one ? `<p class="first">${leads[0][1]}</p>` : leads.map(([a, x]) => `<p class="first" data-for="${a}">${PET[a]}: ${x}</p>`).join("");
  return first + (first ? assumed(ps, item.kind === "medicine" && !sureMuch ? amountText(item, n) : "") : "") + ps.map(([a, kg]) => against(item, a, kg, DATA.ref, n).map((x) => `<dl class="limits" data-for="${a}"><dt>${num(kg)}kg ${PET[a]}, ${x.name} ${x.dose}mg/kg</dt>${
    x.cells.map(([mean, limit, r]) => `<dd>${mean} <span><b>${limit}mg/kg</b>${r === "닿음" ? "에" : "의"}</span> <strong>${r}</strong></dd>`).join("")}${x.more ? `<dd class="none">${x.more}</dd>` : ""}</dl>`).join("")).join("") + (species(item) ? `<p class="assume">${species(item)}</p>` : "");
}

/** 계산하지 않는 이름의 결론. build.py의 lead_both()와 같다. */
function leadBoth(item, ps) {
  const leads = ps.map(([a, kg]) => [a, judge(item, a, kg, DATA.ref).lead]);
  return new Set(leads.map((x) => x[1])).size === 1 ? leads[0][1] : leads.map(([a, x]) => `${PET[a]}: ${x}`).join("\n");
}

function drawStand(el) {
  const ps = pets(), n = pageAmount(), item = itemOf(el.dataset.stand), stamp = $(".stamp", el), box = $(".nums", el);
  const stop = n === null || (me.pet && !ps);
  if (stamp) { el.first = el.first || stamp.textContent; stamp.textContent = el.first; stamp.hidden = false; }
  delete el.dataset.place;
  if (box) box.innerHTML = stop ? '<p class="stop">숫자를 고치면 다시 계산합니다</p>' : numbers(item, basis(), n);
  if (stop || !ps) return;
  const j = judgeAll(item, ps, DATA.ref, n);
  el.dataset.place = j.place;
  if (!stamp) return;
  if (item.kind === "plant") stamp.textContent = j.tag;
  else if (item.kind === "noted") stamp.textContent = leadBoth(item, ps);
  else if (!ps.some(([a]) => a === "cat")) { // 개만 고르면 아래 숫자 위의 결론이 이 자리를 대신한다
    stamp.hidden = item.kind === "chocolate";
    stamp.textContent = judge(item, ...ps[0], DATA.ref, n).lead;
  }
  stamp.classList.toggle("long", item.kind === "noted" || stamp.textContent === DATA.ref.choco.head);
}

function drawLists() {
  const ps = pets();
  $$("[data-verdict]").forEach((el) => (el.innerHTML = verdictHTML(itemOf(el.dataset.verdict))));
  $$(".results").forEach((el) => el.toggleAttribute("data-off", !ps && !(el.id === "lists" && $(".scene:not([data-later])").dataset.kind === "plant"))); // 식물 판정은 고양이와 개가 같아 고르기 전에도 보인다
  $$(".stand").forEach(drawStand);
  $$("[data-for]").forEach((el) => (el.hidden = chosen().length === 1 && chosen()[0] !== el.dataset.for));
  $$("[data-tag]").forEach((el) => {
    el.first = el.first || el.textContent;
    el.textContent = ps ? judgeAll(itemOf(el.dataset.tag), ps, DATA.ref).tag : el.first;
  });
  $$("[data-why]").forEach((el) => {
    el.first = el.first || el.textContent;
    el.textContent = ps ? judgeAll(itemOf(el.dataset.why), ps, DATA.ref).whys.join(" / ") : el.first;
  });
  drawFresh(ps);
  $$("[data-weekhit]").forEach((el) => (el.textContent = DATA.fresh.filter((id) => judgeAll(itemOf(id), basis(), DATA.ref).hit).length));
  $$(".groups .for").forEach((el) => { el.first = el.first || el.textContent; if (!ps) el.textContent = el.first; });
  if (!ps) return;
  $$(".groups").forEach((box) => {
    if ($(".for", box)) $(".for", box).textContent = `${josa(box.dataset.kind === "plant" ? ps.map(([a]) => PET[a]).join("와 ") : label(ps), "이/가")} 있는 집이라면`;
    const lists = Object.fromEntries($$("[data-g]", box).map((s) => [s.dataset.g, s]));
    const order = box.order = box.order || $$("[data-g] li", box);
    order.forEach((li) => $("ol", lists[judgeAll(itemOf(li.dataset.id), ps, DATA.ref).place]).append(li));
    Object.values(lists).forEach((s) => {
      const n = $$("li", s).length;
      s.hidden = !n;
      $(".count", s).textContent = n || "";
    });
  });
}

/** 홈의 새 이름 목록. 고른 동물에게 걸리는 것만, 앞의 몇 개를 보인다. 첫 줄에는 지난주와 이번 주에 달라진 답의 수를 함께 적는다. */
function drawFresh(ps) {
  const ul = $("[data-fresh]");
  if (!ul) return;
  ul.order = ul.order || $$("li", ul);
  ul.append(...ul.order);
  ul.dataset.drawn = "";
  const got = new Map(ul.order.map((li) => [li, judgeAll(itemOf(li.dataset.id), basis(), DATA.ref)])), mine = ul.order.filter((li) => got.get(li).hit);
  const top = mine.find((li) => got.get(li).place === "fall") || mine[0];
  ul.order.forEach((li) => { li.hidden = true; li.classList.toggle("turned", li === top); });
  if (top) { ul.prepend(top); mine.splice(mine.indexOf(top), 1); mine.unshift(top); }
  mine.slice(0, +ul.dataset.fresh).forEach((li) => (li.hidden = false));
  const more = mine.length - ul.dataset.fresh;
  $("[data-freshnone]").hidden = mine.length > 0;
  $("[data-freshrest]").hidden = more <= 0;
  $("[data-freshrest]").textContent = `이 밖에 ${more}개는 질문 페이지마다 적었습니다.`;
  $("[data-weekwho]").textContent = ps ? label(ps) : "4kg 고양이나 5kg 개";
}

let openKg = false; // 식물 질문에서 접어 둔 몸무게 칸을 사람이 펼쳤는지
const kindNow = () => ($("#nokg").dataset.kind || $(".scene:not([data-later])").dataset.kind);

const noKg = () => ["plant", "noted", "nocalc"].includes(kindNow()); // 몸무게가 판정을 바꾸지 않는 화면

function drawPicker() {
  $$(".pet").forEach((b) => b.setAttribute("aria-pressed", b.dataset.pet === me.pet));
  $$("[data-kg]").forEach((row) => {
    const a = row.dataset.kg, box = $("input", row);
    row.hidden = !chosen().includes(a) || (noKg() && !openKg && !wrong[a]);
    box.toggleAttribute("aria-invalid", !!wrong[a]);
    if (!wrong[a] && box !== document.activeElement) box.value = me.kg[a];
  });
  $(".kgs").classList.toggle("pairup", me.pet === "both");
  $("#nokg").hidden = !me.pet || !noKg() || openKg;
  const bad = chosen().filter((a) => wrong[a]);
  $("#badkg").hidden = !bad.length;
  $("#badkg").textContent = bad.map((a) => MSG.kg.say.replace("{who}", PET[a]).replace("{low}", RANGE[a][0]).replace("{high}", RANGE[a][1])).concat(MSG.stop.say).join(" ");
}

function draw(animate) {
  drawPicker();
  $$(".scene").forEach((s) => drawScene(s, animate && !s.hasAttribute("data-later")));
  drawLists();
  saveButtons();
  renderMy();
  script();
  document.dispatchEvent(new Event("drawn")); // 집들이의 심사위원도 같은 동물로 맞춘다
}

function choose(pet) {
  chosen().forEach((a) => delete wrong[a]);
  me.pet = pet;
  keep();
  draw(true);
}
// 고른 동물을 다시 누르면 처음 목록으로 돌아간다
$$(".pet").forEach((b) => b.addEventListener("click", () => choose(b.dataset.pet === me.pet ? null : b.dataset.pet)));

function weigh(a, value) {
  const kg = value === "" ? NaN : +value;
  wrong[a] = !inRange(a, kg);
  me.sure[a] = !wrong[a];
  if (!wrong[a]) { me.kg[a] = kg; keep(); }
  draw(true);
}
$$("[data-kg] input").forEach((el) => el.addEventListener("input", () => weigh(el.closest("[data-kg]").dataset.kg, el.value)));
$$("button[data-step]").forEach((b) => b.addEventListener("click", () => {
  const row = b.closest(".kg"), box = $("input", row), a = row.dataset.kg, up = +b.dataset.step, now = +box.value || 0;
  if (!a) { // 먹은 양
    const by = itemOf($("#what").dataset.item).kind === "medicine" ? 1 : 5, next = now + up * by;
    if (next > 0) box.value = Math.min(1000, next);
    return eat();
  }
  const next = Math.round((now + up * (now > 10 || (now === 10 && up > 0) ? 1 : 0.5)) * 100) / 100;
  if (!inRange(a, next) && inRange(a, now)) return toast(`${PET[a]}는 ${RANGE[a][0]}~${RANGE[a][1]}kg까지 넣을 수 있어요.`);
  box.value = next;
  weigh(a, box.value);
}));

$$("[data-openkg]").forEach((b) => b.addEventListener("click", () => {
  openKg = true;
  drawPicker();
  $(`#kg-${me.pet === "both" ? ate || "cat" : me.pet}`).focus();
}));

function ask(slug) {
  $$(".scene, .groups").forEach((el) => el.toggleAttribute("data-later", el.dataset.q !== slug));
  draw(false);
}
if ($("#q")) $("#q").addEventListener("change", (e) => { ask(e.target.value); follow($(".scene:not([data-later])")); });

document.addEventListener("click", (e) => {
  const jump = e.target.closest('a[href^="#"]'), goal = jump && jump.hash.length > 1 && $(jump.hash);
  if (goal) {
    for (let d = goal.closest("details"); d; d = d.parentElement.closest("details")) d.open = true; // 접힌 곳에 있으면 펼친다
    if (jump.hash === "#ate") { e.preventDefault(); goal.scrollIntoView({ behavior: "instant" }); history.replaceState(null, "", "#ate"); } // 급할 때는 미끄러지지 않고 바로 간다
  }
  const save = e.target.closest("[data-save]");
  if (save) toggleSave(save.dataset.save);
  const send = e.target.closest("[data-send]");
  if (send) share(send.dataset.send);
});

// ---------- 보내기 ----------
async function copy(text, done) {
  try { await navigator.clipboard.writeText(text); toast(done); } catch (e) { prompt("아래를 길게 눌러 복사하세요.", text); }
}

async function share(what) {
  const who = (pets() || []).map(([a, kg]) => `${a}-${kg}`).join("+");
  const here = location.href.split("#")[0];
  let url, text;
  if (what === "list") {
    url = `${here}#list=${who || "none"}:${me.list.map((x) => encodeURIComponent(x.id)).join(",")}`;
    text = "우리 집에 있는 것 목록이에요.";
  } else {
    url = `${here}#${who}${$("#q") ? `/${$("#q").value}` : ""}`;
    text = `${label(pets())}. ${$(".scene:not([data-later]) .big").textContent}`;
  }
  if (navigator.share) { try { return await navigator.share({ title: document.title, text, url }); } catch (e) { if (e.name === "AbortError") return; } }
  copy(url, "주소를 복사했습니다. 붙여 넣어 보내세요.");
}

let shared = null;
function badLink() {
  if ($("#s-badlink")) { $("#s-badlink").hidden = false; $("#my").scrollIntoView(); } else toast(MSG.badlink.say);
}

/** 'cat-4', 'dog-30', 'cat-4+dog-5'를 읽는다. 잘못됐거나 범위를 벗어나면 null. */
function readPets(s) {
  const kg = {};
  for (const part of (s || "").split("+")) {
    const m = /^(cat|dog)-(\d+(?:\.\d+)?)$/.exec(part);
    if (!m || kg[m[1]] || !inRange(m[1], +m[2])) return null;
    kg[m[1]] = +m[2];
  }
  return { pet: kg.cat && kg.dog ? "both" : kg.cat ? "cat" : "dog", kg };
}
/** 받은 주소의 몸무게는 화면 계산에만 쓴다. 이 사람이 확인한 값이 아니면 병원 문장에 넣지 않는다. */
function take(got) {
  for (const a in got.kg) me.sure[a] = !!me.sure[a] && me.kg[a] === got.kg[a];
  me.pet = got.pet;
  me.kg = { ...me.kg, ...got.kg };
}

function readHash() {
  const hash = location.hash.slice(1);
  if (!/^(list|cat|dog)/.test(hash)) return;
  if (hash.startsWith("list=")) {
    const m = /^list=([^:]*):(.+)$/.exec(hash);
    if (!m || !$("#my") || (m[1] !== "none" && !readPets(m[1]))) return badLink();
    try { shared = { who: m[1] === "none" ? null : readPets(m[1]), ids: m[2].split(",").map(decodeURIComponent).filter(Boolean) }; } catch (e) { return badLink(); }
    return;
  }
  const [who, slug] = hash.split("/"), got = readPets(who);
  if (!got || (slug && (!$("#q") || ![...$("#q").options].some((o) => o.value === slug)))) return badLink();
  take(got);
  if (slug) { $("#q").value = slug; ask(slug); }
  if ($("#shelf")) requestAnimationFrame(() => $("#shelf").scrollIntoView({ behavior: "instant" })); // 이 주소는 집들이가 아니라 선반의 결과다
}

// ---------- 우리 집 목록 ----------
function renderMy() {
  if (!$("#my")) return;
  const ps = pets();
  const has = me.list.length > 0;
  $("#mynone").hidden = has;
  $("#myhas").hidden = $("#mylist").hidden = !has;
  $("#mylist").innerHTML = !has ? "" : me.list.map((x) => {
    const item = itemOf(x.id);
    if (!item) return index ? `<li class="slot"><span class="thing">${art("plain")}<b>${esc(x.id)}</b><i>지금 자료에 없음</i></span><button type="button" data-save="${esc(x.id)}">빼기</button></li>` : "";
    const j = ps ? judgeAll(item, ps, DATA.ref) : { place: "", tag: "" };
    // 이미 집에 있는 것이니 떨어뜨리지 않고 기울여 둔다
    return `<li class="slot"><a class="thing" data-place="${j.place === "fall" ? "tilt" : j.place}" href="${esc(item.kind ? `${UP}item/${item.id}/` : item.gr)}" style="--pot:${item.kind === "plant" ? "#fff" : "#c2371f"}">${art(item.shape)}<b>${esc(item.label)}</b><i>${esc(j.tag || `${x.week.slice(5).replace("-", "/")} 담음`)}</i></a><button type="button" data-save="${esc(x.id)}" aria-label="${esc(item.label)} 빼기">빼기</button></li>`;
  }).join("") + '<li class="slot" aria-hidden="true"></li>'.repeat((4 - (me.list.length % 4)) % 4); // 줄 끝까지 선반을 잇는다
  if (!index) return;
  if (shared) {
    const known = shared.ids.filter(itemOf);
    if (!known.length) { shared = null; return badLink(); }
    $("#s-shared").hidden = false;
    const lost = shared.ids.length - known.length;
    $("#s-shared span").textContent = `받은 목록 ${known.length}개: ${known.map((id) => itemOf(id).label).join(", ")}.${lost ? ` ${lost}개는 찾지 못했습니다.` : ""}`;
  }
  renderNews();
}

/** 목록을 마지막으로 본 주와 견준다. */
function renderNews() {
  if (!me.week || me.week >= index.week) return;
  const fresh = index.items.filter((i) => i.weeks.includes(index.week) && !i.weeks.includes(me.week));
  const ps = pets() || [["cat", DEFAULT_KG.cat]];
  const hit = fresh.map((i) => [i, judgeAll(i, ps, index.ref)]).filter(([, j]) => j.hit);
  const unknown = fresh.filter((i) => !i.kind).length, met = fresh.length - unknown;
  const lines = hit.map(([i, j]) => `<li><a href="${UP}item/${i.id}/"><b>${esc(i.label)}</b></a> ${esc(j.tag)}</li>`);
  const from = `출처: ${DATA.cats.map(([url, text], i) => `<a href="${esc(url)}">${esc(i ? text.replace("GenRank.com ", "") : text)}</a>`).join(", ")} <span class="nb">측정 주 ${esc(index.week)}</span>`;
  const blind = unknown ? `아직 확인 안 한 새 이름도 ${unknown}개 있습니다.` : "";
  $("#news").hidden = false;
  document.documentElement.classList.add("has-news");
  // 집들이를 밀어내지 않게 수만 먼저 보이고 이름은 펼치면 나온다
  $("#news div").innerHTML = hit.length ? `<details><summary>새 이름 중 ${label(ps)}에게 걸리는 것 ${hit.length}개</summary><p>${esc(me.week)}에 보신 뒤로 AI 답에 처음 나온 이름입니다. ${blind}</p><ul>${lines.join("")}</ul><p>${from}</p></details>`
    : `<p>${met ? `자료와 대조한 ${met}개 중에서는 걸리는 것을 찾지 못했어요. 괜찮다는 뜻이 아니에요.` : ""} ${blind} ${from}</p>`;
  $("#weekly").textContent = `${index.week} 측정이 새로 올라왔습니다. 마지막으로 보신 ${josa(me.week, "과/와")} 견준 결과가 맨 위에 있습니다.`;
}

// ---------- 이름 찾기 ----------
/** 띄어쓰기와 대소문자를 지우고, 흔한 다른 표기를 한 가지로 모은다. */
const canon = (s) => (index ? index.spell : []).reduce((t, [a, b]) => t.split(a).join(b), s.toLowerCase().replace(/\s+/g, ""));
function state(name) { $$("#load [data-s]").forEach((p) => (p.hidden = p.dataset.s !== name)); }

function search() {
  const word = canon($("#s").value);
  if (!index) return;
  const hits = !word ? [] : index.items.filter((i) => [i.label, ...i.names, i.sci || "", i.product || ""].some((n) => canon(n).includes(word) || n.toLowerCase().includes($("#s").value.trim().toLowerCase())))
    .sort((a, b) => !a.kind - !b.kind || canon(a.label).indexOf(word) - canon(b.label).indexOf(word)).slice(0, 8);
  state(!word ? "" : !hits.length ? "empty" : hits.some((i) => i.kind) ? "" : "part");
  $("#found").innerHTML = hits.map((i) => {
    const same = (i.differs || []).length ? `<p class="same">${art("label", "mini")}AI가 말한 이름과 같은 제품인지 포장을 확인하세요.</p>` : "";
    const note = i.choco ? `<p>${esc(DATA.ref.choco.head)} ${esc(DATA.ref.choco.rest)}</p>` : verdictHTML(i);
    return `<li><h4><a href="${esc(i.kind ? `${UP}item/${i.id}/` : i.gr)}">${esc(i.label)}</a></h4><button type="button" class="save" data-save="${esc(i.id)}"></button><div class="verdict">${note}</div>${same}<p class="meta"><a href="${esc(i.gr)}">GenRank.com에서 보기</a> <span class="nb">측정 주 ${esc(index.week)}</span></p></li>`;
  }).join("");
  saveButtons();
}

function loadIndex() {
  state("loading");
  const stop = new AbortController();
  const slow = setTimeout(() => state("slow"), 4000), late = setTimeout(() => stop.abort(), 20000); // 20초가 지나면 그만 기다리고 다시 시도를 권한다
  fetch(`${UP}data/index.json`, { signal: stop.signal }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((d) => { index = d; search(); renderMy(); names(); script(); })
    .catch(() => { index = null; state("fail"); })
    .finally(() => { clearTimeout(slow); clearTimeout(late); });
}

// ---------- 병원에 말할 문장 ----------
$$("[data-who]").forEach((b) => b.addEventListener("click", () => { if (me.pet === "both") { ate = b.dataset.who; script(); } else if (me.pet !== b.dataset.who) choose(b.dataset.who); }));

function names() {
  if (!$("#names")) return;
  const all = (index ? index.items : Object.values(DATA.items)).filter((i) => i.kind);
  $("#names").innerHTML = all.map((i) => `<option value="${esc(i.product || i.label)}">`).join("");
}

/** 적은 이름을 자료의 항목으로 잇는다. 없으면 null. */
function eatenItem() {
  const el = $("#what"), word = canon(el.value);
  if (el.dataset.item) return itemOf(el.dataset.item);
  return (word && (index ? index.items : Object.values(DATA.items)).find((i) => i.kind && [i.label, i.product || "", ...i.names].some((n) => canon(n) === word))) || null;
}

/** 병원에 말할 문장. 사람이 직접 넣거나 '맞아요'를 누른 몸무게와 양만 쓴다. 나머지는 모른다고 적고, 그대로 복사할 수 있게 둔다. */
function script() {
  const who = me.pet === "both" ? ate : me.pet;
  $("#fixkg").hidden = !me.pet;
  $$("[data-who]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.who === who));

  let item = eatenItem();
  const typed = $("#what").value.trim(), page = !!$("[data-amount]");
  const loose = !item && ($("#what").hasAttribute("data-choco") || /초콜|쵸콜|초코|choco/i.test(typed)); // 자료에 없는 초콜릿은 카카오 %로 계산한다
  const counted = loose || (item && !["plant", "noted"].includes(item.kind));
  if ($("#f-much")) {
    const pill = item && item.kind === "medicine";
    $("#f-cacao").hidden = !loose;
    $("#f-much").hidden = !counted;
    $("#f-bar").hidden = !counted || pill;
    $("#f-text").hidden = !!counted;
    $("#unit").textContent = pill ? item.u : "g";
  }
  const n = counted ? amount() : null, bad = !!counted && n === null && (page || $("#much").value !== "" || $("#much").validity.badInput);
  if ($("#badmuch")) {
    $("#badmuch").hidden = !bad;
    $("#badmuch").textContent = MSG.much.say;
  }
  const cacao = loose ? +$("#cacao").value : 0, fit = cacao >= 1 && cacao <= 100;
  if ($("#badcacao")) $("#badcacao").hidden = !loose || fit || ($("#cacao").value === "" && !$("#cacao").validity.badInput);
  if (fit) item = { kind: "chocolate", cacao, mgg: (DATA.ref.choco.perG * cacao) / 100 };

  const say = $("#script"), dose = $("#dose");
  say.textContent = dose.textContent = "";
  // 동물을 고르기 전에도 문장은 있다. 모르는 것은 모른다고 적고, 계산과 판정은 하지 않는다
  const kg = who && me.sure[who] && !wrong[who] ? me.kg[who] : null, ate_n = n !== null && (sureMuch || !page) ? n : null;
  const [hour, min] = $("#when").value.split(":");
  const when = hour ? `${+hour < 12 ? "오전" : "오후"} ${+hour % 12 || 12}시${+min ? ` ${+min}분` : ""}에 ` : "";
  const round = (x) => num(sig3(x) > 999 ? Math.round(x) : sig3(x));
  const per = (mg) => (kg === null ? "" : `, 몸무게 1kg에 ${mgkg(mg / kg)}mg`);
  const what = item && item.kind === "plant" ? `${item.label}(${item.sci})` : typed;
  let much = counted ? "" : $("#muchtext") ? $("#muchtext").value.trim() : "", more = "";
  if (ate_n !== null) much = item && item.kind === "medicine" ? amountText(item, ate_n) : `${num(ate_n)}g`;
  if (item && item.kind === "medicine") {
    more = ` 자료에서 ${josa(item.product, "은/는")} ${item.unit}에 ${Object.entries(item.mg).map(([m, mg]) => `${m} ${mg}mg${ate_n === null ? "" : `(모두 ${round(mg * ate_n)}mg${per(mg * ate_n)})`}`).join(", ")}이에요.${item.also ? ` ${item.also}` : ""}`;
  } else if (item && item.kind === "chocolate") {
    more = ` ${item.range ? `카카오 ${item.range[0]}~${item.range[1]}%이고, 높은 ${item.cacao}%로 봤어요.` : `카카오 ${item.cacao}%예요.`}${ate_n === null ? "" : ` 메틸잔틴은 어림해서 ${round(item.mgg * ate_n)}mg${per(item.mgg * ate_n)}이에요.`}`;
  } else if (item && item.kind === "xylitol") more = " 제품 이름에 자일리톨이 들어 있고, 함량은 포장을 봐야 해요.";
  else if (item && item.kind === "noted") more = ` ${item.tell}`;
  else if (loose) more = " 카카오 함량은 아직 몰라요.";
  const eaten = what ? `${josa(much ? `${what} ${much}` : what, "을/를")} ${(item && item.verb) || "먹었어요"}.` : "무언가를 먹었어요. 무엇인지는 몰라요.";
  say.textContent = `${kg === null ? "" : `${num(kg)}kg `}${josa(who ? PET[who] : "반려동물", "이/가")} ${when}${eaten}${kg === null ? " 몸무게는 확인하지 못했어요." : ""}${much ? "" : " 먹은 양은 몰라요."}${more}`;

  // 화면에 미리 채워 둔 값은 확인을 받아야 문장에 들어간다
  const askKg = !!who && !me.sure[who] && !wrong[who], askMuch = page && !sureMuch && n !== null;
  $("#sure").hidden = !askKg && !askMuch;
  $("[data-sure=kg]").hidden = !askKg;
  $("[data-sure=much]").hidden = !askMuch;
  if (askKg) $("[data-sure=kg]").textContent = `${num(me.kg[who])}kg 맞아요`;
  if (askMuch) $("[data-sure=much]").textContent = `${amountText(item, n)} 먹었어요`;

  const hint = [!who && "누가 먹었는지", !typed && "먹은 것의 이름", kg === null && "몸무게", counted && ate_n === null && "먹은 양", !hour && "먹은 시각"].filter(Boolean);
  if (kg !== null && ate_n !== null && item) dose.textContent = `${judge(item, who, kg, DATA.ref, ate_n).line} `;
  else if (counted && (loose || item.kind !== "medicine")) dose.textContent = `${DATA.ref.choco.head} ${DATA.ref.choco.rest} `;
  if (loose && !fit && who === "dog") dose.textContent += "포장에 적힌 카카오 %를 넣으면 계산해요. ";
  if (hint.length) dose.textContent += `${hint.join(", ")}${josa(hint[hint.length - 1], "을/를").slice(hint[hint.length - 1].length)} 알면 넣으세요. 몰라도 이대로 복사하면 돼요.`;
}
let lastWhat = $("#what").value.trim();
$("#what").addEventListener("input", () => {
  // 다른 것을 적으면 앞에서 넣은 양과 함량은 더 이상 맞지 않는다
  if ($("#what").value.trim() !== lastWhat) ["#much", "#cacao", "#muchtext"].forEach((s) => $(s) && ($(s).value = ""));
  lastWhat = $("#what").value.trim();
  script();
});
["#cacao", "#muchtext", "#when"].forEach((s) => $(s) && $(s).addEventListener("input", script));
const eat = () => { sureMuch = true; $("[data-amount]") ? draw(true) : script(); };
if ($("#much")) $("#much").addEventListener("input", eat);
$$("[data-grams]").forEach((b) => b.addEventListener("click", () => { $("#much").value = b.dataset.grams; eat(); }));
$$("[data-sure]").forEach((b) => b.addEventListener("click", () => {
  if (b.dataset.sure === "much") sureMuch = true;
  else { me.sure[me.pet === "both" ? ate : me.pet] = true; keep(); }
  draw(false);
}));
$("#copy").addEventListener("click", () => copy($("#script").textContent, "문장을 복사했습니다."));

function nextSunday() {
  // 자료가 오래돼 적힌 날짜가 지났으면 오늘 다음 일요일로 바꾼다
  const day = new Date(`${DATA.week}T00:00:00`);
  while (day <= new Date()) day.setDate(day.getDate() + 7);
  const ymd = `${day.getFullYear()}${String(day.getMonth() + 1).padStart(2, "0")}${String(day.getDate()).padStart(2, "0")}`;
  $$("[data-next]").forEach((el) => (el.textContent = `${day.getMonth() + 1}월 ${day.getDate()}일`));
  $("#ics").textContent = `다음 측정일 ${day.getMonth() + 1}월 ${day.getDate()}일(일) 캘린더에 넣기`;
  fetch($("#ics").href).then((r) => r.text()).then((t) => {
    const url = URL.createObjectURL(new Blob([t.replace(/(VALUE=DATE:)\d{8}/, `$1${ymd}`).replace(/UID:[^@]*/, `UID:${ymd}`)], { type: "text/calendar" }));
    $$("[data-ics], #ics").forEach((el) => (el.href = url));
  }).catch(() => {});
}

// ---------- 시작 ----------
// 측정일은 일요일, 갱신은 월요일. 화요일까지 새 자료가 없으면 지난 자료라고 알린다
$("#old").hidden = Date.now() < new Date(`${DATA.week}T00:00:00`).getTime() + 9 * 864e5;
if (!$("#old").hidden) {
  const ko = (d) => `${d.getMonth() + 1}월 ${d.getDate()}일`, d = new Date(`${DATA.week}T00:00:00`), week = ko(d);
  d.setDate(d.getDate() + 7);
  $("#old").innerHTML = `${MSG.old.say.replace("{next}", ko(d)).replace("{week}", week)} <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com에서 최신 답 보기</a>`;
}
if (!$("#old").hidden && $("#week")) $("#week h2").firstChild.nodeValue = $("#week h2").firstChild.nodeValue.replace("이번 주", `${+DATA.week.slice(5, 7)}월 ${+DATA.week.slice(8)}일에`); // 지난 자료를 "이번 주"라고 부르지 않는다
if (matchMedia("(max-width: 899px)").matches) $$("details[data-fold]").forEach((d) => (d.open = false)); // 좁은 화면에서는 자세한 것을 접어 둔다
names();
readHash();
keep();
draw(false);
addEventListener("hashchange", () => { readHash(); draw(false); });
if ($("#my")) {
  $("#s").addEventListener("input", search);
  $("#retry").addEventListener("click", loadIndex);
  $("#take").addEventListener("click", () => {
    shared.ids.filter(itemOf).forEach((id) => { if (!me.list.some((x) => x.id === id)) me.list.push({ id, week: DATA.week }); });
    if (!me.pet && shared.who) take(shared.who);
    me.week = me.week || DATA.week;
    closeShared();
    toast("받은 목록을 담았습니다.");
  });
  $("#drop").addEventListener("click", closeShared);
  $("#seen").addEventListener("click", () => { me.week = index.week; $("#news").hidden = true; document.documentElement.classList.remove("has-news"); keep(); });
  loadIndex();
  if (Date.now() > new Date(`${DATA.week}T00:00:00`).getTime() + 7 * 864e5) nextSunday();
}
function closeShared() {
  shared = null;
  $("#s-shared").hidden = true;
  history.replaceState(null, "", location.pathname);
  keep();
  draw(false);
}
