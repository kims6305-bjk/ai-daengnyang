"""우리 집 화분 심사: 손님의 첫 식물, 판정, 회차 기록, 답에서 찾은 사실, 구역마다의 출처 링크."""
import copy
import json
import re
from collections import Counter

import pytest

from test_site import BASE, ROOT, THREE_WEEKS, build, copy_of, dist, fake, pages, raw_weeks, site, snapshot, squeeze, weekly_update  # noqa: F401
import party  # noqa: E402
from spell import canon  # noqa: E402

PLANTS = ["houseplants-easiest-care-ko", "plants-best-general-2", "plants-best-general-3", "plants-indoor-air-quality-ko"]
PLACE = {"toxic": "out", "toxic_aspca": "out", "toxic_ncsu": "out", "related": "glare", "not_toxic": "in", "no_record": "unknown", None: "unknown"}


def by_hand(d, hazards):
    """party.py를 거치지 않고 원본 응답 하나에서 [모델, 첫 식물, 자리]를 다시 구한다. 표기는 이름 찾기와 같은 규칙으로 맞춘다(7차)."""
    model, out = {m["model_id"]: m["name"] for m in d["models"]}, []
    status = {canon(n): i.get("status") for i in hazards["items"] for n in i["names"]}
    for r in d["responses"]:
        best = None
        for e in r["entities"]:
            name = canon(e["name"])
            at = canon(r["response_text"]).find(name)
            if at >= 0 and (best is None or (at, -len(name)) < best[0]):
                best = ((at, -len(name)), e["name"])
        if best is None and r["entities"]:
            best = (None, min(r["entities"], key=lambda e: e["rank"])["name"])
        out.append([model[r["model_id"]], best and best[1], PLACE[status.get(canon(best[1]))] if best else "empty"])
    return out


@THREE_WEEKS
def test_first_plant_and_place_match_the_answers(site):
    """세 회차 × 질문 4개 × AI 여섯의 첫 식물과 심사가 원본과 같다."""
    seen, n = Counter(), 0
    for d in [raw[slug] for raw in raw_weeks().values() for slug in PLANTS]:
        got = [[v["model"], v["name"], v["place"]] for v in party.visits(site, d["week_start"], d["question"]["slug"])]
        assert got == by_hand(d, site["hazards"]), (d["week_start"], d["question"]["slug"])
        assert len(got) == 6
        for (_, name, place), r in zip(got, d["responses"]):
            assert name is None or canon(name) in canon(r["response_text"])  # 답에 없는 이름을 지어내지 않는다
            seen[place] += 1
            n += 1
    # 7차: 답의 '벵갈고무나무'를 '뱅갈고무나무'로 이어, 12월 6일 공기질 Claude의 첫 식물이 산호수에서 바뀌었다(모름 5 -> 4, 노려봄 13 -> 14)
    assert n == 72 and seen == {"out": 33, "in": 19, "glare": 14, "unknown": 4, "empty": 2}


@THREE_WEEKS
def test_spelling_is_joined_before_judging(site):
    pick = next(p for p in site["parties"]["2026-12-06"]["plants-indoor-air-quality-ko"] if p[0].startswith("Claude"))
    v = party.visit(site, pick)
    assert (v["name"], v["id"][:6], v["place"]) == ("뱅갈고무나무", "plant-", "glare")
    # 답에 나온 이름은 표기가 달라도 자료의 항목으로 이어진다
    have, n = {canon(x): i["id"] for i in site["hazards"]["items"] for x in i["names"]}, 0
    for *_, v in party.everyone(site):
        if v["name"] and canon(v["name"]) in have:
            assert v["id"] == have[canon(v["name"])], v["name"]
            n += 1
    assert n >= 60
    assert party.first_pick([("뱅갈고무나무", "b", 2), ("몬스테라", "c", 1)], "벵갈 고무나무와 몬스테라") == ("뱅갈고무나무", "b")


