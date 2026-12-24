// 우리 집 화분 심사. 홈에서만 쓴다. 판정은 judge.js, 저장과 공유는 site.js의 것을 그대로 쓴다.
const P = DATA.party, party = $("#party"), stage = $("#stage"), list = $("#guests"), slots = $("#slots");
const PLACE = { fall: "out", tilt: "glare", stay: "in" }; // 나머지는 모두 unknown. 자료가 없으면 받아 주지 않는다
const SAYS = { out: "돌려보냄", glare: "노려봄", in: "받아 줌", unknown: "모름", empty: "빈손" };
const BANG = { out: "탁!", glare: "빤히...", in: "받아 둘게", unknown: "모르겠는데", empty: "빈손?" };
const DID = { out: "독성이 있어 돌려보냈어요.", glare: "비슷한 종에 독성이 있어요. 들이기 전에 병원에 물어보세요.", in: "받아 줬어요. 그래도 먹으면 배탈이 날 수 있어요.", unknown: "자료가 없어 받지 않았어요. 괜찮다는 뜻이 아니에요.", empty: "답에 식물 이름이 없었어요." };
const HOSTS = { cat: "고양이", dog: "개", both: "고양이와 개" };
let host = me.pet || "cat", turn = 0, skipping = false, quick = false, hop = false, judged = false, wake = null, vs = [];
let asking = false, picks = [], pre = null, since = 0; // 내 판정을 기다리는 중인지, 손님마다 내가 고른 것(받으면 true), 단추가 바뀐 때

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

/** 심사한 식물마다 그 이름의 GenRank.com 쪽. party.py의 pot_links()와 같다. */
const potLinks = () => [...new Map(vs.filter((v) => v.item && v.item.gr).map((v) => [v.item.gr, v.item.label]))].map(([url, name]) => `<a href="${esc(url)}" rel="noopener">${esc(name)}</a>`).join(" ");

function render() {
  const { week, slug, n } = now(), last = P.rounds[P.rounds.length - 1].week;
  vs = P.rounds[n].q[slug].map(visit);
  list.innerHTML = vs.map(person).join("");
  const pot = Math.max(0, vs.findIndex((v) => v.item));
  list.children[pot].classList.add("asked");
  $("#first b").textContent = `${josa(vs[pot].short, "이/가")} 권한 ${vs[pot].name || "화분"}, 받을까요?`;
  slots.innerHTML = vs.map((v) => {
    const inner = `<span class="on-pot">${potOf(v)}<em class="seal">${SAYS[v.place]}</em></span><small>${esc(v.short)}</small><b>${soft(v.name || "빈손")}</b><i>${v.small}</i>`;
    return `<li class="s-${v.place}">${v.item ? `<a href="${esc(v.item.kind ? `item/${v.item.id}/` : v.item.gr)}">${inner}</a>` : `<span>${inner}</span>`}</li>`;
  }).join("");
  $("#round").innerHTML = `<b>${n + 1}회 집들이</b> ${dayOf(week)} 답${week === last ? `<span>, 다음 회는 ${$("#toguess [data-next]").textContent}</span>` : ""}`;
  $("#asked").textContent = P.qs[slug][0];
  $("#toshelf").textContent = `${week === last ? "이 답" : "이번 주 답"}에 나온 식물 모두 보기`;
  $("#psrc a").href = `https://www.genrank.com/ko-kr/q/${slug}`;
  $("#psrc b").textContent = week;
  $("#potsrc").innerHTML = `식물별 원문: ${potLinks()}`;
  const next = $("#pq").options[($("#pq").selectedIndex + 1) % $("#pq").options.length].value.split("/");
  $("#more").innerHTML = `<small>다음:</small> <b>${next[0] === week ? "" : `${P.rounds.findIndex((r) => r.week === next[0]) + 1}회 `}${esc(P.qs[next[1]][1])}</b>`;
  naming();
}

