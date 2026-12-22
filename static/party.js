// 우리 집 화분 심사. 홈에서만 쓴다. 판정은 judge.js, 저장과 공유는 site.js의 것을 그대로 쓴다.
const P = DATA.party, party = $("#party"), stage = $("#stage"), list = $("#guests"), slots = $("#slots");
const PLACE = { fall: "out", tilt: "glare", stay: "in" }; // 나머지는 모두 unknown. 자료가 없으면 받아 주지 않는다
const SAYS = { out: "돌려보냄", glare: "노려봄", in: "받아 줌", unknown: "모름", empty: "빈손" };
const BANG = { out: "탁!", glare: "빤히...", in: "받아 둘게", unknown: "모르겠는데", empty: "빈손?" };
const DID = { out: "독성이 있어 돌려보냈어요.", glare: "비슷한 종에 독성이 있어요. 들이기 전에 병원에 물어보세요.", in: "받아 줬어요. 그래도 먹으면 배탈이 날 수 있어요.", unknown: "자료가 없어 받지 않았어요. 괜찮다는 뜻이 아니에요.", empty: "답에 식물 이름이 없었어요." };
const HOSTS = { cat: "고양이", dog: "개", both: "고양이와 개" };
let host = me.pet || "cat", turn = 0, skipping = false, quick = false, hop = false, judged = false, wake = null, vs = [];

const hostPets = () => (host === "both" ? ["cat", "dog"] : [host]).map((a) => [a, DEFAULT_KG[a]]);
const hostName = () => me.name || HOSTS[host];
const now = () => { const [week, slug] = $("#pq").value.split("/"); return { week, slug, n: P.rounds.findIndex((r) => r.week === week) }; };
const dayOf = (week) => `${+week.slice(5, 7)}월 ${+week.slice(8)}일`;

/** 기록 한 줄 [열쇠, 모델 이름, 식물 id, 답에 나온 이름]에 판정을 붙인다. */
function visit([key, model, id, name]) {
  const who = P.who[key], item = id && itemOf(id);
  if (!item) return { ...who, key, model, name: null, place: "empty", small: P.why.empty };
  const j = judgeAll(item, hostPets(), DATA.ref);
  return { ...who, key, model, name, item, place: PLACE[j.place] || "unknown", small: P.why[j.level] || P.why.no_record };
}

/** 결과 문장. party.py의 result_line()과 같다. 화분을 세고, 노려본 것과 돌려보낸 것은 따로 센다. */
function resultLine(name, vs) {
  const n = (p) => vs.filter((v) => v.place === p).length, pots = vs.length - n("empty"), first = n("out") ? "out" : n("in") ? "in" : "";
  const rest = ["glare", "in", "unknown", "empty"].filter((p) => n(p) && p !== first).map((p) => `${SAYS[p]} ${n(p)}${p === "empty" ? "명" : "개"}`).join(", ");
  const tail = { out: `${n("out")}개를 돌려보냈어요`, in: `${n("in")}개만 받았어요`, "": "하나도 받지 않았어요" }[first];
  return { who: josa(name, "이/가"), mid: first ? `화분 ${pots}개 중` : `화분 ${pots}개를`, tail, rest: `${rest ? `${rest}.` : ""}${n("out") && !n("in") ? " 받아\u00a0준 화분이 없어요." : ""}` };
}

/** 판정 바로 아래의 주의. party.py의 note_line()과 같다. 시작하기 전에는 바탕 문장만 둔다. */
const noteLine = (places) => [...["glare", "unknown", "in"].filter((p) => places.includes(p)).map((p) => P.notes[p]), P.notes.base].join(" ");

/** 좁은 칸에서 긴 이름이 낱말 가운데서 끊기지 않게 한다. */
const soft = (name) => esc(name).replace(/([가-힣]{2})(고무나무|산세베리아|극락조)$/, "$1<wbr>$2");
const potOf = (v) => (v.item ? `<span class="pt">${art(v.item.shape)}</span>` : '<span class="pt none"></span>');
const person = (v) => `<li class="guest">${art(`g-${v.fig}`, "body")}<span class="hold">${potOf(v)}</span><p class="tagline"><small>${esc(v.short)}</small> <b>${soft(v.name || "빈손")}</b></p></li>`;