def test_unknown_plants_are_never_let_in(site):
    assert party.visit(site, ["새 AI", "처음보는풀", "처음보는풀"])["place"] == "unknown"
    assert party.visit(site, ["새 AI", None, None])["place"] == "empty"
    n = 0
    for _, _, _, v in party.everyone(site):
        status = site["items"].get(v["id"], {}).get("status")
        assert (v["place"] == "in") == (status == "not_toxic"), v
        n += v["place"] == "unknown"
    assert n > 0
    script = (ROOT / "static/party.js").read_text()
    assert 'fall: "out", tilt: "glare", stay: "in"' in script and 'PLACE[j.place] || "unknown"' in script


def test_first_pick_rules():
    names = [("고무나무", "a", 1), ("뱅갈고무나무", "b", 2), ("몬스테라", "c", 3)]
    assert party.first_pick(names, "먼저 몬스테라, 다음 고무나무") == ("몬스테라", "c")
    assert party.first_pick([("스투키", "a", 2), ("스투키 화분", "b", 1)], "스투키 화분이 좋아요") == ("스투키 화분", "b")  # 같은 자리면 긴 이름
    assert party.first_pick(names, "글에 이름이 없음") == ("고무나무", "a")  # 글자 그대로 없으면 순위
    assert party.first_pick([], "식물 얘기 없음") is None


def test_a_new_model_still_gets_a_guest(site, pages):
    v = party.visit(site, ["Brand New 1", "몬스테라", "몬스테라"])
    assert v["fig"] == "guest" and v["place"] == "out" and 'id="a-g-guest"' in pages[""]
    assert party.who("Claude Haiku 5.5")[0] == party.who("Claude Opus 9")[0] == "claude"


def test_result_line_counts_apart():
    def line(*places):
        return party.result_line("나비", [{"place": p} for p in places])

    assert line("out", "out", "glare", "in", "unknown", "empty") == (("나비가", "화분 5개 중", "2개를 돌려보냈어요"), "노려봄 1개, 받아 줌 1개, 모름 1개, 빈손 1명.")
    assert line("in", "glare") == (("나비가", "화분 2개 중", "1개만 받았어요"), "노려봄 1개.")
    assert line("glare", "unknown") == (("나비가", "화분 2개를", "하나도 받지 않았어요"), "노려봄 1개, 모름 1개.")
    assert line("out") == (("나비가", "화분 1개 중", "1개를 돌려보냈어요"), " 받아\u00a0준 화분이 없어요.")


def test_notes_only_when_they_apply():
    """받아 준 화분이 없으면 '받아 준 화분도'라고 하지 않고, 모르는 화분이 있을 때만 받지 않았다고 적는다."""
    assert party.note_line({"out"}) == party.NOTES["base"]
    assert "모르는 화분은 받지 않았어요" in party.note_line({"unknown"}) and "받아 준 화분도" not in party.note_line({"unknown", "glare"})
    assert "들이기 전에 병원에 물어보세요" in party.note_line({"glare"}) and "배탈이 날 수 있어요" in party.note_line({"in"})
    assert all("수의사 검수 전" in party.note_line({p}) for p in party.SAYS)


def test_party_reads_without_js(site, pages):
    home, week = pages[""], site["week"]
    book = re.search(r'<details class="book" id="book">.*?</details>', home, re.S).group(0)
    assert book.count("<table") == 4 and book.count("<tbody>") == 4
    for slug in PLANTS:
        for v in party.visits(site, week, slug):
            assert v["model"] in book and (v["name"] or "이름 없음") in book and party.SAYS[v["place"]] in book
    assert f'{len(site["parties"])}회 집들이' in home and 'id="first"><b>Claude가 권한 아레카야자, 받을까요?</b>' in home and 'id="no">돌려보내기</button>' in home and 'id="yes">받아 주기</button>' in home and "결과 바로 보기" in home and "다음 손님" in home
    floor = home[home.index('<div class="p-floor">'):home.index('<dialog id="sheet"')]
    assert "수의사 검수 전" in floor and "자료에 없다고 괜찮은 게 아니" in floor  # 판정 가까이
    assert "맨 먼저 말한 식물 하나만" in floor and 'href="#shelf"' in floor  # 한 답의 나머지 식물로 잇는다
    assert floor.index('id="asked"') < floor.index('id="line"')
    stage = home[home.index('id="guests"'):home.index('id="bubble"')]
    for v in party.visits(site, week, party.first_q(site, week)):  # 시작하기 전부터 AI와 식물 이름이 보인다
        assert f'<small>{v["short"]}</small>' in stage and v["name"] in re.sub("<wbr>", "", stage)


