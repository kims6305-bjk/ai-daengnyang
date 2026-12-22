"""표기 규칙. 이름 찾기(static/site.js), 손님의 첫 식물, 독성 자료와 잇기가 모두 이 표를 쓴다."""

# 앞의 것을 뒤의 것으로 바꿔 놓고 견준다.
SPELL = [["쵸", "초"], ["콜렛", "콜릿"], ["tylenol", "타이레놀"], ["advil", "애드빌"], ["brufen", "부루펜"], ["브루펜", "부루펜"],
         ["geworin", "게보린"], ["theraflu", "테라플루"], ["naxen", "낙센"], ["이지앤", "이지엔"],
         ["산세비에리아", "산세베리아"], ["산세베이라", "산세베리아"], ["스파티필룸", "스파티필름"], ["스파티필럼", "스파티필름"],
         ["안스리움", "안시리움"], ["쉐플레라", "셰플레라"], ["벵갈", "뱅갈"], ["monstera", "몬스테라"], ["pachira", "파키라"], ["ivy", "아이비"],
         ["chocolate", "초콜릿"], ["dark", "다크"], ["lindt", "린트"], ["excellence", "엑설런스"], ["엑셀런스", "엑설런스"],
         ["ghirardelli", "기라델리"], ["godiva", "고디바"], ["bouchard", "부샤드"], ["callebaut", "깔리바우트"], ["칼리바우트", "깔리바우트"],
         ["valrhona", "발로나"], ["vivani", "비바니"], ["xylitol", "자일리톨"]]


def canon(text):
    """띄어쓰기와 대소문자를 지우고 흔한 다른 표기를 한 가지로 모은다. static/site.js의 canon()과 같다."""
    text = "".join(text.lower().split())
    for a, b in SPELL:
        text = text.replace(a, b)
    return text


def lookup(items):
    """답에 나온 이름 -> 항목 id. 식물은 표기만 다른 이름도 잇는다. 약과 초콜릿은 제품이 달라질 수 있어 글자 그대로만 잇는다."""
    return {**{("plant", canon(n)): i["id"] for i in items if i["kind"] == "plant" for n in i["names"]}, **{n: i["id"] for i in items for n in i["names"]}}


def key_of(by_name, name, slug):
    return by_name.get(name) or by_name.get(("plant", canon(name))) or slug