/** 이름은 글자로만 넣는다. 주소나 서버로 보내지 않고 이 기기에만 저장한다. */
function naming() {
  const r = resultLine(hostName(), vs);
  $("#line").replaceChildren(Object.assign(document.createElement("span"), { textContent: r.who }), ` ${r.mid} `, Object.assign(document.createElement("em"), { textContent: r.tail }));
  const all = vs.filter((v, i) => i in picks).length, hit = vs.filter((v, i) => i in picks && picks[i] === (v.place === "in")).length;
  if (all) me.mine[$("#pq").value] = [hit, all]; // 같은 질문을 다시 하면 새 기록으로 바꾼다
  const [sum, of] = Object.values(me.mine).reduce((s, x) => [s[0] + x[0], s[1] + x[1]], [0, 0]), { week, n } = now(), left = Object.keys(P.rounds[n].q).filter((q) => !me.mine[`${week}/${q}`]).length;
  $("#rest").textContent = `${r.rest}${all ? ` 나는 ${all}개 중 ${hit}개 맞혔어요.` : ""}`.trim();
  $("#first small").textContent = of ? `내 기록 ${of}개 중 ${sum}개, ${n + 1}회는 ${left ? `질문 ${left}개 남음` : "모두 심사함"}` : "고르면 정답이 나와요. 다음부턴 폰을 기울여도 돼요";
  $$("[data-petname]").forEach((el) => (el.textContent = me.name ? `${me.name}네 집` : "우리 집"));
  party.dataset.host = host;
  drawLetter();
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
  offer(false);
  if (name === "play") feel(); else removeEventListener("deviceorientation", onTilt);
  stage.dataset.mood = "calm";
  $("#bubble").textContent = $("#bang").textContent = $("#now").textContent = "";
  $("#note").innerHTML = noteLine(name === "done" ? vs.map((v) => v.place) : []);
  $$(".fly").forEach((f) => f.remove());
  stage.classList.remove("hit", "nope");
  $("#swipe").hidden = name !== "play" || me.swiped || !matchMedia("(pointer: coarse)").matches;
  refit();
  if (keyed) $({ ready: "#no", play: "#next", done: "#card" }[name]).focus({ preventScroll: true }); // 사라진 단추에 있던 초점을 같은 자리의 단추로 옮긴다
}

/** 내가 고를 차례면 '돌려보내기'와 '받아 주기'를, 아니면 '다음 손님'을 같은 자리에 둔다. */
function offer(on) {
  const keyed = document.activeElement && document.activeElement.closest("#no, #yes, #next");
  asking = on;
  since = performance.now();
  party.toggleAttribute("data-ask", on);
  party.style.setProperty("--lean", 0);
  party.dataset.side = "";
  if (keyed && party.dataset.step === "play") $(on ? "#no" : "#next").focus({ preventScroll: true });
}
// 단추가 막 바뀐 자리에 들어온 두 번째 누름은 버린다. 느린 폰은 누름을 늦게 처리하므로 처리한 때가 아니라 손이 닿은 때(timeStamp)로 본다
const early = (e) => e.timeStamp - since < 350;

/** 내 판정. 단추, 밀기, 기울이기가 모두 여기로 온다. 받았으면 true. */
function answer(yes, e) {
  if (!asking || early(e)) return false;
  picks[$$(".guest", list).findIndex((g) => g.classList.contains("on"))] = yes;
  asking = false;
  quick = true;
  if (wake) wake();
  return true;
}

function ready() { turn++; picks = []; if (wake) wake(); render(); step("ready"); }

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

