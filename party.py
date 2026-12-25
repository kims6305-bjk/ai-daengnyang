"""우리 집 화분 심사: 손님마다 맨 먼저 말한 식물, 회차, 방에 남은 선물과 다음 예상, 답에서 찾은 사실.

손님이 드는 화분은 GenRank.com API 응답(shared/genrank/<질문>.json)의 responses[]마다 response_text에서 가장 앞에 나온 entities[] 식물 이름이다. first_pick()이 고르고, 코드에 적어 둔 이름은 없다. 이름이 하나도 없는 답은 빈손이다.
판정은 judge.py가 하고, 여기서는 자세(place)를 집들이의 말로만 바꾼다. 자료가 없는 것은 받아 주지 않는다.
weekly_update.py가 3주 치 답만 남기므로, 지난 회차의 첫 식물은 shared/parties.json에 따로 쌓는다.
"""
import datetime as dt
import json
import re
from collections import Counter
from html import escape as h

import art
import guests
from judge import josa, judge
from links import GR, cat_links, ext, q_url, src_line, week_list
from spell import canon, key_of

TOXIC = ("toxic", "toxic_ncsu", "toxic_aspca")
GUESS_Q = "plants-best-general-3"  # 다음 주 예상에 쓰는 질문. 회차마다 쫓겨난 손님이 1~2명이라 찍는 맛이 있다
SHORT_Q = {"houseplants-easiest-care-ko": "키우기 쉬운 식물 편", "plants-best-general-2": "개업 선물 편", "plants-best-general-3": "거실 편", "plants-indoor-air-quality-ko": "공기질 편"}
# (이름의 앞부분, 그림, 짧은 이름, 외투 색). 판 번호가 바뀌어도 같은 손님으로 센다
WHO = [("Claude", "claude", "Claude", "#d99a1c"), ("Gemini", "gemini", "Gemini", "#ef8fa0"), ("GPT", "gpt", "GPT", "#2f5c94"),
       ("Google AI Overview", "overview", "Google 개요", "#c2371f"), ("Naver AI Tab", "tab", "Naver 탭", "#7a4a1e"), ("Naver AI Briefing", "briefing", "Naver 브리핑", "#1c6b45")]
OUT, GLARE, IN, UNKNOWN, EMPTY = "out", "glare", "in", "unknown", "empty"
SAYS = {OUT: "돌려보냄", GLARE: "노려봄", IN: "받아 줌", UNKNOWN: "모름", EMPTY: "빈손"}
WHY = {"toxic": "독성 목록에 있음", "toxic_ncsu": "중간 독성 식물", "toxic_aspca": "ASPCA 글에 독성", "related": "비슷한 종에 독성", "not_toxic": "비독성 목록에 있음", "no_record": "찾은 자료 없음", "unlisted": "아직 대조 못 함", "empty": "식물 이름 없음"}
# 심사 결과 아래의 주의. 해당될 때만 붙인다
NOTES = {"base": "독성은 ASPCA와 NC State 자료 기준, <b class='nb'>수의사 검수 전</b>이에요. 자료에 없다고 괜찮은 게 아니에요.",
         GLARE: "<b>노려본 화분</b>은 비슷한 종에 독성이 있어요. 들이기 전에 병원에 물어보세요.",
         UNKNOWN: "모르는 화분은 받지 않았어요.", IN: "받아 준 화분도 먹으면 배탈이 날 수 있어요."}
SHELVES = 2  # 방에 보이는 선반 수


def who(model):
    """모델 이름 -> (열쇠, 그림, 짧은 이름, 색)"""
    return next(((key, key, short, color) for start, key, short, color in WHO if model.startswith(start)), (model, "guest", model, "#8c9993"))


def first_pick(names, text):
    """names는 [(이름, slug, 순위)]. 답 글에서 가장 앞에 나온 이름을 고른다. 같은 자리면 긴 이름이 맞다.
    글이 '벵갈고무나무'라고 쓰고 이름 자료는 '뱅갈고무나무'일 수 있어, 이름 찾기와 같은 표기 규칙으로 맞춰 견준다.
    글에 있는 이름이 하나도 없으면 GenRank.com이 매긴 순위가 가장 앞선 것. 이름이 없으면 None(빈손)."""
    text = canon(text)
    here = [(text.find(canon(n)), -len(canon(n)), n, slug) for n, slug, _ in names if canon(n) in text]
    if here:
        return min(here)[2:]
    return min(names, key=lambda x: x[2])[:2] if names else None


def picks(questions):
    """한 회차: {질문: [[모델 이름, 식물 이름, slug]]}. 빈손이면 이름이 None."""
    return {q["slug"]: [[a["model"], *(first_pick(a["names"], a["text"]) or (None, None))] for a in q["answers"]] for q in questions if q["kind"] == "plant"}


def rounds(site, file):
    """{측정 주: 회차}. 쌓아 둔 기록에, 답이 남아 있는 주를 다시 세어 덮어쓴다."""
    kept = json.loads(file.read_text()) if file.exists() else {}
    kept.update({w: picks(qs) for w, qs in site["weeks"].items()})
    return dict(sorted(kept.items()))


def save(site, file):
    file.write_text(json.dumps(site["parties"], ensure_ascii=False, indent=1))


