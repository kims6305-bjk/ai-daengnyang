import copy
import json
import re
import shutil
import subprocess
import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import weekly_update  # noqa: E402
from judge import LOW_MEAN, MEAN, against, gram_edge, hits, josa, judge, mgkg, polite, ratio, weight_edge  # noqa: E402

BASE = "https://example.test/sub"  # 하위 경로 배포를 흉내 낸다
TYLENOL, SARIDON, IBUPROFEN = "drug-202106092", "drug-200610627", "drug-197700120"
N = len(json.loads((build.SHARED / "hazards.json").read_text())["items"])


@pytest.fixture(scope="session")
def site():
    return build.load()


@pytest.fixture(scope="session")
def dist(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "dist"
    build.build(BASE, dist=out)
    return out


@pytest.fixture(scope="session")
def pages(dist):
    # 항목 87 -> 107: 4차에서 계산하는 약 2개, 제품마다 다른 이름 4개, 붙이거나 뿌리는 약 7개, 항생제 연고 5개, 로프민, 마카다미아초콜릿을 더했다
    found = {str(p.parent.relative_to(dist)).replace(".", "", 1) if p.parent == dist else str(p.parent.relative_to(dist)) + "/": p.read_text()
             for p in dist.rglob("index.html")}
    assert N == 107 and len(found) == 1 + 20 + N + 3
    return found


def visible(html):
    return unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|svg|style)\b.*?</\1>", " ", html, flags=re.S)))


# ---------- 판정 ----------

def test_tylenol_4kg_cat(site):
    j = judge(site["items"]["drug-202106092"], "cat", 4, site["ref"])
    assert j["place"] == "fall" and "125mg/kg" in j["line"] and "3.1배" in j["line"]


@pytest.mark.parametrize("kg,level", [(12.5, "touch"), (12.6, "lower")])
def test_threshold_edge(site, kg, level):  # 500mg / 40mg/kg = 12.5kg
    j = judge(site["items"][TYLENOL], "cat", kg, site["ref"])
    assert (j["place"], j["level"]) == ("fall", level)  # 기준보다 낮아도 10mg/kg 보고가 있어 걸리는 쪽이다


def test_animals_differ(site):
    item = site["items"]["drug-197700120"]  # 이부프로펜 200mg: 고양이 5(ASPCApro, 4차에 개의 절반 50에서 바꿈), 개 100mg/kg
    cat = judge(item, "cat", 4, site["ref"])
    assert cat["level"] == "over" and "약 10배" in cat["line"] and "신장 문제가 걱정되는 양(20mg/kg)의 약 2.5배" in cat["line"]
    assert judge(item, "dog", 4, site["ref"])["level"] == "repeat"  # 50mg/kg: 한 번 기준 아래, 되풀이하면 8mg/kg에서도 보고
    assert judge(item, "dog", 30, site["ref"])["level"] == "below"


def test_null_threshold_is_not_borrowed(site):
    naproxen, dexi = site["items"]["drug-197500016"], site["items"]["drug-202001495"]  # 나프록센은 4차에 고양이 수치를 찾아, 수치가 없는 덱시부프로펜으로 시험한다
    cat = judge(dexi, "cat", 1, site["ref"])
    assert (cat["place"], cat["level"]) == ("fall", "class") and "고양이 기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요." in cat["line"]
    assert not re.search("배|%", cat["line"] + cat["tag"] + cat["lead"])
    assert judge(naproxen, "dog", 5, site["ref"])["place"] == "fall"
    choco = judge(site["items"]["choco-81"], "cat", 1, site["ref"])
    assert choco["place"] == "away" and "확인하지 못했습니다" in choco["line"]


def test_plant_states_stay_apart(site):
    got = {s: judge({"kind": "plant", "status": s}, "cat", 4, site["ref"]) for s in site["hazards"]["status_meaning"]}
    assert got["toxic"]["place"] == "fall" and got["related"]["place"] == "tilt"
    assert got["not_toxic"]["place"] == "stay" and got["no_record"]["place"] == "unknown"
    assert judge(None, "cat", 4, site["ref"])["tag"] == "아직 대조하지 못함"


def test_js_gives_same_answers(site):
    if not shutil.which("node"):
        pytest.skip("node 없음")
    cases = [[i, a, kg, n] for i in site["items"] for a in ("cat", "dog") for kg in (0.5, 3, 4, 5, 7.3, 12.5, 30) for n in (None, 0.5, 3, 25)]
    code = ("const{judge}=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
            "const{items,ref,cases}=JSON.parse(s);console.log(JSON.stringify(cases.map(([i,a,k,n])=>judge(items[i],a,k,ref,n===null?undefined:n))))})")
    out = subprocess.run(["node", "-e", code, str(ROOT / "static/judge.js")], capture_output=True, text=True, check=True,
                         input=json.dumps({"items": site["items"], "ref": site["ref"], "cases": cases}))
    js = json.loads(out.stdout)
    assert len(js) == len(cases) > 5000
    for (i, a, kg, n), got in zip(cases, js):
        assert got == judge(site["items"][i], a, kg, site["ref"], n), (i, a, kg, n)


# ---------- 자료 ----------

def test_data_is_the_original(site, dist):
    """화면이 읽는 자료는 shared 원본 하나뿐이고, 원문이 그대로 실린다."""
    files = sorted((ROOT / "shared/genrank").glob("*.json"))
    assert len(files) == 20 and build.SHARED == ROOT / "shared" and 'ROOT / "data"' not in (ROOT / "build.py").read_text() + (ROOT / "weekly_update.py").read_text()
    for f, q in zip(files, sorted(site["questions"], key=lambda q: f"{q['slug']}.json")):
        d = json.loads(f.read_text())
        assert [r["response_text"] for r in d["responses"]] == [a["text"] for a in q["answers"]] and d["week_start"] == q["week"]
    index = {i["id"]: i for i in json.loads((dist / "data/index.json").read_text())["items"]}
    for i in site["hazards"]["items"]:
        assert index[i["id"]].get("mg") == i.get("mg") and index[i["id"]].get("status") == i.get("status")


def test_pet_mentions(site):
    n = {q["slug"]: sum(a["pet"] for a in q["answers"]) for q in site["questions"]}
    plants = [q for q in site["questions"] if q["kind"] == "plant"]
    assert len(plants) == 4 and sum(len(q["answers"]) for q in plants) == 24
    if site["week"] != "2026-12-20":
        pytest.skip("검산값은 2026-12-20 주의 것이다")
    assert sum(n[q["slug"]] for q in plants) == 6
    assert n["plants-best-general-3"] == 4 and n["houseplants-easiest-care-ko"] == 0


def test_every_hazard_name_is_used(site):
    assert sum(1 for i in site["items"].values() if i.get("kind")) == N
    if site["week"] != "2026-12-20":
        pytest.skip("다음 주에는 빠지는 이름이 있을 수 있다")
    seen = {r["id"] for q in site["questions"] for r in q["rows"]}
    assert {i["id"] for i in site["hazards"]["items"]} <= seen


def test_excerpts_are_verbatim_and_short(site):
    n = 0
    for q in site["questions"]:
        for r in q["rows"]:
            for a in r["answers"]:
                for name in r["names"]:
                    t = build.excerpt(q["answers"][a]["text"], name)
                    if t:
                        n += 1
                        assert len(t) <= 200 and name in t
    assert n > 100


# ---------- 페이지 ----------

def test_head_is_unique(pages):
    for pattern in (r"<title>(.*?)</title>", r'<meta name="description" content="(.*?)">', r'<link rel="canonical" href="(.*?)">',
                    r'<meta property="og:image" content="(.*?)">'):
        values = [re.findall(pattern, html) for html in pages.values()]
        assert all(len(v) == 1 and v[0] for v in values), pattern
        assert len({v[0] for v in values}) == len(pages), pattern


def test_internal_links(pages, dist):
    checked = 0
    for path, html in pages.items():
        ids = set(re.findall(r'\bid="([^"]+)"', html))
        for ref in re.findall(r'(?:href|src)="([^"]+)"', re.sub(r"<script type=.*?</script>", "", html, flags=re.S)):
            ref = unescape(ref)
            if ref.startswith("http") and not ref.startswith(BASE):
                continue
            url = urlparse(urljoin(f"{BASE}/{path}", ref))
            assert url.path.startswith("/sub/"), (path, ref)
            target = dist / unquote(url.path[len("/sub/"):])
            assert (target / "index.html" if target.is_dir() else target).exists(), (path, ref)
            if url.fragment and ref.startswith("#"):
                assert url.fragment in ids, (path, ref)
            checked += 1
        og = re.search(r'og:image" content="([^"]+)"', html).group(1)
        assert (dist / og[len(BASE) + 1:]).exists()
    assert checked > 1000


def test_no_verdict_of_safety(pages, dist):
    agencies = re.compile("식품의약품안전처|의약품안전나라")
    for path, html in pages.items():
        ours = re.sub(r'<q class="pet-quote">.*?</q>', "", html, flags=re.S)  # AI가 한 말을 따옴표로 옮긴 곳만 뺀다
        assert "안전" not in agencies.sub("", visible(ours)), path
    for f in ("site.js", "judge.js", "party.js"):
        assert "안전" not in (dist / f).read_text()


def test_banned_words(pages):
    for path, html in pages.items():
        text = visible(re.sub(r"<(blockquote|q)>.*?</\1>", "", html, flags=re.S))  # AI 답 인용은 원문 그대로 둔다
        for word in ("AI 기반", "한눈에", "인사이트", "스마트한", "혁신", "—", "절대"):
            assert word not in text, (path, word)


