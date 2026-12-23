"""판정 계산. 사실은 전부 shared/hazards.json에서 온다. static/judge.js와 결과가 같아야 한다.

place(자세): fall 떨어짐 · tilt 기울어짐(비슷한 종, 되풀이해 먹을 때) · away 치워 두기 · check 포장 확인 · unknown 흐림 · stay 바로 섬
level(까닭): over 넘음 · touch 닿음 · lower 더 적은 양에서 보고 · class 수치는 없지만 같은 계열 · repeat 되풀이하면 보고 · below 기준 아래 · null 수치 미확인 · note 초콜릿 · 식물 status
             varies 제품마다 성분이 다름 · lick 핥거나 씹지 않게 · mild 대체로 가벼운 배탈 · named 이름에 위험한 재료
mg/kg으로 계산하지 않는 이름(kind가 noted)은 동물마다의 판정과 문장을 hazards.json에 적어 두고 그대로 쓴다.
"""
import math
import re
from decimal import ROUND_HALF_UP, Decimal

PET = {"cat": "고양이", "dog": "개"}
RANGE = {"cat": (0.5, 15), "dog": (0.5, 90)}
CHOCO_G = 10  # 초콜릿은 10g을 먹었을 때로 자리를 나눈다(화면에 적는다)
CHOCO_BAR = 100  # 한 판
NOT_OK = "괜찮다는 뜻이 아닙니다."
CALL = "바로 동물병원에 전화하세요."
# 약·초콜릿 항목에서 숫자보다 먼저 읽는 결론. 기준에 닿은 것만 '위험한 양'이라고 쓴다
LEAD = {"over": f"먹었다면 위험한 양이에요. {CALL}", "touch": f"먹었다면 위험한 양이에요. {CALL}",
        "lower": f"기준보다 적어도 증상이 보고된 양이에요. 먹었다면 {CALL}",
        "class": f"기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요. 먹었다면 {CALL}",
        "null": "기준 수치를 확인하지 못했어요. 괜찮다는 뜻이 아니에요.", "below": "기준보다 적은 양이에요. 괜찮다는 뜻이 아니에요."}


def before(item):
    """항목 페이지에서 동물을 고르기 전의 첫 문장. 먹었는지도 모르는 사람에게 전화부터 하라고 하지 않는다."""
    return f"고양이나 개가 먹었다면 위험할 수 있는 {'약' if item['kind'] == 'medicine' else '초콜릿'}이에요. 먹었다면 바로 전화하세요."


# 자세, 목록에 쓰는 짧은 까닭, 문장
PLANT = {
    "toxic": ("fall", "ASPCA 개·고양이 목록 모두에 독성", "ASPCA 개·고양이 목록 모두에 독성으로 올라 있습니다."),
    "toxic_ncsu": ("fall", "NC State가 중간 독성으로 분류, ASPCA도 2025년 글에서 독성", "NC State가 개·고양이에게 중간 독성으로 분류했고, ASPCA도 2025년 글에서 독성 식물로 꼽았습니다."),
    "toxic_aspca": ("fall", "ASPCA가 2025년 글에서 독성으로 꼽음", "ASPCA가 2025년 글에서 이 식물의 속 전체를 독성으로 꼽았습니다."),
    "related": ("tilt", "이 종 자체는 목록에 없음", "이 종은 목록에 없지만, 비슷한 종이 독성으로 올라 있습니다."),
    "not_toxic": ("stay", "ASPCA 개·고양이 목록 모두에 비독성", "ASPCA 개·고양이 목록 모두에 비독성으로 올라 있습니다. 그래도 먹으면 배탈은 날 수 있습니다."),
    "no_record": ("unknown", "찾아본 자료에 없음", f"찾아본 자료에 없습니다. {NOT_OK}"),
}

