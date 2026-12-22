// judge.py와 같은 계산. tests/test_site.py가 모든 항목에서 두 결과가 같은지 확인한다.
const PET = { cat: "고양이", dog: "개" };
const RANGE = { cat: [0.5, 15], dog: [0.5, 90] };
const CHOCO_G = 10, CHOCO_BAR = 100;
const MILD = "가벼운 증상이 나타나는 양";
const NOT_OK = "괜찮다는 뜻이 아닙니다.";
const CALL = "바로 동물병원에 전화하세요.";
const LEAD = {
  over: `먹었다면 위험한 양이에요. ${CALL}`, touch: `먹었다면 위험한 양이에요. ${CALL}`, lower: `기준보다 적어도 증상이 보고된 양이에요. 먹었다면 ${CALL}`,
  class: `기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요. 먹었다면 ${CALL}`,
  null: "기준 수치를 확인하지 못했어요. 괜찮다는 뜻이 아니에요.", below: "기준보다 적은 양이에요. 괜찮다는 뜻이 아니에요.",
};

/** 항목 페이지에서 동물을 고르기 전의 첫 문장. judge.py의 before와 같다. */
const before = (item) => `고양이나 개가 먹었다면 위험할 수 있는 ${item.kind === "medicine" ? "약" : "초콜릿"}이에요. 먹었다면 바로 전화하세요.`;

const num = (x) => String(x);
const same = (x, t) => Math.abs(x - t) <= 1e-9 * t;
const sig3 = (x) => (x <= 0 ? 0 : Number(x.toPrecision(3)));