def test_core_content_without_js(pages, site):
    home = visible(pages[""])
    for text in ("출처: GenRank.com", f"측정 주 {site['week']}", "수의사 검수 전", "AI 답에 나온 이름 중에 없을 뿐이에요", "읽지 못했습니다", "4초가 넘었습니다",
                 "저장을 막고 있습니다", "공유 주소가 잘못", "뺄 것", "들이기 전에 물어볼 것", "비독성으로 올라 있는 것", "권하는 목록이 아닙니다", "ASPCA 개·고양이 목록 모두에 독성"):
        assert text in home or text in re.sub(r"\s+", " ", home), text
    for q in site["questions"]:
        html = pages[f"q/{q['slug']}/"]
        assert f"https://www.genrank.com/ko-kr/q/{q['slug']}" in html and site["week"] in html
        assert all(r["name"] in visible(html) for r in q["rows"])
    for i in site["hazards"]["items"]:
        html = pages[f"item/{i['id']}/"]
        assert "genrank.com/ko-kr/e/" in html and "토하게 하지 마세요" in html


def test_no_key_and_no_noindex(dist):
    files = [p for p in dist.rglob("*") if p.suffix in (".html", ".js", ".json", ".txt", ".xml") and p.name != "404.html"]  # 없는 주소 화면만 색인을 막는다
    files += [p for p in ROOT.glob("*") if p.suffix in (".py", ".mjs", ".md")]
    assert len(files) > 100
    for p in files:
        text = p.read_text()
        assert not re.search(r"Bearer [A-Za-z0-9_-]{12,}|\b(gr|sk|gk)[_-][A-Za-z0-9_-]{16,}|GENRANK_API_KEY=[A-Za-z0-9]{8,}", text), p
        assert p.suffix != ".html" or "noindex" not in text
    assert "Allow: /" in (dist / "robots.txt").read_text()
    assert (dist / "sitemap.xml").read_text().count("<loc>") == 1 + 20 + N + 3


# ---------- 주간 갱신 ----------

@pytest.fixture
def copy_of(tmp_path):
    shutil.copytree(ROOT / "shared", tmp_path / "data", ignore=shutil.ignore_patterns("genrank_prev*"))
    (tmp_path / "data/history.json").unlink(missing_ok=True)
    for f in (tmp_path / "data/genrank").glob("*.json"):  # 저장소의 자료가 새 주로 바뀌어도 같은 날짜로 시험한다
        d = json.loads(f.read_text())
        d["week_start"] = "2026-12-20"
        f.write_text(json.dumps(d, ensure_ascii=False))
    dist = tmp_path / "dist"
    build.build(BASE, tmp_path / "data", dist)
    return tmp_path / "data", dist


def snapshot(*dirs):
    return {str(p): p.read_bytes() for d in dirs for p in d.rglob("*") if p.is_file()}


def fake(data, week, broken=None):
    """새 주의 응답을 흉내 낸다. 쉬운 식물 질문의 첫 답에 처음 보는 이름과 다른 질문에만 있던 약을 넣는다."""
    def get(slug):
        if slug == broken:
            raise OSError("연결 끊김")
        d = copy.deepcopy(json.loads((data / "genrank" / f"{slug}.json").read_text()))
        d["week_start"] = week
        if slug == "houseplants-easiest-care-ko":
            d["responses"][0]["entities"].append({"name": "처음보는풀", "slug": "처음보는풀", "rank": 99})
        return d
    return get


def test_update_failure_keeps_everything(copy_of):
    data, dist = copy_of
    before = snapshot(data, dist)
    last = sorted((data / "genrank").glob("*.json"))[-1].stem
    with pytest.raises(OSError):
        weekly_update.update(BASE, data, dist, fake(data, "2026-12-27", broken=last))
    assert snapshot(data, dist) == before and not data.with_name("data.new").exists()