# 기준 수치가 자료에서 무슨 뜻인지. hazards.json의 note를 짧게 옮긴 말이고, 테스트가 note와 맞는지 본다.
MEAN = {
    ("아세트아미노펜", "cat"): "중독이 흔한 양",
    ("아세트아미노펜", "dog"): "넘으면 급성 증상이 나타날 수 있는 양",
    ("이부프로펜", "cat"): "넘으면 위궤양이 생길 수 있는 양",
    ("이부프로펜", "dog"): "구토·설사·복통이 올 수 있는 양",
    ("나프록센", "cat"): "신장 문제가 보고된 양",
    ("나프록센", "dog"): "구토·토혈·혈변이 보고된 양",
    ("슈도에페드린", "cat"): "증상이 나타나는 양",
    ("슈도에페드린", "dog"): "증상이 나타나는 양",
}
LOW_MEAN = {("아세트아미노펜", "cat"): "증상이 보고된 양"}
MILD = "가벼운 증상이 나타나는 양"  # 개와 초콜릿


# ---------- 글과 숫자 ----------

def polite(text):
    """자료의 '-다'를 화면의 존댓말로만 바꾼다. 내용은 그대로 둔다."""
    for a, b in ((r"(있|없|했|었|았|됐)다(?=\.|$|\()", r"\1습니다"), (r"된다(?=\.|$)", "됩니다"), (r"않는다(?=\.|$)", "않습니다"), (r"아니다(?=\.|$)", "아닙니다"),
                 (r"크다(?=\.|$)", "큽니다"), (r"가능하다(?=\.|$)", "가능합니다"), (r"챙긴다(?=\.|$)", "챙깁니다"), (r"분류한다(?=\.|$)", "분류합니다")):
        text = re.sub(a, b, text)
    return text


def josa(word, pair):
    """josa('1포', '을/를') -> '1포를'. 괄호와 따옴표는 빼고 마지막 글자로 정한다."""
    with_final, without = pair.split("/")
    core = re.sub(r"\([^)]*\)|[’”\"')\s]", "", word)
    c = core[-1:] or "가"
    if "가" <= c <= "힣":
        final = (ord(c) - 0xAC00) % 28
    elif c.isdigit():
        final = {"0": 21, "1": 8, "3": 16, "6": 1, "7": 8, "8": 8}.get(c, 0)
    else:
        final = {"l": 8, "m": 16, "n": 4, "r": 8, "g": 16}.get(c.lower(), 0)
    return word + (without if not final or (with_final == "으로" and final == 8) else with_final)


def num(x):
    return str(int(x)) if x == int(x) else repr(float(x))


def same(x, t):
    return abs(x - t) <= 1e-9 * t


def sig3(x):
    """유효숫자 3자리. 반은 올린다(JS의 toPrecision과 같다)."""
    if x <= 0:
        return 0.0
    d = Decimal(x)
    return float(d.quantize(Decimal(1).scaleb(d.adjusted() - 2), ROUND_HALF_UP))


def mgkg(x, *limits):
    """mg/kg 어림값. 반올림 때문에 기준을 넘거나 못 미친 것처럼 보이면 한 칸 옮긴다."""
    v, step = sig3(x), 10.0 ** (math.floor(math.log10(x)) - 2)
    for t in limits:
        if t is None or same(x, t):
            continue
        if x < t <= v:
            v = sig3(v - step)
        elif v <= t < x:
            v = sig3(v + step)
    return num(v)


def ratio(x):
    """기준에 견준 크기. 1보다 작으면 %, 크면 '약 n배'. 0배로 보이는 일이 없다."""
    if same(x, 1):
        return "100%"
    if x < 1:
        return "1% 미만" if x < 0.01 else f"{max(1, min(99, math.floor(x * 100 + 0.5)))}%"
    return f"약 {num(math.floor(x + 0.5) if x >= 99.95 else math.floor(x * 10 + 0.5) / 10)}배"


def weight_edge(mg, limit):
    """이 몸무게 이하면 기준에 닿는다. 소수 둘째 자리에서 내려서 '이하'가 늘 맞게 한다."""
    return math.floor(mg / limit * 100 + 1e-6) / 100


def gram_edge(limit, kg, mg_per_g):
    """이 양부터 기준에 닿는다. 소수 첫째 자리에서 올려서 '부터'가 늘 맞게 한다."""
    return math.ceil(limit * kg / mg_per_g * 10 - 1e-6) / 10


# ---------- 판정 ----------