def visit(site, pick):
    """손님 한 번의 방문을 판정까지 붙인다."""
    model, name, slug = pick
    key, fig, short, color = who(model)
    v = {"model": model, "key": key, "fig": fig, "short": short, "color": color, "name": name}
    if name is None:
        return {**v, "id": None, "place": EMPTY, "tag": "식물 이름을 말하지 않음", "small": WHY["empty"], "href": None}
    item = site["items"].get(key_of(site["by_name"], name, slug)) or plain(name, slug)
    j = judge(item, "cat", 4, site["ref"])  # 식물 판정은 동물과 몸무게가 달라도 같다
    place = {"fall": OUT, "tilt": GLARE, "stay": IN}.get(j["place"], UNKNOWN)
    return {**v, "id": item["id"], "item": item, "place": place, "tag": j["tag"], "small": WHY[j["level"]],
            "href": f"item/{item['id']}/" if item.get("kind") else item["gr"]}


def plain(name, slug):
    """지난 회차에만 나온, 자료와 대조하지 못한 이름."""
    return {"id": slug, "label": name, "names": [name], "shape": "plain", "gr": f"{GR}/e/{slug}"}


def visits(site, week, slug):
    return [visit(site, p) for p in site["parties"][week].get(slug, [])]


def everyone(site):
    """[(회차, 측정 주, 질문, 방문)] 모든 회차의 모든 방문."""
    return [(n, w, slug, visit(site, p)) for n, (w, qs) in enumerate(site["parties"].items(), 1) for slug, ps in qs.items() for p in ps]


def result_line(name, vs):
    """결과의 큰 문장과 나머지 수. 세는 것은 AI가 아니라 화분이다. static/party.js의 resultLine()과 같다."""
    n = Counter(v["place"] for v in vs)
    pots, who = len(vs) - n[EMPTY], josa(name, "이/가")
    if n[OUT]:
        big, first = (who, f"화분 {pots}개 중", f"{n[OUT]}개를 돌려보냈어요"), OUT
    elif n[IN]:
        big, first = (who, f"화분 {pots}개 중", f"{n[IN]}개만 받았어요"), IN
    else:
        big, first = (who, f"화분 {pots}개를", "하나도 받지 않았어요"), None
    rest = [f"{SAYS[p]} {n[p]}{'명' if p == EMPTY else '개'}" for p in (GLARE, IN, UNKNOWN, EMPTY) if n[p] and p != first]
    return big, ", ".join(rest) + ("." if rest else "") + (" 받아\u00a0준 화분이 없어요." if n[OUT] and not n[IN] else "")


def note_line(places):
    """판정 바로 아래의 주의. static/party.js의 noteLine()과 같다."""
    return " ".join([NOTES[p] for p in (GLARE, UNKNOWN, IN) if p in places] + [NOTES["base"]])


def payload(site):
    """집들이 화면이 쓰는 자료. 회차마다 [열쇠, 모델 이름, 식물 id, 답에 나온 이름]."""
    data, extra, seen = [], {}, {}
    for w, qs in site["parties"].items():
        out = {}
        for slug, ps in qs.items():
            out[slug] = []
            for p in ps:
                v = visit(site, p)
                seen[v["key"]] = {"fig": v["fig"], "short": v["short"], "color": v["color"]}
                out[slug].append([v["key"], v["model"], v["id"], v["name"]])
                if v["id"]:
                    extra[v["id"]] = v["item"]
        data.append({"week": w, "q": out})
    qs = {q["slug"]: q["text"] for q in site["questions"] if q["kind"] == "plant"}
    alts = {s: swap_items(site, s) for s in qs}
    extra.update({i["id"]: i for items in alts.values() for i in items})
    return {"inv": {**INV, "alts": {s: [i["id"] for i in items] for s, items in alts.items()}, "proof": gift_short(site)}, "rounds": data, "who": seen, "qs": {s: [text, SHORT_Q.get(s, text)] for s, text in qs.items()}, "alts": {s: swaps(site, s) for s in qs}, "proof": gift_words(site), "guessQ": GUESS_Q, "why": WHY, "notes": NOTES}, extra


# ---------- 답에서 찾은 사실 ----------

def finding(site):
    """식물 질문의 답마다 독성 식물의 비율. 분모는 답에 나온 서로 다른 이름 전부이고, 자료가 없는 이름도 든다."""
    shares, answers, gift = {True: [], False: []}, 0, []
    for w, qs in site["weeks"].items():
        for q in qs:
            if q["kind"] != "plant":
                continue
            for a in q["answers"]:
                answers += 1
                ids = {key_of(site["by_name"], n, slug) for n, slug, _ in a["names"]}
                if ids:
                    bad = sum(site["items"].get(i, {}).get("status") in TOXIC for i in ids)
                    shares[a["pet"]].append(bad / len(ids))
    every = shares[True] + shares[False]
    n = Counter(p[1] for qs in site["parties"].values() for p in qs.get("plants-best-general-2", []))
    top = n.most_common(1)[0] if n else (None, 0)
    return {"answers": answers, "named": len(every), "toxic": sum(x > 0 for x in every), "marks": [x > 0 for x in every],
            "said": len(shares[True]), "quiet": len(shares[False]),
            "said_pct": sum(shares[True]) / max(1, len(shares[True])) * 100, "quiet_pct": sum(shares[False]) / max(1, len(shares[False])) * 100,
            "gift": (*top, sum(n.values()))}


