"""정적 사이트 생성: python3 build.py [--base-url https://...]  ->  dist/"""
import argparse
import datetime as dt
import json
import re
import shutil
from collections import Counter
from html import escape as h
from pathlib import Path
from urllib.parse import quote, urlsplit

import art
import party
from judge import CHOCO_BAR, CHOCO_G, NOT_OK, PET, RANGE, against, before, cacao_text, gram_edge, hits, josa, judge, mgkg, num, polite, ratio, reference, same, weight_edge
from links import GR, cat_links, categories, ext, q_url, src_line, week_list
from spell import SPELL, key_of, lookup

ROOT = Path(__file__).resolve().parent
SHARED = ROOT / "shared"  # hazards.json, genrank/(이번 주), genrank_prev/(지난주), genrank_prev2/(2주 전). 지난 자료는 없어도 된다
# 문제가 생겼을 때 화면에 뜨는 글. 브라우저도 같은 파일을 읽는다
MSG = {k: v["say"] for k, v in json.loads(re.search(r"const MSG = (\{.*?\n\});", (ROOT / "static/messages.js").read_text(), re.S)[1]).items()}
BASE_URL = "https://ai-daengnyang.vercel.app"
HOSPITAL = "https://map.naver.com/p/search/" + quote("24시 동물병원")
PET_WORDS = re.compile("고양이|강아지|반려동물|반려견|반려묘")
CACAO_SPAN = re.compile(r"(\d+)\s*%?\s*[~∼～–-]\s*(\d+)\s*%")  # 85% ~ 90%
SUGAR_FREE = re.compile("무설탕|슈가프리|sugar ?free", re.I)
CANDY = re.compile("캔디|사탕")
DEFAULT_KG = {"cat": 4, "dog": 5}
GIFT_PLANTS = "plants-best-general-2"
# 홈의 선반에서 고르는 질문. 식물 질문 넷은 심사와 이어지므로 모두 둔다
HOME = ["houseplants-easiest-care-ko", GIFT_PLANTS, "plants-best-general-3", "plants-indoor-air-quality-ko",
        "health-otc-best-pain-relief", "health-otc-best-cold-medicine-2", "food-chocolate-best-dark-chocolate"]
POTS = {"plant": ["#ffffff", "#f3bcc4", "#24477a"], "medicine": ["#c2371f", "#24477a", "#1c6b45"],
        "chocolate": ["#c2371f", "#24477a", "#d99a1c"]}
KIND = {"plant": "식물", "medicine": "약", "chocolate": "초콜릿"}
SAME = "AI가 말한 이름과 같은 제품인지 포장을 확인하세요."
KEEP = "사람이 먹을 것이라면 문이 닫히는 곳에 넣고, 떨어뜨리면 바로 주우세요."
XYLITOL = "성분표에서 자일리톨 확인"
FRESH_SHOWN = 3  # 홈의 새 이름 목록에 먼저 보이는 수
NO_PREV = "비교할 지난주 자료가 아직 없어요"

GROUPS = {
    "plant": {
        "fall": ("뺄 것", "ASPCA 개·고양이 목록 모두에 독성으로 올라 있거나, ASPCA 글이나 NC State가 독성으로 적은 식물입니다. 집에 들이지 마세요."),
        "tilt": ("들이기 전에 물어볼 것", "비슷한 종이 독성으로 올라 있어요. 동물병원에 먼저 물어보세요."),
        "stay": ("비독성으로 올라 있는 것", "그래도 먹으면 배탈이 날 수 있어요. 권하는 목록이 아닙니다."),
        "unknown": ("자료가 없는 것", f"찾아본 자료에 없거나 아직 대조하지 못한 이름입니다. {NOT_OK}")},
    "medicine": {
        "fall": ("닿는 곳에서 뺄 것", f"1정, 1병, 1포만 먹어도 기준에 닿거나, 더 적은 양에서도 증상 보고가 있는 약입니다. 기준 수치가 없는 같은 계열 약도 여기에 두고 이름표에 적었습니다. {KEEP}"),
        "tilt": ("되풀이해 먹으면 위험한 것", f"하나로는 한 번 먹은 기준보다 적지만, 되풀이해 먹은 경우의 보고가 있는 약입니다. {NOT_OK} 문이 닫히는 곳에 넣으세요."),
        "away": ("이것도 치워 둘 것", f"하나로는 기준 아래이거나, 핥거나 씹지 않게 둘 약이거나, 기준 수치를 확인하지 못한 약입니다. {NOT_OK} 까닭은 이름마다 적었습니다."),
        "check": ("포장에서 성분 확인할 것", "이 이름의 제품마다 성분이 다르거나 같은 제품을 찾지 못했습니다. 포장에서 아세트아미노펜·이부프로펜·슈도에페드린이 있는지 확인하세요."),
        "unknown": ("아직 대조하지 못한 것", f"성분을 자료와 대조하지 못한 이름입니다. {NOT_OK}")},
    "chocolate": {
        "fall": ("닿는 곳에서 뺄 것", f"{CHOCO_G}g만 먹어도 개의 가벼운 증상 기준에 닿거나, 이름에 자일리톨이나 마카다미아가 든 초콜릿입니다. {KEEP}"),
        "away": ("이것도 치워 둘 것", f"{CHOCO_G}g으로는 개의 기준 아래이거나, 고양이의 기준 수치를 확인하지 못한 초콜릿입니다. {NOT_OK}"),
        "unknown": ("이름만으로는 함량을 모르는 것", "하나씩 판정하지 않았습니다. 초콜릿이라면 위의 초콜릿 안내를 읽어 주세요. 괜찮다는 뜻이 아닙니다.")},
}


# ---------- 자료 ----------

def span_ko(weeks):
    """['2026-12-06', '2026-12-13', '2026-12-20'] -> '3번 측정(12월 6·13·20일)'. 주마다 하루를 잰 것이라 기간처럼 쓰지 않는다."""
    months = {}
    for d in map(dt.date.fromisoformat, weeks):
        months.setdefault(d.month, []).append(str(d.day))
    days = ", ".join(f"{m}월 {'·'.join(ds)}일" for m, ds in months.items())
    return f"{f'{len(weeks)}번' if len(weeks) > 1 else '이번'} 측정({days})"


def flat(name):
    return re.sub(r"\s", "", name).lower()


def core(name):
    """제형과 함량을 뗀 이름. '타이레놀정500밀리그람'과 '타이레놀'은 같고, '판콜'과 '판콜에스내복액'은 다르다."""
    return re.sub(r"(서방정|연질캡슐|캡슐|건조시럽|시럽|내복액|정|액)?(\d+밀리그[람램])?$", "", re.sub(r"\s", "", name))


def family(item):
    """식물, 약, 초콜릿 가운데 어디에 드는지."""
    return item.get("family") or {"xylitol": "chocolate"}.get(item["kind"], item["kind"])


def slim(item):
    """화면과 판정에 쓰는 만큼만 남긴다."""
    s = {"id": item["id"], "kind": item["kind"], "label": item["label"], "names": item["names"],
         "gr": item["genrank"][item["names"][0]], "shape": art.shape(item)}
    if item["kind"] == "plant":
        s.update(status=item["status"], sci=item["scientific"])
    elif item["kind"] == "medicine":
        u, vol = re.fullmatch(r"1([^(\d]+)(?:\((.+)\))?", item["unit"]).groups()
        s.update(product=item["product"], unit=item["unit"], u=u, vol=vol, mg=item["mg"], also=item.get("also"),
                 short=[n for n in item["names"] if core(n).lower() != core(item["product"]).lower()],  # AI가 덜 말한 이름. 계산에 쓴 제품을 옆에 적는다
                 differs=[n for n in item["names"] if item["product_differs"] or flat(n) != flat(item["product"])])
    elif item["kind"] == "noted":  # mg/kg으로 계산하지 않는 이름. 판정과 문장이 자료에 있다
        s.update(family=item["family"], say=item["say"], tell=item["tell"], verb=item["verb"], step=item.get("step"))
    elif item["kind"] == "chocolate":
        s.update(cacao=item["cacao_percent"], mgg=item["methylxanthine_mg_per_g"])
        span = CACAO_SPAN.search(item["label"])  # 이름에 함량 범위가 있으면 높은 쪽으로 판정한다
        if span:
            lo, hi = sorted(map(int, span.groups()))
            if item["cacao_percent"] != hi:
                raise ValueError(f"{item['id']}: 함량 범위의 높은 쪽({hi}%)으로 적어야 합니다")
            s["range"] = [lo, hi]
    return s


def parse(d, by_name, items, check):
    """질문 하나의 응답에서 이름별 줄을 만든다. 처음 보는 이름은 items에 더한다."""
    models = {m["model_id"]: m["name"] for m in d["models"]}
    category = d["question"]["categories"][0]
    q = {"slug": d["question"]["slug"], "text": d["question"]["text"], "week": d["week_start"], "categories": d["question"]["categories"],
         "kind": "plant" if "plants" in category else "medicine" if "health" in category else "chocolate",
         "answers": [{"model": models.get(r["model_id"], r["model_id"]), "text": r["response_text"],
                      "names": [(e["name"], e["slug"], e["rank"]) for e in r["entities"]], "pet": bool(PET_WORDS.search(r["response_text"]))} for r in d["responses"]]}
    rows = {}
    for n, r in enumerate(d["responses"]):
        for e in r["entities"]:
            key = key_of(by_name, e["name"], e["slug"])
            if key not in items:
                items[key] = {"id": key, "label": e["name"], "names": [e["name"]], "shape": "plain", "gr": f"{GR}/e/{e['slug']}"}
                if e["name"] in check:
                    items[key].update(check=re.sub("확인$", "확인하세요.", polite(check[e["name"]])), shape="label")
                elif q["kind"] == "chocolate":
                    items[key]["choco"] = 1
            row = rows.setdefault(key, {"id": key, "names": Counter(), "answers": set(), "rank": 0})
            row["names"][e["name"]] += 1
            row["answers"].add(n)
            row["rank"] += e["rank"]
    q["rows"] = sorted(rows.values(), key=lambda r: (-len(r["answers"]), r["rank"] / sum(r["names"].values()), r["id"]))
    for r in q["rows"]:
        r["name"] = r["names"].most_common(1)[0][0]
    return q


def in_text(q, names):
    """이름 추출이 빈 답이 주마다 있다. 답 본문에 이름이 글자 그대로 있으면 그 주에도 나온 이름으로 본다."""
    return any(n in a["text"] for a in q["answers"] for n in names)


def changed(q, old, items):
    """지난주 답에 없던 이름과 이번 주 답에서 빠진 이름. 표기만 다른 이름은 hazards 항목 하나로 묶여 있어 새 이름이 아니다."""
    now, was = {r["id"] for r in q["rows"]}, {r["id"] for r in old["rows"]}

    def names(r):
        return {*r["names"], *items.get(r["id"], {"names": []})["names"]}

    return {"week": old["week"], "said": said(old),
            "new": [r for r in q["rows"] if r["id"] not in was and not in_text(old, names(r))],
            "gone": [r["name"] for r in old["rows"] if r["id"] not in now and not in_text(q, names(r))]}


def said(*questions):
    """(동물을 말한 답, 답 전체)"""
    pets = [a["pet"] for q in questions for a in q["answers"]]
    return sum(pets), len(pets)