def reference(hz):
    note = [s + "." for s in polite(hz["chocolate_note"]["text"]).rstrip(".").split(". ")]
    mg = {}
    for name, v in hz["thresholds_mg_per_kg"].items():
        low, rep, high = v.get("lower_report") or {}, v.get("repeated") or {}, v.get("higher") or {}
        mg[name] = {"cat": v["cat"], "dog": v["dog"],
                    "low": {a: [low[a]["mg_per_kg"], low[a]["text"], LOW_MEAN[name, a]] if low.get(a) else None for a in PET},
                    # 한 번 먹었을 때 더 심한 일이 보고된 양. [mg/kg, 뜻]
                    "high": {a: [high[a]["mg_per_kg"], high[a]["mean"]] if high.get(a) else None for a in PET},
                    # 되풀이해 먹은 경우의 수치는 한 번 먹은 양과 배수로 견주지 않는다. [mg/kg, 문장, 짧은 말]
                    "rep": {a: [rep[a]["mg_per_kg"], polite(rep[a]["text"]), rep[a]["short"]] if rep.get(a) else None for a in PET},
                    "cls": bool(v.get("same_class")),
                    # 원문이 개와 고양이를 나누지 않은 수치에는 이 말을 늘 붙인다
                    "sp": v.get("species_note", ""),
                    "mean": {a: MEAN.get((name, a), "") for a in PET},
                    # 자료가 '넘으면 나타날 수 있다'고 적은 개의 값은, 정확히 같을 때 '넘음'으로 읽지 않는다
                    "over": bool(re.search(rf"개는 {v['dog']}mg/kg을 넘으면", v["note"]))}
    return {"plant": {s: {"place": p, "level": s, "tag": hz["status_label"][s], "why": why, "line": line} for s, (p, why, line) in PLANT.items()},
            "mg": mg,
            "xyl": [hz["thresholds_mg_per_kg"]["자일리톨"]["dog"], hz["thresholds_mg_per_kg"]["자일리톨"]["severe"]["dog"]],
            "xylCat": hz["thresholds_mg_per_kg"]["자일리톨"]["cat_note"],
            "choco": {"perG": hz["chocolate_dog_mg_per_kg"]["mg_per_g_at_100"], **{k: hz["chocolate_dog_mg_per_kg"][k] for k in ("mild", "cardiac", "seizure")},
                      "head": note[0], "rest": " ".join(note[1:])}}


def amount_text(item, n):
    if item["kind"] != "medicine":
        return f"{num(n)}g"
    return item["unit"] if n == 1 else num(n) + item["u"] + (f"({item['vol']}씩)" if item["vol"] else "")


def cacao_text(item):
    """이름에 함량 범위가 있으면 높은 쪽으로 계산했다고 적는다."""
    r = item.get("range")
    return f"카카오 {r[0]}~{r[1]}% 중 높은 {item['cacao']}%로 계산" if r else f"카카오 {item['cacao']}%"