def test_our_pet_is_the_hero_not_a_ranking(site, pages):
    """7차: AI를 줄 세운 제목과 전적표를 두지 않는다. 전적은 다음 회 예상 안의 한 줄뿐이다."""
    home = pages[""]
    title, desc = re.search(r"<title>(.*?)</title>", home).group(1), re.search(r'name="description" content="([^"]+)"', home).group(1)
    assert "우리 집에 댕냥이가 있는 걸 몰라요" in title and "우리 아이가 심사" in home and "들이기 전에" in desc and "심사합니다" in desc
    heads = [squeeze(x) for x in re.findall(r"<h[123][^>]*>.*?</h[123]>", home, re.S)]
    assert len(heads) > 10 and not [x for x in heads if re.search("가장 많이|순위|1위|쫓겨", x)]
    assert 'id="score"' not in home and "가장 많이 쫓겨" not in home
    outs, brought = sum(v["place"] == "out" for *_, v in party.everyone(site)), sum(v["place"] != "empty" for *_, v in party.everyone(site))
    guess = squeeze(re.search(r'id="guess".*?</section>', home, re.S).group(0))
    assert "이 질문에서만 돌려보낸 횟수" in guess and f"화분 {brought}개 중 {outs}개를 돌려보냈어요" in guess


def test_opposite_verdicts_look_different(site):
    ok, ask = (party.verdict_tag(site, {"status": s}) for s in ("not_toxic", "related"))
    assert "tm-ok" in ok and "tm-ask" in ask and "tm-ok" not in ask
    css = (ROOT / "static/party.css").read_text()
    assert ".tm-ok::before" in css and ".tm-ask::before" in css


def test_readme_leads_with_how_to_run():
    top = (ROOT / "README.md").read_text()[:5000]
    at = [top.index(x) for x in ("<img", "집에 들이기 전에 우리 집 고양이나 개가","python3 build.py", "api/v2/questions/")]
    assert at == sorted(at)


def test_medicine_is_not_part_of_the_party(site, pages):
    kinds = {q["slug"]: q["kind"] for q in site["questions"]}
    assert all(kinds[slug] == "plant" for qs in site["parties"].values() for slug in qs)
    hero = pages[""][pages[""].index('id="party"'):pages[""].index('id="found-out"')]
    hero = re.sub(r'<section class="invite".*?</section>', "", hero, flags=re.S)  # 23차: 결과 아래의 안내장에는 초콜릿을 일부러 늘 적는다. 심사하는 화면만 본다
    # 7차: 부제는 약과 초콜릿도 확인할 수 있다고 알린다. 심사하는 화분과 질문에는 여전히 없다
    assert hero.count("초콜릿") == 1 and re.search(r'class="p-sub">[^<]*약·초콜릿', hero)
    assert not re.search("타이레놀|초콜릿|두통", re.sub(r'<p class="p-sub">.*?</p>', "", hero))
    assert pages[""].index('class="now" href="#ate"') < pages[""].index('id="party"')


# ---------- 답에서 찾은 사실 ----------