def load(data=SHARED):
    hazards = json.loads((data / "hazards.json").read_text())
    items = {i["id"]: slim(i) for i in hazards["items"]}
    by_name = lookup(hazards["items"])

    def read(folder, into):
        return [parse(json.loads(p.read_text()), by_name, into, hazards["check_label"]) for p in sorted((data / folder).glob("*.json"))]

    questions = read("genrank", items)
    weeks = {q["week"] for q in questions}
    if len(weeks) != 1:
        raise ValueError(f"질문마다 측정 주가 다릅니다: {sorted(weeks)}")
    week = weeks.pop()

    # 지난 측정 주. 질문마다 양쪽 주가 다 있을 때만 견준다
    prev = [q for q in read("genrank_prev", dict(items)) if q["week"] < week]
    prev2 = [q for q in read("genrank_prev2", dict(items)) if q["week"] < min([week, *(p["week"] for p in prev)])]
    old = {q["slug"]: q for q in prev}
    compare = {q["slug"]: changed(q, old[q["slug"]], items) for q in questions if q["slug"] in old}

    # 홈에서 세는 새 이름: 지난주 어느 질문의 답에도 없던 것만. 질문마다 견주면 다른 질문에 있던 이름도 '새 이름'이 된다
    was = {r["id"] for q in old.values() for r in q["rows"]}
    fresh = [i for i in dict.fromkeys(r["id"] for c in compare.values() for r in c["new"])
             if i not in was and not any(in_text(q, items[i]["names"]) for q in old.values())]

    # 여러 주를 합쳐 셀 때는 모든 질문이 다 있는 주만 쓴다. 오래된 주부터
    slugs = {q["slug"] for q in questions}
    weeks = {qs[0]["week"]: qs for qs in (prev2, prev, questions) if {q["slug"] for q in qs} == slugs and len({q["week"] for q in qs}) == 1}

    # '우리 집' 목록이 마지막으로 본 주와 견주는 데 쓰는, 주마다 나온 이름
    history = json.loads((data / "history.json").read_text()) if (data / "history.json").exists() else {}
    for w, qs in weeks.items():
        history[w] = sorted({r["id"] for q in qs for r in q["rows"]} | {i["id"] for i in items.values() if any(in_text(q, i["names"]) for q in qs)})
    site = {"hazards": hazards, "raw": {i["id"]: i for i in hazards["items"]}, "items": items, "questions": questions, "week": week, "by_name": by_name,
            "compare": compare, "fresh": fresh, "weeks": weeks, "history": dict(sorted(history.items())), "ref": reference(hazards),
            "quotes": json.loads((data / "quotes.json").read_text()) if (data / "quotes.json").exists() else []}
    site["parties"] = party.rounds(site, data / "parties.json")
    site["failed"] = json.loads((data / "failed.json").read_text())["on"] if (data / "failed.json").exists() else None
    site["gift"] = json.loads((data / "gift.json").read_text())
    return site


def tally(site, *kinds):
    """[(측정 주, 동물을 말한 답, 답 전체)]. 화면의 언급 수는 전부 여기서 센다."""
    return [(w, *said(*(q for q in qs if q["kind"] in kinds))) for w, qs in site["weeks"].items()]


def said_text(site, q):
    n, total = said(q)
    c = site["compare"].get(q["slug"])
    return f"이번 주 {total}개 중 {n}개" + (f", 지난주 {c['said'][1]}개 중 {c['said'][0]}개" if c else "")


def known(site, r):
    return bool(site["items"][r["id"]].get("kind"))


# ---------- AI 답 인용 ----------

def clean(text):
    """AI 답에서 꾸밈 기호, 링크, 추적 주소를 걷어 낸다. 말은 바꾸지 않는다."""
    text = re.sub(r"\s*\[강조 표시 (시작|끝)\]\s*", " ", text)  # 수집 때 붙은 화면 낭독용 표시
    text = re.sub(r"\(?\[((?:[^\[\]]|\[[^\]]*\])*)\]\([^)]*\)\)?", lambda m: "" if "." in m[1] else m[1], text)
    text = re.sub(r"https?://\S+|\[\d+\]|\*+|`+|~~", "", text)
    text = re.sub(r"(?m)^[\s#>•-]*(\d+\.\s+)?", "", text)
    return re.sub(r"[ \t]+", " ", text)


def cut(line, at, limit):
    if len(line) <= limit:
        return line
    start = max(0, at - 30)
    return ("…" if start else "") + line[start:start + limit].strip() + ("…" if start + limit < len(line) else "")


def excerpt(text, name, limit=150):
    """이름이 든 줄을 200자 안에서 그대로 옮긴다. 없으면 None."""
    for line in text.splitlines():
        if line.lstrip().startswith("|"):  # 표의 줄은 앞뒤가 끊겨 읽히지 않는다
            continue
        line = clean(line).strip(" |#")
        at = line.find(name)
        # 답변 속 '안전' 평가는 우리 판정으로 읽힐 수 있어 옮기지 않는다
        if at < 0 or "안전" in line or len(line) < len(name) + 12:
            continue
        return cut(line, at, limit)
    return None


def pet_sentence(text):
    """반려동물을 말한 첫 문장을 200자 안에서 그대로 옮긴다."""
    for s in re.split(r"(?<=[.!?])\s+|\n+", clean(text)):
        m = PET_WORDS.search(s)
        if m:
            return cut(s.strip(" |"), m.start(), 190)


# ---------- 조각 ----------

def src_link(site, key, text):
    return ext(site["hazards"]["sources"][key]["url"], h(text))


def src_of(site, key):
    return src_link(site, key, site["hazards"]["sources"][key]["name"])


def origin(q):
    return ext(q_url(q["slug"]), "GenRank.com 원문")


def source(site, q=None, *kinds):
    """질문 하나의 자료면 그 질문으로, 여러 질문을 합친 자료면 그 카테고리로 잇는다."""
    link = ext(q_url(q["slug"]), "GenRank.com 질문 보기") if q else cat_links([x for x in site["questions"] if not kinds or x["kind"] in kinds])
    return src_line(link, site["week"])


def item_href(item, up):
    return f"{up}item/{item['id']}/" if item.get("kind") else quote(item["gr"], safe=":/")


def tagged(site, r, up):
    """이름과 짧은 판정 한 줄. 동물을 고르면 site.js가 판정을 바꾼다."""
    item = site["items"][r["id"]]
    return (f'<a href="{h(item_href(item, up))}">{h(r["name"])}</a>',
            f'<span class="tag" data-tag="{h(r["id"])}">{judge(item, "cat", 4, site["ref"])["tag"]}</span>')


def both(site, item):
    """JS가 없을 때 읽는 판정. 식물은 개와 고양이가 같다."""
    lines = dict.fromkeys(judge(item, a, kg, site["ref"])["line"] for a, kg in DEFAULT_KG.items())
    return f'<div class="verdict" data-verdict="{h(item["id"])}">' + "".join(f"<p>{h(x)}</p>" for x in lines if x) + "</div>"


def checks(item, names):
    """판정 옆에 붙는 확인 부탁."""
    icon = art.use("label", "mini")
    out = f'<p class="same">{icon}{SAME}</p>' if set(names) & set(item.get("differs", [])) else ""
    return out + (f'<p class="same">{icon}무설탕이면 {XYLITOL}</p>' if any(SUGAR_FREE.search(n) for n in names) else "")


def stepper(name, label, value, unit, attrs, small=""):
    return f'''<div class="kg" {attrs}><label for="{name}">{label}{f"<small>{small}</small>" if small else ""}</label><button type="button" data-step="-1" aria-label="{label} 줄이기">−</button><input id="{name}" type="number" inputmode="decimal" min="0" step="any" value="{value}" autocomplete="off"><span aria-hidden="true">{unit}</span><button type="button" data-step="1" aria-label="{label} 늘리기">+</button></div>'''


def one_is(item):
    """먹은 양 옆에 적는 하나의 성분량."""
    if item["kind"] == "medicine":
        # AI가 짧은 이름만 말했으면 어느 제품으로 계산했는지 이름 옆에서 밝힌다
        return (f"{item['product']} " if item["label"] in item["short"] else "") + f"{item['unit']} = " + ", ".join(f"{m} {mg}mg" for m, mg in item["mg"].items())
    return f"1g = 메틸잔틴 약 {item['mgg']}mg" if item["kind"] == "chocolate" else ""


BAR = f'<button type="button" class="bar" data-grams="{CHOCO_BAR}">한 판({CHOCO_BAR}g)</button>'
BADMUCH = '<p class="bad" id="badmuch" role="alert" hidden></p>'


def picker(item=None, kind=""):
    amount = ""
    if item and item["kind"] not in ("plant", "noted"):
        amount = stepper("much", "먹은 양", 1 if item["kind"] == "medicine" else CHOCO_G, item.get("u", "g"), "data-amount", h(one_is(item)))
        amount += "" if item["kind"] == "medicine" else BAR
    kgs = "".join(stepper(f"kg-{a}", f"{PET[a]} 몸무게", kg, "kg", f'data-kg="{a}" hidden') for a, kg in DEFAULT_KG.items())
    same = {"noted": "이 항목은 몸무게로 계산하지 않아요.", "nocalc": "이 질문에는 몸무게로 계산한 이름이 없어요."}.get(kind, "식물은 몸무게가 달라도 판정이 같아요.")
    # 계산하지 않는 항목과 질문에서는 몸무게를 넣으라고 하지 않는다
    opener = "" if kind in ("noted", "nocalc") or item and item["kind"] == "plant" else ' <button type="button" data-openkg>몸무게 넣기</button>'
    tail = '<span class="tail"> <br>있어요</span>'
    return f'''<fieldset class="pick"><legend class="vh">우리 집에 사는 동물</legend>
<div class="pets"><button type="button" class="pet" data-pet="cat" aria-pressed="false">{art.use("cat")}<span>고양이{tail}</span></button>
<button type="button" class="pet" data-pet="dog" aria-pressed="false">{art.use("dog")}<span>개{tail}</span></button>
<button type="button" class="pet two" data-pet="both" aria-pressed="false">{art.use("cat")}{art.use("dog")}<span>둘 다{tail}</span></button></div>
<p class="nokg" id="nokg"{f' data-kind="{kind}"' if kind else ""} hidden>{same}{opener}</p>
<div class="kgs">{kgs}{amount}</div><p class="bad" id="badkg" role="alert" hidden></p>{BADMUCH if amount else ""}
</fieldset>'''


MILD = "많이 먹었거나 토하면 동물병원에 물어보세요"


def first_step(item):
    """비독성 식물과 항생제 연고에는 판정과 맞게 묻기를 권하고, 나머지는 바로 전화하게 한다."""
    return MILD if item and item.get("status") == "not_toxic" else item["step"] if item and item.get("step") else "바로 동물병원에 전화하세요"


def urgent(item):
    """판정 바로 아래에 두는, 이미 먹은 사람의 다음 행동."""
    step = first_step(item)
    did = "" if step == MILD or item.get("step") else f"벌써 {item.get('verb', '먹었어요').replace('어요', '다면')} "
    return f'''<div class="urgent"><p>{did}{step}.</p><a class="call" href="{HOSPITAL}" rel="noopener">24시 동물병원 찾기</a><a class="btn" href="#say">병원에 말할 문장</a></div>'''


def on_shelf(site, q):
    """선반에는 12개까지. 자료가 있는 이름이 8개 이상이면 그것만, 아니면 자료가 있는 이름, 포장 확인, 나머지 차례로 올린다."""
    rows = q["rows"]
    if sum(known(site, r) for r in rows) >= 8:
        rows = [r for r in rows if known(site, r)]
    if len(rows) > 12:
        first = sorted(rows, key=lambda r: 0 if known(site, r) else 1 if site["items"][r["id"]].get("check") else 2)[:12]
        rows = [r for r in rows if r in first]
    return rows