function render() {
  const { week, slug, n } = now(), last = P.rounds[P.rounds.length - 1].week;
  vs = P.rounds[n].q[slug].map(visit);
  list.innerHTML = vs.map(person).join("");
  slots.innerHTML = vs.map((v) => {
    const inner = `<span class="on-pot">${potOf(v)}<em class="seal">${SAYS[v.place]}</em></span><small>${esc(v.short)}</small><b>${soft(v.name || "빈손")}</b><i>${v.small}</i>`;
    return `<li class="s-${v.place}">${v.item ? `<a href="${esc(v.item.kind ? `item/${v.item.id}/` : v.item.gr)}">${inner}</a>` : `<span>${inner}</span>`}</li>`;
  }).join("");
  $("#round").innerHTML = `<b>${n + 1}회 집들이</b> ${dayOf(week)} 답`;
  $("#asked").textContent = P.qs[slug][0];
  $("#toshelf").textContent = `${week === last ? "이 답" : "이번 주 답"}에 나온 식물 모두 보기`;
  $("#psrc a").href = `https://www.genrank.com/ko-kr/q/${slug}`;
  $("#psrc b").textContent = week;
  const next = $("#pq").options[($("#pq").selectedIndex + 1) % $("#pq").options.length].value.split("/");
  $("#more").innerHTML = `<small>다음:</small> <b>${next[0] === week ? "" : `${P.rounds.findIndex((r) => r.week === next[0]) + 1}회 `}${esc(P.qs[next[1]][1])}</b>`;
  naming();
}