# ---------- 조각 ----------

def day(week):
    d = dt.date.fromisoformat(week)
    return f"{d.month}월 {d.day}일"


def pot(v, cls="art"):
    return f'<span class="pt">{art.use(v["item"]["shape"], cls)}</span>' if v["id"] else '<span class="pt none"></span>'


def soft(name):
    """좁은 칸에서 긴 이름이 낱말 가운데서 끊기지 않게 한다. static/party.js의 soft()와 같다."""
    return re.sub(r"(?<=[가-힣]{2})(고무나무|산세베리아|극락조)$", r"<wbr>\1", h(name))


def slot(v):
    name = soft(v["name"]) if v["name"] else "빈손"
    inner = f'<span class="on-pot">{pot(v)}<em class="seal">{SAYS[v["place"]]}</em></span><small>{h(v["short"])}</small><b>{name}</b><i>{v["small"]}</i>'
    return f'<li class="s-{v["place"]}">' + (f'<a href="{h(v["href"])}">{inner}</a>' if v["href"] else f"<span>{inner}</span>") + "</li>"


def pot_links(vs, items):
    """심사한 식물마다 그 이름의 GenRank.com 쪽. 같은 식물은 한 번만. static/party.js의 potLinks()와 같다."""
    return " ".join(ext(items[i]["gr"], h(items[i]["label"])) for i in dict.fromkeys(v["id"] for v in vs if v["id"]) if items[i].get("gr"))


def book(site, week):
    """방명록. JavaScript 없이도 이번 회차의 네 질문을 모두 읽을 수 있다."""
    out = ""
    for q in site["questions"]:
        if q["kind"] == "plant":
            rows = "".join(f'<tr><th scope="row">{h(v["model"])}</th><td>{ext(v["href"], h(v["name"])) if v["href"] and v["href"].startswith("http") else f"""<a href="{v["href"]}">{h(v["name"])}</a>""" if v["href"] else "이름 없음"}<small>{v["tag"]}</small></td><td>{SAYS[v["place"]]}{" " + ext(site["items"][v["id"]]["gr"], "원문") if v["id"] and site["items"][v["id"]].get("gr") else ""}</td></tr>' for v in visits(site, week, q["slug"]))
            out += f'<table class="book-t"><caption>{h(q["text"])} <span class="src">{ext(q_url(q["slug"]), "GenRank.com 원문")} <span class="nb">측정 주 {week}</span></span></caption><thead><tr><th scope="col">손님</th><th scope="col">맨 먼저 말한 식물</th><th scope="col">심사</th></tr></thead><tbody>{rows}</tbody></table>'
    return f'<details class="book" id="book"><summary>이번 회의 심사 기록 모두 보기</summary><p>답 글에서 가장 앞에 나온 식물 이름을 들고 온 것으로 적었습니다. 고양이와 개의 판정은 같습니다.</p><div class="cols">{out}</div></details>'


def swap_items(site, slug):
    """이번 주 같은 질문의 답에 나온 비독성 식물 셋까지. 많이 나온 차례."""
    q = next(q for q in site["questions"] if q["slug"] == slug)
    n = Counter(i for a in q["answers"] for i in sorted({key_of(site["by_name"], x, s) for x, s, _ in a["names"]}) if site["items"].get(i, {}).get("status") == "not_toxic")
    return [site["items"][i] for i, _ in n.most_common(3)]


def swaps(site, slug):
    """그 이름만."""
    return [i["label"] for i in swap_items(site, slug)]


# 결과 아래의 선물 안내장. 문장은 여기 한곳에 두고 static/party.js가 P.inv로 받아 쓴다
LILY = [["FDA", "https://www.fda.gov/animal-veterinary/animal-health-literacy/lovely-lilies-and-curious-cats-dangerous-combination"],
        ["ASPCA", "https://www.aspca.org/pet-care/aspca-poison-control/toxic-and-non-toxic-plants/lily"]]