def test_update_build_failure_keeps_everything(copy_of, monkeypatch):
    data, dist = copy_of
    before = snapshot(data, dist)
    monkeypatch.setattr(build, "home", lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        weekly_update.update(BASE, data, dist, fake(data, "2026-12-27"))
    assert snapshot(data, dist) == before


def test_same_week_does_nothing(copy_of):
    data, dist = copy_of
    before, calls = snapshot(data, dist), []
    get = fake(data, "2026-12-20")
    assert weekly_update.update(BASE, data, dist, lambda s: calls.append(s) or get(s)) is False
    assert len(calls) == 1 and snapshot(data, dist) == before


def test_new_week_is_built(copy_of):
    data, dist = copy_of
    assert weekly_update.update(BASE, data, dist, fake(data, "2026-12-27")) is True
    index = json.loads((dist / "data/index.json").read_text())
    assert index["week"] == "2026-12-27"
    new = next(i for i in index["items"] if i["label"] == "처음보는풀")
    assert new["weeks"] == ["2026-12-27"]
    assert next(i for i in index["items"] if i["id"] == "drug-202106092")["weeks"] == ["2026-12-20", "2026-12-27"]
    page = visible((dist / "q/houseplants-easiest-care-ko/index.html").read_text())
    assert "처음보는풀" in page and "아직 대조하지 못함" in page and "2026-12-27" in page
    assert "20270103" in (dist / "next.ics").read_text()
    # 지난 자료는 지난주 자리로 가고, 달라진 이름이 화면에 켜진다
    assert {json.loads(f.read_text())["week_start"] for f in (data / "genrank_prev").glob("*.json")} == {"2026-12-20"}
    assert "이번 주 새로 나온 이름 1개" in visible((dist / "index.html").read_text())
    assert not data.with_name("data.new").exists() and not data.with_name("data.old").exists()


def test_two_updates_in_a_row(copy_of):
    data, dist = copy_of
    assert weekly_update.update(BASE, data, dist, fake(data, "2026-12-27"))
    assert weekly_update.update(BASE, data, dist, fake(data, "2027-01-03"))
    assert build.load(data)["compare"]["houseplants-easiest-care-ko"]["week"] == "2026-12-27"
    assert list(json.loads((data / "history.json").read_text())) == ["2026-12-20", "2026-12-27"]


def test_weeks_move_back_one_step(copy_of):
    """새 주가 올 때마다 이번 주 -> 지난주 -> 2주 전으로 밀리고, 3주 자료만 남는다."""
    data, dist = copy_of
    folders = ("genrank", "genrank_prev", "genrank_prev2")

    def weeks():
        return [{json.loads(f.read_text())["week_start"] for f in (data / name).glob("*.json")} for name in folders]

    assert weeks() == [{"2026-12-20"}, set(), set()]
    for week, want in (("2026-12-27", [{"2026-12-27"}, {"2026-12-20"}, set()]),
                       ("2027-01-03", [{"2027-01-03"}, {"2026-12-27"}, {"2026-12-20"}]),
                       ("2027-01-10", [{"2027-01-10"}, {"2027-01-03"}, {"2026-12-27"}])):
        assert weekly_update.update(BASE, data, dist, fake(data, week)) and weeks() == want
    assert all(len(list((data / name).glob("*.json"))) == 20 for name in folders)
    assert sorted(p.name for p in data.iterdir()) == [*folders, "gift.json", "hazards.json", "history.json", "parties.json", "quotes.json"]  # 6차: 집들이 회차 기록과 원문 인용이 늘었다
    assert list(build.load(data)["weeks"]) == ["2026-12-27", "2027-01-03", "2027-01-10"]
    before = snapshot(data, dist)
    with pytest.raises(OSError):
        weekly_update.update(BASE, data, dist, fake(data, "2027-01-17", broken="plants-best-general-3"))
    assert snapshot(data, dist) == before


# ---------- A. 읽는 사람이 다칠 수 있는 말 ----------

def js(code, data):
    """static/judge.js의 함수를 불러 계산한다. code는 d(자료)를 받아 값을 돌려주는 식."""
    run = "const J=require(process.argv[1]);let s='';process.stdin.on('data',x=>s+=x).on('end',()=>{const d=JSON.parse(s);console.log(JSON.stringify(" + code + "))})"
    out = subprocess.run(["node", "-e", run, str(ROOT / "static/judge.js")], capture_output=True, text=True, check=True, input=json.dumps(data))
    return json.loads(out.stdout)


def test_a1_nothing_reads_as_all_clear(pages, dist):
    bad = re.compile(r"떨어진 것은 없|(?<!\d)0가지|(?<!\d)0개를 다시|걸리는 것 없|걸리는 것은 없|문제없|괜찮습니다|괜찮아요")
    for path, html in pages.items():
        ours = re.sub(r"<(blockquote|q)\b.*?</\1>", "", html, flags=re.S)
        assert not bad.search(visible(ours)), (path, bad.search(visible(ours)))
    script = (dist / "site.js").read_text()
    assert not bad.search(script) and not bad.search((dist / "party.js").read_text())
    # 5차: 무엇 중에서 못 찾았는지 분모를 앞에 붙인다
    assert "${of} 중에서는 기준을 넘는 것을 찾지 못했어요. 괜찮다는 뜻이 아니에요." in script and "이 자료로는 기준을" not in script and "판정하지 못했어요" in script


def test_a2_cat_and_chocolate(site, pages):
    n = 0
    for i in site["items"].values():
        if i.get("kind") in ("chocolate", "xylitol"):
            j = judge(i, "cat", 4, site["ref"])
            assert j["place"] == "away" and hits(j) and "치워 두기" in j["tag"], i["id"]
            stamp = re.search(r'<p class="stamp long">(.*?)</p>', pages[f"item/{i['id']}/"]).group(1)
            assert "죽을 수도 있습니다" in stamp
            n += 1
    assert n == 26
    for q in site["questions"]:
        if q["kind"] == "chocolate":
            assert "죽을 수도 있습니다" in visible(pages[f"q/{q['slug']}/"])


def test_a3_lower_report_is_a_level(site, pages):
    j = judge(site["items"][SARIDON], "cat", 7, site["ref"])
    assert j["level"] == "lower" and hits(j) and j["tag"] == "더 적은 양에서도 증상 보고" and "35.7mg/kg" in j["line"]
    assert judge(site["items"][SARIDON], "cat", 15, site["ref"])["level"] == "lower"  # 16.7mg/kg
    edge = {"kind": "medicine", "product": "가", "unit": "1정", "u": "정", "vol": None, "mg": {"아세트아미노펜": 40}}
    assert judge(edge, "cat", 4, site["ref"])["level"] == "lower" and judge(edge, "cat", 4.1, site["ref"])["level"] == "below"
    n = 0
    for i in site["items"].values():
        if "아세트아미노펜" in i.get("mg", {}):
            box = re.search(r'<dl class="limits" data-for="cat"><dt>[^<]*아세트아미노펜 [\d.]+mg/kg</dt>(.*?)</dl>', pages[f"item/{i['id']}/"]).group(1)
            assert re.findall(r"<b>(.*?)</b>", box) == ["40mg/kg", "10mg/kg"]
            n += 1
    assert n >= 15


def test_a4_exactly_at_the_dog_limit(site):
    j = judge(site["items"][TYLENOL], "dog", 5, site["ref"])
    assert j["level"] == "touch" and j["tag"] == "기준에 닿음"
    assert "넘으면 급성 증상이 나타날 수 있는 양(100mg/kg)에 닿습니다" in j["line"] and "넘음이 아니라 닿음" in j["line"]  # 4차: 이중 부정을 쉬운 말로
    assert judge(site["items"][TYLENOL], "dog", 4.9, site["ref"])["level"] == "over"
    assert judge(site["items"][TYLENOL], "dog", 5.1, site["ref"])["level"] == "below"


@pytest.mark.parametrize("x,text", [(0.0001, "1% 미만"), (0.07, "7%"), (0.004, "1% 미만"), (0.9999, "99%"), (3.125, "약 3.1배"), (1.96, "약 2배"), (12.4, "약 12.4배"), (12.5, "약 12.5배"), (124.4, "약 124배")])
def test_a5_ratio(x, text):
    assert ratio(x) == text


def test_a5_numbers_never_mislead(site):
    assert weight_edge(325, 100) == 3.25 and weight_edge(250, 35) == 7.14
    assert gram_edge(20, 5, 13.18) * 13.18 / 5 >= 20 > (gram_edge(20, 5, 13.18) - 0.1) * 13.18 / 5
    assert mgkg(99.96, 100) == "99.9" and mgkg(100.04, 100) == "101" and mgkg(100.0, 100) == "100"
    n = 0
    for i in site["items"].values():
        for a in ("cat", "dog"):
            for kg in (0.5, 1.7, 3.3, 7, 15, 71.3):
                line = judge(i, a, kg, site["ref"], 1.3)["line"]
                assert not re.search(r"(?<![\d.])0(배|%|mg/kg)", line), line
                for v in re.findall(r"([\d.]+)mg/kg(?=,|입)", line):
                    assert len(v.replace(".", "").strip("0")) <= 3, line
                    n += 1
    assert n > 200


def test_a6_sentence_before_choosing_knows_nothing(pages, dist):
    """7차: 급할 때 바로 복사하게, 동물을 고르기 전에도 칸과 문장이 보인다. 대신 첫 HTML에는 동물, 몸무게, 계산이 없다."""
    for path, html in pages.items():
        assert '<div id="talk">' in html and "누가 먹었나요?" in html and '<p id="script" class="speech"></p>' in html, path
        assert 'id="when"' in html and 'id="copy">문장 복사' in html and 'aria-pressed="true"' not in html[html.index('id="talk"'):html.index('id="script"')], path
    script = (dist / "site.js").read_text()
    assert "who && me.sure[who] && !wrong[who] ? me.kg[who] : null" in script  # 고르고 확인한 몸무게만 문장에 넣는다


def test_a7_range_is_told_not_changed(dist):
    script = (dist / "site.js").read_text()
    assert "고칠 때까지 계산을 멈췄어요" in (dist / "messages.js").read_text() and "MSG.stop.say" in script  # 8차: 안내 문구를 messages.js로 모았다
    assert 'cat: [0.5, 15], dog: [0.5, 90]' in (dist / "judge.js").read_text()


def test_a8_emergency_words_and_source(pages, site):
    url = site["hazards"]["sources"][site["hazards"]["emergency"]["src"]]["url"]
    for path, html in pages.items():
        assert "수의사와 먼저 상의하지 않고 집에서 토하게 하지 마세요." in visible(html), path
        assert f'근거: <a href="{url}"' in html, path


def test_a9_same_product_and_check_label(site, pages):
    n = 0
    for q in site["questions"]:
        html = pages[f"q/{q['slug']}/"]
        for r in q["rows"]:
            item, li = site["items"][r["id"]], None
            if item.get("differs") or item.get("check"):
                li = re.search(rf'<li data-id="{re.escape(r["id"])}"><h4>.*?</li>', html, re.S).group(0)
            if item.get("differs") and set(r["names"]) & set(item["differs"]):
                assert build.SAME in li, r["name"]
                n += 1
            if item.get("check"):
                assert "포장에서 아세트아미노펜·이부프로펜·슈도에페드린이 있는지 확인하세요." in visible(li)
                n += 1
        if q["kind"] == "medicine":
            assert html.index('data-g="check"') < html.index('data-g="unknown"')
    assert n > 10
    assert all(not i["differs"] or build.SAME in pages[f"item/{i['id']}/"] for i in site["items"].values() if i.get("product"))


# ---------- B ----------

def test_both_animals():
    site = build.load()
    pair = {"ref": site["ref"], "pill": site["items"][TYLENOL], "gum": next(i for i in site["items"].values() if i.get("kind") == "xylitol"),
            "vine": site["items"]["plant-monstera-deliciosa"]}
    got = js("[J.judgeAll(d.pill,[['cat',4],['dog',30]],d.ref),J.judgeAll(d.gum,[['cat',4],['dog',5]],d.ref),J.judgeAll(d.vine,[['cat',4],['dog',5]],d.ref)]", pair)
    assert got[0]["place"] == "fall" and got[0]["tag"] == "고양이 때문에. 기준의 약 3.1배" and len(got[0]["lines"]) == 2
    assert got[1]["place"] == "fall" and got[1]["tag"].startswith("개 때문에.")
    assert got[2]["tag"] == "둘 다 독성" and len(got[2]["lines"]) == 1


def test_first_screen_words(site, pages):
    for slug in build.HOME:
        q = next(q for q in site["questions"] if q["slug"] == slug)
        assert f"이번 주 {len(q['answers'])}개 중 {sum(a['pet'] for a in q['answers'])}개" in pages[""]
    assert pages[""].count("이 질문에서 동물을 말한 답") == len(build.HOME)
    assert "AI가 답한 이름" in pages[""]
    pair = re.search(r'id="pair".*?</section>', pages[""], re.S).group(0)  # 4차: 결론을 먼저, 견준 양은 모두 같은 크기로
    cat, dog = re.findall(r'<p class="who">.*?</b></p>(.*?)<div class="dose">', pair, re.S)[:2]
    assert cat == ('<p class="much">한 알도 주지 마세요</p><p class="times"><small>중독이 흔한 양 40mg/kg의</small>약 3.1배</p>'
                   '<p class="times"><small>증상이 보고된 양 10mg/kg의</small>약 12.5배</p>')
    # 5차: 개 몸무게를 다른 곳과 같은 기본값 5kg으로 맞춰, 4kg의 약 1.3배에서 정확히 닿음으로 바뀌었다
    assert dog == '<p class="much">한 알도 주지 마세요</p><p class="times"><small>넘으면 급성 증상이 나타날 수 있는 양 100mg/kg에</small>닿음</p>' and "5kg 개" in pair


def test_quotes_have_no_marks(site):
    n = 0
    for q in site["questions"]:
        for a in q["answers"]:
            texts = [t for r in q["rows"] for name in r["names"] for t in [build.excerpt(a["text"], name)] if t]
            if a["pet"]:
                texts.append(build.pet_sentence(a["text"]))
            for t in texts:
                n += 1
                assert len(t) <= 200 and not re.search(r"##|\*\*|강조 표시|utm_source|\]\(|https?://", t), t
    assert n > 300


def test_josa_and_endings(site, pages):
    assert [josa(w, "을/를") for w in ("1포(20mL)", "1정", "1병")] == ["1포(20mL)를", "1정을", "1병을"]
    assert josa("‘타이레놀’", "으로/로") == "‘타이레놀’로" and josa("500mg", "이/가") == "500mg이"
    texts = [v["note"] for v in site["hazards"]["thresholds_mg_per_kg"].values()] + list(site["hazards"]["check_label"].values())
    texts += [i["note"] for i in site["hazards"]["items"] if i.get("note")] + [site["hazards"]["emergency"]["text"], site["hazards"]["chocolate_note"]["text"]]
    for t in texts:
        assert not re.search(r"(?<!니)다(\.|$)", polite(t)), polite(t)
    wrong = re.compile(r"\d포을|\d정를|\d병를|\d캡슐를|mg가|놀으로")
    for path, html in pages.items():
        assert not wrong.search(visible(html)), path


def test_alternatives_name_their_question(site, pages):
    n = 0
    for i in site["items"].values():
        for other, text, total, got in re.findall(r'<a href="\.\./\.\./item/([^/]+)/"><svg.*?<span>‘(.*?)’ 답 (\d+)개 중 (\d+)개</span>', pages.get(f"item/{i['id']}/", "")):
            q = next(q for q in site["questions"] if q["text"] == unescape(text))
            assert int(total) == len(q["answers"]) and int(got) == len(next(r for r in q["rows"] if r["id"] == other)["answers"])
            n += 1
    assert n > 50


def test_ncsu_is_not_called_aspca(site, pages):
    zz = next(i for i in site["items"].values() if i.get("status") == "toxic_ncsu")
    text = visible(pages[f"item/{zz['id']}/"])
    assert "NC State가 개·고양이에게 중간 독성으로 분류" in text and "ASPCA 개·고양이 목록 모두에 독성" not in text


# ---------- 지난주와 달라진 점 ----------

def with_prev(tmp_path, slugs, week="2026-12-13"):
    """지난 측정 주를 흉내 낸다. 쉬운 식물 질문의 지난 답에는 몬스테라가 없고 '옛날풀'이 있었다."""
    data = tmp_path / "data"
    shutil.copytree(ROOT / "shared", data, ignore=shutil.ignore_patterns("genrank_prev*"))
    (data / "history.json").unlink(missing_ok=True)
    (data / "genrank_prev").mkdir()
    for slug in slugs:
        d = json.loads((data / "genrank" / f"{slug}.json").read_text())
        d["week_start"] = week
        if slug == "houseplants-easiest-care-ko":
            for r in d["responses"]:
                r["entities"] = [e for e in r["entities"] if e["name"] != "몬스테라"]
                r["response_text"] = r["response_text"].replace("몬스테라", "")
            d["responses"][0]["entities"].append({"name": "옛날풀", "slug": "옛날풀", "rank": 9})
        (data / "genrank_prev" / f"{slug}.json").write_text(json.dumps(d, ensure_ascii=False))
    build.build(BASE, data, tmp_path / "dist")
    return data, tmp_path / "dist"


def squeeze(html):
    return re.sub(r"\s+", " ", visible(html))


def test_prev_missing_or_empty(tmp_path):
    _, dist = with_prev(tmp_path, [])
    for f in ("index.html", "q/houseplants-easiest-care-ko/index.html"):
        assert build.NO_PREV in (dist / f).read_text()
    assert "이번 주 새로 나온 이름" not in (dist / "index.html").read_text()


def test_prev_for_one_question_only(tmp_path):
    data, dist = with_prev(tmp_path, ["houseplants-easiest-care-ko"])
    assert set(build.load(data)["compare"]) == {"houseplants-easiest-care-ko"}
    home, q = squeeze((dist / "index.html").read_text()), squeeze((dist / "q/houseplants-easiest-care-ko/index.html").read_text())
    assert "이번 주 새로 나온 이름 1개, 그중 걸리는 것 1 개" in home  # 6차: 같은 말을 하던 윗줄은 이 제목 하나로 합쳤다
    assert "이 질문에 새로 나온 이름 1개, 그중 걸리는 것 1 개" in q and "빠진 이름 1개 옛날풀" in q
    assert build.NO_PREV in (dist / "q/plants-best-general-3/index.html").read_text()
    assert len(build.load(data)["history"]) == 1  # 일부 질문만으로는 '우리 집' 비교에 쓰지 않는다


def test_prev_for_every_question(tmp_path, site):
    data, dist = with_prev(tmp_path, [q["slug"] for q in site["questions"]])
    got = build.load(data)
    assert len(got["compare"]) == 20 and list(got["history"]) == ["2026-12-13", got["week"]]
    assert "새로 나온 이름 없음" in (dist / "q/plants-best-general-3/index.html").read_text()


def test_prev_of_the_same_week_is_ignored(tmp_path, site):
    data, _ = with_prev(tmp_path, ["houseplants-easiest-care-ko"], week=site["week"])
    assert build.load(data)["compare"] == {}


def raw_weeks():
    """build를 거치지 않고 원본에서 바로 읽는다."""
    return {f: {p.stem: json.loads(p.read_text()) for p in sorted((ROOT / "shared" / f).glob("*.json"))} for f in ("genrank_prev2", "genrank_prev", "genrank")}


THREE_WEEKS = pytest.mark.skipif({d["week_start"] for w in raw_weeks().values() for d in w.values()} != {"2026-12-06", "2026-12-13", "2026-12-20"},
                                 reason="검산값은 2026-12-06, 13, 20 자료의 것이다")


@THREE_WEEKS
def test_three_weeks_of_mentions(site, pages):
    words = re.compile("고양이|강아지|반려동물|반려견|반려묘")
    kind = {q["slug"]: q["kind"] for q in site["questions"]}
    count = {k: [] for k in ("plant", "medicine", "chocolate")}
    for week in raw_weeks().values():
        for k in count:
            texts = [r["response_text"] for slug, d in week.items() if kind[slug] == k for r in d["responses"]]
            count[k].append((sum(bool(words.search(t)) for t in texts), len(texts)))
    assert count == {"plant": [(10, 24), (11, 24), (6, 24)], "medicine": [(0, 48), (0, 48), (1, 48)], "chocolate": [(0, 48)] * 3}
    for k, want in count.items():
        assert [r[1:] for r in build.tally(site, k)] == want
    home = squeeze(pages[""])
    assert "3번 측정(12월 6·13·20일)에서 AI 답 288개 중 동물을 말한 답은 1개 였어요" in home
    assert "이 질문에서 동물을 말한 답 이번 주 6개 중 0개, 지난주 6개 중 3개" in home
    for text in ("약 질문 8개 답 144개 중 1개", "초콜릿 질문 8개 답 144개 중 0개", "식물 질문 4개 답 72개 중 27개", "24개 중 10개", "24개 중 11개", "24개 중 6개", "AI가 모른다는 뜻은 아닙니다"):
        assert text in home, text
    easy = [sum(a["pet"] for q in qs if q["slug"] == build.HOME[0] for a in q["answers"]) for qs in site["weeks"].values()]
    assert easy == [3, 3, 0]


def test_claim_without_past_weeks(tmp_path):
    """지난 자료가 없으면 '3주'라고 쓰지 않고 이번 주만 센다."""
    data, dist = with_prev(tmp_path, [])
    home = squeeze((dist / "index.html").read_text())
    assert list(build.load(data)["weeks"]) == [build.load(data)["week"]]
    assert "3번 측정(" not in home and "이번 측정(" in home and "AI 답 96개 중 동물을 말한 답은" in home and "지난주 6개" not in home


@THREE_WEEKS
def test_new_names_are_checked_against_the_text(site):
    """추출이 빈 답이 있어서, 지난주 본문에 글자 그대로 있던 이름은 새 이름이 아니다. 빠진 이름도 같다."""
    raw = raw_weeks()
    item_of = {n: i for i in site["hazards"]["items"] for n in i["names"]}
    before, flagged, dropped = set(), set(), 0
    for slug, now in raw["genrank"].items():
        old, c = raw["genrank_prev"][slug], site["compare"][slug]
        names = [{e["name"] for r in d["responses"] for e in r["entities"]} for d in (now, old)]
        texts = ["\n".join(r["response_text"] for r in d["responses"]) for d in (now, old)]
        before |= names[0] - names[1]
        new = {n for r in c["new"] for n in r["names"]}
        assert new <= names[0] - names[1] and not [n for n in new if n in texts[1]]
        assert not [n for n in c["gone"] if n in texts[0] or n in names[0]]
        # 표기만 다른 이름: 같은 hazards 항목이 지난주에 있었으면 새 이름이 아니다
        assert not {item_of[n]["id"] for n in new if n in item_of} & {item_of[n]["id"] for n in names[1] if n in item_of}
        dropped += len(names[0] - names[1] - new)
    flagged = {n for n in before if n in item_of and (item_of[n].get("status") in ("toxic", "toxic_ncsu", "toxic_aspca") or item_of[n]["kind"] in ("medicine", "chocolate", "xylitol"))}
    assert len(before) == 227 and len(flagged) == 39 and dropped > 0
    assert 0 < len(build.fresh_ids(site)) < 227


def test_extraction_gap_is_not_news(tmp_path):
    """지난주 답의 entities만 비어 있고 본문에는 이름이 있는 경우."""
    data, _ = with_prev(tmp_path, ["houseplants-easiest-care-ko"])
    f = data / "genrank_prev/houseplants-easiest-care-ko.json"
    d = json.loads(f.read_text())
    for r in d["responses"]:
        r["entities"] = []
    f.write_text(json.dumps(d, ensure_ascii=False))
    q = next(q for q in build.load(data)["questions"] if q["slug"] == "houseplants-easiest-care-ko")
    body = "".join(r["response_text"] for r in d["responses"])
    new = {r["name"] for r in build.load(data)["compare"][q["slug"]]["new"]}
    assert "몬스테라" in new and "산세베리아" not in new and new == {r["name"] for r in q["rows"] if not any(n in body for n in r["names"])}


def test_week_numbers_on_the_page(site, pages):
    ids = build.fresh_ids(site)
    n = sum(build.hit_by_default(site, i) for i in ids)
    assert f"이번 주 새로 나온 이름 {len(ids)}개, 그중 걸리는 것 {n} 개" in squeeze(pages[""])
    box = re.search(r'<ul class="fresh" data-fresh="\d+">(.*?)</ul>', pages[""], re.S).group(1)
    assert box.count("<li") == n > 0
    for q in site["questions"]:
        c, html = site["compare"][q["slug"]], visible(pages[f"q/{q['slug']}/"])
        assert all(r["name"] in html for r in c["new"]) and all(name in html for name in c["gone"])


# ---------- 2차에서 화면을 보고 고친 것 ----------

def test_meaning_of_each_limit_comes_from_the_note(site):
    """'기준'이 무슨 양인지 적은 말이 hazards.json의 설명과 맞는지."""
    hz = site["hazards"]["thresholds_mg_per_kg"]
    word = {("아세트아미노펜", "cat"): "중독이 일반적", ("아세트아미노펜", "dog"): "넘으면 급성 증상이 나타날 수 있다", ("이부프로펜", "cat"): "5mg/kg을 넘으면 위궤양", ("나프록센", "cat"): "10mg/kg에서 신장 문제",
            ("이부프로펜", "dog"): "구토·설사·복통", ("나프록센", "dog"): "구토·토혈·혈변이 보고", ("슈도에페드린", "cat"): "5~6mg/kg에서 증상", ("슈도에페드린", "dog"): "5~6mg/kg에서 증상"}
    used = {m for i in site["items"].values() for m in i.get("mg", {})}
    assert set(MEAN) == set(word) == {(m, a) for m in used for a in ("cat", "dog") if hz[m][a]}
    assert all(w in hz[m]["note"] for (m, _), w in word.items())
    assert set(LOW_MEAN) == {("아세트아미노펜", "cat")} == {(m, a) for m in used for a in ("cat", "dog") if (hz[m].get("lower_report") or {}).get(a)}


def test_two_amounts_side_by_side(site, pages):
    t = site["items"][TYLENOL]
    assert against(t, "cat", 4, site["ref"]) == [{"name": "아세트아미노펜", "dose": "125", "cells": [["중독이 흔한 양", 40, "약 3.1배"], ["증상이 보고된 양", 10, "약 12.5배"]], "more": ""}]
    assert against(t, "dog", 5, site["ref"])[0]["cells"][0][2] == "닿음"
    assert against(site["items"]["drug-202001495"], "cat", 4, site["ref"])[0]["cells"] == []  # 수치가 없으면 견주지 않는다
    html = squeeze(pages[f"item/{TYLENOL}/"])
    assert "중독이 흔한 양 40mg/kg 의 약 3.1배 증상이 보고된 양 10mg/kg 의 약 12.5배" in html and "1정 = 아세트아미노펜 500mg" in html
    cases = [[i, a, kg, n] for i in site["items"] if site["items"][i].get("kind") for a in ("cat", "dog") for kg in (0.5, 4, 5, 7.3) for n in (None, 3)]
    got = js("d.cases.map(([i,a,k,n])=>J.against(d.items[i],a,k,d.ref,n===null?undefined:n))", {"items": site["items"], "ref": site["ref"], "cases": cases})
    assert len(got) == len(cases) > 1000
    for (i, a, kg, n), g in zip(cases, got):
        assert g == against(site["items"][i], a, kg, site["ref"], n), (i, a, kg, n)


def test_item_pages_send_people_to_the_vet_first(site, pages):
    n = 0
    for i in site["items"].values():
        if i.get("kind") in ("medicine", "chocolate", "xylitol"):
            html = pages[f"item/{i['id']}/"]
            stand = html[html.index('<div class="stand"'):html.index("무엇을 보고 나눴나요")]
            assert stand.index("벌써 먹었다면 바로 동물병원에 전화하세요") < stand.index("우리 집에 있어요"), i["id"]
            assert build.HOSPITAL in stand and 'href="#say"' in stand and 'id="say"' in html
            assert not re.search(r"#a-(cat|dog)", stand), i["id"]  # 위험한 화면에 얌전한 동물 그림을 두지 않는다
            n += 1
    assert n == 51  # 49에 액티피드정과 테라플루 데이타임을 더했다
    assert all('class="now" href="#ate"' in html and 'id="ate"' in html for html in pages.values())


def test_home_order(pages):
    home = pages[""]
    # 7차: 발견 다음에 무엇을 들일지, 이름 찾기와 우리 집 목록이 오고, 방과 예상은 그 뒤로 간다
    at = [home.index(x) for x in ('id="party"', 'id="book"', 'id="found-out"', 'class="room"', 'class="band results"', 'id="my"', 'id="nest"', 'id="guess"', 'id="said"', 'id="pair"', 'id="ate"', 'id="week"', 'id="questions"', "<footer>")]
    assert at == sorted(at)
    assert home.index('id="my"') < home.index('id="s"') < home.index('id="mylist"') < home.index('id="questions"')
    assert re.search(r'id="myhas" hidden>.*?id="sendlist"', home, re.S) and 'id="mylist"></ul>' in home  # 7차: 빈 목록은 한 줄만
    assert "한 주치" not in home


def test_instead_and_list_say_the_same_number(site, pages):
    n = 0
    for slug in build.HOME:
        q = next(q for q in site["questions"] if q["slug"] == slug)
        if q["kind"] != "plant":
            continue
        scene = re.search(rf'<div class="scene" data-q="{slug}".*?</ul>', pages[""], re.S).group(0)
        rest = re.search(r"외 (\d+)가지", re.search(r'<p class="instead".*?</p>', scene, re.S).group(0))
        shown = 2 + int(rest.group(1)) if rest else 2
        stay = re.search(rf'<div class="groups short" data-q="{slug}".*?data-g="stay"><h3>[^<]*<span class="count">(\d+)', pages[""], re.S)
        assert shown == int(stay.group(1)), slug
        n += 1
    assert n == 4  # 7차: 집들이의 식물 질문 넷을 모두 선반에서 이어 볼 수 있다


def test_related_never_reads_as_toxic(dist):
    assert '비슷한 종에\\u00a0독성' in (dist / "site.js").read_text()  # '독성'만 다음 줄에 남지 않는다
    for f in [*dist.rglob("*.html"), dist / "site.js", dist / "judge.js"]:
        assert "가까운 종" not in f.read_text(), f
    fig = visible((dist / "item/plant-ficus-lyrata/index.html").read_text())
    assert "비슷한 종에 독성" in fig and "같은 속의 다른 종이 독성으로 올라 있습니다" in fig  # '같은 속' 설명은 항목 페이지에 둔다
    assert "같은 속" not in visible((dist / "index.html").read_text())


def test_plants_look_different(site):
    shape = {i["label"]: i["shape"] for i in site["items"].values() if i.get("kind") == "plant"}
    for names in (["인도고무나무", "뱅갈고무나무", "고무나무", "떡갈고무나무"], ["아레카야자", "테이블야자", "켄차야자", "멕시코소철"]):
        assert len({shape[n] for n in names}) == 4


# ---------- 3차 ----------

def test_cacao_range_uses_the_high_end(site, pages):
    """이름에 함량 범위가 있으면 높은 쪽으로 판정한다. 5kg 개 7.3g은 85%로 19.2, 90%로 20.4mg/kg이라 판정이 갈린다."""
    item = site["items"]["choco-63"]
    assert item["cacao"] == 90 and item["range"] == [85, 90]
    j = judge(item, "dog", 5, site["ref"], 7.3)
    assert (j["place"], j["level"]) == ("fall", "over") and "20.4mg/kg" in j["line"] and "85~90% 중 높은 90%로 계산" in j["line"]
    assert js("J.judge(d.i,'dog',5,d.ref,7.3)", {"i": item, "ref": site["ref"]}) == j
    assert "85~90% 중 높은 90%로 계산" in visible(pages["item/choco-63/"])
    n = 0
    for i in site["hazards"]["items"]:
        if i["kind"] == "chocolate":
            top = max(int(x) for x in re.findall(r"(\d+)\s*%", i["label"]))
            assert i["cacao_percent"] == top and abs(i["methylxanthine_mg_per_g"] - site["ref"]["choco"]["perG"] * top / 100) < 0.006, i["label"]
            n += 1
    assert n == 25


def test_repeated_doses_do_not_judge_one_dose(site, pages):
    ref, n = site["ref"], 0
    j = judge(site["items"][IBUPROFEN], "dog", 5, ref)
    assert (j["place"], j["level"]) == ("tilt", "repeat") and j["tag"] == "한 번 기준보다 적지만, 되풀이해 먹으면 위궤양 보고"
    assert not hits(j) and "괜찮다는 뜻이 아닙니다" in j["line"] and "괜찮다는 뜻이 아니에요" in j["lead"] and "위험한 양" not in j["lead"]
    assert judge(site["items"][IBUPROFEN], "dog", 5, ref, 3)["level"] == "over"  # 세 알이면 한 번 기준을 넘는다
    assert judge(site["items"]["drug-197500016"], "dog", 10, ref)["level"] == "repeat"  # 나프록센 25mg/kg
    assert [c[1] for c in against(site["items"][IBUPROFEN], "dog", 5, ref)[0]["cells"]] == [100]  # 8mg/kg과 배수로 견주지 않는다
    # 되풀이 조건이 붙은 수치는 어느 성분에서도 lower_report에 있지 않다
    for m, v in site["hazards"]["thresholds_mg_per_kg"].items():
        for low in (v.get("lower_report") or {}).values():
            assert not low or not re.search("여러 번|되풀이|반복", low["text"]), m
        if re.search("반복|되풀이", v["note"]):
            assert v["repeated"]["dog"], m
            n += 1
    assert n == 3
    home = pages[""]
    pain = home[home.index('<div class="groups short" data-q="health-otc-best-pain-relief"'):]
    assert "되풀이해 먹으면 위험한 것" in pain


def test_same_class_without_a_number_falls_but_is_labelled(site):
    ref, n = site["ref"], 0
    for a in ("cat", "dog"):  # 4차: 나프록센은 고양이 수치를 찾아 빠지고 덱시부프로펜만 남는다
        i = "drug-202001495"
        j = judge(site["items"][i], a, 4, ref)
        assert j["place"] == "fall" and j["tag"] == "기준 수치는 없지만 같은 계열이라 위험할 수 있음" and hits(j)
        assert against(site["items"][i], a, 4, ref)[0]["cells"] == []
        n += 1
    assert n == 2
    both = js("J.judgeAll(d.i,[['cat',4],['dog',5]],d.ref)", {"i": site["items"]["drug-202001495"], "ref": ref})
    assert both["tag"] == "둘 다 기준 수치는 없지만 같은 계열이라 위험할 수 있음" and both["noNumber"]


def test_conclusion_comes_before_the_numbers(site, pages):
    danger, n = "먹었다면 위험한 양이에요. 바로 동물병원에 전화하세요.", 0  # 5차: 먹었는지 모르는 사람에게는 조건을 붙인다
    for i in site["items"].values():
        if i.get("kind") not in ("medicine", "chocolate"):
            continue
        for a in ("cat", "dog"):
            for kg in (0.5, 4, 5, 15):
                j = judge(i, a, kg, site["ref"])
                assert (j["lead"] == danger) == (j["level"] in ("over", "touch")), (i["id"], a, kg)
                n += 1
        nums = re.search(r'<div class="nums">(.*?)</dl>', pages[f"item/{i['id']}/"], re.S).group(1)
        assert nums.index('class="first"') < nums.index("<strong>") if "<strong>" in nums else 'class="first"' in nums
    assert n == 50 * 8  # 계산하는 약 25개와 초콜릿 25개


def test_not_reviewed_is_said_near_the_verdict(pages, dist):
    for path, html in pages.items():
        if path.startswith("item/"):
            assert re.search(r'<div class="stand"[^>]*><p class="unvet">수의사 검수 전</p>', html), path
        else:
            assert html.count('<p class="unvet">수의사 검수 전</p>') >= 1, path
    script = (dist / "site.js").read_text()  # 5차: 결과 문장을 만드는 곳이 하나로 모여, 말은 한 번 적고 두 곳에서 쓴다
    assert script.count("수의사 검수 전.") == 1 and script.count('<p class="why">${vet}') == 2


def test_cat_and_xylitol_leads_with_the_warning(pages):
    pair = re.search(r'id="pair".*?</section>', pages[""], re.S).group(0)
    assert '<p class="much">초콜릿이라 고양이에게도 주지 마세요</p>' in pair and "중독 보고 없음" not in pair
    # 5차: '개뿐'은 자료보다 넓은 말이라 '가축 중 보고된 것은 개, 고양이는 연구가 적다'로 바꿨다
    assert pair.index("초콜릿이라 고양이에게도 주지 마세요") < pair.index("가축 중 자일리톨 중독이 보고된 것은 개예요. 고양이는 연구가 적어요.")


def test_harmless_plants_do_not_say_call_now(site, pages):
    n = 0
    for i in site["items"].values():
        if i.get("kind") == "plant":
            text = visible(pages[f"item/{i['id']}/"])
            mild = i["status"] == "not_toxic"
            assert ("많이 먹었거나 토하면 동물병원에 물어보세요" in text) == mild and ("바로 동물병원에 전화하세요" in text) == (not mild), i["id"]
            n += mild
    assert n == 7


@THREE_WEEKS
def test_home_counts_only_names_new_to_every_question(site, pages):
    raw = raw_weeks()
    item_of = {n: i for i in site["hazards"]["items"] for n in i["names"]}
    was = {e["name"] for d in raw["genrank_prev"].values() for r in d["responses"] for e in r["entities"]}
    body = "\n".join(r["response_text"] for d in raw["genrank_prev"].values() for r in d["responses"])
    want = set()
    for d in raw["genrank"].values():
        for r in d["responses"]:
            for e in r["entities"]:
                names = item_of[e["name"]]["names"] if e["name"] in item_of else [e["name"]]
                if not any(n in was or n in body for n in names):
                    want.add(item_of[e["name"]]["id"] if e["name"] in item_of else e["name"])
    ids = build.fresh_ids(site)
    assert len(ids) == len(want) == 166
    # 4차: 이 가운데 9개(노즈에프, 화이투벤 나잘스프레이, 화이투벤 큐, 베아로반, 제놀푸로탑, 제놀 쿨, 안티푸라민 연고, 맥시부펜, 로프민)를 새로 대조했다.
    # 대조 못 함 138 -> 129. 걸림은 대체로 가벼운 배탈인 베아로반을 빼고 8개 늘어 25 -> 33
    assert sum(not site["items"][i].get("kind") for i in ids) == 129 and sum(build.hit_by_default(site, i) for i in ids) == 33
    assert len(site["items"]) == 367 and sum(bool(i.get("kind")) for i in site["items"].values()) == 107
    each = {r["id"] for c in site["compare"].values() for r in c["new"]}
    assert len(each) == 199 and set(ids) < each and not {"drug-200610785", "plant-chamaedorea-elegans", "plant-pachira-aquatica"} & set(ids)
    home = squeeze(pages[""])
    blind = sum(not site["items"][i].get("kind") for i in ids)
    assert f"이 중 {blind}개는 독성 자료와 대조하지 못했어요." in home
    assert f"질문 페이지의 수를 더하면 {sum(len(c['new']) for c in site['compare'].values())}개입니다" in home


@THREE_WEEKS
def test_mentions_by_service(site, pages):
    want = {}
    for week in site["weeks"].values():
        for q in week:
            for a in q["answers"]:
                x = want.setdefault(a["model"], [0, 0, 0, 0])
                k = 2 if q["kind"] == "plant" else 0
                x[k] += a["pet"]
                x[k + 1] += 1
    table = squeeze(re.search(r'<table class="said-t by">.*?</table>', pages[""], re.S).group(0))
    assert len(want) == 6 and sum(x[0] for x in want.values()) == 1 and sum(x[2] for x in want.values()) == 27
    for m, (a, b, c, d) in want.items():
        assert f"{m} {b}개 중 {a}개 {d}개 중 {c}개" in table, m
    assert "낱말이 들어 있는지만 셌습니다" in pages[""]
    assert re.search(r'<p class="claim">.*?<a href="#only"><b>1개</b></a>', pages[""]) and 'id="only"' in pages[""]


def test_medical_numbers_live_in_hazards_with_a_source(site, pages):
    """판정 코드에 의학 수치를 적지 않는다. 항목 페이지에는 함량과 수치의 출처 링크가 있다."""
    hz, src = site["hazards"], site["hazards"]["sources"]
    for f in ("judge.py", "static/judge.js", "static/site.js", "build.py"):
        assert not re.search(r"(?<![\d.{])\d+(\.\d+)?mg/kg|15\.5", re.sub(r"(?m)#.*$|//.*$|\"\"\".*?\"\"\"", "", (ROOT / f).read_text())), f
    assert hz["chocolate_dog_mg_per_kg"]["mg_per_g_at_100"] == 15.5 and hz["thresholds_mg_per_kg"]["자일리톨"]["severe"]["dog"] == 500
    assert all(v["src"] in src for v in [*hz["thresholds_mg_per_kg"].values(), hz["chocolate_dog_mg_per_kg"]])
    n = 0
    for i in hz["items"]:
        html = pages[f"item/{i['id']}/"]
        if i["kind"] == "medicine":
            assert f'함량 출처: <a href="{i["source_url"]}"' in html, i["id"]
            n += 1
    assert n == 25 and "itemSeq=202401290" in pages["item/drug-202401290/"]
    assert f'100mg/kg과 500mg/kg의 출처: <a href="{src["merck_xylitol"]["url"]}"' in pages["item/xylitol-schuka/"]
    assert f'출처: <a href="{src["merck_chocolate"]["url"]}"' in pages["item/choco-63/"]


# ---------- 4차 ----------

def test_new_cat_numbers(site, pages):
    """낙센·탁센 1정은 4kg 고양이에게 62.5mg/kg, 신장 문제가 보고된 10mg/kg의 6.25배다."""
    for i in ("drug-197500016", "drug-200710782"):
        j = judge(site["items"][i], "cat", 4, site["ref"])
        assert j["level"] == "over" and "62.5mg/kg" in j["line"] and "신장 문제가 보고된 양(10mg/kg)의 약 6.3배" in j["line"]
    assert against(site["items"][IBUPROFEN], "cat", 4, site["ref"])[0]["cells"] == [["넘으면 위궤양이 생길 수 있는 양", 5, "약 10배"], ["신장 문제가 걱정되는 양", 20, "약 2.5배"]]
    for html in pages.values():
        assert "절반" not in visible(re.sub(r"<(blockquote|q)\b.*?</\1>", "", html, flags=re.S))
    assert "aspcapro.org" in pages["item/drug-197500016/"] and "aspcapro.org" in pages["item/drug-197700120/"]


def test_two_new_medicines(site, pages):
    ref = site["ref"]
    j = judge(site["items"]["drug-197000053"], "cat", 4, ref)
    assert j["level"] == "over" and "15mg/kg" in j["line"] and "죽을 수 있는 양(10mg/kg)의 약 1.5배" in j["line"]
    assert [c[1:] for c in against(site["items"]["drug-197000053"], "cat", 4, ref)[0]["cells"]] == [[5, "약 3배"], [10, "약 1.5배"]]
    tera = site["items"]["drug-200807251"]
    assert tera["mg"] == {"아세트아미노펜": 650} and "163mg/kg" in judge(tera, "cat", 4, ref)["line"]
    assert "페닐레프린염산염 10mg" in pages["item/drug-200807251/"] and "itemSeq=200807251" in pages["item/drug-200807251/"]
    assert "슈도에페드린염산염 60mg" in pages["item/drug-197000053/"] and "itemSeq=197000053" in pages["item/drug-197000053/"]


def test_noted_items_are_not_calculated(site, pages):
    """제품마다 다르거나 붙이고 뿌리는 이름은 mg/kg을 내지 않고, 괜찮은 쪽에도 두지 않는다."""
    got = {}
    for i in site["items"].values():
        if i.get("kind") != "noted":
            continue
        html = pages[f"item/{i['id']}/"]
        for a in ("cat", "dog"):
            j = judge(i, a, 4, site["ref"])
            got.setdefault(j["level"], set()).add(i["label"])
            assert j["place"] != "stay" and not re.search(r"\d(\.\d+)?mg/kg|\d배", j["line"] + j["tag"] + j["lead"]), i["label"]
            assert j == judge(i, a, 0.5, site["ref"], 9)
            assert hits(j) == (j["level"] != "mild"), i["label"]
        assert against(i, "cat", 4, site["ref"]) == [] and "data-amount" not in html and '<ul class="proofs">' in html
        for e in site["raw"][i["id"]]["evidence"]:
            assert site["hazards"]["sources"][site["hazards"]["evidence"][e]["src"]]["url"] in unescape(html), i["label"]
    assert got["varies"] == {"화이투벤 큐", "맥시부펜", "노즈에프", "알레그라"}
    assert got["lick"] == {"케토톱", "제놀푸로탑", "안티푸라민 연고", "신신파스 아렉스", "제놀 쿨", "오트리빈", "화이투벤 나잘스프레이"}
    assert got["mild"] == {"마데카솔", "마데카솔케어", "복합 마데카솔", "에스로반", "베아로반"}
    assert got["null"] == {"로프민"} and got["named"] == got["note"] == {"부보 마카다미아초콜릿"}
    for name, words in {"name-nosef": "확실하지 않습니다", "name-ketotop": "처방 크림이고, 파스 사례가 아닙니다", "name-zenol-protop": "처방 크림이고, 파스 사례가 아닙니다", "name-antiphlamine": "처방 크림이고, 파스 사례가 아닙니다",
                        "name-esroban": "대체로 가벼운 배탈", "name-lopmin": "MDR1 유전자 변이가 있는 개는", "name-bubo-macadamia": "2.4g/kg"}.items():
        assert words in visible(pages[f"item/{name}/"]), name


def test_numbers_that_are_not_limits_stay_out(site, pages):
    """반수 치사량, 시험 용량, 독성 관찰 안 됨, 되풀이 섭취는 판정의 기준이 아니다."""
    hz, n = site["hazards"], 0
    assert not [e for e in hz["evidence"].values() if e["value"] and re.search("기준 아님|되풀이|실험", e["kind"])]
    for m, t in hz["thresholds_mg_per_kg"].items():
        for a, ids in t.get("evidence", {}).items():
            want = [t[a]] + ([t["higher"][a]["mg_per_kg"]] if t.get("higher", {}).get(a) else [])
            got = [hz["evidence"][i] for i in ids]
            assert [e["value"] for e in got] == want and all(e["kind"] == "증상 보고 기준" and e["unit"] == "mg/kg" for e in got), m
            n += len(ids)
    assert n == 7
    for html in pages.values():
        assert not re.search("반수 치사량|1,?000mg/kg", visible(html))


def test_not_found_names_say_so(site):
    """식약처에서 못 찾았거나 위험 성분 목록에 없던 이름은 '아직 대조하지 못함'으로 남는다."""
    label = {i["label"]: i for i in site["items"].values()}
    for name in ("후시딘", "우루사", "마데카솔겔", "신신파스 쿨"):
        j = judge(label[name], "cat", 4, site["ref"])
        assert (j["place"], j["tag"]) == ("unknown", "아직 대조하지 못함") and "괜찮다는 뜻이 아닙니다" in j["line"], name


def test_question_list_wording(site, pages):
    home = pages[""][pages[""].index('id="questions"'):]
    notes = re.findall(r'<li><a href="q/([^/]+)/">.*?</a> <span>(.*?)</span></li>', home)
    assert len(notes) == 20
    for slug, note in notes:
        new = site["compare"][slug]["new"]
        want = (len(new), sum(build.hit_by_default(site, r["id"]) for r in new), sum(not site["items"][r["id"]].get("kind") for r in new))
        assert note.split(" · <a")[0] == "새 이름 {} · 걸림 {} · 대조 못 함 {}".format(*want), slug
        assert f'href="https://www.genrank.com/ko-kr/q/{slug}"' in note


def test_meaning_is_said_instead_of_the_word_limit(pages):
    for path, html in pages.items():
        if path.startswith("item/"):
            assert not re.search(r"기준 ?\(?\d+mg/kg", visible(html)), path


def test_span_lists_the_days():
    assert build.span_ko(["2026-12-06", "2026-12-13", "2026-12-20"]) == "3번 측정(12월 6·13·20일)"
    assert build.span_ko(["2026-11-29", "2026-12-06"]) == "2번 측정(11월 29일, 12월 6일)" and build.span_ko(["2026-12-20"]) == "이번 측정(12월 20일)"


# ---------- 5차 ----------

SPECIES = "원문은 동물 종을 나누지 않았어요."


def test_unspecified_species_is_said_everywhere(site, pages, dist):
    """Merck의 슈도에페드린, 덱스트로메토르판 문장은 개와 고양이를 나누지 않는다. 이 자료를 쓰는 곳마다 그렇게 적는다."""
    hz = site["hazards"]
    loose = {k for k, e in hz["evidence"].items() if e["ingredient"] in ("슈도에페드린", "덱스트로메토르판")}
    assert loose == {"pse-sign", "pse-death", "dxm"}
    assert all(hz["evidence"][k]["animal"] == "동물(종을 밝히지 않음)" and hz["evidence"][k]["species_note"] == SPECIES for k in loose)
    assert hz["thresholds_mg_per_kg"]["슈도에페드린"]["species_note"] == SPECIES
    calc, noted = [], []
    for i in site["items"].values():
        html = pages.get(f"item/{i['id']}/", "")
        if "슈도에페드린" in i.get("mg", {}):
            for a in ("cat", "dog"):
                j = judge(i, a, 4, site["ref"])  # 병원에 말할 문장 아래의 계산도 이 말을 그대로 쓴다
                assert SPECIES in j["line"] and (a == "dog" or j["place"] == "fall")
            for part in (r'<div class="nums">.*?</dl><p class="assume">(.*?)</p></div>', r"<caption>(.*?)</caption>", r'<p class="th">(.*?)</p>', r'<ul class="edges">.*?</ul><p class="src">(.*?)</p>', r'<p class="note"><b>슈도에페드린</b>(.*?)</p>', r'<ul class="proofs">(.*?)</ul>', r'data-verdict="[^"]+">(.*?)</div>'):
                assert any(SPECIES in x for x in re.findall(part, html, re.S)), (i["label"], part)
            calc.append(i["label"])
        elif loose & set(site["raw"].get(i["id"], {}).get("evidence", [])):
            assert all(SPECIES in i["say"][a]["line"] for a in ("cat", "dog")) and html.count(SPECIES) >= 3, i["label"]
            noted.append(i["label"])
        assert not re.search(r"(슈도에페드린|덱스트로메토르판)</b>, (개|고양이)", html), i["label"]
    assert sorted(calc) == ["노즈쏙정", "모드콜S", "액티피드정", "코싹정", "타이레놀 콜드-에스"] and sorted(noted) == ["노즈에프", "맥시부펜", "알레그라", "화이투벤 큐"]
    for slug in ("health-otc-best-allergy", "health-otc-best-cold-medicine-2"):
        assert f"슈도에페드린: {SPECIES}" in re.search(r'<p class="basis">(.*?)</p>', pages[f"q/{slug}/"]).group(1)
    assert "바로 동물병원에 전화하세요" in judge(site["items"]["drug-197000053"], "cat", 4, site["ref"])["lead"]


def test_actifed_names_what_was_left_out(site, pages):
    text = visible(pages["item/drug-197000053/"])
    assert "트리프롤리딘염산염수화물 2.5mg으로 적혀 있습니다" in text and "트리프롤리딘 2.5mg도 들어 있고, 계산에는 넣지 않았어요." in text
    assert site["items"]["drug-197000053"]["mg"] == {"슈도에페드린": 60}
    assert judge(site["items"]["drug-197000053"], "dog", 5, site["ref"])["line"].endswith("계산에는 넣지 않았어요.")


def test_xylitol_words_do_not_reassure_cat_owners(site, pages, dist):
    want = "가축 중 자일리톨 중독이 보고된 것은 개예요. 고양이는 연구가 적어요. 초콜릿이라 고양이에게도 주지 마세요."
    gum = next(i for i in site["items"].values() if i.get("kind") == "xylitol")
    assert judge(gum, "cat", 4, site["ref"])["line"].startswith(want)
    assert want in visible(pages["q/food-chocolate-best-sugar-free/"]) and want in visible(pages[f"item/{gum['id']}/"])
    for name, text in [*pages.items(), ("hazards", (ROOT / "shared/hazards.json").read_text()), ("judge.js", (dist / "judge.js").read_text())]:
        assert not re.search("위험이 없다|개뿐", re.sub(r"<(blockquote|q)\b.*?</\1>", "", text, flags=re.S)), name


def test_no_order_to_call_before_choosing(site, pages, dist):
    """동물을 고르기 전 항목 페이지는 먹었다고 단정하지 않는다."""
    n = 0
    for i in site["items"].values():
        if i.get("kind") in ("medicine", "chocolate"):
            first = re.findall(r'<p class="first"[^>]*>(.*?)</p>', pages[f"item/{i['id']}/"])
            what = "약" if i["kind"] == "medicine" else "초콜릿"
            assert first == [f"고양이나 개가 먹었다면 위험할 수 있는 {what}이에요. 먹었다면 바로 전화하세요."], i["id"]
            assert js("[J.before(d)]", i) == first if n < 2 or i["id"] == "choco-63" else True
            n += 1
    assert n == 50
    for f in [*dist.rglob("*.html"), dist / "judge.js", dist / "site.js"]:
        assert "지금 동물병원에 전화" not in f.read_text(), f


def test_filled_in_values_are_called_provisional(site, pages, dist):
    for name in ("site.js", "judge.js"):
        assert not re.search("몸무게를 넣지 않아|재지 않았", (dist / name).read_text())
    assert '<p class="assume">고양이 4kg, 개 5kg, 1정으로 가정. 실제 몸무게로 바꿔 주세요.</p>' in pages[f"item/{TYLENOL}/"]
    assert '<p class="assume">고양이 4kg, 개 5kg은 임시값이에요. 실제 몸무게로 바꿔 주세요.</p>' in pages["item/choco-63/"]
    assert not [p for p, html in pages.items() if "몸무게를 넣지 않아" in html]


def test_short_names_show_the_product_used(site, pages):
    """'판콜'처럼 덜 말한 이름에는 계산에 쓴 제품을 적는다. 제형과 함량만 다른 '타이레놀'은 같은 이름으로 본다."""
    short = {n for i in site["items"].values() for n in i.get("short", [])}
    assert {"판콜", "콜대원", "테라플루", "이지엔6", "펜잘", "화이투벤", "코싹정", "애드빌"} <= short
    assert not {"타이레놀", "부루펜", "게보린", "낙센", "판콜에이", "타이레놀 콜드-에스"} & short
    n = 0
    for q in site["questions"]:
        scene = re.search(r'<ul class="shelf">.*?</ul>', pages[f"q/{q['slug']}/"], re.S).group(0)
        for name, rest in re.findall(r"<b>([^<]*)</b>(.*?)</a>", scene):
            item = next(site["items"][r["id"]] for r in q["rows"] if r["name"] == unescape(name))
            assert ("<small>" in rest) == (unescape(name) in item.get("short", [])), name
            if "<small>" in rest:
                assert f"<small>{build.core(item['product'])}" in rest and rest.index("<small>") < rest.index("<i>")
                n += 1
    assert n >= 10
    why = judge(site["items"]["drug-198900672"], "cat", 4, site["ref"])["why"]
    assert why.startswith("판콜에스내복액 1병(30mL)에 아세트아미노펜 300mg")


def test_patches_warn_about_skin_and_used_patches(site, pages):
    skin, kin = "바르거나 붙인 피부와 쓰고 버린 파스도 핥지 못하게 하세요.", "파스 사례가 아닙니다. 하지만 같은 계열 성분이라 주의해야 해요."
    got = {i["label"] for i in site["items"].values() if i.get("kind") == "noted" and skin in i["say"]["cat"]["line"]}
    assert got == {"케토톱", "제놀푸로탑", "안티푸라민 연고", "신신파스 아렉스", "제놀 쿨"}
    n = 0
    for i in site["items"].values():
        html = pages.get(f"item/{i['id']}/", "")
        if i.get("kind") == "noted":
            assert ("파스 사례가 아닙니다" in html) == (kin in html), i["label"]
            n += kin in html
        # 계산하지 않는 항목에는 '몸무게 넣기'가 없다
        if i.get("kind") in ("noted", "plant"):
            assert "몸무게 넣기" not in html, i["label"]
    assert n == 3 and "몸무게 넣기" in pages[""]


def test_search_says_what_it_searches(site, pages):
    box = re.search(r'<div class="find">.*?</ol></div>', pages[""], re.S).group(0)
    assert re.search(r'<label for="s">[^<]*<small>AI 답에 나온 이름만 찾아요</small></label><input id="s"', box)
    for state in ("empty", "part"):
        text = re.search(rf'<p data-s="{state}" hidden>(.*?)</p>', box).group(1)
        assert "여기 없다고 괜찮은 게 아니에요" in text and "독성" not in visible(text)
        assert all(site["hazards"]["sources"][s]["url"] in text for s in ("aspca_cats", "aspca_dogs", "aspca_foods"))


@THREE_WEEKS
def test_week_shows_one_real_change(site, pages):
    """새 이름의 '지난주 0개'와 이번 주 답의 수를 원본에서 다시 센다."""
    raw, n = raw_weeks(), 0
    box = re.search(r'<ul class="fresh" data-fresh="\d+">(.*?)</ul>', pages[""], re.S).group(1)
    lis = re.findall(r"<li data-id=.*?</li>", box, re.S)
    assert len(lis) == 33 and [" class=turned" in x for x in lis] == [True] + [False] * 32
    for li in lis:
        key, slug = unescape(re.search(r'data-id="([^"]+)"', li).group(1)), re.search(r'href="q/([^/]+)/"', li).group(1)
        names = site["items"][key]["names"]
        old, now = raw["genrank_prev"][slug], raw["genrank"][slug]
        assert not [r for r in old["responses"] if any(x in r["response_text"] for x in names) or {e["name"] for e in r["entities"]} & set(names)], key
        count = sum(bool({e["name"] for e in r["entities"]} & set(names)) for r in now["responses"])
        assert f"지난주(12월 13일) 답 {len(old['responses'])}개 중 0개 → 이번 주(12월 20일) 답 {len(now['responses'])}개 중 {count}개" in squeeze(li), key
        n += count
    assert n >= 33 and "다음 측정은 12월 27일 이에요" in squeeze(pages[""])


# ---------- C. 공개 준비 ----------

def test_public_addresses(tmp_path):
    out = tmp_path / "dist"
    build.build(build.BASE_URL, dist=out)
    assert build.BASE_URL == "https://ai-daengnyang.vercel.app"
    n = 0
    for p in out.rglob("*"):
        if p.suffix in (".html", ".js", ".json", ".txt", ".xml", ".ics", ".css", ".svg"):
            assert not re.search(r"localhost|127\.0\.0\.1|/" + "Users/", p.read_text()), p
            n += 1
    assert n > 108
    assert f'<link rel="canonical" href="{build.BASE_URL}/">' in (out / "index.html").read_text()
    assert f'content="{build.BASE_URL}/og/home.jpg"' in (out / "index.html").read_text()
    assert f"Sitemap: {build.BASE_URL}/sitemap.xml" in (out / "robots.txt").read_text()


def test_no_private_paths_in_the_repo():
    skip = {"dist", "__pycache__", ".pytest_cache", ".git", ".work"}
    assert "/.work/" in (ROOT / ".gitignore").read_text().split()  # 작업 문서는 저장소에 올리지 않는다
    assert not [n for n in ("BRIEF.md", "RULES.md", "OFFICIAL_SCORE.md", "TASK.md", "shot.mjs") for p in (ROOT, ROOT / "shared") if (p / n).exists()]
    files = [p for p in ROOT.rglob("*") if p.suffix in (".py", ".mjs", ".js", ".md", ".yml", ".json", ".css") and not skip & set(p.relative_to(ROOT).parts)]
    assert len(files) > 60
    for p in files:
        assert "/" + "Users/" not in p.read_text(), p


def test_workflow():
    text = (ROOT / ".github/workflows/weekly.yml").read_text()
    assert re.search(r'cron: "\d+ \d+ \* \* 1-3"', text) and "python3 weekly_update.py" in text
    assert "secrets.GENRANK_API_KEY" in text and "git diff --cached --quiet" in text

def test_failed_update_is_told_at_once(copy_of, tmp_path):
    """API가 실패하면 그날부터 모든 쪽이 실패한 날을 알고, 다시 성공하면 사라진다."""
    import weekly_update
    data = copy_of[0] if isinstance(copy_of, tuple) else copy_of
    for on in ("2026-12-28", None):
        weekly_update.note_failure(data, on)
        out = tmp_path / f"d{on}"
        build.build(BASE, data, out)
        pages = [f.read_text() for f in out.rglob("index.html")]
        assert len(pages) == 131 and all(('"failed":"2026-12-28"' in s) == bool(on) for s in pages)
    text = (ROOT / ".github/workflows/weekly.yml").read_text()
    assert "if: always()" in text and text.index("if: always()") < text.index("git add -A shared")


def test_untoken():
    """출처 주소의 열람용 토큰은 지우고 글 주소와 나머지 글은 남긴다."""
    import weekly_update
    s = '{"url": "https://cafe.naver.com/abc/12?art=ZXh0.eyJhbGci.eyJjYWZl.x-_9", "t": "(https://cafe.naver.com/abc/12?art=ZXh0.a.b) 좋아요"}'
    assert weekly_update.untoken(s) == '{"url": "https://cafe.naver.com/abc/12", "t": "(https://cafe.naver.com/abc/12) 좋아요"}'
    for f in (build.ROOT / "shared").glob("genrank*/*.json"):
        assert "?art=" not in weekly_update.untoken(f.read_text())


def test_lost_and_old(site, tmp_path):
    """없는 주소 화면은 사이트맵에 없고, 어느 깊이에서도 링크가 맞는다. 고장·지난 자료 안내는 그 상황이 아니면 어느 쪽의 글에도 없다."""
    out = tmp_path / "dist"
    build.build("https://a.test/sub", dist=out)
    lost = (out / "404.html").read_text()
    assert '<base href="/sub/">' in lost and 'content="noindex"' in lost and "괜찮은 이름이라는 뜻은 아니에요" in lost
    assert "404" not in (out / "sitemap.xml").read_text()
    pages = list(out.rglob("index.html"))
    assert len(pages) == 131
    for f in pages:
        s = f.read_text()
        assert '<p class="old" id="old" role="status" hidden></p>' in s and 'id="broken" role="alert">화면을 움직이는 파일을 받지 못했어요. 아래 심사 결과는 그대로' in s, f
        assert "받지 못했어요" not in re.sub(r"(?s)<script.*?</script>", "", s), f  # 글자만 읽는 심사 AI가 고장으로 읽었다(8차)


def test_calls_and_answers_side_by_side(site, pages):
    """신고 비율과 AI 답을 견준 표. 수는 자료에서 세고, 신고 통계의 한계를 바로 옆에 적는다."""
    calls = site["hazards"]["calls"]
    text = squeeze(re.search(r'<table class="calls">.*?</table>\n<p class="note">.*?</p>', pages[""], re.S).group(0))
    s = calls["share"]
    assert f"{s['chocolate'] + s['medicine']:.1f}%" in text and f"{s['plant']}%" in text
    for kinds in (("chocolate", "medicine"), ("plant",)):
        rows = build.tally(site, *kinds)
        n, total = sum(r[1] for r in rows), sum(r[2] for r in rows)
        assert f"답 {total}개 중 {n}개" in text and f"{n / total * 100:.1f}%" in text
    assert "한국 통계가 아니고" in text and "더 독하다는 뜻도 아닙니다" in text
    assert site["hazards"]["sources"][calls["src"]]["url"] in pages[""]
    assert f"식물의 {round((s['medicine'] + s['chocolate']) / s['plant'])}배쯤" in pages[""]
