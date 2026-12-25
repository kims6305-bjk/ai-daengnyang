"""새 측정 주가 나왔으면 20개 질문을 다시 받아 빌드한다. 실패하면 지난 자료와 dist/를 그대로 둔다.

자료는 한 칸씩 뒤로 옮긴다: genrank -> genrank_prev(지난주) -> genrank_prev2(2주 전) -> 지움.
지난주 자료는 달라진 이름을 견주는 데, 3주 자료는 동물을 말한 답을 세는 데 쓴다.
집들이 회차는 3주보다 오래 남아야 하므로 parties.json에 한 줄씩 쌓는다.
GENRANK_API_KEY=... python3 weekly_update.py
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import build
import party

API = "https://www.genrank.com/api/v2/questions/{}/results?language=ko"


def fetch(slug):
    time.sleep(7)  # 기본 한도가 분당 10건이다
    req = urllib.request.Request(API.format(urllib.parse.quote(slug)),
                                 headers={"Authorization": "Bearer " + os.environ["GENRANK_API_KEY"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def untoken(text):
    """AI가 출처로 든 네이버 카페 주소의 열람용 토큰(?art=...)을 지운다. 글 주소는 남는다."""
    return re.sub(r"[?&]art=[\w.\-]+", "", text)


def check(d, slug, week):
    if d["question"]["slug"] != slug or d["week_start"] != week:
        raise ValueError(f"{slug}: 다른 질문이거나 측정 주가 다릅니다")
    if not d["responses"] or not all("response_text" in r and "entities" in r for r in d["responses"]):
        raise ValueError(f"{slug}: 답이 비어 있습니다")


def update(base_url, data=build.SHARED, dist=build.ROOT / "dist", get=fetch):
    """새 주를 반영했으면 True, 새 주가 아니면 False. 문제가 있으면 예외를 던지고 자료는 바꾸지 않는다."""
    site = build.load(data)
    slugs = [q["slug"] for q in site["questions"]]
    first = get(slugs[0])
    week = first["week_start"]
    if week <= site["week"]:
        return False

    new = data.with_name(data.name + ".new")
    if new.exists():
        shutil.rmtree(new)
    try:
        shutil.copytree(data, new)
        shutil.rmtree(new / "genrank_prev2", ignore_errors=True)
        if (new / "genrank_prev").exists():
            (new / "genrank_prev").rename(new / "genrank_prev2")
        (new / "genrank").rename(new / "genrank_prev")
        (new / "genrank").mkdir()
        for i, slug in enumerate(slugs):
            d = first if i == 0 else get(slug)
            check(d, slug, week)
            (new / "genrank" / f"{slug}.json").write_text(untoken(json.dumps(d, ensure_ascii=False)))
        (new / "history.json").write_text(json.dumps(site["history"], ensure_ascii=False))
        (new / "gift.json").write_text(json.dumps(party.gift_rows(site), ensure_ascii=False, indent=1))  # 지워질 답에서 개업 선물의 금전수 기록만 남긴다
        party.save(build.load(new), new / "parties.json")  # 3주가 지나 지워질 답에서 회차마다의 첫 식물만 남긴다
        build.build(base_url, new, dist)  # 다 만들어진 뒤에만 dist를 바꾼다
    except BaseException:
        shutil.rmtree(new, ignore_errors=True)
        raise
    old = data.with_name(data.name + ".old")
    data.rename(old)
    new.rename(data)
    shutil.rmtree(old)
    return True


def note_failure(data=build.SHARED, on=None):
    """실패한 날을 failed.json에 남기면 다음 빌드부터 모든 쪽 맨 위에 뜬다. on이 없으면(다시 성공) 지운다."""
    f = data / "failed.json"
    if on:
        f.write_text(json.dumps({"on": on}))
    else:
        f.unlink(missing_ok=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=build.BASE_URL)
    args = ap.parse_args()
    if not os.environ.get("GENRANK_API_KEY"):
        sys.exit("GENRANK_API_KEY 환경변수가 없습니다. 자료는 그대로입니다.")
    try:
        new = update(args.base_url)
        note_failure()
        print("새 측정 주를 반영했습니다." if new else "새 측정 주가 아직 없습니다. 자료는 그대로입니다.")
    except Exception as e:
        note_failure(on=time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)))  # 한국 날짜
        sys.exit(f"받지 못했습니다. 지난 자료를 그대로 둡니다: {type(e).__name__}: {e}")