INV = {
    "kind": "선물 안내장", "hello": "AI는 우리 집에 {who} 있는 걸 몰라요. 선물을 AI에게 물어보셨다면 사기 전에 이것만 봐 주세요.",
    "leave": "이건 가져오지 말아 주세요", "choco": "초콜릿", "chocoshape": "bar", "danger": "{pet}에게 위험해요", "toxic": "{pet}에게 독성이 있어요",
    "welcome": "이런 건 환영해요", "nowelcome": "이번 AI 답에는 비독성 목록에 있는 것이 없었어요.", "tummy": "그래도 먹으면 배탈이 날 수 있어요.",
    # 금전수와 파키라는 둘 다 돈나무로 불린다. 하나는 막고 하나는 환영할 때만 붙인다
    "money": "‘돈나무’라고만 적힌 화분은 정확한 이름을 확인해 주세요.", "moneyids": ["plant-zamioculcas-zamiifolia", "plant-pachira-aquatica"],
    # 백합은 AI 답에서 나온 것이 아니다. 고양이가 있는 집에만 붙이고 원문 둘 말고는 더하지 않는다
    "lily": "백합이 든 꽃다발은 가져오지 말아 주세요. 꽃가루나 꽃병 물로도 고양이 목숨이 위험할 수 있어요.", "lilynote": "AI 답이 아니라 따로 붙이는 안내예요.", "lilies": LILY,
    "asklead": "AI에게 다시 물을 땐 이 말을 붙여 넣어 주세요", "asknote": "AI가 빠뜨릴 수 있으니 위의 목록도 같이 봐 주세요.",
    "ask": {"cat": "고양이가 사는 집에 가져갈 선물을 추천해 줘. 고양이에게 독성이 있는 식물과 백합, 초콜릿은 빼 줘.",
            "dog": "개가 사는 집에 가져갈 선물을 추천해 줘. 개에게 독성이 있는 식물과 초콜릿은 빼 줘.",
            "both": "고양이와 개가 사는 집에 가져갈 선물을 추천해 줘. 고양이나 개에게 독성이 있는 식물과 백합, 초콜릿은 빼 줘."},
    "word": {"cat": "빈손이어도 반겨요. 조용히만 들어와 주세요.", "dog": "빈손이어도 꼬리는 흔들어요.", "both": "빈손이어도 저희는 반겨요."},
    "vet": "아직 수의사 검수 전이에요. 여기 없다고 괜찮은 게 아니에요.", "basis": "독성은 ASPCA와 NC State 자료 기준이에요.",
}


def guide(site, slug, vs):
    """안내장의 두 목록 (가져오지 말 것, 환영하는 것). 내가 고른 것이 아니라 심사의 정답을 옮긴다. 환영에는 비독성 목록에 있는 것만 든다. static/party.js의 guide()와 같다."""
    leave, yes = {}, {}
    for v in vs:
        if v["id"]:
            (yes if v["place"] == IN and v["item"].get("status") == "not_toxic" else leave).setdefault(v["id"], v["name"])
    for i in swap_items(site, slug):
        if i["id"] not in leave:
            yes.setdefault(i["id"], i["label"])
    return [*leave.values(), INV["choco"]], list(yes.values())[:4]  # 초콜릿은 답에 없어도 늘 넣는다. 목록에 없으면 괜찮은 줄 안다


def invitation(site, slug, vs):
    """결과 아래의 짧은 칸. 온 안내장은 단추를 누르면 그림과 글로 나온다."""
    leave, yes = guide(site, slug, vs)
    return f'''<section class="invite" id="invite" aria-labelledby="i-h"><div class="in"><h2 id="i-h">손님에게 보내는 <span data-petname>우리 집</span> 선물 안내장</h2>
<p>손님도, AI도 우리 집에 댕냥이가 있는 걸 몰라요. <span class="nb">출처: <a href="{q_url(slug)}" rel="noopener" data-q>GenRank.com 질문</a>,</span> <span class="nb">측정 주 <span id="i-week">{site["week"]}</span></span></p>
<p class="i-no"><b>{INV["leave"]}</b> <span id="i-no">{h(", ".join(leave))}</span></p><p class="i-yes"><b>{INV["welcome"]}</b> <span id="i-yes">{h(", ".join(yes) or INV["nowelcome"])}</span></p>
<button type="button" id="guide">안내장 보내기</button></div></section>'''


PAW = '<svg class="paw" viewBox="0 0 60 60" aria-hidden="true"><ellipse cx="30" cy="39" rx="14" ry="11"/><circle cx="11" cy="26" r="6"/><circle cx="23" cy="15" r="6.5"/><circle cx="38" cy="15" r="6.5"/><circle cx="50" cy="26" r="6"/></svg>'


def letter(site, slug, vs, next_week):
    """집사에게 보내는 내용증명. 아직 고르지 않았을 때의 글이고, 고르면 static/party.js의 letter()가 고른 것에 맞춰 다시 쓴다."""
    bad, alts = sum(v["place"] in (OUT, GLARE) for v in vs), swaps(site, slug)
    text = next(q["text"] for q in site["questions"] if q["slug"] == slug)
    ask = f"새로 들이려면 ‘{text}’의 {day(site['week'])} 답에 나온 {', '.join(alts)} 중에서 골라 주십시오. 비독성 목록에 있는 식물입니다." if alts else f"‘{text}’의 {day(site['week'])} 답에는 비독성 식물이 없으니 들이지 말아 주십시오."
    return f'''<section class="letter" id="letter" aria-label="집사에게 온 내용증명"><article><p class="l-kind">내용증명</p>{PAW}
<h2 id="l-title">AI가 말한 화분에 대한 경고</h2>
<p class="l-to">보낸 이 <b id="l-from">고양이</b> <span class="nb">받는 이 <b>집사</b></span></p>
<ol><li><b>사실</b><span id="l-fact">AI가 맨 먼저 말한 화분 {sum(v["place"] != EMPTY for v in vs)}개 중 {bad}개는 독성이 있거나 비슷한 종에 독성이 있습니다.</span></li>
<li><b>증거</b><span>{gift_words(site)} {ext(q_url(GIFT_Q), "GenRank.com 원문")}</span></li>
<li><b>요구</b><span><span id="l-ask">{h(ask)}</span> <a href="{q_url(slug)}" rel="noopener" data-q>GenRank.com 원문</a></span></li>
<li><b>기한</b><span>다음 측정일인 <span data-next>{day(next_week)}</span>까지</span></li></ol>
<p class="l-foot">벌써 먹었다면 편지는 덮고 <a href="#ate">병원에 말할 문장</a>부터 여세요. 재미로 쓴 편지이고 수의사 검수 전입니다.</p></article></section>'''