/** 이름은 글자로만 넣는다. 주소나 서버로 보내지 않고 이 기기에만 저장한다. */
function naming() {
  const r = resultLine(hostName(), vs);
  $("#line").replaceChildren(Object.assign(document.createElement("span"), { textContent: r.who }), ` ${r.mid} `, Object.assign(document.createElement("em"), { textContent: r.tail }));
  $("#rest").textContent = r.rest;
  $$("[data-petname]").forEach((el) => (el.textContent = me.name ? `${me.name}네 집` : "우리 집"));
  party.dataset.host = host;
  $$(".judges button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.host === host));
  fit();
}

// ---------- 폰에서 단추 자리 ----------
const narrow = matchMedia("(max-width: 899px)");
let above = 0; // 화분 심사 위에 있는 것(메뉴와 알림 띠)의 높이

/** 무대를 뺀 나머지 높이를 재서 phone.css의 --rest에 넣는다. 무대가 남는 높이를 쓰므로, 세 단계의 큰 단추가 화면 아래에서 같은 거리에 온다. */
function fit() {
  if (!narrow.matches) return party.style.removeProperty("--rest");
  const last = $({ ready: ".p-ask", play: "#skip", done: "#more" }[party.dataset.step]).getBoundingClientRect().bottom;
  party.style.setProperty("--rest", `${above + last - party.getBoundingClientRect().top - stage.getBoundingClientRect().height}px`);
}
/** 알림 띠가 생기거나 사라지면 다시 잰다. 심사 중에는 단추를 움직이지 않는다. */
function refit() {
  if (party.dataset.step === "ready") above = Math.min(party.offsetTop, 260);
  fit();
}

function step(name) {
  const keyed = document.activeElement && document.activeElement.closest(".p-floor .p-acts");
  party.dataset.step = name;
  stage.dataset.mood = "calm";
  $("#bubble").textContent = $("#bang").textContent = $("#now").textContent = "";
  $("#note").innerHTML = noteLine(name === "done" ? vs.map((v) => v.place) : []);
  $$(".fly").forEach((f) => f.remove());
  stage.classList.remove("hit", "nope");
  $("#swipe").hidden = name !== "play" || me.swiped || !matchMedia("(pointer: coarse)").matches;
  refit();
  if (keyed) $({ ready: "#open", play: "#next", done: "#card" }[name]).focus({ preventScroll: true }); // 사라진 단추에 있던 초점을 같은 자리의 단추로 옮긴다
}

function ready() { turn++; if (wake) wake(); render(); step("ready"); }

const nap = (ms) => new Promise((r) => { if (skipping || quick || hop) return r(); const t = setTimeout(r, ms); wake = () => { clearTimeout(t); r(); }; });

/** 화분 하나를 from 자리에 띄운다. 돌려주는 함수로 다른 자리까지 옮긴다. */
function lift(v, from) {
  const room = party.getBoundingClientRect(), a = from.getBoundingClientRect(), el = document.createElement("span");
  el.className = "fly";
  el.innerHTML = potOf(v);
  Object.assign(el.style, { left: `${a.left - room.left}px`, top: `${a.top - room.top}px`, width: `${a.width}px`, height: `${a.height}px` });
  party.append(el);
  let at = "translate(0px,0px)";
  return { el, to(x, y, scale, turn, ms, high) {
    const end = `translate(${x - a.left - a.width / 2}px,${y - a.bottom}px) scale(${scale}) rotate(${turn}deg)`, [x0, y0] = (at.match(/-?[\d.]+(?=px)/g) || [0, 0]).map(Number);
    const mid = `translate(${(x0 + x - a.left - a.width / 2) / 2}px,${Math.min(y0, y - a.bottom) - high}px) scale(${(1 + scale) / 2}) rotate(${turn * 0.45}deg)`;
    const run = el.animate([{ transform: at, easing: "ease-out" }, { transform: mid, easing: "ease-in" }, { transform: end }], { duration: ms, fill: "forwards" });
    at = end;
    return run;
  } };
}

/** 노란 칸의 심사 카드: 몇 번째, 누가, 무엇을. 판정이 나오면 도장과 까닭이 붙는다. */
function tell(v, i, place) {
  $("#now").innerHTML = `<p class="nth"><b>${i + 1} / ${vs.length}</b> ${esc(v.model)}</p><p class="what${v.name && v.name.length > 10 ? " long" : ""}">${esc(v.name || "빈손")}</p>${place ? `<em class="seal s-${place}">${SAYS[place]}</em><p class="because">${place === "glare" ? "" : `<b>${v.small}.</b> `}${DID[place]}</p>` : '<p class="because">심사하고 있어요…</p>'}`;
}

async function meet(i) {
  const v = vs[i], li = list.children[i], hold = $(".hold", li), mine = turn;
  quick = hop = judged = false;
  li.classList.add("on");
  $("#bubble").textContent = v.name || "…";
  tell(v, i);
  await nap(i ? 700 : 900);
  if (skipping || mine !== turn) return;
  let pot = null;
  if (v.item) {
    pot = lift(v, hold);
    li.classList.add("gave");
    const table = $(".table").getBoundingClientRect(), judges = $(".hosts").getBoundingClientRect(), w = hold.getBoundingClientRect().width;
    pot.to(judges.right + w * 0.18, table.top + 5, 1.2, 0, 300, 26);
  }
  stage.dataset.mood = "wide";
  await nap(500);
  if (skipping || mine !== turn) return;
  quick = false;
  judged = true;
  $("#bang").textContent = BANG[v.place];
  $("#bang").className = `bang b-${v.place}`;
  stage.dataset.mood = { out: "glare", glare: "glare", in: "glad", unknown: "wide", empty: "wide" }[v.place];
  tell(v, i, v.place);
  if (v.place === "out") stage.classList.add("hit");
  if (v.place === "unknown" || v.place === "empty") stage.classList.add("nope");
  await nap(v.place === "out" ? 130 : 700);
  if (skipping || mine !== turn) return;
  li.classList.add(`m-${v.place}`);
  if (pot) {
    // 돌려보낸 화분은 문 밖으로 날아가고, 받은 화분은 심사위원 옆으로, 나머지는 손님 손으로 돌아간다
    const room = party.getBoundingClientRect(), judges = $(".hosts").getBoundingClientRect(), at = hold.getBoundingClientRect(), ms = v.place === "out" ? 620 : 460;
    if (v.place === "out") pot.to(room.right + at.width, at.top, 0.9, 84 + 360, ms, 90);
    else if (v.place === "in") pot.to(judges.left + judges.width * 0.2, $(".table").getBoundingClientRect().top + 6, 0.9, 0, ms, 50);
    else pot.to(at.left + at.width / 2, at.bottom, 1, 0, ms, 30);
    await nap(ms);
    if (v.place === "glare" || v.place === "unknown") { pot.el.remove(); li.classList.remove("gave"); }
  }
  await nap(v.place === "glare" ? 2000 : 1300);
  if (mine !== turn) return;
  if (pot) pot.el.remove();
  li.classList.remove("on");
  stage.classList.remove("hit", "nope");
  stage.dataset.mood = "calm";
  $("#bang").textContent = $("#bubble").textContent = "";
}

async function play() {
  const mine = ++turn;
  if (wake) wake();
  skipping = calm;
  render();
  step("play");
  if (narrow.matches) toStage();
  for (let i = 0; i < vs.length && !skipping; i++) {
    $("#next").textContent = i < vs.length - 1 ? "다음 손님" : "결과 보기";
    await meet(i);
    if (mine !== turn) return;
  }
  done();
}

/** 알림 띠에 밀렸거나 많이 내려가 있으면 무대가 맨 위에 오게 한다. 다른 구역을 보고 있으면 끌고 오지 않는다. */
function toStage() {
  const { top, bottom } = party.getBoundingClientRect();
  if (bottom < 120 || (top > -80 && top < (above === 46 ? 50 : 120))) return; // 이미 맨 위로 올린 뒤라면 띠가 조금만 보여도 다시 맞춘다
  above = 46; // section의 scroll-margin-top
  fit();
  party.scrollIntoView();
}

let doneAt = 0; // 저절로 끝난 때. 같은 자리의 '다음 손님'을 누르던 손이 '결과 보내기'를 누르지 않게 한다
function done() {
  doneAt = skipping ? 0 : performance.now();
  me.swiped = true;
  keep();
  step("done");
  // 돌려보낸 손님은 빈손으로 흐려지고, 노려본 손님과 모르는 손님은 화분을 든 채 문 앞에 남는다
  const back = vs.map((v, i) => i).sort((a, b) => (vs[a].place !== "out") - (vs[b].place !== "out"));
  back.forEach((i, k) => {
    list.children[i].className = `guest m-${vs[i].place}${["out", "in"].includes(vs[i].place) ? " gave" : ""}`;
    list.children[i].style.cssText = `--col:${k % 3};--line:${k < 3 ? 0 : 1}`;
  });
  stage.dataset.mood = vs.some((v) => v.place === "in") ? "glad" : "glare";
  toStage();
}

$("#open").addEventListener("click", play);
// 판정 전에 누르면 판정부터 보여 주고, 판정 뒤에 누르면 다음 손님으로 간다
function next() { if (judged) hop = true; else quick = true; if (wake) wake(); }
$("#next").addEventListener("click", next);

// 무대를 왼쪽으로 밀어도 '다음 손님'과 같다. 세로 움직임이 더 크면 스크롤로 보고 무시한다
let grip = null;
stage.addEventListener("pointerdown", (e) => { grip = e.isPrimary && party.dataset.step === "play" ? [e.clientX, e.clientY] : null; });
stage.addEventListener("pointercancel", () => (grip = null));
stage.addEventListener("pointerup", (e) => {
  if (!grip) return;
  const x = e.clientX - grip[0], y = e.clientY - grip[1];
  grip = null;
  if (x > -40 || Math.abs(y) > -x || party.dataset.step !== "play") return;
  $("#swipe").hidden = true;
  next();
});
document.addEventListener("touchstart", () => {}, { passive: true }); // iOS에서 누른 모습(:active)이 바로 나오게
$("#skip").addEventListener("click", () => { skipping = true; if (wake) wake(); });
$("#more").addEventListener("click", () => { const q = $("#pq"); q.selectedIndex = (q.selectedIndex + 1) % q.options.length; play(); });
$("#pq").addEventListener("change", ready);
$("#toshelf").addEventListener("click", () => {
  const { slug } = now();
  if ($("#q").value !== slug) { $("#q").value = slug; ask(slug); }
  if (me.pet !== host) choose(host);
});
$$(".judges button").forEach((b) => b.addEventListener("click", () => {
  host = b.dataset.host;
  if (me.pet !== host) choose(host);
  ready();
}));
document.addEventListener("drawn", () => { if (me.pet && me.pet !== host) { host = me.pet; ready(); } });
$("#petname").value = me.name;
$("#petname").addEventListener("input", (e) => { me.name = e.target.value.trim().slice(0, 12); keep(); naming(); });
$("#petname").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.blur(); });