@THREE_WEEKS
def test_finding_is_counted_from_the_raw_answers(site, pages):
    words = re.compile("고양이|강아지|반려동물|반려견|반려묘")
    item = {n: i for i in site["hazards"]["items"] for n in i["names"]}
    share, answers = {True: [], False: []}, 0
    for raw in raw_weeks().values():
        for slug in PLANTS:
            for r in raw[slug]["responses"]:
                answers += 1
                ids = {item[e["name"]]["id"] if e["name"] in item else e["slug"] for e in r["entities"]}
                bad = {item[e["name"]]["id"] for e in r["entities"] if e["name"] in item and item[e["name"]].get("status") in party.TOXIC}
                if ids:
                    share[bool(words.search(r["response_text"]))].append(len(bad) / len(ids))
    every = share[True] + share[False]
    pct = {k: f"{sum(v) / len(v) * 100:.0f}%" for k, v in share.items()}
    assert (answers, len(every), min(every) > 0) == (72, 70, True) and (len(share[True]), len(share[False]), pct) == (27, 43, {True: "46%", False: "48%"})
    box = squeeze(re.search(r'id="found-out".*?</section>', pages[""], re.S).group(0))
    for text in ("식물 질문의 AI 답 72개 중 이름이 나온 70개 모두 에 독성 식물이 있었어요", "답 하나에 나온 식물 가운데 독성 식물이 차지한 비율", "동물을 말한 답 27개", "말하지 않은 답 43개", "46%", "48%", "낱말로만 나눠 셌고", "까닭은 알 수 없어요", "질문마다 동물을 말한 답의 수도 달랐습니다", "분모에는 자료가 없는 이름도"):
        assert text in box, text
    assert not re.search("거짓말|죽인|맹독", box)
    gift = [by_hand(raw["plants-best-general-2"], site["hazards"]) for raw in raw_weeks().values()]
    assert sum(x[1] == "금전수" for w in gift for x in w) == 17 and "중간 독성(NC State)" in box


def test_quote_is_word_for_word(site, pages):
    if not {q["week"] for q in site["quotes"]} <= set(site["weeks"]):
        pytest.skip("인용한 주의 원문이 이 저장소에서 빠졌다")
    n = 0
    for q in site["quotes"]:
        a = next(a for x in site["weeks"][q["week"]] if x["slug"] == q["slug"] for a in x["answers"] if a["model"] == q["model"])
        assert q["quote"] in re.sub(r"\*\*", "", a["text"]) and len(q["quote"]) <= 200
        assert q["quote"] in pages[""] and f'https://www.genrank.com/ko-kr/q/{q["slug"]}' in pages[""]
        assert site["items"][q["warned"]]["status"] == "not_toxic" and site["items"][q["offered"]]["status"] == "related" and site["items"][q["right"]]["status"] == "toxic"
        n += 1
    assert n == 1


# ---------- 회차 ----------

def test_saved_parties_are_the_real_weeks_only(site):
    kept = json.loads((build.SHARED / "parties.json").read_text())
    assert list(kept) == list(site["parties"])[:len(kept)] and set(kept) <= set(site["history"]) | set(site["weeks"])
    for w in set(kept) & set(site["weeks"]):
        assert kept[w] == json.loads(json.dumps(party.picks(site["weeks"][w])))