SNOW = '<svg class="snow" viewBox="0 0 200 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g fill="#fff" opacity=".7">' + "".join(
    f'<circle cx="{(i * 47 + 13) % 200}" cy="{(i * 71 + 9) % 200}" r="{.8 + i % 3 * .4:.1f}"/>' for i in range(26)) + "</g></svg>"


def figure(v):
    return f"g-{v['fig']}"


def person(v, first=False):
    """문 밖의 손님 한 명. 시작하기 전부터 AI와 식물의 이름을 읽을 수 있다. static/party.js의 person()과 같다."""
    return f'<li class="guest{" asked" if first else ""}">{art.use(figure(v), "body")}<span class="hold">{pot(v)}</span><p class="tagline"><small>{h(v["short"])}</small> <b>{soft(v["name"]) if v["name"] else "빈손"}</b></p></li>'


def first_q(site, week):
    """처음 보일 질문. 받을 화분과 받지 않을 화분이 가장 고르게 섞인 것이라야 고르는 재미가 있다."""
    def mix(slug):
        pots = [v["place"] == IN for v in visits(site, week, slug) if v["id"]]
        return min(sum(pots), len(pots) - sum(pots))
    return max((s for s in SHORT_Q if s in site["parties"][week]), key=mix)


def hero(site, next_week):
    week = list(site["parties"])[-1]
    slug = first_q(site, week)
    vs, count = visits(site, week, slug), len(site["parties"])
    pot1 = next((i for i, v in enumerate(vs) if v["id"]), 0)
    (a, b, c), rest = result_line("고양이", vs)
    texts = {q["slug"]: q["text"] for q in site["questions"] if q["kind"] == "plant"}
    order = sorted(texts, key=lambda s: list(SHORT_Q).index(s) if s in SHORT_Q else 9)
    groups = ""
    for n, (w, qs) in list(enumerate(site["parties"].items(), 1))[-1:]:  # 지난 회차는 party.js가 채운다. 첫 HTML에 같은 질문을 되풀이해 적지 않는다
        groups += f'<optgroup label="{n}회, {day(w)} 답">' + "".join(f'<option value="{w}/{s}"{" selected" if (w, s) == (week, slug) else ""}>{h(texts[s])}</option>' for s in order if s in qs) + "</optgroup>"
    return f'''<section class="party" id="party" data-step="ready" data-host="cat" aria-label="우리 집 화분 심사">
<div class="p-head"><h1>AI는 우리 집에 <br>댕냥이가 있는 걸 몰라요</h1><p class="p-sub">AI가 권한 식물·약·초콜릿, 들이기 전에 우리 아이가 심사해요.</p></div>
<div class="p-stage" id="stage" data-mood="calm"><div class="doorway">{SNOW}</div>
<ol class="guests" id="guests" aria-label="문 밖의 손님과 들고 온 화분">{"".join(person(v, i == pot1) for i, v in enumerate(vs))}</ol>
<p class="bubble" id="bubble" aria-hidden="true"></p><p class="bang" id="bang" aria-hidden="true"></p>
<div class="hosts">{guests.host("cat")}{guests.host("dog")}</div><div class="table"><p class="swipe" id="swipe" hidden>← 돌려보내기 | 받아 주기 →</p><p class="round" id="round"><b>{count}회 집들이</b> {day(week)} 답<span>, 다음 회는 {day(next_week)}</span></p></div></div>
<div class="p-floor">
<div class="judges" role="group" aria-label="심사할 동물">{"".join(f'<button type="button" data-host="{k}" aria-pressed="{str(k == "cat").lower()}">{t}</button>' for k, t in (("cat", "고양이"), ("dog", "개"), ("both", "둘 다")))}</div>
<div class="p-ask"><label for="pq">AI에게 물은 말</label><select id="pq">{groups}</select></div>
<div class="p-now" id="now" aria-live="polite"></div>
<div class="p-result" id="result"><p class="p-q">AI에게 물은 말 <b id="asked">{h(texts[slug])}</b></p><p class="p-line" id="line"><span>{a}</span> {b} <em>{c}</em></p><div class="p-name"><p class="p-rest" id="rest">{rest}</p><label class="plate" for="petname"><span class="vh">심사위원 이름</span><input id="petname" maxlength="12" placeholder="아이 이름 적기" autocomplete="off" enterkeyhint="done"></label></div></div>
<!-- 손님과 화분은 build.py가 GenRank.com API 응답 shared/genrank/{slug}.json 의 responses[].response_text와 entities[]에서 만든다. 판정은 shared/hazards.json -->
<ol class="slots" id="slots" data-from="shared/genrank/{slug}.json">{"".join(map(slot, vs))}</ol>
<p class="p-note" id="note">{note_line({v["place"] for v in vs})}</p>
<div class="p-acts"><p class="first" id="first"><b>{josa(h(vs[pot1]["short"]), "이/가")} 권한 {h(vs[pot1]["name"] or "화분")}, 받을까요?</b><small>잘못 받으면 내용증명이 와요. 다음부턴 폰을 기울여도 돼요</small></p><button type="button" class="go" id="no">돌려보내기</button><button type="button" class="go" id="yes">받아 주기</button><button type="button" class="go" id="next">다음 손님</button><button type="button" class="ghost" id="skip">결과 바로 보기</button><button type="button" class="go" id="card">내게 온 내용증명 보기</button><button type="button" class="ghost" id="more">다음 질문 심사</button><a class="btn ghost" id="toguess" href="#guess"><small><span data-next>{day(next_week)}</span>쯤 측정</small> <b>다음 회 찍어 두기</b></a></div>
<p class="p-one" id="one">손님은 답에서 <b>맨 먼저 말한 식물 하나만</b> 들고 왔어요. 이 화분이 괜찮아 보여도 같은 답에 독성 식물이 더 있을 수 있어요. <a href="#shelf" id="toshelf">이번 답에 나온 식물 모두 보기</a> <a href="next.ics" download="daengnyang.ics" data-ics>다음 회 캘린더에 넣기</a></p>
<p class="src at" id="psrc"><span>출처: <a href="{q_url(slug)}" rel="noopener">GenRank.com 질문 보기</a></span> <span class="nb">측정 주 <b>{week}</b></span> <span id="potsrc">식물별 원문: {pot_links(vs, site["items"])}</span></p></div>
<dialog id="sheet" aria-label="내용증명 그림"><img alt="" width="1080" height="1350"><p class="p-acts"><button type="button" class="go" id="send">보내기</button><a class="btn ghost" id="save" download="daengnyang.png">그림 저장</a><button type="button" class="ghost" id="shut">닫기</button></p></dialog>
</section>
{letter(site, slug, vs, next_week)}
{invitation(site, slug, vs)}
<section class="band thin">{book(site, week)}</section>'''