// ---------- 결과 카드 ----------
const CARD = [1080, 1350], CELL = (i) => [50 + (i % 3) * 335, i < 3 ? 892 : 1052];

/** 무대를 그대로 그린 SVG. 글자는 넣지 않고 캔버스에서 따로 쓴다. */
function cardArt() {
  const names = [...new Set([...vs.map((v) => `g-${v.fig}`), ...vs.filter((v) => v.item).map((v) => v.item.shape), "soil"])];
  const put = (name, x, y, w, style = "", turn = 0) => `<g style="${style}" transform="translate(${x} ${y})rotate(${turn} ${w / 2} ${w / 2})"><use href="#a-${name}" width="${w}" height="${name.startsWith("g-") ? (w * 176) / 120 : w}"/></g>`;
  const mood = { out: "--ok:0;--shock:1;opacity:.5", in: "--ok:0;--glad:1", glare: "--ok:0;--sweat:1", unknown: "--ok:0;--sweat:1", empty: "--ok:0;--sweat:1" };
  const at = [[428, 360], [638, 360], [848, 360], [428, 574], [638, 574], [848, 574]];
  const people = vs.map((v, i) => { const [x, y] = at[i] || at[5]; return put(`g-${v.fig}`, x, y, 142, mood[v.place]) + (v.item && (v.place === "glare" || v.place === "unknown") ? put(v.item.shape, x + 31, y + 88, 80) : ""); }).join("");
  const judges = (host === "both" ? ["cat", "dog"] : [host]).map((a, i) => { const el = $(`.j-${a}`).cloneNode(true), w = host === "both" ? 220 : 350; el.setAttribute("x", 30 + i * 160); el.setAttribute("y", 800 - (w * 220) / 210); el.setAttribute("width", w); el.setAttribute("height", (w * 220) / 210); return el.outerHTML; }).join("");
  const pots = vs.map((v, i) => { const [x, y] = CELL(i); return v.item ? put(v.item.shape, x, y - 4, 116, `opacity:${v.place === "unknown" ? 0.6 : 1}`, v.place === "out" ? 84 : v.place === "glare" ? 14 : 0) : ""; }).join("");
  const defs = names.map((n) => { const s = $(`#a-${n}`).cloneNode(true); s.setAttribute("overflow", "visible"); return s.outerHTML; }).join("");
  const face = vs.some((v) => v.place === "in") ? "glad" : "glare";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${CARD[0]}" height="${CARD[1]}" viewBox="0 0 ${CARD.join(" ")}"><style>.e{display:none}.e-${face}{display:inline}</style>${defs}
<path d="M0 0h1080v1350H0z" fill="#f7a98f"/><path d="${[...Array(14)].map((_, i) => `M${i * 80} 0h40v860h-40z`).join("")}" fill="#f9b7a0"/><path d="M392 336h650v490H392z" fill="#0f4a2e"/><path d="M412 356h610v470H412z" fill="#22324a"/>${people}
<path d="M0 860h1080v490H0z" fill="#f2c53d"/><path d="M0 790h1080v24H0z" fill="#5b3d22"/><path d="M0 814h1080v52H0z" fill="#8a6138"/>${judges}${pots}</svg>`;
}

const STAMP = { out: ["#a92417", "#fff"], glare: ["#ffe27a", "#15241d"], in: ["#14573a", "#fff"], unknown: ["#fff", "#15241d"], empty: ["#fff", "#15241d"] };

async function card() {
  const c = Object.assign(document.createElement("canvas"), { width: CARD[0], height: CARD[1] }), g = c.getContext("2d"), pic = new Image();
  pic.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(cardArt())}`;
  await Promise.all([pic.decode(), document.fonts.load("40px Jua", "가")]);
  g.drawImage(pic, 0, 0);
  const r = resultLine(hostName(), vs), { week, slug } = now();
  const write = (text, x, y, size, color = "#15241d", font = "Jua", room = 980, align = "left") => {
    g.font = `${font === "Jua" ? "" : "600 "}${size}px ${font}, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif`;
    g.fillStyle = color; g.textAlign = align;
    while (g.measureText(text).width > room && size > 18) { size -= 2; g.font = g.font.replace(/\d+px/, `${size}px`); }
    g.fillText(text, x, y);
  };
  write(`“${P.qs[slug][0]}”`, 50, 72, 34, "#15241d", "sans-serif");
  write(`${r.who} ${r.mid}`, 50, 150, 66);
  write(r.tail, 50, 250, 94);
  write(r.rest, 50, 308, 34, "#15241d", "sans-serif");
  vs.forEach((v, i) => {
    const [x, y] = CELL(i), [paper, ink] = STAMP[v.place];
    write(v.short, x + 128, y + 24, 25, "#4a3a10", "sans-serif", 195);
    write(v.name || "빈손", x + 128, y + 62, 34, "#15241d", "Jua", 195);
    write(v.small, x + 128, y + 95, 24, "#15241d", "sans-serif", 195);
    g.save();
    g.translate(x + 58, y + 112);
    g.rotate(-0.1);
    g.fillStyle = paper; g.strokeStyle = "#15241d"; g.lineWidth = 3;
    g.fillRect(-58, -20, 116, 38); g.strokeRect(-58, -20, 116, 38);
    write(SAYS[v.place], 0, 9, 27, ink, "Jua", 108, "center");
    g.restore();
  });
  write("답에서 맨 먼저 말한 식물 하나씩만 심사했어요. 자료에 없다고 괜찮은 게 아니에요.", 50, 1240, 28, "#15241d", "sans-serif");
  write(`출처: GenRank.com ${week} 답, 수의사 검수 전`, 50, 1282, 27, "#4a3a10", "sans-serif");
  write("ai-daengnyang.vercel.app", 50, 1326, 34);
  return new Promise((ok) => c.toBlob(ok, "image/png"));
}