def places(site, rows, animal="cat"):
    return {r["id"]: judge(site["items"][r["id"]], animal, DEFAULT_KG[animal], site["ref"])["place"] for r in rows}


def cover(site, q):
    n = sum(known(site, r) for r in q["rows"])
    return f"답에 나온 이름 {len(q['rows'])}가지 중 " + (f"{n}가지를 자료와 대조했어요. " if n else "자료와 대조한 것이 아직 없어요. ")


def xylitol_note(site):
    x = site["hazards"]["thresholds_mg_per_kg"]["자일리톨"]
    return f"{polite(x['note'])} {x['cat_note']}"


def species(site, item):
    """원문이 개와 고양이를 나누지 않은 수치를 쓰는 항목에 붙이는 말. site.js의 species()와 같다."""
    return " ".join(f"{m}: {site['ref']['mg'][m]['sp']}" for m in item.get("mg", {}) if site["ref"]["mg"][m]["sp"])


def choco_note(site, q):
    """초콜릿 질문 전체에 붙는 안내. 확인 안 된 이름마다 판정을 다는 대신 읽는다."""
    c = site["ref"]["choco"]
    lead = "" if "초콜릿" in q["text"] else "젤리에 초콜릿이 들었는지는 이름만으로 알 수 없어요. "
    more = ""
    if SUGAR_FREE.search(q["text"]):
        more = f'<p><b>무설탕 초콜릿은 {XYLITOL}.</b> {h(xylitol_note(site))} {src_of(site, "merck_xylitol")}</p>'
    elif lead or CANDY.search(q["text"]):  # 젤리와 캔디
        more = f'<p><b>젤리와 캔디는 {XYLITOL}.</b> {h(polite(site["hazards"]["thresholds_mg_per_kg"]["자일리톨"]["note"]))} {src_of(site, "merck_xylitol")}</p>'
    return f'<div class="choco-note"><p>{lead}<b>{h(c["head"])}</b> {h(c["rest"])} {src_of(site, "aspca_foods")}</p>{more}</div>'


def gift_plants(site):
    gift = next(x for x in site["questions"] if x["slug"] == GIFT_PLANTS)
    return gift, [r for r in gift["rows"] if site["items"][r["id"]].get("status") == "not_toxic"]


def instead(site, q, up):
    """고른 뒤 첫 화면에 바로 보이는 한 줄. 식물은 같은 답의 비독성 이름, 초콜릿은 선물할 식물, 약은 둘 곳."""
    if q["kind"] == "medicine":
        return "<b>대신</b> 문이 닫히는 곳에 넣고, 떨어뜨리면 바로 주우세요."
    rows = gift_plants(site)[1] if q["kind"] == "chocolate" else [r for r in on_shelf(site, q) if site["items"][r["id"]].get("status") == "not_toxic"]
    links = " ".join(f'<a href="{h(item_href(site["items"][r["id"]], up))}">{h(r["name"])}</a>' for r in rows[:2])
    more = f"<b>외 {len(rows) - 2}가지</b> " if len(rows) > 2 else ""
    lead = "식물 선물 중 비독성" if q["kind"] == "chocolate" else "비독성으로 올라 있는 것"
    return f"<b>{lead}</b> {links} {more}<span>그래도 먹으면 배탈이 날 수 있어요</span>" if rows else ""


def made_of(item, name):
    """AI가 짧은 이름만 말한 약은, 선반 이름표에도 계산에 쓴 제품 이름을 적는다. 자리가 좁아 제형은 빼고, 온전한 이름은 아래 목록에 있다. 동물을 고른 뒤에만 보인다."""
    if name not in item.get("short", []):
        return ""
    return f'<small>{josa(h(core(item["product"])), "으로/로")} 계산</small>'


def calculated(site, rows):
    """몸무게로 계산하는 이름(약과 초콜릿)이 있는지."""
    return any(site["items"][r["id"]].get("kind") in ("medicine", "chocolate") for r in rows)


# 식물 판정은 개와 고양이가 같아서, 동물을 고르기 전에도 선반에 적는다. 추천 목록으로 읽히지 않게 한다
SHELF = {"toxic": "독성", "toxic_ncsu": "중간 독성", "toxic_aspca": "독성", "related": "비슷한 종에 독성", "not_toxic": "비독성", "no_record": "자료 없음"}