def judge(item, animal, kg, ref, amount=None):
    """item은 build.slim()이 만든 모양. kind가 없으면 hazards에 없는 이름이다."""
    if not item or not item.get("kind"):
        if item and item.get("check"):
            return {"place": "check", "level": "check", "tag": "포장에서 성분 확인", "why": "같은 제품을 찾지 못했거나 여러 가지", "line": item["check"]}
        if item and item.get("choco"):  # 초콜릿 질문의 나머지 이름은 항목마다 판정하지 않는다
            return {"place": "unknown", "level": "unlisted", "tag": "", "why": "초콜릿이라면 위의 안내를 읽어 주세요", "line": ""}
        return {"place": "unknown", "level": "unlisted", "tag": "아직 대조하지 못함", "why": "아직 자료와 대조하지 못함",
                "line": f"이 이름은 아직 자료와 대조하지 못했습니다. {NOT_OK}"}
    kind, who = item["kind"], f"{num(kg)}kg {PET[animal]}"
    if kind == "plant":
        return ref["plant"][item["status"]]
    if kind == "noted":
        return item["say"][animal]
    if kind == "xylitol":
        if animal == "dog":
            low, severe = ref["xyl"]
            return {"place": "fall", "level": "over", "lead": "초콜릿도 자일리톨도 위험해요. 주지 마세요.", "tag": "개에게 위험한 자일리톨", "why": "제품 이름에 자일리톨이 들어 있음",
                    "line": f"제품 이름에 자일리톨이 들어 있습니다. 개는 약 {low}mg/kg을 넘으면 저혈당과 관련되고, {severe}mg/kg을 넘으면 일부 개에게 심한 간 손상이 올 수 있습니다. 이 제품의 함량은 확인하지 못했습니다."}
        return {"place": "away", "level": "note", "lead": "초콜릿이라 고양이에게도 주지 마세요.", "tag": "초콜릿이라 치워 두기", "why": "초콜릿이라 고양이에게도 주면 안 됨",
                "line": f"{ref['xylCat']} {ref['choco']['rest']}"}
    if kind == "chocolate":
        g = CHOCO_G if amount is None else amount
        if animal == "cat":
            return {"place": "away", "level": "note", "lead": "고양이에게 주지 마세요.", "tag": "초콜릿, 치워 두기", "why": f"{cacao_text(item)}, 고양이의 기준 수치는 확인하지 못함",
                    "line": f"{cacao_text(item)}{'한' if item.get('range') else ''} 초콜릿입니다. 고양이에게 주지 마세요. 고양이의 기준 수치를 확인하지 못했습니다. {NOT_OK}"}
        dose, c = g * item["mgg"] / kg, ref["choco"]
        name, limit = next(((n, c[k]) for n, k in (("발작이 나타나는 양", "seizure"), ("심장 증상이 나타나는 양", "cardiac"), (MILD, "mild"))
                            if dose >= c[k] or same(dose, c[k])), (MILD, c["mild"]))
        r, edge = dose / limit, gram_edge(c["mild"], kg, item["mgg"])
        hit = r >= 1 or same(r, 1)
        state = "에 닿습니다" if same(r, 1) else f"의 {ratio(r)}입니다"
        level = ("touch" if same(r, 1) else "over") if hit else "below"
        return {"place": "fall" if hit else "away", "level": level, "lead": LEAD[level],
                "tag": f"{num(edge)}g부터 기준", "why": f"{cacao_text(item)}, {who}는 {num(edge)}g부터 {MILD}",
                "line": f"{cacao_text(item) + '하면' if item.get('range') else cacao_text(item) + '로 어림하면'} {who}에게 {num(g)}g은 {mgkg(dose, c['mild'], c['cardiac'], c['seizure'])}mg/kg, {name}({limit}mg/kg){state}. {num(edge)}g부터 {MILD}에 닿습니다."
                        + ("" if hit else f" 기준보다 적어도 {NOT_OK}")}

    n = 1 if amount is None else amount
    best, lines, why, short = (-1, 0, ""), [], [], ""
    for name, one in item["mg"].items():
        dose, t = one * n / kg, ref["mg"][name]
        th, low, rep, high, mean = t[animal], t["low"][animal], t["rep"][animal], t["high"][animal], t["mean"][animal]
        again = f" {rep[1]}" if rep else ""
        head = f"{who}가 {item['product']} {josa(amount_text(item, n), '을/를')} 먹으면 {name} {mgkg(dose, th, low and low[0], high and high[0])}mg/kg"
        why.append(f"{name} {num(one)}mg, {who}에게 {mgkg(one / kg, th, low and low[0], high and high[0])}mg/kg")
        reported = f" {re.sub('있음$', '있습니다', low[1])}." if low else ""
        if high and (dose > high[0] or same(dose, high[0])):
            reported += f" {high[1]}({high[0]}mg/kg)" + ("에 닿습니다." if same(dose, high[0]) else f"의 {ratio(dose / high[0])}입니다.")
        if th is None and t["cls"]:
            rank, level, line = 2, "class", f"{head}입니다. {PET[animal]} 기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요. {NOT_OK}"
        elif th is None:
            rank, level, line = 1, "null", f"{head}입니다. 이 동물의 기준 수치를 확인하지 못했습니다. {NOT_OK}"
        elif same(dose, th):
            touch = " 정확히 같은 양이라, 넘음이 아니라 닿음으로 적었습니다." if t["over"] and animal == "dog" else ""
            rank, level, line = 4, "touch", f"{head}, {mean}({th}mg/kg)에 닿습니다.{touch}{reported}"
        elif dose > th:
            rank, level, line = 4, "over", f"{head}, {mean}({th}mg/kg)의 {ratio(dose / th)}입니다.{reported}"
        elif low and (dose > low[0] or same(dose, low[0])):
            rank, level, line = 3, "lower", f"{head}, {mean}({th}mg/kg)의 {ratio(dose / th)}입니다. 하지만 더 적은 양에서도 증상 보고가 있습니다.{reported}"
        elif rep and rep[0] and (dose > rep[0] or same(dose, rep[0])):
            rank, level, line = 1, "repeat", f"{head}, 한 번에 {mean}({th}mg/kg)의 {ratio(dose / th)}입니다. 한 번 기준보다 적지만{again} {NOT_OK}"
            short = rep[2]
        else:
            rank, level, line = 0, "below", f"{head}, {mean}({th}mg/kg)의 {ratio(dose / th)}입니다.{again} 기준보다 낮아도 {NOT_OK}"
        lines.append(line + (f" {t['sp']}" if t["sp"] else ""))
        best = max(best, (rank, dose / th if th else 0, level))
    _, top, level = best
    again = f"한 번 기준보다 적지만, 되풀이해 먹으면 {short} 보고"
    tag = {"over": f"기준의 {ratio(top)}", "touch": "기준에 닿음", "lower": "더 적은 양에서도 증상 보고",
           "class": "기준 수치는 없지만 같은 계열이라 위험할 수 있음", "repeat": again, "null": "기준 수치 미확인", "below": f"기준의 {ratio(top)}"}[level]
    return {"place": "tilt" if level == "repeat" else "away" if level in ("below", "null") else "fall", "level": level,
            "lead": LEAD.get(level) or f"{again}가 있어요. 괜찮다는 뜻이 아니에요.", "tag": tag,
            "why": f"{item['product'] + ' ' if item.get('short') else ''}{amount_text(item, 1)}에 " + ", ".join(why), "line": " ".join(lines + ([item["also"]] if item.get("also") else []))}