let made = null;
const lineText = () => { const r = resultLine(hostName(), vs); return `${r.who} ${r.mid} ${r.tail}. ${r.rest}`; };
/** 보내는 주소에는 동물, 회차, 질문만 넣는다. 이름은 넣지 않는다. */
const partyUrl = () => `${location.href.split("#")[0]}#party=${host}/${$("#pq").value}`;

$("#card").addEventListener("click", async () => {
  if (doneAt && performance.now() - doneAt < 500) return;
  try { made = await card(); } catch (e) { made = null; }
  if (!made || !$("#sheet").showModal) return copy(`${lineText()} ${partyUrl()}`, "결과를 복사했습니다. 붙여 넣어 보내세요.");
  URL.revokeObjectURL($("#sheet img").src);
  $("#sheet img").src = $("#save").href = URL.createObjectURL(made);
  $("#sheet img").alt = lineText();
  $("#sheet").showModal();
});
$("#send").addEventListener("click", async () => {
  const file = new File([made], "daengnyang.png", { type: "image/png" }), data = { text: lineText(), url: partyUrl() };
  if (navigator.share) {
    try { return await navigator.share(navigator.canShare && navigator.canShare({ files: [file] }) ? { ...data, files: [file] } : data); } catch (e) { if (e.name === "AbortError") return; }
  }
  copy(`${data.text} ${data.url}`, "문장과 주소를 복사했습니다. 붙여 넣어 보내세요.");
});
$("#shut").addEventListener("click", () => $("#sheet").close());

