"""GenRank.com으로 가는 링크. 자료를 보여 주는 곳마다 첫 화면이 아니라 그 자료가 나온 쪽으로 잇는다."""
from html import escape as h
from urllib.parse import quote

GR = "https://www.genrank.com/ko-kr"
CATEGORY = {"animals-plants": "식물", "products-health-otc": "약", "products-food-chocolate": "초콜릿"}  # 처음 보는 카테고리는 slug를 그대로 쓴다


def ext(url, text):
    return f'<a href="{h(quote(url, safe=":/?=&%#"))}" rel="noopener">{text}</a>'


def q_url(slug):
    return f"{GR}/q/{slug}"


def categories(questions):
    """[(주소, 이름)]. 여러 질문을 합친 수는 그 질문들의 카테고리로 잇는다. 카테고리는 API 응답에 있는 것만 쓴다."""
    return [(f"{GR}/c/{c}", f"GenRank.com {CATEGORY.get(c, c)} 질문") for c in dict.fromkeys(c for q in questions for c in q["categories"])]


def cat_links(questions):
    """둘째부터는 'GenRank.com'을 되풀이하지 않는다. 줄이 바뀔 때 끝에 가운뎃점이 남지 않게 쉼표로 잇는다."""
    return ", ".join(ext(url, h(text if not i else text.replace("GenRank.com ", ""))) for i, (url, text) in enumerate(categories(questions)))


def src_line(links, weeks):
    """출처와 측정 주 한 줄. 좁으면 두 덩이로 나뉘고, 날짜는 가운데서 끊기지 않는다."""
    return f'<p class="src at"><span>출처: {links}</span> <span class="nb">측정 주 {weeks}</span></p>'


def week_list(weeks):
    """2026-12-06, 12-13, 12-20. 해가 같으면 뒤에서는 뺀다."""
    return ", ".join(w if not i or w[:4] != weeks[i - 1][:4] else w[5:] for i, w in enumerate(weeks))