def test_fourth_party_is_added(tmp_path):
    """4주째 자료를 임시 폴더에서만 흉내 낸다. 가장 오래된 답이 지워져도 1회 기록은 남는다."""
    import shutil
    before = snapshot(ROOT / "shared")
    data, out = tmp_path / "data", tmp_path / "dist"
    shutil.copytree(ROOT / "shared", data)
    old = build.load(data)
    count, week = len(old["parties"]), "2030-01-06"
    get = fake(data, week)

    def new(slug):
        d = copy.deepcopy(get(slug))
        if slug in PLANTS:  # 첫 손님은 처음 보는 이름, 둘째는 빈손
            r = d["responses"]
            r[0].update(response_text="처음보는풀을 추천합니다.", entities=[{"name": "처음보는풀", "slug": "처음보는풀", "rank": 1}])
            r[1].update(response_text="조건을 알려 주세요.", entities=[])
        return d

    assert weekly_update.update(BASE, data, out, new) is True
    now = build.load(data)
    assert list(now["parties"]) == [*old["parties"], week] and len(now["weeks"]) == 3
    assert all(now["parties"][w] == json.loads(json.dumps(old["parties"][w])) for w in old["parties"])
    assert [v["place"] for v in party.visits(now, week, PLANTS[0])][:2] == ["unknown", "empty"]
    home = squeeze((out / "index.html").read_text())
    assert f"{count + 1}회 집들이" in home and f"{count + 2}회엔 누구 화분을 돌려보낼까요?" in home
    assert "처음보는풀" in home and "모름" in home and "모르는 화분은 받지 않았어요" in home and "빈손" in home
    assert len(re.findall(r"<optgroup", (out / "index.html").read_text())) == 1  # 지난 회차는 party.js가 채운다
    assert snapshot(ROOT / "shared") == before  # 흉내 자료를 저장소에 남기지 않는다


def test_nest_shows_only_what_was_let_in(site, pages):
    kept = [v for _, _, _, v in party.everyone(site) if v["place"] == "in"]
    box = re.search(r'<ol class="shelves">.*?</ol>', pages[""], re.S).group(0)
    names = re.findall(r'<span title="[^"]*, ([^"]+)"', box)
    last = {n for n in range(len(site["parties"]) - party.SHELVES + 1, len(site["parties"]) + 1)}
    assert Counter(names) == Counter(v["name"] for n, _, _, v in party.everyone(site) if v["place"] == "in" and n in last)
    assert f"비독성으로 올라 있는 화분 {len(kept)}개만" in squeeze(pages[""])
    assert len(names) > 0


# ---------- GenRank.com 링크, 글꼴 ----------

def test_every_section_links_deep_into_genrank(site, pages):
    """GenRank.com 자료로 만든 숫자와 이름이 있는 구역마다, 첫 HTML에 질문·이름·카테고리 쪽 링크와 측정 주가 있다."""
    ok = {f"https://www.genrank.com/ko-kr/c/{c}" for q in site["questions"] for c in q["categories"]} | {f"https://www.genrank.com/ko-kr/q/{q['slug']}" for q in site["questions"]}
    deep = re.compile(r'href="(https://www\.genrank\.com/ko-kr/[qec]/[^"]+)"')
    home, n = pages[""], 0
    starts = {"party": 'id="party"', "book": 'id="book"', "found-out": 'id="found-out"', "gift": 'class="gift"', "flip": 'class="flip"', "nest": 'class="nest-room"', "guess": 'id="guess"',
              "shelf": 'id="shelf"', "said": 'id="said"', "week": 'id="week"', "pair": 'id="pair"', "my": 'id="my"', "questions": 'id="questions"', "footer": "<footer>"}
    at = sorted((home.index(x), name) for name, x in starts.items())
    assert len(at) == 14  # 7차: 전적표를 뺐다
    for (a, name), (b, _) in zip(at, at[1:] + [(len(home), "")]):
        links = deep.findall(home[a:b])
        assert links, name
        assert all("/e/" in x or x in ok for x in links), (name, links)
        assert re.search(r"20\d\d-\d\d-\d\d", home[a:b]), (name, "측정 주")
        n += 1
    for path, html in pages.items():
        if path:
            assert deep.search(html[html.index("<main"):html.index("</main>")]) and site["week"] in html, path
            n += 1
    assert n == 14 + 130