// ---------- 다음 주 예상 ----------
/** 찍은 뒤 처음 열린 회차에서 그 손님의 화분을 돌려보냈는지 본다. 아직 새 회차가 없으면 null. */
function check(guess, rounds) {
  const r = rounds.find((x) => x.week > guess.week);
  if (!r) return null;
  const p = (r.q[P.guessQ] || []).find((x) => x[0] === guess.key);
  return { n: rounds.indexOf(r) + 1, v: p ? visit(p) : null, hit: !!p && visit(p).place === "out" };
}

function drawGuess() {
  if (!$("#guess")) return;
  const last = P.rounds[P.rounds.length - 1], g = me.guess;
  $$("[data-guess]").forEach((b) => b.setAttribute("aria-pressed", !!g && g.week === last.week && g.key === b.dataset.guess));
  const on = g && g.week === last.week && P.who[g.key], t = me.tally;
  $("#toguess b").textContent = on ? `${josa(P.who[g.key].short, "을/를")} 찍었어요` : "다음 회 찍어 두기";
  $("#guessed").hidden = !on && !t;
  $("#guessed").textContent = `${on ? `${josa(P.who[g.key].short, "을/를")} 찍었어요. 바꾸려면 다른 손님을 누르세요.` : ""}${t ? ` 지금까지 ${t[1]}번 찍어 ${t[0]}번 맞혔어요.` : ""}`.trim();
}