function josa(word, pair) {
  const [withFinal, without] = pair.split("/");
  const c = word.replace(/\([^)]*\)|[’”"')\s]/g, "").slice(-1) || "가";
  let final;
  if (c >= "가" && c <= "힣") final = (c.charCodeAt(0) - 0xac00) % 28;
  else if (/\d/.test(c)) final = { 0: 21, 1: 8, 3: 16, 6: 1, 7: 8, 8: 8 }[c] || 0;
  else final = { l: 8, m: 16, n: 4, r: 8, g: 16 }[c.toLowerCase()] || 0;
  return word + (!final || (withFinal === "으로" && final === 8) ? without : withFinal);
}

function mgkg(x, ...limits) {
  let v = sig3(x);
  const step = 10 ** (Math.floor(Math.log10(x)) - 2);
  for (const t of limits) {
    if (t === null || t === undefined || same(x, t)) continue;
    if (x < t && t <= v) v = sig3(v - step);
    else if (v <= t && t < x) v = sig3(v + step);
  }
  return num(v);
}

function ratio(x) {
  if (same(x, 1)) return "100%";
  if (x < 1) return x < 0.01 ? "1% 미만" : `${Math.max(1, Math.min(99, Math.floor(x * 100 + 0.5)))}%`;
  return `약 ${num(x >= 99.95 ? Math.floor(x + 0.5) : Math.floor(x * 10 + 0.5) / 10)}배`;
}

const gramEdge = (limit, kg, mgg) => Math.ceil(((limit * kg) / mgg) * 10 - 1e-6) / 10;

function amountText(item, n) {
  if (item.kind !== "medicine") return `${num(n)}g`;
  return n === 1 ? item.unit : num(n) + item.u + (item.vol ? `(${item.vol}씩)` : "");
}

const cacaoText = (item) => (item.range ? `카카오 ${item.range[0]}~${item.range[1]}% 중 높은 ${item.cacao}%로 계산` : `카카오 ${item.cacao}%`);

function judge(item, a, kg, ref, amount) {
  if (!item || !item.kind) {
    if (item && item.check) return { place: "check", level: "check", tag: "포장에서 성분 확인", why: "같은 제품을 찾지 못했거나 여러 가지", line: item.check };
    if (item && item.choco) return { place: "unknown", level: "unlisted", tag: "", why: "초콜릿이라면 위의 안내를 읽어 주세요", line: "" };
    return { place: "unknown", level: "unlisted", tag: "아직 대조하지 못함", why: "아직 자료와 대조하지 못함", line: `이 이름은 아직 자료와 대조하지 못했습니다. ${NOT_OK}` };
  }
  const who = `${num(kg)}kg ${PET[a]}`;
  if (item.kind === "plant") return ref.plant[item.status];
  if (item.kind === "noted") return item.say[a];
  if (item.kind === "xylitol") {
    if (a === "dog") return { place: "fall", level: "over", lead: "초콜릿도 자일리톨도 위험해요. 주지 마세요.", tag: "개에게 위험한 자일리톨", why: "제품 이름에 자일리톨이 들어 있음", line: `제품 이름에 자일리톨이 들어 있습니다. 개는 약 ${ref.xyl[0]}mg/kg을 넘으면 저혈당과 관련되고, ${ref.xyl[1]}mg/kg을 넘으면 일부 개에게 심한 간 손상이 올 수 있습니다. 이 제품의 함량은 확인하지 못했습니다.` };
    return { place: "away", level: "note", lead: "초콜릿이라 고양이에게도 주지 마세요.", tag: "초콜릿이라 치워 두기", why: "초콜릿이라 고양이에게도 주면 안 됨", line: `${ref.xylCat} ${ref.choco.rest}` };
  }
  if (item.kind === "chocolate") {
    const g = amount === undefined ? CHOCO_G : amount;
    if (a === "cat") return { place: "away", level: "note", lead: "고양이에게 주지 마세요.", tag: "초콜릿, 치워 두기", why: `${cacaoText(item)}, 고양이의 기준 수치는 확인하지 못함`, line: `${cacaoText(item)}${item.range ? "한" : ""} 초콜릿입니다. 고양이에게 주지 마세요. 고양이의 기준 수치를 확인하지 못했습니다. ${NOT_OK}` };
    const c = ref.choco, dose = (g * item.mgg) / kg;
    const [name, key] = [["발작이 나타나는 양", "seizure"], ["심장 증상이 나타나는 양", "cardiac"], [MILD, "mild"]].find(([, k]) => dose >= c[k] || same(dose, c[k])) || [MILD, "mild"];
    const limit = c[key], r = dose / limit, edge = gramEdge(c.mild, kg, item.mgg), hit = r >= 1 || same(r, 1);
    const state = same(r, 1) ? "에 닿습니다" : `의 ${ratio(r)}입니다`;
    const level = hit ? (same(r, 1) ? "touch" : "over") : "below";
    return {
      place: hit ? "fall" : "away", level, lead: LEAD[level], tag: `${num(edge)}g부터 기준`, why: `${cacaoText(item)}, ${who}는 ${num(edge)}g부터 ${MILD}`,
      line: `${cacaoText(item)}${item.range ? "" : "로 어림"}하면 ${who}에게 ${num(g)}g은 ${mgkg(dose, c.mild, c.cardiac, c.seizure)}mg/kg, ${name}(${limit}mg/kg)${state}. ${num(edge)}g부터 ${MILD}에 닿습니다.${hit ? "" : ` 기준보다 적어도 ${NOT_OK}`}`,
    };
  }
  const n = amount === undefined ? 1 : amount, lines = [], why = [];
  let best = [-1, 0, ""], short = "";
  for (const [name, one] of Object.entries(item.mg)) {
    const dose = (one * n) / kg, t = ref.mg[name], th = t[a], low = t.low[a], rep = t.rep[a], high = t.high[a], mean = t.mean[a], again = rep ? ` ${rep[1]}` : "";
    const head = `${who}가 ${item.product} ${josa(amountText(item, n), "을/를")} 먹으면 ${name} ${mgkg(dose, th, low && low[0], high && high[0])}mg/kg`;
    why.push(`${name} ${num(one)}mg, ${who}에게 ${mgkg(one / kg, th, low && low[0], high && high[0])}mg/kg`);
    let reported = low ? ` ${low[1].replace(/있음$/, "있습니다")}.` : "";
    if (high && (dose > high[0] || same(dose, high[0]))) reported += ` ${high[1]}(${high[0]}mg/kg)${same(dose, high[0]) ? "에 닿습니다." : `의 ${ratio(dose / high[0])}입니다.`}`;
    let rank, level, line;
    if (th === null && t.cls) [rank, level, line] = [2, "class", `${head}입니다. ${PET[a]} 기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요. ${NOT_OK}`];
    else if (th === null) [rank, level, line] = [1, "null", `${head}입니다. 이 동물의 기준 수치를 확인하지 못했습니다. ${NOT_OK}`];
    else if (same(dose, th)) {
      const touch = t.over && a === "dog" ? " 정확히 같은 양이라, 넘음이 아니라 닿음으로 적었습니다." : "";
      [rank, level, line] = [4, "touch", `${head}, ${mean}(${th}mg/kg)에 닿습니다.${touch}${reported}`];
    } else if (dose > th) [rank, level, line] = [4, "over", `${head}, ${mean}(${th}mg/kg)의 ${ratio(dose / th)}입니다.${reported}`];
    else if (low && (dose > low[0] || same(dose, low[0]))) [rank, level, line] = [3, "lower", `${head}, ${mean}(${th}mg/kg)의 ${ratio(dose / th)}입니다. 하지만 더 적은 양에서도 증상 보고가 있습니다.${reported}`];
    else if (rep && rep[0] && (dose > rep[0] || same(dose, rep[0]))) {
      [rank, level, line] = [1, "repeat", `${head}, 한 번에 ${mean}(${th}mg/kg)의 ${ratio(dose / th)}입니다. 한 번 기준보다 적지만${again} ${NOT_OK}`];
      short = rep[2];
    } else [rank, level, line] = [0, "below", `${head}, ${mean}(${th}mg/kg)의 ${ratio(dose / th)}입니다.${again} 기준보다 낮아도 ${NOT_OK}`];
    lines.push(line + (t.sp ? ` ${t.sp}` : ""));
    const top = th ? dose / th : 0;
    if (rank > best[0] || (rank === best[0] && top > best[1])) best = [rank, top, level];
  }
  const [, top, level] = best, again = `한 번 기준보다 적지만, 되풀이해 먹으면 ${short} 보고`;
  const tag = { over: `기준의 ${ratio(top)}`, touch: "기준에 닿음", lower: "더 적은 양에서도 증상 보고", class: "기준 수치는 없지만 같은 계열이라 위험할 수 있음", repeat: again, null: "기준 수치 미확인", below: `기준의 ${ratio(top)}` }[level];
  return { place: level === "repeat" ? "tilt" : ["below", "null"].includes(level) ? "away" : "fall", level, lead: LEAD[level] || `${again}가 있어요. 괜찮다는 뜻이 아니에요.`, tag, why: `${(item.short || []).length ? `${item.product} ` : ""}${amountText(item, 1)}에 ${why.join(", ")}`, line: [...lines, ...(item.also ? [item.also] : [])].join(" ") };
}

/** 먹은 양을 자료의 양과 하나씩 견준다. judge.py의 against와 같다. */
function against(item, a, kg, ref, amount) {
  const cell = (mean, limit, dose) => [mean, limit, same(dose, limit) ? "닿음" : ratio(dose / limit)];
  if (item.kind === "chocolate" && a === "dog") {
    const c = ref.choco, dose = ((amount === undefined ? CHOCO_G : amount) * item.mgg) / kg;
    return [{ name: "메틸잔틴", dose: mgkg(dose, c.mild, c.cardiac, c.seizure), cells: [["가벼운 증상", "mild"], ["심장 증상", "cardiac"], ["발작", "seizure"]].map(([n, k]) => cell(n, c[k], dose)), more: "" }];
  }
  return Object.entries(item.mg || {}).map(([name, one]) => {
    const t = ref.mg[name], dose = (one * (amount === undefined ? 1 : amount)) / kg, low = t.low[a], rep = t.rep[a], high = t.high[a];
    let more = (t[a] && dose >= t[a] * (1 - 1e-9)) || !rep ? "" : rep[1];
    if (t[a] === null) more = t.cls ? `${PET[a]} 기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요.` : `${PET[a]}의 기준 수치를 확인하지 못했어요. 괜찮다는 뜻이 아니에요.`;
    return { name, dose: mgkg(dose, t[a], low && low[0], high && high[0]), cells: [...(t[a] ? [cell(t.mean[a], t[a], dose)] : []), ...(high ? [cell(high[1], high[0], dose)] : []), ...(low ? [cell(low[2], low[0], dose)] : [])], more };
  });
}

const hits = (j) => j.place === "fall" || ["related", "null", "note", "varies", "lick"].includes(j.level);

// 같이 키우는 집. 하나라도 걸리면 떨어뜨리고, 누구 때문인지 이름표에 쓴다.
const ORDER = ["fall", "tilt", "away", "check", "unknown", "stay"];
function judgeAll(item, pets, ref, amount) {
  const js = pets.map(([a, kg]) => ({ ...judge(item, a, kg, ref, amount), a }));
  const place = ORDER.find((p) => js.some((j) => j.place === p));
  const at = js.filter((j) => j.place === place);
  let tag = at[0].tag;
  if (js.length > 1 && (place === "fall" || place === "tilt")) {
    const none = at.find((j) => j.level === "class"), other = at.find((j) => j !== none);
    if (at.length === 1) tag = place === "fall" ? `${PET[at[0].a]} 때문에. ${tag}` : `${PET[at[0].a]}는 ${tag}`;
    else if (at[0].tag === at[1].tag) tag = place === "tilt" ? tag : `둘 다 ${tag.replace("으로 올라 있음", "")}`;
    else tag = none ? `${PET[other.a]}는 ${other.tag}, ${PET[none.a]}는 수치 없지만 같은 계열` : "고양이도 개도 걸림";
  }
  return { place, level: at[0].level, noNumber: at.every((j) => j.level === "class"), tag, hit: js.some(hits), whys: [...new Set(js.map((j) => j.why))], lines: [...new Set(js.map((j) => j.line))].filter(Boolean) };
}

if (typeof module !== "undefined") module.exports = { before, judge, judgeAll, against, hits, josa, ratio, mgkg, gramEdge };