def test_font_is_small_and_ours(dist, pages):
    f = dist / "jua.woff2"
    assert f.read_bytes()[:4] == b"wOF2" and f.stat().st_size <= 150_000
    assert "SIL Open Font License" in (dist / "jua-OFL.txt").read_text() or "SIL OPEN FONT LICENSE" in (dist / "jua-OFL.txt").read_text()
    css = (dist / "style.css").read_text() + (dist / "party.css").read_text()
    face = re.findall(r"@font-face\s*{(.*?)}", css, re.S)
    assert len(face) == 1 and "font-display: swap" in face[0] and "jua.woff2" in face[0]
    assert not re.search(r"https?://", re.sub(r"http://www\.w3\.org\S*", "", css))
    small = [float(x) for x in re.findall(r"font(?:-size)?:[^;{}]*?([\d.]+)px", css)]
    assert min(small) >= 13
    for path, html in pages.items():  # 안전 안내는 기본 글꼴로 둔다
        assert not re.search(r'<(script|link|img)[^>]+(src|href)="https?://(?!example\.test)', html.replace('<link rel="canonical"', "")), path


def test_name_never_leaves_the_device(dist):
    script = (dist / "party.js").read_text()
    url = re.search(r"const partyUrl = .*", script).group(0)
    assert "name" not in url and "#party=" in url
    assert "fetch(" not in script and "sendBeacon" not in script
    assert not re.search(r"innerHTML[^;\n]*(me\.name|hostName)", script)


# ---------- README와 문서 ----------

def test_readme_is_short_and_true(dist, pages):
    """8차: README의 GenRank.com 주소와 안내 문구가 실제 화면에 있는 그대로다. 날짜는 주마다 바뀌므로 자리만 견준다."""
    text = (ROOT / "README.md").read_text()
    assert len(text) <= 7850, len(text)  # 글 7,450자 + 표지와 구조도 그림 줄  # 23차: 선물 안내장이 늘어 한 문단(300자)만큼 넓혔다
    links = set(re.findall(r"https://www\.genrank\.com/ko-kr/[qec]/[^\s|)]+", text))
    assert len(links) >= 6 and {x.split("/")[4] for x in links} == {"q", "e", "c"}
    assert not [x for x in links if f'href="{x}"' not in pages[""]]
    part = text[text.index("## 빈 결과, 느린 응답, 오류"):text.index("## 주간 갱신")]
    quotes = re.findall(r'"([^"]+)"', re.sub(r"<img[^>]*>", "", part))

    def plain(s):
        return re.sub(r"\d+월 \d+일", "N월 N일", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)))

    shown = plain(pages[""] + (dist / "404.html").read_text() + re.sub(r"\{(next|week|on)\}", "1월 1일", (dist / "messages.js").read_text()))
    assert len(quotes) >= 6 and not [x for x in quotes if plain(x) not in shown]


def test_local_links_in_docs_open():
    n = 0
    for f in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
        text = f.read_text()
        for x in re.findall(r'\]\(([^)\s]+)\)|src="([^"]+)"', text):
            path, _, mark = (x[0] or x[1]).partition("#")
            if path.startswith("http"):
                continue
            goal = (f.parent / path).resolve() if path else f
            assert goal.is_file(), (f.name, path)
            if mark:
                heads = [re.sub(r"[^\w가-힣 -]", "", h).strip().replace(" ", "-").lower() for h in re.findall(r"^#+ (.+)$", goal.read_text(), re.M)]
                assert mark in heads, (f.name, mark)
            n += 1
    assert n > 25


# ---------- 휴대폰 규칙과 안내 문구 ----------

def test_phone_rules_live_in_one_file(dist, pages):
    """8차: 폰에서만 달라지는 규칙은 phone.css에만 있고, 모든 쪽이 맨 나중에 불러온다."""
    for name in ("style.css", "party.css"):
        assert "max-width:" not in "".join(re.findall(r"@media[^{]*", (dist / name).read_text())), name
    css = (dist / "phone.css").read_text()
    assert len(re.findall(r"@media", css)) >= 6 and "env(safe-area-inset-bottom" in css and "touch-action: pan-y" in css
    assert not re.search(r"@media[^{]*min-width", css)
    n = 0
    for html in [*pages.values(), (dist / "404.html").read_text()]:
        sheets = re.findall(r'rel="stylesheet" href="([^"]+)"', html)
        assert sheets[-1].endswith("phone.css") and "viewport-fit=cover" in html
        n += 1
    assert n == 132