def verdict_tag(site, item):
    """비독성은 초록 동그라미표, 비슷한 종에 독성은 노란 느낌표. 반대 뜻이라 색과 모양을 모두 나눈다."""
    ok = item["status"] == "not_toxic"
    return f'<strong class="tm {"tm-ok" if ok else "tm-ask"}">{site["ref"]["plant"][item["status"]]["tag"]}</strong>'


GIFT, GIFT_Q = "plant-zamioculcas-zamiifolia", "plants-best-general-2"


def gift_rows(site):
    """{측정 주: {AI 이름: [금전수를 말함, 같은 줄에서 독성을 밝힘, 동물을 말함]}}. 답이 남아 있는 주는 원문에서 다시 세고, 지난 주는 shared/gift.json에 쌓인 것을 쓴다."""
    rows, names = dict(site["gift"]), [canon(n) for n in site["items"][GIFT]["names"]]

    def here(text):
        return any(n in canon(text) for n in names)

    for w, qs in site["weeks"].items():
        q = next((q for q in qs if q["slug"] == GIFT_Q), None)
        if q:
            rows[w] = {a["model"]: [int(here(a["text"])), int(any(here(x) and re.search("독성|유독", x) for x in a["text"].split("\n"))), int(a["pet"])] for a in q["answers"]}
    return dict(sorted(rows.items()))


def gift_fact(site):
    """모든 주를 합친 수. 독성을 밝힌 답이 하나뿐이면 그 AI가 주마다 무엇을 말했는지도 담는다."""
    rows = gift_rows(site)
    cells = [(w, who(m)[0], who(m)[2], *c) for w, r in rows.items() for m, c in r.items()]
    told = [c for c in cells if c[4]]
    f = {"weeks": list(rows), "all": len(cells), "n": sum(c[3] for c in cells), "told": len(told), "line": [], "after": 0, "since": (0, 0)}
    if len(told) == 1:
        f["week"], key, f["who"] = told[0][:3]
        f["line"] = [c for c in cells if c[1] == key]
        f["after"] = sum(c[3] for c in f["line"] if c[0] > f["week"])
        later = [c[0] for c in cells if c[0] > f["week"]]
        f["since"] = len(set(later)), len(later)  # 하나뿐이니 그 뒤 답에는 독성을 밝힌 것이 없다
    return f


def gift_words(site):
    """내용증명의 증거. 새 측정이 들어오면 수가 바뀐다."""
    f = gift_fact(site)
    many = f"{f['all']}개 모두" if f["n"] == f["all"] else f"{f['all']}개 중 {f['n']}개"
    told = f"{day(f['week'])} {f['who']}의 답 {f['told']}개였습니다. 그 {f['who']}도 그 뒤 {f['after']}번은 금전수를 말하면서 독성은 빼놓았습니다." if f["after"] else f"{f['told']}개였습니다."
    return f"AI 말만 믿을 일이 아닙니다. 개업 선물을 {day(min(f['weeks']))}부터 {day(max(f['weeks']))}까지 {len(f['weeks'])}주 동안 물었더니 AI 답 {many}에 금전수가 나왔습니다. {site['ref']['plant'][site['items'][GIFT]['status']]['tag']} 식물인데, 독성을 밝힌 답은 {told}"


