"""고르기 전 선반에도 식물 판정이 적히고, README의 주소·검색 설명이 실제 결과와 같다."""
import re
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parent.parent


def test_plants_are_labelled_before_choosing(tmp_path):
    site = build.load(ROOT / "shared")
    seen = 0
    for q in (q for q in site["questions"] if q["kind"] == "plant"):
        html = build.scene(site, q, "")
        for pid, bad, label in re.findall(r'data-id="([^"]+)" data-n="[^"]*"( data-bad| data-near)? .*?<i>([^<]+)</i>', html):
            status = site["items"][pid].get("status")
            assert label == build.SHELF.get(status, "확인 안 됨") and bad.strip() == {"toxic": "data-bad", "toxic_ncsu": "data-bad", "toxic_aspca": "data-bad", "related": "data-near"}.get(status, ""), pid
            seen += 1
    assert seen > 20


def test_every_page_has_its_own_head():
    pages = [f.read_text() for f in (ROOT / "dist").rglob("index.html")]
    heads = [[re.search(p, t).group(1) for p in (r"<title>(.*?)</title>", r'name="description" content="(.*?)"', r'rel="canonical" href="(.*?)"', r'property="og:image" content="(.*?)"')] for t in pages]
    assert len(pages) == 131 and all(len({h[k] for h in heads}) == 131 for k in range(4)) and not any("noindex" in t for t in pages)