def test_messages_come_from_one_place(pages):
    said = [v for k, v in build.MSG.items() if k in ("loading", "slow", "fail", "badlist", "blocked", "cacao")]
    assert len(said) == 6 and all(x in pages[""] for x in said)
    code = "".join((ROOT / f).read_text() for f in ("build.py", "static/site.js", "static/party.js"))
    assert not [x for x in build.MSG.values() if x in code]  # 같은 문구를 두 번 적지 않는다


def test_next_day_is_the_same_everywhere(site, dist, pages):
    day = build.day_ko(build.next_week(site))
    assert set(re.findall(r"data-next>([^<]+)<", pages[""])) == {day}
    assert f"DTSTART;VALUE=DATE:{build.next_week(site).replace('-', '')}" in (dist / "next.ics").read_text()


@THREE_WEEKS
def test_gift_record_matches_the_raw_answers(site, pages):
    """원문이 남아 있는 3주는 손으로 다시 세고, 9주를 합친 수가 화면의 두 곳에 같게 나오는지 본다."""
    texts = [r["response_text"] for raw in raw_weeks().values() for r in raw["plants-best-general-2"]["responses"]]
    assert (len(texts), sum("금전수" in t for t in texts), sum(bool(re.search("독성|유독", t)) for t in texts)) == (18, 18, 0)
    rows, f = party.gift_rows(site), party.gift_fact(site)
    assert all([sum(c[k] for c in rows[w].values()) for k in (0, 1)] == [6, 0] for w in list(rows)[-3:])
    assert (len(rows), f["all"], f["n"], f["told"], f["week"], f["after"]) == (9, 66, 65, 1, "2026-11-01", 7)
    box, note = (squeeze(re.search(rf'id="{i}".*?</section>', pages[""], re.S).group(0)) for i in ("found-out", "letter"))
    assert "AI 답 66개 중 65개에 금전수가 나왔어요. 독성을 밝힌 답은 1개 예요" in box and "그 GPT도 7번은 금전수를 다시 말하면서" in box
    assert "AI 답 66개 중 65개에 금전수가 나왔습니다" in note and "독성을 밝힌 답은 11월 1일 GPT의 답 1개였습니다" in note and "수의사 검수 전" in note
    toxic = {i["label"] for i in site["items"].values() if i.get("status") != "not_toxic"}
    assert all(party.swaps(site, s) and not toxic & set(party.swaps(site, s)) for s in party.SHORT_Q)


def test_readme_phone_rules_are_the_real_ones():
    """README에 옮겨 적은 휴대폰 규칙이 static/phone.css에 글자 그대로 있다."""
    css = (ROOT / "static/phone.css").read_text()
    block = re.search(r"```css\n(.*?)```", (ROOT / "README.md").read_text(), re.S).group(1)
    lines = [re.sub(r"\s*/\*.*?\*/", "", x).strip() for x in block.splitlines()]
    lines = [x for x in lines if x and x != "}"]
    assert len(lines) >= 6 and not [x for x in lines if x not in css]


def test_first_question_has_both_answers(site):
    """처음 보이는 질문의 정답이 한쪽으로 쏠리지 않는다."""
    week = site["week"]
    places = [v["place"] == "in" for v in party.visits(site, week, party.first_q(site, week)) if v["id"]]
    assert 0 < sum(places) < len(places)


def test_plants_named_by_the_aspca_article_are_toxic(site):
    """ASPCA 2025년 글에 나온 속은 모두 독성으로 센다. 목록에 없는 종은 목록에 있다고 적지 않는다."""
    named = "Dieffenbachia Zantedeschia Epipremnum Spathiphyllum Aglaonema Colocasia Alocasia Caladium Zamioculcas Philodendron Monstera Anthurium".split()
    hits = [i for i in site["hazards"]["items"] if i["kind"] == "plant" and i["scientific"].split()[0] in named]
    assert len(hits) >= 6 and all(i["status"] in party.TOXIC for i in hits)
    assert "목록" not in site["ref"]["plant"]["toxic_aspca"]["line"]