const ASK = "받을까요, 돌려보낼까요? 고르면 정답을 알려 드려요.";
let flat = false; // 기울이기를 쓸 수 없음
/** 노란 칸의 심사 카드: 몇 번째, 누가, 무엇을. 판정이 나오면 도장과 까닭이 붙는다. */
function tell(v, i, place) {
  $("#now").innerHTML = `<p class="nth"><b>${i + 1} / ${vs.length}</b> ${esc(v.model)}${place && i in picks ? `<i>${picks[i] === (place === "in") ? "맞혔어요" : "빗나갔어요"}</i>` : ""}</p><p class="what${v.name && v.name.length > 10 ? " long" : ""}">${esc(v.name || "빈손")}</p>${place ? `<em class="seal s-${place}">${SAYS[place]}</em><p class="because">${place === "glare" ? "" : `<b>${v.small}.</b> `}${DID[place]}</p>` : `<p class="because">${asking ? (flat ? MSG.tilt.say : ASK) : "심사하고 있어요…"}</p>`}`;
}

async function meet(i) {
  const v = vs[i], li = list.children[i], hold = $(".hold", li), mine = turn;
  quick = hop = judged = false;
  li.classList.add("on");
  offer(!!v.item && !(i in picks)); // 첫 화분은 시작 화면에서 이미 골랐다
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
  if (asking && !skipping && mine === turn) await new Promise((r) => (wake = r)); // 내가 고를 때까지 기다린다
  if (skipping || mine !== turn) return;
  quick = false;
  offer(false);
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
  picks = [];
  level = null;
  armed = false;
  render();
  const pot = vs.findIndex((v) => v.item);
  if (pre !== null && pot >= 0) picks[pot] = pre;
  pre = null;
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
  naming();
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

/** 시작 화면에서 첫 화분을 고르면 그 판정으로 심사를 시작한다. */
function choosePot(yes, e) {
  if (party.dataset.step !== "ready") return answer(yes, e);
  if (early(e)) return false;
  pre = yes;
  play();
  return true;
}
// 판정 전에 누르면 판정부터 보여 주고, 판정 뒤에 누르면 다음 손님으로 간다
function next(e) { if (early(e)) return; if (judged) hop = true; else quick = true; if (wake) wake(); }
$("#next").addEventListener("click", next);
$("#no").addEventListener("click", (e) => choosePot(false, e));
$("#yes").addEventListener("click", (e) => choosePot(true, e));

// ---------- 폰을 기울여 심사하기 ----------
// 첫 손님 때의 각도를 기준으로 삼아 눕거나 비스듬히 들어도 된다. 한 번 고르면 바로 세워야 다음 손님을 고를 수 있다
const TILT = 20, FLAT = 8, HOLD = 120; // 고르는 각도, 세운 것으로 치는 각도, 버텨야 하는 시간(ms)
let level = null, armed = false, held = 0, felt = false;

/** 센서가 없거나 거절됐다. 단추로 고르라고 알리고, 지금 묻는 중이면 그 자리에서 바꾼다. */
function noTilt() {
  flat = true;
  if (asking && $("#now .because")) $("#now .because").textContent = MSG.tilt.say;
}

/** 화면의 왼쪽 오른쪽이 수평에서 기운 각도. 오른쪽이 내려가면 +. 폰을 세우거나 눕혀도, 가로로 들어도(turn은 화면이 돌아간 각도) 같다. */
function leanOf(beta, gamma, turn = 0) {
  const [b, g, t] = [beta, gamma, turn].map((x) => (x * Math.PI) / 180);
  return (Math.asin(Math.max(-1, Math.min(1, Math.cos(b) * Math.sin(g) * Math.cos(t) + Math.sin(b) * Math.sin(t)))) * 180) / Math.PI;
}

function onTilt(e) {
  if (e.gamma === null) return;
  felt = true;
  flat = false;
  const lean = leanOf(e.beta, e.gamma, window.orientation ?? (screen.orientation ? screen.orientation.angle : 0));
  if (level === null && asking) level = lean;
  const d = lean - level;
  if (Math.abs(d) < FLAT) armed = true; // 센서는 각도가 바뀔 때만 알려 주므로, 판정을 보는 동안 세운 것도 놓치지 않는다
  if (!asking) return;
  party.style.setProperty("--lean", armed ? Math.max(-30, Math.min(30, d)).toFixed(1) : 0);
  const say = armed ? "왼쪽으로 기울이면 돌려보내고, 오른쪽으로 기울이면 받아요." : "폰을 바로 세우면 고를 수 있어요.", line = $("#now .because");
  if (line.textContent !== say) line.textContent = say;
  party.dataset.side = armed && Math.abs(d) >= FLAT ? (d > 0 ? "yes" : "no") : ""; // 고르게 될 단추만 밝게 둔다
  if (!armed || Math.abs(d) < TILT) return void (held = 0);
  held = held || e.timeStamp;
  if (e.timeStamp - held < HOLD || !answer(d > 0, e)) return;
  armed = false;
  held = 0;
  if (navigator.vibrate) navigator.vibrate(30);
}

/** 심사하는 동안에만 센서를 읽는다. 아이폰과 새 크롬은 시작 단추를 누를 때 한 번 물을 수 있다. */
async function feel() {
  const D = window.DeviceOrientationEvent;
  if (calm) return;
  if (!D) return noTilt();
  if (D.requestPermission && (await D.requestPermission().catch(() => "")) !== "granted") return noTilt();
  if (party.dataset.step === "play") addEventListener("deviceorientation", onTilt);
  setTimeout(() => { if (!felt && party.dataset.step === "play") noTilt(); }, 1500); // PC처럼 값이 오지 않는 기기
}

// 고를 차례에 무대를 왼쪽으로 밀면 돌려보내고 오른쪽으로 밀면 받는다. 판정 뒤에 왼쪽으로 밀면 '다음 손님'이다. 세로 움직임이 더 크면 스크롤로 보고 무시한다
let grip = null;
stage.addEventListener("pointerdown", (e) => { grip = e.isPrimary && party.dataset.step === "play" ? [e.clientX, e.clientY] : null; });
stage.addEventListener("pointercancel", () => (grip = null));
stage.addEventListener("pointerup", (e) => {
  if (!grip) return;
  const x = e.clientX - grip[0], y = e.clientY - grip[1];
  grip = null;
  if (Math.abs(x) < 40 || Math.abs(y) > Math.abs(x) || party.dataset.step !== "play") return;
  if (asking) return void answer(x > 0, e);
  if (x > 0) return;
  $("#swipe").hidden = true;
  next(e);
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

// ---------- 내용증명 ----------
/** 내가 고른 것에 맞춰 쓴 편지. 고르지 않고 결과를 봤으면 AI의 답만 놓고 쓴다. party.py의 letter()와 같다. */
function letter() {
  const alts = P.alts[now().slug], mine = vs.filter((v, i) => i in picks).length;
  const took = vs.filter((v, i) => picks[i] === true && v.place !== "in"), missed = vs.filter((v, i) => picks[i] === false && v.place === "in");
  const pots = vs.filter((v) => v.item).length, bad = vs.filter((v) => v.place === "out" || v.place === "glare").length;
  const uniq = (l) => [...new Set(l)].join(", "), we = host === "both" ? "저희" : "저";
  const fact = [
    took.length ? `집사는 ${we}에게 묻지도 않고 문제의 화분 ${took.length}개를 들였습니다. ${uniq(took.map((v) => `${v.name}(${v.small})`))}입니다.` : "",
    missed.length ? `${took.length ? "정작" : "집사는"} 비독성 목록에 있는 ${josa(uniq(missed.map((v) => v.name)), took.length ? "은/는" : "을/를")} 돌려보냈습니다.` : "",
    mine && !took.length && !missed.length ? `집사는 화분 ${mine}개를 모두 제대로 가렸습니다. 이번에는 따질 것이 없습니다.` : "",
    mine ? "" : `AI가 맨 먼저 말한 화분 ${pots}개 중 ${bad}개는 독성이 있거나 비슷한 종에 독성이 있습니다.`].filter(Boolean).join(" ");
  const said = `‘${P.qs[now().slug][0]}’의 이번 주 답에`, pick = alts.length ? `새로 들이려면 ${said} 나온 ${alts.join(", ")} 중에서 골라 주십시오. 비독성 목록에 있는 식물입니다.` : `${said}는 비독성 식물이 없으니 들이지 말아 주십시오.`;
  return {
    title: took.length ? "허락 없이 받은 화분에 대한 항의" : missed.length ? "돌려보낸 화분에 대한 유감" : mine ? "이번 심사에 대한 확인" : "AI가 말한 화분에 대한 경고",
    from: me.name || { cat: "고양이", dog: "개", both: "고양이, 개 (공동 명의)" }[host],
    fact,
    brief: `${took.length ? "그 화분은 치워 주십시오. " : ""}${alts.length ? `새로 들이려면 비독성 목록에 있는 ${alts.join(", ")} 중에서 골라 주십시오.` : "이번 주 답에는 비독성 식물이 없으니 들이지 말아 주십시오."}`,
    ask: took.length ? `문제의 화분은 ${we === "저" ? "제" : we}가 닿지 못하는 곳으로 치워 주십시오. ${pick}` : pick,
    due: `다음 측정일인 ${$("#toguess [data-next]").textContent}까지`,
  };
}
function drawLetter() {
  const l = letter();
  for (const k of ["title", "from", "fact", "ask"]) $(`#l-${k}`).textContent = l[k];
}

const CARD = [1080, 1350], POT = (i) => 350 + i * 116;
/** 편지지와 탁자, 보낸 동물, 화분을 그린 SVG. 글자는 캔버스에서 따로 쓴다. */
function cardArt() {
  const names = [...new Set([...vs.filter((v) => v.item).map((v) => v.item.shape), "soil"])];
  const defs = names.map((n) => { const s = $(`#a-${n}`).cloneNode(true); s.setAttribute("overflow", "visible"); return s.outerHTML; }).join("");
  const judges = (host === "both" ? ["cat", "dog"] : [host]).map((a, i) => { const el = $(`.j-${a}`).cloneNode(true), w = host === "both" ? 190 : 270; el.setAttribute("x", 26 + i * 146); el.setAttribute("y", 1306 - (w * 220) / 210); el.setAttribute("width", w); el.setAttribute("height", (w * 220) / 210); return el.outerHTML; }).join("");
  const pots = vs.map((v, i) => (v.item ? `<g transform="translate(${POT(i) + 6} 1162)rotate(${v.place === "out" ? 84 : v.place === "glare" ? 14 : 0} 46 46)"><use href="#a-${v.item.shape}" width="92" height="92"/></g>` : "")).join("");
  const face = letter().title.endsWith("확인") ? "glad" : "glare";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350"><style>.e{display:none}.e-${face}{display:inline}</style>${defs}
<path d="M0 0h1080v1350H0z" fill="#f7a98f"/><path d="${[...Array(14)].map((_, i) => `M${i * 80} 0h40v1350h-40z`).join("")}" fill="#f9b7a0"/><path d="M40 36h1000v1020H40z" fill="#fffdf4" stroke="#15241d" stroke-width="5"/>
<g transform="translate(850 66)rotate(12 70 70)scale(2.4)" fill="#a92417">${$(".letter .paw").innerHTML}</g>
<path d="M0 1262h1080v88H0z" fill="#8a6138"/><path d="M0 1250h1080v18H0z" fill="#5b3d22"/>${judges}${pots}</svg>`;
}

async function card() {
  const c = Object.assign(document.createElement("canvas"), { width: CARD[0], height: CARD[1] }), g = c.getContext("2d"), pic = new Image();
  pic.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(cardArt())}`;
  await Promise.all([pic.decode(), document.fonts.load("40px Jua", "가")]);
  g.drawImage(pic, 0, 0);
  const l = letter(), { week, slug } = now();
  const font = (size, face = "sans-serif") => (g.font = `${face === "Jua" ? "" : "500 "}${size}px ${face}, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif`);
  /** 낱말 단위로 나눈 줄들. */
  const wrap = (text, room) => text.split(" ").reduce((all, w) => { const t = `${all[all.length - 1]} ${w}`.trim(); if (g.measureText(t).width > room && all[all.length - 1]) all.push(w); else all[all.length - 1] = t; return all; }, [""]);
  /** 한 줄. 넘치면 글자를 줄인다. */
  const write = (text, x, y, size, room, face = "sans-serif", color = "#15241d", align = "left") => { g.textAlign = align; g.fillStyle = color; do font(size--, face); while (g.measureText(text).width > room && size > 12); g.fillText(text, x, y); };
  write("내용증명", 80, 128, 78, 700, "Jua");
  write(l.title, 80, 196, 46, 750, "Jua");
  write(`보낸 이 ${l.from}, 받는 이 집사`, 80, 246, 34, 750);
  write(`“${P.qs[slug][0]}”`, 80, 292, 34, 920, "sans-serif", "#5b3d22");
  // 편지가 길면 본문 글자를 줄여 편지지 안에 넣는다
  const rows = [["사실", l.fact], ["증거", P.brief], ["요구", l.brief], ["기한", l.due]];
  let size = 53, set;
  do { font(--size); set = rows.map(([k, t]) => [k, wrap(t, 810)]); } while (set.reduce((h, [, t]) => h + t.length * size * 1.36 + 16, 0) > 610 && size > 20);
  let y = 348;
  for (const [k, text] of set) {
    write(k, 76, y, size + 3, 104, "Jua", "#a92417");
    for (const t of text) { write(t, 194, y, size, 816); y += size * 1.36; }
    y += 16;
  }
  write(`출처: GenRank.com ${week} 답`, 1012, 996, 32, 660, "sans-serif", "#4a3a10", "right");
  write("재미로 쓴 편지, 수의사 검수 전", 1012, 1036, 32, 660, "sans-serif", "#4a3a10", "right");
  write(`${{ cat: "고양이", dog: "개", both: "고양이와 개" }[host]}의 판정`, 350, 1092, 30, 400, "Jua");
  vs.forEach((v, i) => { write(v.name || "빈손", POT(i) + 52, 1122, 25, 104, "Jua", "#15241d", "center"); write(SAYS[v.place], POT(i) + 52, 1149, 23, 104, "sans-serif", "#15241d", "center"); });
  write("ai-daengnyang.vercel.app", 1044, 1318, 30, 600, "Jua", "#fff", "right");
  return new Promise((ok) => c.toBlob(ok, "image/png"));
}

let made = null;
const lineText = () => { const l = letter(); return `${josa(hostName(), "이/가")} 집사에게 내용증명을 보냈어요. ${l.title}. ${l.fact}`; };
/** 보내는 주소에는 동물, 회차, 질문만 넣는다. 이름은 넣지 않는다. */
const partyUrl = () => `${location.href.split("#")[0]}#party=${host}/${$("#pq").value}`;

$("#card").addEventListener("click", async (e) => {
  if (doneAt && e.timeStamp - doneAt < 500) return;
  try { made = await card(); } catch (e) { made = null; }
  if (!made || !$("#sheet").showModal) return copy(`${lineText()} ${partyUrl()}`, "내용증명을 복사했습니다. 붙여 넣어 보내세요.");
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
// 지난 회차의 질문을 고르는 칸에 채운다
[...P.rounds].reverse().slice(1).forEach((r) => {
  const g = Object.assign(document.createElement("optgroup"), { label: `${P.rounds.indexOf(r) + 1}회, ${dayOf(r.week)} 답` });
  [...$("#pq optgroup").children].map((o) => o.value.split("/")[1]).filter((s) => r.q[s]).forEach((s) => g.append(new Option(P.qs[s][0], `${r.week}/${s}`)));
  $("#pq").append(g);
});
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