def against(item, animal, kg, ref, amount=None):
    """먹은 양을 자료의 양과 하나씩 견준다. [{name, dose, cells: [[뜻, 기준 mg/kg, 크기]], more}]. 견줄 수치가 없으면 cells가 빈다.
    more는 배수로 견주지 않는 말이다: 되풀이해 먹은 경우, 수치 없는 같은 계열 약."""
    def cell(mean, limit, dose):
        return [mean, limit, "닿음" if same(dose, limit) else ratio(dose / limit)]

    if item["kind"] == "chocolate" and animal == "dog":
        dose, c = (CHOCO_G if amount is None else amount) * item["mgg"] / kg, ref["choco"]
        return [{"name": "메틸잔틴", "dose": mgkg(dose, c["mild"], c["cardiac"], c["seizure"]),
                 "cells": [cell(n, c[k], dose) for n, k in (("가벼운 증상", "mild"), ("심장 증상", "cardiac"), ("발작", "seizure"))], "more": ""}]
    out = []
    for name, one in item.get("mg", {}).items():
        dose, t = one * (1 if amount is None else amount) / kg, ref["mg"][name]
        th, low, rep, high = t[animal], t["low"][animal], t["rep"][animal], t["high"][animal]
        more = "" if th and dose >= th * (1 - 1e-9) else rep[1] if rep else ""
        if th is None:
            more = f"{PET[animal]} 기준 수치는 없지만 같은 계열 약이라 위험할 수 있어요." if t["cls"] else f"{PET[animal]}의 기준 수치를 확인하지 못했어요. 괜찮다는 뜻이 아니에요."
        out.append({"name": name, "dose": mgkg(dose, th, low and low[0], high and high[0]),
                    "cells": ([cell(t["mean"][animal], th, dose)] if th else []) + ([cell(high[1], high[0], dose)] if high else []) + ([cell(low[2], low[0], dose)] if low else []), "more": more})
    return out


def hits(j):
    """'걸리는 것'에 세는 판정. 기준 아래, 되풀이해 먹을 때만의 보고, 비독성, 대체로 가벼운 배탈, 대조하지 못한 이름은 세지 않는다.
    제품에 따라 위험한 성분이 든 이름과 핥거나 씹지 않게 둘 약은 센다."""
    return j["place"] == "fall" or j["level"] in ("related", "null", "note", "varies", "lick")