if (me.guess && P.who[me.guess.key]) {
  const got = check(me.guess, P.rounds);
  if (got) {
    const who = P.who[me.guess.key].short, went = got.v ? (got.v.name ? `${josa(got.v.name, "을/를")} 들고 ${{ out: "왔다가 그대로 돌아갔어요", glare: "와서 눈총을 받았어요", in: "와서 받아 줬어요", unknown: "왔지만 몰라서 받지 않았어요" }[got.v.place]}` : "빈손으로 왔어요") : "오지 않았어요";
    $("#told p").innerHTML = `<b>${got.v ? (got.hit ? "예상이 맞았어요!" : "이번엔 빗나갔어요.") : "이번엔 무효예요."}</b> ${got.n}회 ${esc(P.qs[P.guessQ][1])}에서 ${josa(who, "은/는")} ${esc(went)}. <a href="https://www.genrank.com/ko-kr/q/${esc(P.guessQ)}">GenRank.com</a>`;
    $("#told").hidden = false;
    if (got.v && !me.guess.told) { me.tally = [(me.tally ? me.tally[0] : 0) + got.hit, (me.tally ? me.tally[1] : 0) + 1]; me.guess.told = true; keep(); }
  }
}
$("#ok").addEventListener("click", () => { $("#told").hidden = true; me.guess = null; keep(); drawGuess(); });
$$("[data-guess]").forEach((b) => b.addEventListener("click", () => {
  me.guess = { week: P.rounds[P.rounds.length - 1].week, key: b.dataset.guess };
  $("#told").hidden = true;
  keep();
  drawGuess();
}));

// ---------- 시작 ----------
function readParty() {
  if (!location.hash.startsWith("#party=")) return;
  const m = /^#party=(cat|dog|both)\/(.+)$/.exec(location.hash);
  if (!m || ![...$("#pq").options].some((o) => o.value === m[2])) return toast(MSG.badparty.say);
  host = m[1];
  $("#pq").value = m[2];
}
readParty();
addEventListener("hashchange", () => { if (location.hash.startsWith("#party=")) { readParty(); ready(); } });
$("#book").open = false;
drawGuess();
ready();
document.fonts.ready.then(fit);
narrow.addEventListener("change", refit);
addEventListener("orientationchange", () => setTimeout(refit, 300));
new ResizeObserver(refit).observe($("#news"));
new ResizeObserver(refit).observe($("#told"));