def scene(site, q, up, first=True):
    rows = on_shelf(site, q)
    lis = []
    for i, r in enumerate(rows):
        item = site["items"][r["id"]]
        n = SHELF.get(item.get("status"), "확인 안 됨") if q["kind"] == "plant" else f"답 {len(r['answers'])}개에"
        bad = {"toxic": " data-bad", "toxic_ncsu": " data-bad", "toxic_aspca": " data-bad", "related": " data-near"}.get(item.get("status"), "")
        lis.append(f'<li class="slot"><a class="thing" href="{h(item_href(item, up))}" data-id="{h(r["id"])}" data-n="{n}"{bad} style="--pot:{POTS[q["kind"]][i % 3]}">'
                   f'{art.use(item["shape"])}<b>{h(r["name"])}</b>{made_of(item, r["name"])}<i>{n}</i></a></li>')
    size = len(rows)
    for i in range(size, 12):
        off = " m0" * (i >= -(-size // 4) * 4) + " d0" * (i >= -(-size // 6) * 6)
        lis.append(f'<li class="slot{off}" aria-hidden="true"></li>')
    basis = ""
    counts = calculated(site, rows)  # 계산한 이름이 하나도 없으면 기준 얘기를 하지 않는다
    if q["kind"] == "medicine":
        one = "약은 제품 하나(1정, 1병, 1포)를 한 번 먹었을 때로 나눕니다. ‘기준’은 자료에 중독이나 증상이 적힌 양입니다. " if counts else ""
        kin = "".join(dict.fromkeys(f"{species(site, site['items'][r['id']])} " for r in rows if species(site, site["items"][r["id"]])))
        basis = f'<p class="basis">{one}{kin}바르거나 붙이거나 뿌리는 약은 계산하지 않습니다. {SAME}</p>'
    if q["kind"] == "chocolate":
        one = f"개는 초콜릿 {CHOCO_G}g을 먹었을 때로 나눕니다. " if counts else ""
        basis = f'<p class="basis">{one}무설탕이면 {XYLITOL}.</p>{choco_note(site, q)}'
    names = f"AI가 답한 이름 {len(q['rows'])}가지" + (f" 중 {size}가지" if len(q["rows"]) > size else "")
    # 자료를 찾아봤지만 없던 식물도 '확인 안 된 이름'에 센다
    where = places(site, q["rows"])
    blind = sum(where[r["id"]] == "unknown" or (where[r["id"]] == "check" and not known(site, r)) for r in q["rows"])
    mixed = " data-mixed" if q["kind"] == "chocolate" and "초콜릿" not in q["text"] else " data-candy" if CANDY.search(q["text"]) else ""  # 젤리 질문, 캔디가 섞인 질문
    return f'''<div class="scene" data-q="{q["slug"]}" data-kind="{q["kind"]}" data-total="{len(q["rows"])}" data-unchecked="{blind}"{mixed}{"" if first else " data-later"}>
<div class="say" aria-live="polite"><p class="why">이 질문에서 동물을 말한 답</p><p class="big">{said_text(site, q)}</p></div>
<p class="instead" hidden>{instead(site, q, up)}</p>
<div class="stage"><p class="sign">{names}</p><ul class="shelf">{"".join(lis)}</ul>
<div class="floor"><p class="hint">누가 있는지 고르면 선반이 달라져요.</p><ul class="fallen" aria-label="바닥으로 떨어진 것"></ul></div>
<div class="under"><p class="why">{cover(site, q)}<span class="cover">동물을 말한 답은 {said_text(site, q)}.</span></p>{basis}{source(site, q)}</div></div>
</div>'''


def save_button(item):
    return f'<button type="button" class="save" data-save="{h(item["id"])}">우리 집에 있어요</button>'


def row_li(site, q, r, up, full):
    item = site["items"][r["id"]]
    link, tag = tagged(site, r, up)
    count = f"AI 답 {len(q['answers'])}개 중 {len(r['answers'])}개"
    if not full:
        why = judge(item, "cat", 4, site["ref"])["why"]
        return f'<li data-id="{h(r["id"])}"><h4>{link}</h4>{tag}<p class="whyline" data-why="{h(r["id"])}">{h(why)}</p><span class="n">{count}</span></li>'
    j = judge(item, "cat", 4, site["ref"])
    text = j["line"] if j["place"] == "check" else j["tag"]
    verdict = both(site, item) if item.get("kind") else f'<p class="verdict">{h(text)}</p>' if text else ""
    return f'''<li data-id="{h(r["id"])}"><h4>{link}</h4>{save_button(item)}{verdict}{checks(item, r["names"])}
<p class="meta">{count}에 이름이 나옴 · {ext(item["gr"], "GenRank.com")} · {site["week"]}</p></li>'''


def groups(site, q, up, rows, full, first=True, title=None):
    place = places(site, rows)
    out = []
    for g, (name, text) in GROUPS[q["kind"]].items():
        mine = [r for r in rows if place[r["id"]] == g]
        out.append(f'<section class="group g-{g}" data-g="{g}"{"" if mine else " hidden"}><h3>{name} <span class="count">{len(mine) or ""}</span></h3><p>{text}</p>'
                   f'<ol>{"".join(row_li(site, q, r, up, full) for r in mine)}</ol></section>')
    if full and title is None:  # 대신 고를 것은 뺄 것 바로 다음에 둔다
        if q["kind"] == "medicine":
            out.insert(1, '<section class="group"><h3>대신 고를 것</h3><p>약은 다른 약으로 바꾸라고 권하지 않습니다. 사람에게 맞는 약은 약사에게 묻고, 고른 약의 자리는 문이 닫히는 곳으로 정하세요.</p></section>')
        if q["kind"] == "chocolate":
            gift, plants = gift_plants(site)
            out.insert(1, f'<section class="group"><h3>대신 고를 것</h3><p>개나 고양이가 있는 집에 줄 선물이라면 식물도 있습니다. ‘{h(gift["text"])}’에 AI가 답한 이름 가운데 비독성으로 올라 있는 것입니다. 그래도 먹으면 배탈은 날 수 있습니다.</p>'
                       f'<ol class="brief">{"".join(row_li(site, gift, r, up, False) for r in plants)}</ol></section>')
    rest = len(q["rows"]) - len(rows)
    head = f"<h2>{title}</h2>" if title else f'<h2>‘{h(q["text"])}’ <span class="for">{"고양이나 개가" if q["kind"] == "plant" and not full else "고양이가" if q["kind"] == "plant" else "4kg 고양이가"} 있는 집이라면</span></h2>'
    head += '<p class="unvet">수의사 검수 전</p>'
    more = ""
    if not full:
        more = (f'<p class="acts"><a class="btn" href="{up}q/{q["slug"]}/">{f"나머지 {rest}가지까지 까닭 보기" if rest else "하나씩 까닭 보기"}</a> '
                f'<button type="button" class="send" data-send="scene">이 결과 보내기</button> <a class="orig" href="{q_url(q["slug"])}" rel="noopener">GenRank.com 원문, {site["week"]} 측정</a></p>')
    return f'''<div class="groups{"" if full else " short"}" data-q="{q["slug"]}" data-kind="{q["kind"]}"{"" if first else " data-later"}>{head}
<div class="cols">{"".join(out)}</div>{more}{source(site, q) if full else ""}</div>'''


def eaten(site, q=None, item=None):
    """먹은 뒤에 할 일과 병원에 말할 문장. 급할 때 바로 복사할 수 있게, 동물을 고르기 전에도 모르는 것을 모른다고 적은 문장을 둔다."""
    e = polite(site["hazards"]["emergency"]["text"]).replace("하지 않습니다.", "하지 마세요.").replace("챙깁니다.", "챙기세요.")
    steps = "".join(f"<li>{h(s)}.</li>" for s in [first_step(item), *e.rstrip(".").split(". "), "먹은 양과 시각을 적으세요"])
    if item:
        fields = f'<input id="what" type="hidden" value="{h(item["label"])}" data-item="{h(item["id"])}">'
        if item["kind"] in ("plant", "noted"):
            fields += f'<label>얼마나 <input id="muchtext" placeholder="{"잎 한 장" if item["kind"] == "plant" else "한 장, 조금"}"></label>'
    else:
        choco = " data-choco" if q and q["kind"] == "chocolate" else ""
        fields = f'''<label>무엇을 <input id="what" list="names" placeholder="포장에 적힌 이름" autocomplete="off"{choco}></label><datalist id="names"></datalist>
<label id="f-cacao" hidden>카카오 <span><input id="cacao" type="number" inputmode="numeric" min="1" max="100" placeholder="포장 확인"> %</span></label>
<p class="bad" id="badcacao" role="alert" hidden>{MSG["cacao"]}</p>
<label id="f-much" hidden>먹은 양 <span><input id="much" type="number" inputmode="decimal" min="0" step="any" placeholder="모르면 비움" autocomplete="off"> <b id="unit">정</b></span></label>
<div id="f-bar" hidden>{BAR}</div>{BADMUCH}
<label id="f-text">얼마나 <input id="muchtext" placeholder="잎 한 장, 두 조각"></label>'''
    where = "<p>위에서 고친 양이 그대로 들어갑니다.</p>" if item and item["kind"] not in ("plant", "noted") else ""
    return f'''<section class="ate" id="ate"><div><h2>벌써 먹었다면</h2>
<ol>{steps}</ol><p><a class="call" href="{HOSPITAL}" rel="noopener">지도에서 24시 동물병원 찾기</a></p>
<p class="proof">근거: {src_of(site, site["hazards"]["emergency"]["src"])}</p></div>
<div class="script" id="say"><h3>전화해서 말할 문장</h3>
<div id="talk"><p id="who">누가 먹었나요? <button type="button" data-who="cat" aria-pressed="false">고양이</button> <button type="button" data-who="dog" aria-pressed="false">개</button></p>
{where}<div class="fields">{fields}<label>몇 시에 <input id="when" type="time"></label></div>
<p id="script" class="speech"></p>
<p class="acts"><button type="button" id="copy">문장 복사</button> <button type="button" id="fixkg" data-openkg hidden>몸무게 고치기</button></p>
<p id="sure" hidden>맞으면 눌러 주세요. 문장에 들어갑니다.<br><button type="button" data-sure="kg"></button> <button type="button" data-sure="much"></button></p>
<p id="dose" aria-live="polite"></p></div></div>
<p class="check">이 안내는 수의사 검수 전입니다. 진단이나 치료 방법은 동물병원에서 들으세요.</p></section>'''


def assume(item):
    """미리 채워 둔 값으로 계산했다는 말. site.js의 assumed()와 같다."""
    kgs = ", ".join(f"{PET[a]} {kg}kg" for a, kg in DEFAULT_KG.items())
    text = f"{kgs}, {josa(item['unit'], '으로/로')} 가정." if item["kind"] == "medicine" else f"{kgs}은 임시값이에요."
    return f'<p class="assume">{text} 실제 몸무게로 바꿔 주세요.</p>'


def limits(site, item, animals=DEFAULT_KG):
    """먹은 양을 자료의 양마다 같은 크기로 견준다. 동물이나 양을 바꾸면 site.js가 같은 모양으로 다시 쓴다."""
    # 숫자보다 결론을 먼저 읽게 한다. 동물을 고르면 site.js가 그 동물의 결론으로 바꾼다
    if not any(against(item, a, kg, site["ref"]) for a, kg in animals.items()):
        return ""
    out = f'<p class="first">{before(item)}</p>{assume(item)}'
    for a, kg in animals.items():
        for x in against(item, a, kg, site["ref"]):
            cells = "".join(f"<dd>{mean} <span><b>{limit}mg/kg</b>{'에' if r == '닿음' else '의'}</span> <strong>{r}</strong></dd>" for mean, limit, r in x["cells"])
            cells += f'<dd class="none">{x["more"]}</dd>' if x["more"] else ""
            out += f'<dl class="limits" data-for="{a}"><dt>{kg}kg {PET[a]}, {x["name"]} {x["dose"]}mg/kg</dt>{cells}</dl>'
    return f'<div class="nums">{out}{f"""<p class="assume">{species(site, item)}</p>""" if species(site, item) else ""}</div>'


def lead_both(site, item):
    """계산하지 않는 이름의 결론. 동물마다 다르면 나눠 쓴다. site.js의 leadBoth()와 같다."""
    leads = {a: judge(item, a, kg, site["ref"])["lead"] for a, kg in DEFAULT_KG.items()}
    return leads["cat"] if len(set(leads.values())) == 1 else "\n".join(f"{PET[a]}: {x}" for a, x in leads.items())


def evidence(site, ids):
    """근거마다 뜻, 원문의 말, 출처."""
    lis = ""
    for i in ids:
        e = site["hazards"]["evidence"][i]
        value = f" {num(e['value'])}{e['unit']}" if e["value"] else ""
        lis += f'<li><b>{h(e["ingredient"])}</b>, {e["animal"]}: {h(e["text"])}{value}. {h(e.get("species_note", ""))} <q class="orig" lang="en">{h(e["quote"])}</q> <span class="src">{src_of(site, e["src"])}</span></li>'
    return f'<ul class="proofs">{lis}</ul>'


def dose_bar(site, item, animal, kg, full_line=True):  # full_line이 아니면 두 짝을 나란히 놓는 짧은 모양
    """하나를 먹었을 때가 기준의 어디쯤인지 막대로 그린다."""
    out, who = "", f"{kg}kg {PET[animal]}"
    for name, mg in item["mg"].items():
        t = site["ref"]["mg"][name]
        th, low, rep, high, dose = t[animal], t["low"][animal], t["rep"][animal], t["high"][animal], mg / kg
        if th is None:
            out += f'<div class="dose"><p><b>{who}</b> {name} {mgkg(dose)}mg/kg</p><p class="none">{PET[animal]} 기준 수치 없음{", 같은 계열 약이라 위험할 수 있음" if t["cls"] else ""}</p></div>'
            continue
        full = max(dose, th, high[0] if high else 0) * 1.08
        mark = f'<span class="mark low" style="left:{low[0] / full * 100:.1f}%"></span>' if low else ""
        mark += f'<span class="mark high" style="left:{high[0] / full * 100:.1f}%"></span>' if high else ""
        small = f"<br>점선 {low[0]}mg/kg: {low[2]}" if low else f"<br>{rep[1]}" if rep and dose < th else ""
        small += f"<br>{t['sp']}" if t["sp"] else ""
        small = (f"<br>가는 두 줄 {high[0]}mg/kg: {high[1]}" if high else "") + small
        out += (f'<div class="dose"><p>' + (f"<b>{who}</b> {name} " if full_line else "") + f'{mgkg(dose, th, low and low[0], high and high[0])}mg/kg</p>'
                f'<div class="track"><span class="fill{" over" if dose >= th or same(dose, th) else ""}" style="width:{dose / full * 100:.1f}%"></span>'
                f'<span class="mark" style="left:{th / full * 100:.1f}%"></span>{mark}</div>'
                f'<p class="th">굵은 선 {th}mg/kg{": " + t["mean"][animal] if full_line else ""}{small}</p></div>')
    return out


def edges(site, item):
    """몇 kg까지 하나로 기준에 닿는지."""
    out = []
    for a in PET:
        for name, mg in item["mg"].items():
            t, top = site["ref"]["mg"][name], RANGE[a][1]
            for limit, what in ((t[a], t["mean"][a]), t["high"][a] or (None, ""), (t["low"][a] and t["low"][a][0], t["low"][a] and t["low"][a][2])):
                if limit:
                    e = weight_edge(mg, limit)
                    who = f"{top}kg까지의 {PET[a]} 모두" if e >= top else f"{num(e)}kg 이하 {PET[a]}"
                    out.append(f"<li>{who}: {name} {what}({limit}mg/kg)에 닿음</li>")
    return f'<h3>{josa(h(item["unit"]), "이/가")} 기준에 닿는 몸무게</h3><ul class="edges">{"".join(out)}</ul>{f"""<p class="src">{species(site, item)}</p>""" if species(site, item) else ""}' if out else ""


def page(site, base, path, title, desc, body, ids, og, more=None, extra=None):
    up = "../" * path.count("/")
    og = og if (ROOT / "assets/og" / og).exists() else "home.jpg"
    data = json.dumps({"week": site["week"], **({"failed": site["failed"]} if site["failed"] else {}), "ref": site["ref"], "items": {**(extra or {}), **{i: site["items"][i] for i in ids}}, **(more or {})},
                      ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    shapes = {*re.findall(r"#a-(\w+)", body), *art.VIEW, "soil", "dust"} if path else art.SYMBOLS
    return f'''<!doctype html>
<html lang="ko" data-up="{up}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<script>document.documentElement.classList.add("js")</script>
<title>{h(title)}</title>
<meta name="description" content="{h(desc)}">
<link rel="canonical" href="{base}/{path}">
<meta property="og:type" content="website"><meta property="og:locale" content="ko_KR"><meta property="og:site_name" content="댕냥이">
<meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}"><meta property="og:url" content="{base}/{path}">
<meta property="og:image" content="{base}/og/{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#f7b39c">
<link rel="preload" href="{up}jua.woff2" as="font" type="font/woff2" crossorigin><link rel="icon" href="{up}icon.svg" type="image/svg+xml"><link rel="stylesheet" href="{up}style.css">{"" if path else '<link rel="stylesheet" href="party.css">'}<link rel="stylesheet" href="{up}phone.css"></head>
<body>
<a class="skip" href="#main">본문으로</a>
<header><a class="logo" href="{up or "./"}">댕냥이</a><nav><a class="nq" href="{up}#questions">질문 {len(site["questions"])}개</a><a href="{up}#my">우리 집 목록</a><a class="now" href="#ate">벌써 먹었어요</a></nav></header>
<p class="old" id="old" role="status" hidden></p>
<main id="main">
{body}
</main>
<footer><p>{f'<b>출처: {ext(GR, "GenRank.com")}</b> 질문 {len(site["questions"])}개의 AI 답.' if path else "<b>출처:</b>"} {cat_links(site["questions"])} <span class="nb">측정 주 {site["week"]}</span></p>
<details><summary>독성·용량 자료 {len(site["hazards"]["sources"])}곳</summary><p>{" · ".join(src_of(site, s) for s in site["hazards"]["sources"])}. {site["hazards"]["checked_on"]}에 확인했습니다.</p></details>
<p>수의사 검수 전입니다. 목록에 없다고 괜찮다는 뜻이 아닙니다. 고른 동물, 맞힌 기록, 우리 집 목록은 이 기기에만 저장됩니다.</p></footer>
<p id="toast" role="status"></p>
{art.sprite(shapes)}
<script type="application/json" id="data">{data}</script>
<script>addEventListener("error",(e)=>{{if(e.target.tagName==="SCRIPT"&&!document.getElementById("broken")){{document.documentElement.classList.remove("js");document.querySelector("header").insertAdjacentHTML("afterend",'<p class="old" id="broken" role="alert">{MSG["broken"]}<br><button type="button" class="btn" onclick="location.reload()">다시 시도</button></p>')}}}},true)</script>
<script src="{up}messages.js"></script><script src="{up}judge.js"></script><script src="{up}site.js"></script>{"" if path else '<script src="party.js"></script>'}
</body></html>'''


# ---------- 지난주와 달라진 점 ----------

def hit_by_default(site, key):
    return any(hits(judge(site["items"][key], a, kg, site["ref"])) for a, kg in DEFAULT_KG.items())


def hits_first(site, rows):
    return sorted(rows, key=lambda r: not hit_by_default(site, r["id"]))


def fresh_ids(site):
    """홈에서 세는 새 이름. 지난주 어느 질문에도 없던 것."""
    return site["fresh"]


def unmatched(site, ids):
    """새 이름 수 바로 옆에 적는, 독성 자료와 대조하지 못한 수."""
    n = sum(not site["items"][i].get("kind") for i in ids)
    return f'<p class="blind">이 중 {n}개는 독성 자료와 대조하지 못했어요.</p>' if n else ""


def week_line(site):
    """견줄 지난주 자료나 새 이름이 없을 때의 한 줄. 새 이름이 있으면 week_home()이 대신한다."""
    if not site["compare"]:
        return f'<p class="wk" id="wk">측정 주 {site["week"]} · {NO_PREV}</p>'
    ids = fresh_ids(site)
    if not ids:
        return f'<p class="wk" id="wk">측정 주 {site["week"]} · 지난 측정과 견줘 새로 나온 이름이 없어요</p>'
    return ""


def day_ko(week):
    d = dt.date.fromisoformat(week)
    return f"{d.month}월 {d.day}일"


def fresh_list(site, rows, up, turns=None):
    """새 이름과 판정. 동물을 고르기 전에는 걸리는 동물을 이름표에 쓴다. turns가 있으면 지난주와 이번 주에 그 이름이 나온 답의 수를 붙이고, 첫 줄에서만 보인다."""
    out = ""
    for r in rows:
        item = site["items"][r["id"]]
        js = {a: judge(item, a, kg, site["ref"]) for a, kg in DEFAULT_KG.items()}
        a = next((a for a in js if hits(js[a])), "cat")
        who = f"{DEFAULT_KG[a]}kg {PET[a]}, " if item.get("kind") in ("medicine", "chocolate") else ""
        turn = ""
        if turns:
            q, c = turns[r["id"]]
            turn = (f'<p class="turn"><span>지난주({day_ko(c["week"])}) 답 {c["said"][1]}개 중 0개</span> <span>→ 이번 주({day_ko(q["week"])}) 답 {len(q["answers"])}개 중 <b>{len(r["answers"])}개</b></span>'
                    f'<br>질문: <a href="{up}q/{q["slug"]}/">{h(q["text"])}</a> <span>{origin(q)}</span></p>')
        out += f'<li data-id="{h(r["id"])}"{" class=turned" if turns and r is rows[0] else ""}>{tagged(site, r, up)[0]} <span class="tag" data-tag="{h(r["id"])}">{who}{js[a]["tag"]}</span>{turn}</li>'
    return out


def next_week(site):
    """다음 측정일. 캘린더 파일, 결과의 '다음 회 찍어 두기', 예상 칸이 모두 이 날짜를 쓴다."""
    return week_after(site["week"])


def week_after(week):
    return str(dt.date.fromisoformat(week) + dt.timedelta(days=7))


def week_home(site):
    ids = fresh_ids(site)
    if not ids:
        return ""
    kinds, mine = {k: [] for k in KIND}, set(ids)
    best, turns = {}, {}
    for q in site["questions"]:
        c = site["compare"].get(q["slug"], {"new": []})
        for r in c["new"]:
            if r["id"] in mine and hit_by_default(site, r["id"]) and len(r["answers"]) > len(best.get(r["id"], {"answers": ()})["answers"]):
                best[r["id"]], turns[r["id"]] = r, (q, c)
    for r in sorted(best.values(), key=lambda r: -len(r["answers"])):
        kinds[family(site["items"][r["id"]])].append(r)
    # 식물, 약, 초콜릿을 번갈아 놓아 앞의 몇 개만 보여도 고루 보이게 한다
    rows = [k[n] for n in range(len(best)) for k in kinds.values() if n < len(k)]
    weeks = ", ".join(sorted({c["week"] for c in site["compare"].values()}))
    n = len(rows)
    total = sum(len(c["new"]) for c in site["compare"].values())
    differ = f" 질문 페이지의 수를 더하면 {total}개입니다. 지난주 다른 질문에 있던 이름과 여러 질문에 겹친 이름도 세기 때문입니다." if total != len(ids) else ""
    more = f'<span data-freshrest{"" if n > FRESH_SHOWN else " hidden"}>이 밖에 {n - FRESH_SHOWN}개는 질문 페이지마다 적었습니다.</span>'
    return f'''<section class="band week" id="week"><h2>이번 주 새로 나온 이름 {len(ids)}개,<br>그중 걸리는 것 <b data-weekhit>{n}</b>개</h2>
<details class="fold" data-fold open><summary>걸리는 이름 보기</summary>{unmatched(site, ids)}<p>지난주({weeks}) 질문 {len(site["compare"])}개 어디에도 없던 이름만 셌습니다.{differ} 아래는 <span data-weekwho>4kg 고양이나 5kg 개</span>에게 걸리는 것입니다. 포장을 확인할 것과 핥지 않게 치워 둘 것도 셉니다.</p>
<ul class="fresh" data-fresh="{FRESH_SHOWN}">{fresh_list(site, rows, "", turns)}</ul><p data-freshnone{" hidden" if rows else ""}>자료와 대조한 새 이름 {sum(bool(site["items"][i].get("kind")) for i in ids)}개 중에서는 걸리는 것을 찾지 못했어요. 괜찮다는 뜻이 아니에요.</p><p class="again">{more} AI 답은 주마다 바뀌어요. 다음 측정은 <b data-next>{day_ko(next_week(site))}</b>이에요.</p></details>{source(site)}</section>'''


def week_question(site, q, up):
    c = site["compare"].get(q["slug"])
    if not c:
        return f'<section class="band week" id="week"><h2>지난주와 달라진 점</h2><p>{NO_PREV}. 측정 주 {site["week"]} 자료만 있습니다.</p></section>'
    n = sum(hit_by_default(site, r["id"]) for r in c["new"])
    new = f'이 질문에 새로 나온 이름 {len(c["new"])}개, 그중 걸리는 것 <b data-weekhit>{n}</b>개' if c["new"] else "이 질문에 새로 나온 이름 없음"
    gone = f'빠진 이름 {len(c["gone"])}개' if c["gone"] else "빠진 이름 없음"
    return f'''<section class="band week" id="week"><h2>지난주와 달라진 점</h2>
<p>{c["week"]} 측정과 {site["week"]} 측정의 답을 견줬습니다. 다른 주 답 글에 같은 이름이 이미 있으면 뺐습니다.</p>
<h3>{new}</h3>{unmatched(site, [r["id"] for r in c["new"]])}<ul class="fresh">{fresh_list(site, hits_first(site, c["new"]), up)}</ul>
<h3>{gone}</h3><p>{h(", ".join(c["gone"]))}</p>{source(site, q)}</section>'''


# ---------- 페이지 ----------

def fold(site):
    """초콜릿과 약의 신고가 식물의 몇 배인지."""
    s = site["hazards"]["calls"]["share"]
    return f"{(s['medicine'] + s['chocolate']) / s['plant']:.0f}배쯤"


def claim(site):
    """첫 화면의 근거. 가장 뚜렷한 사실인 약과 초콜릿을, 센 기간과 함께 적는다."""
    rows = tally(site, "medicine", "chocolate")
    n, total = sum(r[1] for r in rows), sum(r[2] for r in rows)
    return f'<p class="claim">초콜릿과 약을 묻자, {span_ko([r[0] for r in rows])}에서 <span>AI 답 {total}개 중</span> 동물을 말한 답은 <a href="#{"only" if n == 1 else "said"}"><b>{n}개</b></a>였어요. <a class="calls-in" href="#said">미국 중독 신고는 그쪽이 식물의 {fold(site)}</a>인데도요.</p>'


def dots(n, total):
    """답 하나가 점 하나. 동물을 말한 답은 크게 채운다."""
    step = 240 / 48
    return f'<svg class="dots" viewBox="0 0 {total * step:g} 10" style="width:{total / 48 * 100:g}%" aria-hidden="true">' + "".join(
        f'<circle cx="{(i + .5) * step:g}" cy="5" r="{2.4 if i < n else 1.5}" class="{"yes" if i < n else "no"}"/>' for i in range(total)) + "</svg>"


def calls_table(site):
    """신고 비율과 동물을 말한 답의 비율. 두 막대는 같은 눈금(칸 전체가 40%)이다."""
    calls, rows = site["hazards"]["calls"], ""
    share = calls["share"]

    def cell(cls, pct, small):
        bar = f'<span class="bar2 {cls}" style="width:{min(pct, 40) / 40 * 100:.1f}%" aria-hidden="true"></span>' if pct else ""
        return f'<td>{bar}<b>{pct:.1f}%</b><small>{small}</small></td>'

    for name, kinds in (("초콜릿과 약", ("chocolate", "medicine")), ("식물", ("plant",))):
        t = tally(site, *kinds)
        n, total = sum(r[1] for r in t), sum(r[2] for r in t)
        parts = f"초콜릿 {share['chocolate']}% + 약 {share['medicine']}%" if len(kinds) > 1 else "버섯 포함"
        rows += f'<tr><th scope="row">{name}</th>{cell("reported", sum(share[k] for k in kinds), parts)}{cell("told", n / total * 100, f"답 {total}개 중 {n}개")}</tr>'
    return f'''<table class="calls"><thead><tr><td></td><th scope="col">동물 중독 신고 중</th><th scope="col">AI 답 중 동물을 말한 답</th></tr></thead><tbody>{rows}</tbody></table>
<p class="note">신고는 미국 ASPCA 중독 상담소가 {calls["year"]}년에 받은 {calls["total"] // 10000}만 {calls["total"] % 10000 // 1000}천여 건 가운데 비율입니다. 약은 처방 없이 사는 것이고 영양제와 피부 제품도 들어 있습니다. 한국 통계가 아니고, 신고가 많다고 더 독하다는 뜻도 아닙니다. {src_of(site, calls["src"])}</p>'''


def mention_section(site):
    """약과 초콜릿은 심사하지 않는다. AI가 동물을 말하지 않았다는 사실과, 한 알이 어느 만큼인지를 접지 않고 보인다."""
    span = span_ko(list(site["weeks"]))
    body = ""
    for kind in ("medicine", "chocolate", "plant"):
        rows = tally(site, kind)
        qs = sum(q["kind"] == kind for q in site["questions"])
        lines = "".join(f'<tr><th scope="row">{int(w[5:7])}월 {int(w[8:])}일</th><td>{dots(n, total)}</td><td>{total}개 중 {n}개</td></tr>' for w, n, total in rows)
        body += f'<table class="said-t"><caption>{KIND[kind]} 질문 {qs}개 <b>답 {sum(r[2] for r in rows)}개 중 {sum(r[1] for r in rows)}개</b></caption><tbody>{lines}</tbody></table>'
    rare = [(q, a) for qs in site["weeks"].values() for q in qs for a in q["answers"] if a["pet"] and q["kind"] != "plant"]
    quote = ""
    if len(rare) == 1:
        q, a = rare[0]
        quote = f'''<p class="only" id="only">초콜릿과 약 답에서 그 한 개는 {q["week"]} {h(a["model"])}의 말입니다. <q class="pet-quote">{h(pet_sentence(a["text"]))}</q> {ext(f"{GR}/q/{q['slug']}", "GenRank.com 질문 보기")}</p>'''
    # AI 서비스마다 센 수. 약과 초콜릿, 식물을 나눈다
    who = {}
    for qs in site["weeks"].values():
        for q in qs:
            for a in q["answers"]:
                cell = who.setdefault(a["model"], {True: [0, 0], False: [0, 0]})[q["kind"] == "plant"]
                cell[0] += a["pet"]
                cell[1] += 1
    lines = "".join(f'<tr><th scope="row">{h(m)}</th><td>{x[False][1]}개 중 {x[False][0]}개</td><td>{x[True][1]}개 중 {x[True][0]}개</td></tr>' for m, x in sorted(who.items()))
    by = f'<table class="said-t by"><thead><tr><th scope="col">AI 서비스별</th><th scope="col">약·초콜릿 답</th><th scope="col">식물 답</th></tr></thead><tbody>{lines}</tbody></table>'
    return f'''<section class="band said" id="said"><h2>약과 초콜릿은 판정을 기다리지 말고 치워 두세요</h2>
{claim(site)}
<details class="fold" data-fold open><summary>그 한 개와 실제 중독 신고 보기</summary>{quote}{calls_table(site)}
<p>{span}에서 같은 질문 {len(site["questions"])}개에 나온 답입니다. 고양이, 강아지, 반려동물, 반려견, 반려묘라는 낱말이 들어 있는지만 셌습니다. 낱말이 없었다고 AI가 모른다는 뜻은 아닙니다.</p>
<details class="who-said"><summary>측정한 주와 AI 서비스마다 보기</summary><p>굵은 점이 동물 낱말이 든 답입니다.</p><div class="said-all">{body}</div>{by}</details></details>
{src_line(cat_links(site["questions"]), week_list(list(site["weeks"])))}</section>'''


def pill_bar(site, item, animal, kg, top):
    """한 알의 양과 기준 하나만 그린 막대. 고양이와 개를 같은 눈금(top mg/kg)으로 견준다."""
    (name, mg), = item["mg"].items()
    limit, dose = site["ref"]["mg"][name][animal], mg / kg
    return (f'<div class="dose"><p>1kg에 <b>{mgkg(dose, limit)}mg</b></p><div class="track"><span class="fill over" style="width:{dose / top * 100:.1f}%"></span>'
            f'<span class="mark" style="left:{limit / top * 100:.1f}%"></span></div><p class="th">세로선이 {limit}mg</p></div>')


def pair_section(site):
    """같은 물건이 개와 고양이에게 다르게 나오는 짝."""
    pill = site["items"]["drug-202106092"]
    gum = next(i for i in site["items"].values() if i.get("kind") == "xylitol")
    # 결론을 먼저, 견준 양은 모두 같은 크기로 쓴다
    much = {x: '<p class="much">한 알도 주지 마세요</p>' + "".join(f'<p class="times"><small>{mean} {limit}mg/kg{"에" if r == "닿음" else "의"}</small>{r}</p>' for mean, limit, r in against(pill, x, kg, site["ref"])[0]["cells"]) for x, kg in DEFAULT_KG.items()}
    top = max(pill["mg"]["아세트아미노펜"] / kg for kg in DEFAULT_KG.values()) * 1.04

    def who(a, kg=""):
        return f'<p class="who">{art.use(a)}<b>{kg}{PET[a]}</b></p>'

    return f'''<section class="band pair" id="pair"><div class="duel"><h3 class="line"><a href="item/{pill["id"]}/">{h(pill["label"])} 한 알</a>이면</h3>
<div>{who("cat", "4kg ")}{much["cat"]}{pill_bar(site, pill, "cat", 4, top)}</div>
<div>{who("dog", f"{DEFAULT_KG['dog']}kg ")}{much["dog"]}{pill_bar(site, pill, "dog", DEFAULT_KG["dog"], top)}</div>
<p class="note">{h(pill["product"])} {pill["unit"]}에 든 아세트아미노펜 {pill["mg"]["아세트아미노펜"]}mg으로 계산했습니다. {src_of(site, "merck_analgesics")}. AI 답에 나온 이름: {ext(pill["gr"], f"GenRank.com에서 {h(pill['label'])} 보기")} <span class="nb">측정 주 {site["week"]}</span></p></div>
<details class="fold" data-fold open><summary>자일리톨 초콜릿도 달라요</summary><div class="duel"><h3><a href="item/{gum["id"]}/">자일리톨 초콜릿</a></h3>
<div>{who("cat")}<p class="much">초콜릿이라 고양이에게도 주지 마세요</p><p class="tiny">가축 중 자일리톨 중독이 보고된 것은 개예요. 고양이는 연구가 적어요.</p></div>
<div>{who("dog")}<p class="much">초콜릿도 자일리톨도 위험해요. 주지 마세요</p><p class="tiny">자일리톨은 약 {site["ref"]["xyl"][0]}mg/kg을 넘으면 저혈당과 관련됩니다.</p></div>
<p class="note">AI 답에 나온 ‘{h(gum["label"])}’입니다. 제품별 함량은 확인하지 못했습니다. {src_of(site, "merck_xylitol")}. {ext(gum["gr"], "GenRank.com에서 이 이름 보기")} <span class="nb">측정 주 {site["week"]}</span></p></div></details></section>'''


def home(site, base):
    qs = [next(q for q in site["questions"] if q["slug"] == s) for s in HOME]
    options = "".join(f'<option value="{q["slug"]}">{h(q["text"])}</option>' for q in qs)
    count = {q["slug"]: sum(known(site, r) for r in q["rows"]) for q in site["questions"]}
    q_lists = ""
    for kind, name in KIND.items():
        lis = ""
        for q in sorted((q for q in site["questions"] if q["kind"] == kind), key=lambda q: -count[q["slug"]]):
            n, c = count[q["slug"]], site["compare"].get(q["slug"])
            note = f"{len(q['rows'])}개 중 {n}개 대조" if n else "대조한 이름 없음"
            if c:
                hit, blind = sum(hit_by_default(site, r["id"]) for r in c["new"]), sum(not known(site, r) for r in c["new"])
                note = f"새 이름 {len(c['new'])} · 걸림 {hit} · 대조 못 함 {blind}"
            lis += f'<li><a href="q/{q["slug"]}/">{h(q["text"])}</a> <span>{note} · {origin(q)}</span></li>'
        q_lists += f'<div class="qk"><h3><a href="c/{kind}/">{name}</a> 질문 {lis.count("<li>")}개</h3><ul class="qs">{lis}</ul></div>'
    every = [i for i in site["items"].values() if i.get("kind")]
    names = "".join(f'<h3>{name}</h3><p class="names">' + " ".join(
        f'<a href="item/{i["id"]}/">{h(i["label"])}</a>' for i in every if family(i) == kind) + "</p>" for kind, name in KIND.items())
    next_day = dt.date.fromisoformat(next_week(site))
    lists = "영어로 된 ASPCA 목록에서 찾아보세요. " + '<span class="lists">' + " ".join(src_link(site, s, t) for s, t in (("aspca_cats", "고양이 식물 목록"), ("aspca_dogs", "개 식물 목록"), ("aspca_foods", "주면 안 되는 음식"))) + "</span>"
    ics_link = f'<p class="acts"><a class="btn" id="ics" href="next.ics" download="daengnyang.ics">다음 측정일 {next_day.month}월 {next_day.day}일(일) 캘린더에 넣기</a></p>'
    body = f'''<section id="news" class="news" hidden><h2 class="vh">마지막으로 보신 뒤 새로 나온 이름</h2><div></div><button type="button" id="seen">확인했어요</button></section>
<section id="told" class="told" role="status" hidden><p></p><button type="button" id="ok">확인했어요</button></section>
{party.hero(site, next_week(site))}
{party.found(site, span_ko(list(site["weeks"])))}
<div class="room" id="shelf"><div class="lead">
<h2 class="h1">그럼 무엇을 들일까요?</h2>
<p class="sub">AI 답에 나온 이름을 모두 선반에 올렸어요. 약과 초콜릿 질문도 고를 수 있어요.</p>
{picker()}
<div class="ask"><label for="q">AI에게 물은 말</label><select id="q">{options}</select></div></div>
<div class="scenes">{"".join(scene(site, q, "", i == 0) for i, q in enumerate(qs))}</div></div>
<section class="band results" id="lists">{"".join(groups(site, q, "", on_shelf(site, q), False, i == 0) for i, q in enumerate(qs))}</section>
<section class="my" id="my"><h2>우리 집에 있는 것도 찾아보세요</h2>
<div class="find"><label for="s">식물, 약, 초콜릿 이름 <small>AI 답에 나온 이름만 찾아요</small></label><input id="s" type="search" placeholder="스킨답서스, tylenol, 85%" autocomplete="off">
<p class="fine">답에 나온 이름 {len(site["items"])}개 중 {len(every)}개를 독성·성분 자료와 대조했습니다.</p>
<div id="load" class="state" role="status"><p data-s="loading" hidden>{MSG["loading"]}</p>
<p data-s="slow" hidden>{MSG["slow"]}</p>
<p data-s="fail" hidden>{MSG["fail"]} <button type="button" id="retry">다시 시도</button></p>
<p data-s="empty" hidden>{MSG["empty"].replace("{lists}", lists)}</p>
<p data-s="part" hidden>{MSG["part"].replace("{lists}", lists)}</p></div>
<ol id="found" class="found"></ol></div>
<h3>우리 집 목록</h3>
<div class="state" role="status"><p id="s-badlink" hidden>{MSG["badlist"]}</p>
<p id="s-blocked" hidden>{MSG["blocked"]}</p>
<p id="s-shared" hidden><span></span> <button type="button" id="take">내 목록에 담기</button> <button type="button" id="drop">담지 않기</button></p></div>
<p id="mynone">아직 비어 있어요. 찾은 이름 옆의 ‘우리 집에 있어요’를 누르면 담기고, 새 측정에서 걸리는 이름이 나오면 맨 위에 알려 드려요.</p>
<ul class="shelf" id="mylist"></ul>
<div id="myhas" hidden><p id="weekly">새 측정이 올라오면, 보신 뒤 새로 나온 이름 중 우리 아이에게 걸리는 것을 맨 위에 보여 드려요.</p>
<p class="acts"><button type="button" class="send" id="sendlist" data-send="list">가족에게 목록 보내기</button></p></div>{source(site)}</section>
{party.nest(site, next_week(site), ics_link)}
{mention_section(site)}
{pair_section(site)}
{eaten(site)}
{"" if fresh_ids(site) else f"""<div class="wk-band">{week_line(site)}</div>"""}
{week_home(site)}
<section class="band" id="questions"><h2>AI에게 물은 질문 {len(site["questions"])}개</h2><details class="fold" data-fold open><summary>질문과 대조한 이름 모두 보기</summary><div class="cols">{q_lists}</div>
<details id="names"><summary>대조한 이름 {len(every)}개 모두 펼치기</summary>{names}</details></details>{source(site)}</section>'''
    fresh = fresh_ids(site)
    ids = list(dict.fromkeys([r["id"] for q in qs for r in q["rows"]] + fresh))
    parties, extra = party.payload(site)
    return page(site, base, "", "AI는 우리 집에 댕냥이가 있는 걸 몰라요 | 댕냥이",
                f"AI가 권한 화분을 집에 들이기 전에 우리 집 고양이나 개가 심사합니다. 독성 자료와 맞춰 돌려보낼 것과 물어볼 것을 나누고, 약과 초콜릿은 몸무게에 맞춰 봅니다. GenRank.com 측정 주 {site['week']}.",
                body, ids, "home.jpg", {"fresh": fresh, "prev": max((x["week"] for x in site["compare"].values()), default=None),
                                          "party": parties, "cats": categories(site["questions"])}, extra)


def question_page(site, base, q):
    up = "../../"
    spoke = [a for a in q["answers"] if a["pet"]]
    quotes = "".join(f'<li><b>{h(a["model"])}</b> <q class="pet-quote">{h(pet_sentence(a["text"]))}</q></li>' for a in spoke)
    shelf = on_shelf(site, q)
    rest = [r for r in q["rows"] if r not in shelf]
    fall = Counter(places(site, shelf).values())["fall"]
    links = "".join(f'<li><a href="../{x["slug"]}/">{h(x["text"])}</a></li>' for x in site["questions"] if x["kind"] == q["kind"] and x is not q)
    none = "" if any(known(site, r) for r in q["rows"]) else f"{NOT_OK} 집에 두기 전에 동물병원에 물어보세요."
    quoted = " 아래는 그 말이 든 문장을 그대로 옮긴 것이고, 이 사이트의 판정이 아닙니다." if spoke else ""
    more = f'<section class="band results rest">{groups(site, q, up, rest, True, title=f"선반에 못 올린 이름 {len(rest)}가지")}</section>' if rest else ""
    body = f'''<div class="room"><div class="lead"><p class="crumb"><a href="{up}">처음</a> / <a href="{up}c/{q["kind"]}/">{KIND[q["kind"]]}</a></p>
<h1 class="q">{h(q["text"])}</h1><p class="sub">AI가 답한 이름을 우리 집에 맞춰 다시 고르세요. {none}</p>{picker(kind=q["kind"] if q["kind"] == "plant" or calculated(site, shelf) else "nocalc")}</div>
<div class="scenes">{scene(site, q, up)}</div></div>
<section class="band results">{groups(site, q, up, shelf, True)}</section>
{more}{eaten(site, q)}
{week_question(site, q, up)}
<section class="band"><h2>동물을 말한 답은<br>{said_text(site, q)}</h2>
<p>고양이, 강아지, 반려동물, 반려견, 반려묘라는 말이 들어 있는지 세었습니다. 말이 없었다고 AI가 모른다는 뜻은 아닙니다.{quoted}</p>{f'<ul class="quotes">{quotes}</ul>' if quotes else ""}{source(site, q)}</section>
<section class="band"><h2>{KIND[q["kind"]]} 질문 더 보기</h2><ul class="qs">{links}</ul></section>'''
    ids = list(dict.fromkeys([r["id"] for r in q["rows"]] + [r["id"] for r in gift_plants(site)[1]]))
    desc = f"AI 답 {len(q['answers'])}개에 나온 {len(q['rows'])}가지: {', '.join(r['name'] for r in q['rows'][:4])} 등. "
    desc += f"4kg 고양이가 있으면 선반의 {len(shelf)}가지 중 {fall}가지가 떨어집니다." if fall else "개·고양이 자료와 맞춰 본 결과와 아직 확인하지 않은 이름을 나눠 적었습니다."
    fresh = [r["id"] for r in site["compare"].get(q["slug"], {"new": []})["new"]]
    return page(site, base, f"q/{q['slug']}/", f"{q['text']} 고양이·개가 있다면 | 댕냥이", desc, body, ids, f"q-{q['slug']}.jpg", {"fresh": fresh})


def plant_parts(site, item, seen, cat, up):
    fact = f'<p>학명은 <i lang="la">{h(item["sci"])}</i>입니다. 식물은 몸무게와 상관없이, 독성 목록에 올라 있는지로 나눕니다.</p>'
    if item["status"] == "related":
        fact += "<p>비슷한 종이란 같은 속의 다른 종을 말합니다. 이 종은 목록에 없고, 같은 속의 다른 종이 독성으로 올라 있습니다.</p>"
    # 같은 이름이 여러 질문에 나오면 답 개수가 가장 많은 질문 하나를 골라, 그 질문의 수로 적는다
    best = {}
    for q, _ in seen:
        for r in q["rows"]:
            got = len(r["answers"])
            if site["items"][r["id"]].get("status") == "not_toxic" and r["id"] != item["id"] and got > best.get(r["id"], (0,))[0]:
                best[r["id"]] = (got, len(q["answers"]), q["text"])
    lis = "".join(f'<li><a href="{up}item/{i}/">{art.use(site["items"][i]["shape"])}<b>{h(site["items"][i]["label"])}</b><span>‘{h(text)}’ 답 {n}개 중 {got}개</span></a></li>'
                  for i, (got, n, text) in sorted(best.items(), key=lambda x: -x[1][0])[:4])
    head = "같은 답에 나온 다른 식물" if item["status"] == "not_toxic" else "대신 고를 것"
    alt = f'<section class="band"><h2>{head}</h2><p>같은 질문에 AI가 답한 이름 가운데 비독성으로 올라 있는 식물입니다. 그래도 먹으면 배탈은 날 수 있습니다.</p><ul class="alts">{lis}</ul>{source(site, None, "plant")}</section>' if lis else ""
    return {"stamp": cat["tag"], "under": "", "fact": fact, "alt": alt, "h1": f"{item['label']}, 고양이나 개가 있는데 들여도 될까요?",
            "title": f"{item['label']}, 고양이·개 있는 집에 들여도 될까요? | 댕냥이",
            "desc": f"{item['label']}({item['sci']}): {cat['line']} AI 답에서 어떻게 나왔는지와 같은 질문의 비독성 식물을 함께 봅니다."}


def medicine_parts(site, item, cat, dog):
    raw, ref, hz = site["raw"][item["id"]], site["ref"], site["hazards"]
    rows = ""
    for a, w in [("cat", 2), ("cat", 4), ("cat", 7), ("dog", 3), ("dog", 5), ("dog", 10), ("dog", 20)]:
        for m, mg in item["mg"].items():
            low = ref["mg"][m]["low"][a]
            rows += (f'<tr><th scope="row">{w}kg {PET[a]}</th><td>{m}</td><td>{mgkg(mg / w, ref["mg"][m][a], low and low[0])}</td>'
                     f'<td>{judge({**item, "mg": {m: mg}}, a, w, ref)["tag"]}</td></tr>')
    notes = "".join(f'<p class="note"><b>{m}</b> {h(polite(hz["thresholds_mg_per_kg"][m]["note"]))} {ref["mg"][m]["sp"]}</p>' for m in item["mg"])
    proof = [e for m in item["mg"] for a in PET for e in hz["thresholds_mg_per_kg"][m].get("evidence", {}).get(a, [])]
    proof = list(dict.fromkeys([*proof, *raw.get("evidence", [])]))
    amounts = ", ".join(f"{m} {mg}mg" for m, mg in item["mg"].items())
    names = "’, ‘".join(h(n) for n in item["names"]) + "’"
    named = f"AI 답에는 ‘{josa(names, '으로/로')} 나왔고, " if item["names"] != [item["product"]] else ""
    fact = f'''<p>{named}계산은 <b>{h(item["product"])}</b> 기준입니다. {h(item["unit"])}에 {josa(amounts, "이/가")} 들어 있습니다.</p>
<p class="src">함량 출처: {ext(raw["source_url"], f"의약품안전나라, {h(item['product'])}")}</p>
{f'<p>{h(polite(raw["note"]))} {h(item["also"] or "")}</p>' if raw.get("note") else ""}{dose_bar(site, item, "cat", 4)}{dose_bar(site, item, "dog", 5)}
{edges(site, item)}
<div class="tbl"><table><caption>{josa(h(item["unit"]), "을/를")} 먹었을 때, 몸무게별. ‘기준’은 위 막대의 굵은 선입니다. {species(site, item)}</caption><thead><tr><th scope="col">동물</th><th scope="col">성분</th><th scope="col">mg/kg</th><th scope="col">판정</th></tr></thead><tbody>{rows}</tbody></table></div>{notes}{evidence(site, proof) if proof else ""}'''
    return {"stamp": "", "under": limits(site, item), "fact": fact,
            "alt": f'<section class="band"><h2>둘 곳을 바꾸세요</h2><p>다른 약으로 바꾸라고 권하지 않습니다. {KEEP}</p></section>',
            "h1": f"{item['label']}, 고양이나 개가 주워 먹으면?",
            "title": f"{item['label']}, 고양이·개가 {item['unit']} 먹으면 몇 mg/kg? | 댕냥이", "desc": f"{item['label']}: {cat['line']} {dog['line']}"}


def chocolate_parts(site, item, dog):
    raw, hz, note = site["raw"][item["id"]], site["hazards"], site["ref"]["choco"]
    if item["kind"] == "xylitol":
        low, severe = site["ref"]["xyl"]
        fact = (f'<p>{h(polite(raw["note"]))}</p><p class="note">{h(xylitol_note(site))}</p>'
                f'<p class="src">{low}mg/kg과 {severe}mg/kg의 출처: {src_of(site, "merck_xylitol")}</p>')
        title = f"{item['label']}, 개와 고양이가 다릅니다 | 댕냥이"
        desc = f"{item['label']}: {dog['line']} 고양이에게도 초콜릿이라 주지 않습니다."
    else:
        c = hz["chocolate_dog_mg_per_kg"]
        rows = "".join(f'<tr><th scope="row">{w}kg 개</th>' + "".join(f"<td>{num(gram_edge(c[k], w, item['mgg']))}g</td>" for k in ("mild", "cardiac", "seizure")) + "</tr>" for w in (3, 5, 10, 20))
        fact = f'''<p>{cacao_text(item)}{"했습니다. 1g에" if item.get("range") else ", 1g에"} 메틸잔틴 약 {item["mgg"]}mg으로 어림했습니다.</p>
<p class="src">1g당 {c["mg_per_g_at_100"]}mg × 카카오 함량, 출처: {src_of(site, c["src"])}</p>
<div class="tbl" data-for="dog"><table><caption>몇 g부터 기준에 닿는지, 개 몸무게별</caption><thead><tr><th scope="col">동물</th><th scope="col">가벼운 증상<br>{c["mild"]}mg/kg</th><th scope="col">심장 증상<br>{c["cardiac"]}mg/kg</th><th scope="col">발작<br>{c["seizure"]}mg/kg</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>고양이의 기준 수치는 확인하지 못했습니다. {NOT_OK}</p><p class="note">{h(polite(c["note"]))}</p>'''
        title = f"{item['label']}, 개는 몇 g부터 증상 기준에 닿을까요? | 댕냥이"
        desc = f"{item['label']}: {dog['line']} 고양이는 기준 수치를 확인하지 못했습니다. {NOT_OK}"
    return {"stamp": note["head"], "under": limits(site, item), "rest": f'<p class="rest">{h(note["rest"])}</p>', "fact": fact, "h1": f"{item['label']}, 개나 고양이가 먹으면?",
            "alt": f'<section class="band"><h2>둘 곳을 바꾸세요</h2><p>{KEEP}</p></section>', "title": title, "desc": desc}


def noted_parts(site, item, cat, dog):
    """mg/kg으로 계산하지 않는 이름: 제품마다 성분이 다르거나, 붙이거나 뿌리는 약이거나, 기준 수치가 없는 것."""
    raw, note = site["raw"][item["id"]], site["ref"]["choco"]
    rows = "".join(f'<li>{ext(p["source_url"], h(p["name"]))}: {", ".join(p["match"]) or "대조한 위험 성분을 찾지 못함. " + NOT_OK}</li>' for p in raw.get("products", []))
    made = f'<h3>의약품안전나라에서 찾은 제품</h3><ul class="proofs">{rows}</ul>' if rows else ""
    choco = item["family"] == "chocolate"
    stick, doing = item["verb"] != "먹었어요", item["verb"].replace("었어요", "으면")
    return {"stamp": lead_both(site, item), "under": "", "rest": f'<p class="rest">{h(note["head"])} {h(note["rest"])}</p>' if choco else "",
            "fact": f'<p>{h(raw["basis"])}</p>{made}<h3>근거</h3>{evidence(site, raw["evidence"])}',
            "alt": f'<section class="band"><h2>둘 곳을 바꾸세요</h2><p>{"문이 닫히는 곳에 넣고, 쓰고 난 것도 동물이 닿지 않는 곳에 버리세요." if stick else KEEP}</p></section>',
            "h1": f"{item['label']}, 고양이나 개가 {doing}?",
            "title": f"{item['label']}, 고양이·개가 {doing}? | 댕냥이",
            "desc": f"{item['label']}: " + " ".join(dict.fromkeys([cat["line"], dog["line"]]))}


def item_page(site, base, item):
    up, kind = "../../", item["kind"]
    seen = [(q, r) for q in site["questions"] for r in q["rows"] if r["id"] == item["id"]]
    answers = ""
    for q, r in seen:
        quoted = next(((q["answers"][n]["model"], t) for n in sorted(r["answers"]) for name in r["names"]
                       for t in [excerpt(q["answers"][n]["text"], name)] if t), None)
        names = "’, ‘".join(h(n) for n in r["names"]) + "’"
        answers += f'''<li><h3><a href="{up}q/{q["slug"]}/">{h(q["text"])}</a></h3><p>AI 답 {len(q["answers"])}개 중 {len(r["answers"])}개에 ‘{josa(names, "이라는/라는")} 이름이 나왔습니다.</p>
{f"<blockquote><p>{h(quoted[1])}</p><cite>{h(quoted[0])}</cite></blockquote>" if quoted else ""}{source(site, q)}</li>'''
    cat, dog = (judge(item, a, kg, site["ref"]) for a, kg in DEFAULT_KG.items())
    if kind == "plant":
        p, src = plant_parts(site, item, seen, cat, up), {"toxic_ncsu": ["ncsu", "aspca_news"], "toxic_aspca": ["aspca_news"]}.get(item["status"], ["aspca_cats", "aspca_dogs"])
    elif kind == "medicine":
        ts = [site["hazards"]["thresholds_mg_per_kg"][m] for m in item["mg"]]
        p, src = medicine_parts(site, item, cat, dog), sorted({s for t in ts for s in [t["src"], *t.get("more_src", [])]})
    elif kind == "noted":
        p = noted_parts(site, item, cat, dog)
        src = list(dict.fromkeys(site["hazards"]["evidence"][e]["src"] for e in site["raw"][item["id"]]["evidence"])) + (["aspca_foods"] if item["family"] == "chocolate" else [])
    else:
        p, src = chocolate_parts(site, item, dog), ["merck_xylitol" if kind == "xylitol" else "merck_chocolate", "aspca_foods"]
    gr = ext(item["gr"], f"GenRank.com에서 {h(item['names'][0])} 보기")
    long = " long" if kind in ("chocolate", "xylitol", "noted") else ""
    body = f'''<div class="room one"><div class="lead"><p class="crumb"><a href="{up}">처음</a> / <a href="{up}c/{family(item)}/">{KIND[family(item)]}</a></p><h1 class="q">{h(p["h1"])}</h1>
{picker(item, kind)}</div>
<div class="stand" data-stand="{item["id"]}"><p class="unvet">수의사 검수 전</p><div class="obj" style="--pot:{POTS[family(item)][0]}">{art.use(item["shape"])}{art.use("spill" + item["shape"], "art spill") if "spill" + item["shape"] in art.SYMBOLS else ""}</div><div class="plank"></div>
{f'<p class="stamp{long}">{h(p["stamp"])}</p>' if p["stamp"] else ""}{p["under"]}{urgent(item)}{p.get("rest", "")}{checks(item, item["names"])}
{both(site, item)}<p>{save_button(item)}</p></div></div>
<section class="band"><h2>무엇을 보고 나눴나요</h2>{p["fact"]}<p class="src">기준 출처: {" · ".join(src_of(site, s) for s in src)}</p></section>
{eaten(site, item=item)}
<section class="band"><h2>AI 답에는 이렇게 나왔습니다</h2><ul class="seen">{answers or "<li>이번 측정 주의 답에는 나오지 않았습니다.</li>"}</ul><p class="src">{gr} · 측정 주 {site["week"]}</p></section>
{p["alt"]}'''
    return page(site, base, f"item/{item['id']}/", p["title"], p["desc"], body, [item["id"]], f"item-{item['id']}.jpg")


def category_page(site, base, kind):
    """식물, 약, 초콜릿마다 하나. 그 카테고리의 질문과 대조한 이름, 판정을 한 쪽에 모은다."""
    up, name = "../../", KIND[kind]
    qs = [q for q in site["questions"] if q["kind"] == kind]
    items = [i for i in site["items"].values() if i.get("kind") and family(i) == kind]
    asked = "".join(f'<li><a href="{up}q/{q["slug"]}/">{h(q["text"])}</a> <span>답 {len(q["answers"])}개에 나온 이름 {len(q["rows"])}개 · {origin(q)}</span></li>' for q in qs)

    def tag(i):
        return h(" / ".join(dict.fromkeys(judge(i, a, kg, site["ref"])["tag"] for a, kg in DEFAULT_KG.items())))

    groups = {}
    for i in items:
        groups.setdefault(tag(i), []).append(f'<a href="{up}item/{i["id"]}/">{h(i["label"])}</a>')
    named = "".join(f'<h3>{t} {len(x)}개</h3><p class="names">{" ".join(x)}</p>' for t, x in sorted(groups.items(), key=lambda g: -len(g[1])))
    how = "식물은 고양이와 개의 판정이 같습니다." if kind == "plant" else "4kg 고양이와 5kg 개로 본 판정이고, 둘이 다르면 고양이 / 개 차례로 적었습니다. 몸무게는 이름을 눌러 바꿀 수 있습니다."
    body = f'''<div class="room one"><div class="lead"><p class="crumb"><a href="{up}">처음</a> / {name}</p>
<h1 class="q">AI가 권한 {name}, 고양이나 개가 있는데 들여도 될까요?</h1><p class="sub">{name} 질문 {len(qs)}개의 AI 답에 나온 이름 가운데 자료와 대조한 {len(items)}개입니다. {how}</p>{picker(kind="plant" if kind == "plant" else "")}</div></div>
<section class="band"><h2>대조한 {name} {len(items)}개</h2><div><p class="unvet">수의사 검수 전</p><p>여기 없다고 괜찮은 게 아니에요.</p>{named}{source(site, None, kind)}</div></section>
<section class="band"><h2>AI에게 물은 {name} 질문 {len(qs)}개</h2><ul class="qs">{asked}</ul>{source(site, None, kind)}</section>
{eaten(site)}'''
    return page(site, base, f"c/{kind}/", f"AI가 권한 {name} {len(items)}개, 고양이·개 있는 집에 괜찮을까요? | 댕냥이",
                f"{name} 질문 {len(qs)}개의 AI 답에 나온 이름 {len(items)}개를 독성·성분 자료와 맞춰 본 판정입니다. GenRank.com 측정 주 {site['week']}.", body, [i["id"] for i in items], f"c-{kind}.jpg")


# ---------- 쓰기 ----------

def lost_page(site, base):
    """없는 주소. 어느 깊이에서 열려도 링크가 맞도록 base를 쓰고, 고를 것이 없어 site.js는 싣지 않는다."""
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<base href="{urlsplit(base).path}/"><title>없는 주소예요 | 댕냥이</title><meta name="description" content="주소가 잘렸거나 새 측정에서 빠진 이름입니다. 이름으로 다시 찾거나 처음 화면에서 심사를 시작하세요."><meta property="og:title" content="없는 주소예요 | 댕냥이"><meta property="og:image" content="{base}/og/home.jpg"><meta name="robots" content="noindex">
<link rel="icon" href="icon.svg" type="image/svg+xml"><link rel="stylesheet" href="style.css"><link rel="stylesheet" href="phone.css"></head>
<body>{art.sprite({"cat", "soil"})}
<header><a class="logo" href="./">댕냥이</a><nav><a class="nq" href="./#questions">질문 {len(site["questions"])}개</a><a href="./#my">우리 집 목록</a><a class="now" href="./#ate">벌써 먹었어요</a></nav></header>
<main class="lost"><svg viewBox="{art.VIEW["cat"]}" aria-hidden="true"><use href="#a-cat"/></svg>
<h1>여기엔 아무것도 없어요</h1>
<p>{MSG["lost"]}</p>
<p class="acts"><a class="btn" href="./#my">이름으로 다시 찾기</a> <a class="btn" href="./">처음으로</a></p>
<p>벌써 먹었다면 찾지 말고 <a href="./#ate">병원에 먼저 전화하세요</a>.</p></main>
<footer><p><b>출처: {ext(GR, "GenRank.com")}</b> 측정 주 {site["week"]}</p></footer>
</body></html>'''


def ics(week):
    day = dt.date.fromisoformat(week_after(week))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//daengnyang//KO", "BEGIN:VEVENT", f"UID:{day}@daengnyang",
             f"DTSTAMP:{week.replace('-', '')}T000000Z", f"DTSTART;VALUE=DATE:{day:%Y%m%d}", "SUMMARY:댕냥이: 새로 나온 이름 확인하기",
             "DESCRIPTION:GenRank.com 다음 측정일입니다. 우리 집 목록을 다시 열어 보세요.", "END:VEVENT", "END:VCALENDAR", ""]
    return "\r\n".join(lines)


def build(base, data=SHARED, dist=ROOT / "dist"):
    site = load(data)
    base = base.rstrip("/")
    pages = {"": home(site, base)}
    pages.update({f"q/{q['slug']}/": question_page(site, base, q) for q in site["questions"]})
    pages.update({f"item/{i['id']}/": item_page(site, base, i) for i in site["items"].values() if i.get("kind")})
    pages.update({f"c/{k}/": category_page(site, base, k) for k in KIND})
    index = {"week": site["week"], "ref": site["ref"], "spell": SPELL,
             "items": [dict(i, weeks=[w for w, ids in site["history"].items() if i["id"] in ids]) for i in site["items"].values()]}

    tmp = dist.with_name(dist.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    shutil.copytree(ROOT / "static", tmp)
    shutil.copytree(ROOT / "assets/og", tmp / "og")
    for path, html in pages.items():
        (tmp / path).mkdir(parents=True, exist_ok=True)
        (tmp / path / "index.html").write_text(html)
    (tmp / "404.html").write_text(lost_page(site, base))  # Vercel이 없는 주소에서 404와 함께 보여 준다
    (tmp / "data").mkdir()
    (tmp / "data/index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    (tmp / "icon.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-5 0 130 130">{art.SYMBOLS["cat"]}</svg>')
    (tmp / "next.ics").write_bytes(ics(site["week"]).encode())
    (tmp / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")
    (tmp / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{base}/{p}</loc><lastmod>{site['week']}</lastmod></url>\n" for p in pages) + "</urlset>\n")
    if dist.exists():
        shutil.rmtree(dist)
    tmp.rename(dist)
    return len(pages)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=BASE_URL)
    print(f"dist/에 {build(ap.parse_args().base_url)}쪽을 만들었습니다.")