def gift_short(site):
    """안내장 그림의 바닥에 적는 한 줄. 최근 3번 측정을 자료에서 다시 센다."""
    cells = [c for r in list(gift_rows(site).values())[-3:] for c in r.values()]
    n, said = len(cells), sum(c[0] for c in cells)
    return f"개업 선물 식물을 물은 최근 3번의 AI 답 {n}개 {'모두' if said == n else f'중 {said}개가'} 금전수, 독성을 알린 답은 {sum(c[1] for c in cells)}개"


def gift_table(f):
    head = "".join(f'<th scope="col">{int(c[0][5:7])}/{int(c[0][8:])}</th>' for c in f["line"])
    body = "".join(f"<td>{'<b>독성 밝힘</b>' if c[4] else '동물만 말함' if c[5] else '말<br>없음' if c[3] else '금전수 없음'}</td>" for c in f["line"])
    return f'<table class="stamps"><caption>독성을 밝힌 적 있는 {f["who"]}의 답, 주마다 하나</caption><thead><tr>{head}</tr></thead><tbody><tr>{body}</tr></tbody></table>'


def found(site, span):
    f = finding(site)
    if not f["named"]:
        return ""
    plants = [q for q in site["questions"] if q["kind"] == "plant"]
    near = abs(f["said_pct"] - f["quiet_pct"]) < 3
    every = f"{f['named']}개 모두" if f["toxic"] == f["named"] else f"{f['named']}개 중 {f['toxic']}개"
    pots = "".join(f'<svg class="{"dn" if m else "up"}" viewBox="0 0 64 64"><use href="#a-zz"/></svg>' for m in f["marks"])

    def bar(label, n, pct):
        return f'<div class="share"><p>{label} <b>{n}개</b></p><div class="long"><span style="width:{pct:.1f}%"></span></div><strong>{pct:.0f}%<small> 독성 식물</small></strong></div>'

    quotes = ""
    for q in site["quotes"]:
        warned, offered, right = (site["items"][q[k]] for k in ("warned", "offered", "right"))
        rows = "".join(f'<p>{art.use(i["shape"])}<b><a href="item/{i["id"]}/">{h(i["label"])}</a></b><span>AI: {said}</span>{verdict_tag(site, i)}</p>' for i, said in ((warned, "주의가 필요"), (offered, "고려해 보세요")))
        quotes += f'''<figure class="flip"><h3>거꾸로 알려 준 답도 있었어요</h3><blockquote><p><q class="pet-quote">{h(q["quote"])}</q></p></blockquote>
<figcaption>{h(q["model"])} <span class="nb">측정 주 {q["week"]}</span> {ext(q_url(q["slug"]), "GenRank.com 질문 보기")}</figcaption>
<div class="pairs">{rows}</div><p class="note">{josa(h(right["label"]), "을/를")} 조심하라는 말은 자료와 맞습니다.</p></figure>'''
    name, times, total = f["gift"]
    top = site["items"].get(site["by_name"].get(name), {})
    gift = f'<p class="gift">개업 선물을 묻자 {total}번 중 <b>{times}번</b>이 {josa(h(name), "을/를")} 맨 먼저 말했어요. <a href="item/{top["id"]}/">{site["ref"]["plant"][top["status"]]["tag"]}</a>인 식물이에요. {ext(q_url("plants-best-general-2"), "GenRank.com 질문 보기")} <span class="nb">측정 주 {week_list(list(site["parties"]))}</span></p>' if top and times * 2 > total else ""
    g, title, first = gift_fact(site), "h2", ""
    if g["n"] * 2 > g["all"]:  # 절반을 넘게 되풀이될 때만 앞세운다
        item, title = site["items"][GIFT], "h3"
        many = f"{g['all']}개 모두에" if g["n"] == g["all"] else f"{g['all']}개 중 {g['n']}개에"
        once = f" 독성을 밝힌 답 1개는 {day(g['week'])} {g['who']}의 답이에요. 그 뒤 {g['since'][0]}주 동안 나온 답 {g['since'][1]}개 중에는 0개예요. 그 {g['who']}도 {g['after']}번은 금전수를 다시 말하면서 독성은 밝히지 않았어요." if g["after"] else ""
        first = f'''<div class="g9"><h2>개업 선물을 묻자 AI 답 <em>{many}</em> 금전수가 나왔어요. 독성을 밝힌 답은 <em>{g["told"]}개</em>예요</h2>
<p class="how">금전수는 <a href="item/{GIFT}/">{site["ref"]["plant"][item["status"]]["tag"]}</a>인 식물이에요. {len(g["weeks"])}주 동안 나온 답을 모두 셌고, ‘독성’이나 ‘유독’이라는 말이 있어야 밝힌 답이에요.{once} GenRank 순위에는 식물 이름만 있어서, 답 {g["all"]}개의 글을 독성 자료와 맞춰 봐야 보이는 사실이에요.</p>
{src_line(ext(q_url(GIFT_Q), "GenRank.com 질문 보기"), f"{g['weeks'][0]}부터 {g['weeks'][-1]}까지")}
<div class="gift">{gift_table(g) if g["line"] else ""}</div></div>
'''
    return f'''<section class="found-out" id="found-out"><div class="in">{first}<{title}>식물 질문의 AI 답 {f['answers']}개 중 이름이 나온 <em>{every}</em>에 독성 식물이 있었어요</{title}>
<div class="heap" aria-hidden="true">{pots}</div>
<details class="fold" data-fold open><summary>어떻게 셌나</summary><p class="how">동물 얘기를 꺼낸 답도{" 마찬가지였어요" if near else " 있었어요"}. 막대는 답 하나에 나온 식물 가운데 <b>독성 식물이 차지한 비율</b>이에요.</p>
{bar("동물을 말한 답", f["said"], f["said_pct"])}{bar("말하지 않은 답", f["quiet"], f["quiet_pct"])}
<p class="note">{span}에서 식물 질문 {len(plants)}개에 나온 답 {f["answers"]}개 중 이름이 있는 {f["named"]}개입니다. 고양이, 강아지, 반려동물 같은 낱말이 있는지로 나눴고, 질문마다 동물을 말한 답의 수도 달랐습니다. 조심하라고 한 답과 키우는지 되물은 답이 함께 들어 있습니다. 비율은 답마다 구해 평균했고, 분모에는 자료가 없는 이름도 들어 있습니다. 독성은 ASPCA 목록과 NC State의 중간 독성을 합쳐 셌습니다. 낱말로만 나눠 셌고, 까닭은 알 수 없어요.</p></details>
{src_line(cat_links(plants), week_list(list(site["weeks"])))}{quotes}{"" if first else gift}</div></section>'''