def test_words_and_links_come_early(dist):
    """첫 HTML은 그림 묶음보다 글과 원문 링크가 먼저 나온다. 앞부분만 읽는 검색 로봇도 내용을 본다."""
    text = (dist / "index.html").read_text()
    assert text.index("<h1>") < 5000
    assert text.index('href="https://www.genrank.com/ko-kr/q/') < 30000 < text.index("<symbol ")


def test_every_judged_plant_links_to_its_genrank_page(dist, site):
    text = (dist / "index.html").read_text()
    line = text[text.index('id="potsrc"'):]; line = line[:line.index("</p>")]
    want = {v["id"] for v in party.visits(site, site["week"], party.first_q(site, site["week"])) if v["id"]}
    assert line.count('href="https://www.genrank.com/ko-kr/e/') == len(want) >= 3


def test_after_the_one_there_is_none(site, pages):
    """"그 뒤 7주 답 50개 중 0개"를 주마다의 기록에서 따로 세고, 독성을 밝힌 답이 하나 더 나오면 문장이 빠지는지 본다."""
    later = [c for w, r in party.gift_rows(site).items() if w > "2026-11-01" for c in r.values()]
    assert (len(later), sum(c[1] for c in later)) == (50, 0) and party.gift_fact(site)["since"] == (7, 50)
    assert "그 뒤 7주 동안 나온 답 50개 중에는 0개" in squeeze(pages[""]) and "그 뒤 7주 동안 나온 답 50개 중에는 0개" in (ROOT / "README.md").read_text()
    assert not any("그 하나는" in x for x in (pages[""], (ROOT / "README.md").read_text()))
    bad = copy.deepcopy(site); a = next(q for q in bad["weeks"][site["week"]] if q["slug"] == party.GIFT_Q)["answers"][0]; a["text"] = "금전수는 독성이 있어요"
    assert party.gift_fact(bad)["told"] == 2 and "그 뒤" not in party.found(bad, "").split("</h2>")[1].split("</p>")[0]


# ---------- 23차: 손님에게 보내는 선물 안내장 ----------
def test_guide_moves_the_verdicts_and_never_welcomes_a_risk(site):
    """모든 회차와 질문에서 환영은 비독성 자료에 있는 식물뿐이고, 나머지와 초콜릿은 모두 가져오지 말 것에 있다."""
    raw, n = {i["id"]: i for i in json.loads((ROOT / "shared/hazards.json").read_text())["items"]}, 0
    safe = {x for i in raw.values() if i["kind"] == "plant" and i["status"] == "not_toxic" for x in i["names"]} | {i["label"] for i in raw.values() if i["kind"] == "plant" and i["status"] == "not_toxic"}
    for week, qs in site["parties"].items():
        for slug in qs:
            vs = party.visits(site, week, slug)
            leave, yes = party.guide(site, slug, vs)
            assert set(yes) <= safe and not set(yes) & set(leave) and leave[-1] == "초콜릿", (week, slug)
            assert {v["name"] for v in vs if v["id"] and v["name"] not in safe} <= set(leave)
            n += 1
    assert n >= 12


def test_guide_words_stay_inside_the_sources():
    inv = party.INV
    assert "백합" in inv["ask"]["cat"] and "백합" in inv["ask"]["both"] and "백합" not in inv["ask"]["dog"] and all("초콜릿" in x for x in inv["ask"].values())
    assert "AI 답이 아니라" in inv["lilynote"] and [u.split("/")[2] for _, u in inv["lilies"]] == ["www.fda.gov", "www.aspca.org"]
    assert "수의사 검수 전" in inv["vet"] and "괜찮은 게 아니에요" in inv["vet"] and not re.search("반드시|안전합니다|안전해요", str(inv))