def nest(site, next_week, ics):
    """받아 준 화분이 쌓이는 방과 다음 회 예상."""
    every, count = everyone(site), len(site["parties"])
    kept = [x for x in every if x[3]["place"] == IN]
    plants = [q for q in site["questions"] if q["kind"] == "plant"]
    names = Counter(x[3]["name"] for x in kept)
    top = names.most_common(1)[0] if names else None
    weeks = list(site["parties"])
    shelves = ""
    for n in range(count, max(0, count - SHELVES), -1):
        mine = [v for r, _, _, v in kept if r == n]
        shelves += f'<li><p><b>{n}회</b> {day(weeks[n - 1])}<span>{len(mine)}개</span></p><div>{"".join(f"""<span title="{h(v["model"])}, {h(v["name"])}" style="--pot:{v["color"]}">{pot(v)}</span>""" for v in mine) or "<em>하나도 못 받았어요</em>"}</div></li>'
    older = sum(1 for x in kept if x[0] <= count - SHELVES)
    line = f'손님이 {len(every)}번 다녀갔고, 비독성으로 올라 있는 화분 {len(kept)}개만 남겼어요.' + (f' 그중 <b>{top[1]}개가 {h(top[0])}</b>예요.' if top and top[1] > len(kept) / 2 else "")
    latest = {v["key"]: v for v in visits(site, weeks[-1], GUESS_Q)}
    last = {}
    for _, _, slug, v in every:
        if slug == GUESS_Q:
            last.setdefault(v["key"], []).append(v)
    faces = "".join(f'<li><button type="button" data-guess="{h(k)}" aria-pressed="false">{art.use(figure(v), "head")}<b>{h(v["short"])}</b><small>{len(last[k])}번 중 {sum(x["place"] == OUT for x in last[k])}번</small></button></li>' for k, v in latest.items())
    text = next((q["text"] for q in plants if q["slug"] == GUESS_Q), "")
    outs, brought = sum(v["place"] == OUT for *_, v in every), sum(v["place"] != EMPTY for *_, v in every)
    guess = f'''<div class="guess" id="guess"><h3>{count + 1}회엔 누구 화분을 돌려보낼까요?</h3><p>‘{h(text)}’에 독성 식물부터 말할 손님을 찍어 두세요. <b class="nb" data-next>{day(next_week)}</b> 측정이 나오면 맞았는지 알려 드려요.</p>
<ul class="faces">{faces}</ul><p class="fine"><b>이 질문에서만</b> 돌려보낸 횟수예요. 식물 질문 {len(plants)}개를 합치면 화분 {brought}개 중 {outs}개를 돌려보냈어요.</p>
<p id="guessed" role="status" hidden></p>{ics}{src_line(ext(q_url(GUESS_Q), "GenRank.com 질문 보기"), week_list(weeks[-4:]))}</div>''' if latest else ics
    return f'''<section class="nest" id="nest"><div class="in"><h2><span data-petname>우리 집</span>에 남은 선물</h2><p class="lead-in">{line}</p>
<div class="nest-room">{art.use("catlie", "lie")}<ol class="shelves">{shelves}</ol></div><p class="fine">화분은 들고 온 손님의 외투 색으로 칠해 두었어요.{f" 이전 회차에 받은 {older}개는 치워 두었어요." if older else ""} 비독성이어도 먹으면 배탈이 날 수 있어요.</p>{src_line(cat_links(plants), week_list(weeks[-SHELVES:]))}
{guess}</div></section>'''
