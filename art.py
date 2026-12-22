"""직접 그린 SVG. symbol로 한 번 넣고 use로 쓴다. 식물은 속마다 잎 모양을 다르게 그린다."""
import math

INK = "#15241d"
LEAF, LEAF2, LEAF3, VEIN = "#1c6b45", "#3c9a62", "#7cbf6b", "#bfe0b4"
POT = '<path d="M20 42h24l-3 19a3 3 0 0 1-3 2H26a3 3 0 0 1-3-2z" fill="var(--pot,#fff)"/><path d="M18 39h28v6H18z" fill="var(--pot,#fff)"/><path d="M19 45h26l-.4 2H19.4z" fill="#15241d" opacity=".18"/>'


def r(x):
    return f"{x:.1f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(x) < 0.05 else f"{x:.1f}".rstrip("0").rstrip(".")


def put(x, y, a, inner):
    return f'<g transform="translate({r(x)} {r(y)})rotate({r(a)})">{inner}</g>'


def leaf(x, y, a, n, w, fill, rib=VEIN):
    """(x, y)에서 a도 방향(0이 위)으로 뻗는 길이 n의 뾰족한 잎."""
    d = f"M0 0C{r(w)} {r(-.25 * n)} {r(.8 * w)} {r(-.75 * n)} 0 {r(-n)}C{r(-.8 * w)} {r(-.75 * n)} {r(-w)} {r(-.25 * n)} 0 0z"
    vein = f'<path d="M0 {r(-.1 * n)}V{r(-.82 * n)}" stroke="{rib}" stroke-width=".9"/>' if rib else ""
    return put(x, y, a, f'<path d="{d}" fill="{fill}"/>{vein}')


def heart(x, y, a, s, fill, rib=VEIN):
    d = f"M0 0C{r(.25 * s)} {r(.28 * s)} {r(.72 * s)} {r(.1 * s)} {r(.6 * s)} {r(-.35 * s)}C{r(.5 * s)} {r(-.75 * s)} {r(.15 * s)} {r(-.95 * s)} 0 {r(-1.2 * s)}C{r(-.15 * s)} {r(-.95 * s)} {r(-.5 * s)} {r(-.75 * s)} {r(-.6 * s)} {r(-.35 * s)}C{r(-.72 * s)} {r(.1 * s)} {r(-.25 * s)} {r(.28 * s)} 0 0z"
    vein = f'<path d="M0 0V{r(-.95 * s)}" stroke="{rib}" stroke-width="1"/>' if rib else ""
    return put(x, y, a, f'<path d="{d}" fill="{fill}"/>{vein}')


def curve(p, t):
    (x0, y0), (x1, y1), (x2, y2) = p
    x, y = ((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in ((x0, x1, x2), (y0, y1, y2)))
    dx, dy = (2 * (1 - t) * (b - a) + 2 * t * (c - b) for a, b, c in ((x0, x1, x2), (y0, y1, y2)))
    return x, y, math.degrees(math.atan2(dx, -dy))


def stem(p, w=1.8, color=LEAF):
    (x0, y0), (x1, y1), (x2, y2) = p
    return f'<path d="M{r(x0)} {r(y0)}Q{r(x1)} {r(y1)} {r(x2)} {r(y2)}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'


def feather(p, n, long, fill):
    """야자 잎: 휘어진 줄기 양쪽에 가는 잎이 줄지어 달린다."""
    d = ""
    for i in range(1, n + 1):
        t = .22 + .78 * i / n
        x, y, a = curve(p, t)
        size = long * (1 - .55 * abs(t - .55) / .45)
        for side in (-48, 48):
            b = math.radians(a + side)
            d += f"M{r(x)} {r(y)}l{r(size * math.sin(b))} {r(-size * math.cos(b))}"
    return stem(p, 1.5) + f'<path d="{d}" stroke="{fill}" stroke-width="2" stroke-linecap="round" fill="none"/>'


def paired(p, n, long, w, fills):
    """금전수: 굵은 줄기에 도톰한 잎이 마주난다."""
    out = stem(p, 2.4)
    for i in range(1, n + 1):
        x, y, a = curve(p, .2 + .75 * i / n)
        out += "".join(leaf(x, y, a + s, long, w, fills[i % 2], None) for s in (-52, 52))
    x, y, a = curve(p, 1)
    return out + leaf(x, y, a, long, w, fills[0], None)


def split(x, y, a, s, fill):
    """몬스테라: 깊게 갈라진 잎."""
    right = [(3, 3), (10, 3), (13, -2), (5, -5), (14.500, -7), (14.500, -11), (5, -11), (13, -15), (11, -19), (4, -16), (7, -23), (3, -26)]
    pts = [(0, 0)] + right + [(0, -28)] + [(-px, py) for px, py in reversed(right)]
    d = "M" + "L".join(f"{r(px * s)} {r(py * s)}" for px, py in pts) + "z"
    return put(x, y, a, f'<path d="{d}" fill="{fill}" stroke="{fill}" stroke-width="2" stroke-linejoin="round"/><path d="M0 0V{r(-24 * s)}" stroke="{VEIN}" stroke-width="1.100"/>')


def bloom(x, y, s, color="#fff", middle="#c2371f"):
    petals = "".join(f'<ellipse cx="0" cy="{r(-.62 * s)}" rx="{r(.42 * s)}" ry="{r(.6 * s)}" transform="rotate({72 * i})"/>' for i in range(5))
    return f'<g transform="translate({r(x)} {r(y)})"><g fill="{color}" stroke="#d58a98" stroke-width=".5">{petals}</g><circle r="{r(.3 * s)}" fill="{middle}"/></g>'


CROWN = [(20, 22, 35), (45, 19, -35), (32, 12, 0), (23, 12, 50), (42, 9, -50), (32, 23, 90), (50, 28, -70), (14, 30, 70), (38, 28, 60), (25, 29, -60)]


def tree(size=7, extra="", fills=(LEAF, LEAF2)):
    dots = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{size + 1.500}" ry="{r(size * .62)}" transform="rotate({a} {x} {y})" fill="{fills[i % 2]}"/>' for i, (x, y, a) in enumerate(CROWN))
    return f'<path d="M32 42V20M32 35l-8-8M32 31l9-9" stroke="#6b4a2f" stroke-width="2.600" stroke-linecap="round" fill="none"/>{dots}{extra}'


def berries(color, size=2.4):
    return "".join(f'<circle cx="{x}" cy="{y}" r="{size}" fill="{color}"/>' for x, y in ((18, 27), (28, 18), (41, 16), (47, 25), (36, 27), (25, 9)))


def tufts(points):
    """드라세나: 줄기 끝에 가늘고 긴 잎이 폭포처럼 모인다."""
    out = ""
    for x, y, n in points:
        out += f'<path d="M32 42L{x} {y}" stroke="#8a6a48" stroke-width="3" stroke-linecap="round"/>'
        for i, a in enumerate((-115, 112, -85, 82, -55, 52, -26, 24, 0)):
            out += leaf(x, y, a, n * (1 if abs(a) > 30 else .9), 2.6, (LEAF, LEAF2)[i % 2], None)
    return out


HEAD_CAT = '<path d="M27 40C26 24 27 10 31 5c5 1 13 8 18 14 7-2 15-2 22 0C76 13 84 6 89 5c4 5 5 19 4 35 0 17-14 27-33 27S27 57 27 40z" fill="#1b211f"/><path d="M33 13c4 2 8 6 11 10-4 2-7 4-9 8-2-5-3-12-2-18zM87 13c-4 2-8 6-11 10 4 2 7 4 9 8 2-5 3-12 2-18z" fill="#e79aa0"/><path d="M60 42c4 0 5 5 9 8 3 3 1 11-9 11s-12-8-9-11c4-3 5-8 9-8z" fill="#fff"/>'
HEAD_DOG = '<path d="M60 8c21 0 33 13 33 31 0 20-14 32-33 32S27 59 27 39C27 21 39 8 60 8z" fill="#c98a3c"/><path d="M60 8c5 0 8 9 8 20 0 8 14 12 14 25 0 12-10 18-22 18s-22-6-22-18c0-13 14-17 14-25 0-11 3-20 8-20z" fill="#fff"/><path d="M38 12C22 8 10 20 10 40c0 13 5 22 12 22 9 0 12-13 13-25 1-9 5-16 10-20-2-3-4-4-7-5zM82 12c16-4 28 8 28 28 0 13-5 22-12 22-9 0-12-13-13-25-1-9-5-16-10-20 2-3 4-4 7-5z" fill="#7a4a1e"/>'

SYMBOLS = {
    # 산세베리아: 곧게 선 칼 모양 잎과 노란 테두리
    "spear": f'''<path d="M31 41C24 28 24 14 28 3c5 10 7 24 5 38z" fill="{LEAF}"/><path d="M27 41C17 32 14 21 15 11c8 6 14 18 14 30z" fill="{LEAF2}"/><path d="M35 41c0-13 5-24 14-31 1 11-3 23-11 31z" fill="{LEAF2}"/><path d="M29 41C24 28 24 14 28 3M27 41C17 32 14 21 15 11M38 41c8-8 12-20 11-31" fill="none" stroke="#e9d77a" stroke-width="1.700" stroke-linecap="round"/><path d="M27 14l4 1M26 21l6 1M27 28l6 1M18 20l4 0M20 27l5 0M46 19l-4 0M44 27l-5 0" stroke="{VEIN}" stroke-width="1"/>''',
    # 스투키: 둥근 막대 같은 잎
    "rod": "".join(f'<path d="M{x0} 42L{x1} {y1}" stroke="{c}" stroke-width="5" stroke-linecap="round"/><path d="M{x0 - 1} 40L{x1 - 1} {y1 + 1}" stroke="{VEIN}" stroke-width=".9"/>' for x0, x1, y1, c in ((26, 13, 16, LEAF2), (39, 51, 14, LEAF2), (29, 23, 6, LEAF), (36, 42, 5, LEAF), (32, 32, 12, LEAF2))),
    # 금전수: 통통한 잎이 마주난 줄기
    "zz": paired([(30, 41), (22, 24), (8, 14)], 4, 9, 4.500, (LEAF, LEAF2)) + paired([(34, 41), (42, 24), (56, 15)], 4, 9, 4.500, (LEAF2, LEAF)) + paired([(32, 41), (30, 22), (33, 11)], 4, 9.500, 4.500, (LEAF, LEAF2)),
    # 아레카야자: 노란 줄기 여러 대 위로 높이 휘어지는 깃 모양 잎
    "areca": "".join(f'<path d="M{x0} 42Q{x0} 32 {x1} {y1}" stroke="#cdb24a" stroke-width="2.600" fill="none"/>' for x0, x1, y1 in ((28, 24, 23), (32, 32, 19), (36, 40, 23)))
    + "".join(feather(p, 7, n, c) for p, n, c in (([(24, 24), (14, 12), (3, 27)], 8, LEAF2), ([(40, 24), (50, 12), (61, 27)], 8, LEAF2), ([(25, 23), (22, 7), (9, 8)], 8, LEAF), ([(39, 23), (42, 7), (55, 8)], 8, LEAF), ([(32, 20), (33, 12), (30, 3)], 7, LEAF3))),
    # 테이블야자: 화분에서 바로 갈라지는 낮고 촘촘한 잎
    "parlor": "".join(feather(p, 5, n, c) for p, n, c in (([(30, 42), (20, 35), (9, 37)], 9, LEAF), ([(34, 42), (44, 35), (55, 37)], 9, LEAF), ([(30, 42), (24, 27), (14, 25)], 9, LEAF2), ([(34, 42), (40, 27), (50, 25)], 9, LEAF2), ([(31, 42), (29, 28), (25, 17)], 9, LEAF3), ([(33, 42), (35, 28), (40, 17)], 9, LEAF3))),
    # 켄차야자: 긴 자루 끝에서 처지는 성긴 잎
    "kentia": "".join(feather(p, 6, n, c) for p, n, c in (([(31, 42), (25, 2), (9, 20)], 13, LEAF2), ([(33, 42), (39, 2), (55, 20)], 13, LEAF2), ([(32, 42), (32, 14), (32, 8)], 12, LEAF))),
    # 멕시코소철: 짧고 굵은 밑동과 두꺼운 타원 잎
    "cycad": '<ellipse cx="32" cy="38" rx="8" ry="6" fill="#8a6a48"/><path d="M26 36l12 4M38 36l-12 4" stroke="#5b3d22" stroke-width="1"/>' + "".join(paired(p, 4, 9, 4.500, (LEAF, LEAF2)) for p in ([(32, 36), (20, 26), (6, 32)], [(32, 36), (44, 26), (58, 32)], [(32, 35), (24, 16), (15, 12)], [(32, 35), (40, 16), (49, 12)])),
    # 몬스테라: 갈라진 큰 잎
    "monstera": stem([(32, 41), (28, 34), (18, 28)]) + stem([(32, 41), (36, 32), (47, 26)]) + stem([(32, 41), (32, 32), (32, 24)]) + split(19, 29, -48, .8, LEAF2) + split(46, 27, 46, .82, LEAF) + split(32, 27, -2, .92, LEAF2),
    # 극락조, 여인초: 긴 자루 끝의 노 모양 잎
    "paddle": "".join(stem([(32, 41), ((32 + x) / 2, 32), (x, y)], 2.2) + leaf(x, y, a, n, 8, c) for x, y, a, n, c in ((20, 29, -42, 22, LEAF2), (44, 29, 42, 22, LEAF2), (26, 24, -14, 23, LEAF), (38, 24, 16, 23, LEAF))),
    # 알로카시아: 화살촉 잎과 흰 잎맥
    "arrow": "".join(stem([(32, 41), (x, 36), (x, y)], 2) + put(x, y, a, f'<path d="M0 -4L7 7C10 -2 8 -14 0 -24C-8 -14 -10 -2 -7 7z" fill="{c}"/><path d="M0 -4V-20M0 -5L5 2M0 -5L-5 2M0 -10L5.500 -9M0 -10L-5.500 -9M0 -15L4 -15M0 -15L-4 -15" stroke="#eaf5e4" stroke-width="1.100"/>') for x, y, a, c in ((17, 27, -30, LEAF), (47, 27, 30, LEAF), (32, 25, 0, LEAF2))),
    # 아글라오네마: 얼룩진 넓은 잎
    "aglao": "".join(leaf(32, 41, a, n, 8, c, "#eaf5e4") + put(32, 41, a, f'<path d="M2 {-n * .35:.1f}l2 -5M-2 {-n * .45:.1f}l-2 -5M2 {-n * .6:.1f}l1.500 -4" stroke="#d3ecc8" stroke-width="2" stroke-linecap="round"/>') for a, n, c in ((-72, 26, LEAF2), (72, 26, LEAF2), (-38, 33, LEAF), (38, 33, LEAF), (0, 37, LEAF2))),
    # 드라세나, 행운목
    "tuft": tufts([(24, 21, 18), (41, 15, 17)]),
    # 스킨답서스: 화분 밖으로 늘어지는 하트 잎
    "pothos": stem([(28, 40), (8, 26), (10, 56)]) + stem([(36, 40), (58, 28), (54, 52)]) + "".join(heart(*v) for v in ((23, 33, -30, 12, LEAF2, "#f1e9a0"), (41, 33, 28, 12, LEAF, "#f1e9a0"), (32, 29, 0, 14, LEAF2, "#f1e9a0"), (14, 38, -120, 10, LEAF, "#f1e9a0"), (9, 48, 170, 10, LEAF2, "#f1e9a0"), (51, 38, 130, 10, LEAF2, "#f1e9a0"), (55, 47, 185, 11, LEAF, "#f1e9a0"))),
    # 아이비: 끝이 여러 갈래인 작은 잎
    "ivy": stem([(28, 40), (8, 30), (9, 60)]) + stem([(36, 40), (58, 30), (55, 58)]) + stem([(32, 40), (26, 20), (36, 10)]) + "".join(put(x, y, a, f'<path d="M0 0L5 1.500 4.500 -3 9 -6 4 -7.500 0 -14 -4 -7.500 -9 -6 -4.500 -3 -5 1.500z" fill="{c}" stroke="{c}" stroke-linejoin="round"/><path d="M0 0V-10M0 -3L5 -5.500M0 -3L-5 -5.500" stroke="{VEIN}" stroke-width=".8"/>') for x, y, a, c in ((24, 35, -40, LEAF), (41, 34, 40, LEAF2), (30, 26, -15, LEAF2), (36, 15, 20, LEAF), (13, 38, -110, LEAF2), (9, 50, 190, LEAF), (52, 38, 110, LEAF), (55, 49, 170, LEAF2))),
    # 호야: 늘어진 줄기에 도톰한 타원 잎과 둥근 꽃송이
    "hoya": "".join(paired(p, 4, 9, 5, (LEAF, LEAF2)) for p in ([(28, 40), (10, 20), (9, 48)], [(36, 40), (54, 20), (55, 48)], [(32, 40), (30, 26), (32, 17)])) + "".join(f'<circle cx="{x}" cy="{y}" r="2.200" fill="#f3bcc4" stroke="#c2371f" stroke-width=".6"/>' for x, y in ((28, 35), (32, 33), (36, 35), (30, 38), (34, 38))),
    # 박쥐란: 사슴뿔 잎
    "antler": "".join(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>' for d, c in (("M30 40C18 34 14 26 12 12M16 26L5 20M13 18L20 7", LEAF2), ("M34 40C46 34 50 26 52 12M48 26L59 20M51 18L44 7", LEAF2), ("M32 40V22M32 24L25 14M32 24L39 14", LEAF))) + f'<ellipse cx="32" cy="38" rx="13" ry="7" fill="{LEAF3}"/>',
    # 스파티필름: 흰 불염포
    "peace": "".join(leaf(32, 41, a, n, 6, c) for a, n, c in ((-78, 25, LEAF), (78, 25, LEAF), (-48, 28, LEAF2), (48, 28, LEAF2), (-18, 24, LEAF), (18, 24, LEAF))) + stem([(31, 41), (28, 26), (22, 18)], 1.600, LEAF2) + stem([(33, 41), (36, 24), (43, 14)], 1.600, LEAF2) + "".join(leaf(x, y, a, 18, 8, "#fff", None) + put(x, y, a, '<path d="M0 -3V-11" stroke="#d99a1c" stroke-width="2.600" stroke-linecap="round"/>') for x, y, a in ((22, 19, -22), (43, 16, 20))),
    # 안시리움: 붉은 하트 불염포
    "anthurium": heart(24, 34, -62, 15, LEAF) + heart(40, 34, 62, 15, LEAF) + heart(32, 34, 0, 14, LEAF2) + "".join(stem([(32, 41), (32, 28), (x, y)], 1.600, LEAF2) + heart(x, y, a, 11, "#c2371f", None) + put(x, y, a, '<path d="M0 -2V-10" stroke="#f2c53d" stroke-width="2.400" stroke-linecap="round"/>') for x, y, a in ((18, 17, -30), (45, 16, 28))),
    # 호접란: 휘어진 꽃대에 나비 같은 꽃
    "orchid": leaf(31, 41, -74, 24, 6, LEAF) + leaf(33, 41, 74, 24, 6, LEAF2) + leaf(32, 41, -40, 17, 5, LEAF2) + '<path d="M32 41C30 18 34 6 54 14" fill="none" stroke="#3c9a62" stroke-width="1.700"/>' + "".join(bloom(x, y, 6.600) for x, y in ((31, 25), (34, 14), (44, 9), (54, 16))),
    # 군자란: 부채꼴 잎과 주황 꽃송이
    "clivia": "".join(leaf(32, 41, a, 30, 4, c) for a, c in ((-80, LEAF), (80, LEAF), (-60, LEAF2), (60, LEAF2), (-40, LEAF), (40, LEAF))) + stem([(32, 41), (32, 28), (32, 18)], 2.600, LEAF2) + "".join(leaf(32, 19, a, 14, 4, "#e2702a", "#f2c53d") for a in (-75, -45, -15, 15, 45, 75)),
    # 고무나무: 줄기에 어긋난 크고 윤나는 잎
    "rubber": '<path d="M32 42C31 30 33 18 32 8" stroke="#6b4a2f" stroke-width="2.400" fill="none"/>' + "".join(leaf(32, y, a, n, 8.500, c) for y, a, n, c in ((36, -68, 25, LEAF), (34, 66, 25, LEAF2), (26, -58, 23, LEAF2), (23, 56, 23, LEAF), (15, -40, 17, LEAF), (14, 42, 17, LEAF2), (12, 2, 12, LEAF2))),
    # 뱅갈고무나무: 외줄기 위에 둥글게 모인 연둣빛 잎
    "bengal": '<path d="M32 42V22" stroke="#8a6a48" stroke-width="3.400"/>' + "".join(leaf(32, 24, a, n, 7, c, "#f1e9a0") for a, n, c in ((-112, 19, LEAF2), (112, 19, LEAF3), (-82, 23, LEAF3), (82, 23, LEAF2), (-52, 24, LEAF2), (52, 24, LEAF3), (-22, 23, LEAF3), (22, 23, LEAF2), (0, 15, LEAF2))),
    # 고무나무류: 줄기 여러 대에 작은 잎이 빽빽한 덤불
    "ficus": "".join(f'<path d="M32 42L{x} {y}" stroke="#6b4a2f" stroke-width="2"/>' + "".join(leaf(32 + (x - 32) * k, 42 + (y - 42) * k, a + d, 11, 5, c, None) for k, d, c in ((.45, -62, LEAF), (.6, 62, LEAF2), (.78, -52, LEAF2), (.9, 52, LEAF), (1, 0, LEAF2))) for x, y, a in ((13, 22, -42), (51, 22, 42), (25, 12, -12), (40, 12, 14))),
    # 떡갈고무나무: 굵은 줄기 위에 물결치는 잎
    "fiddle": '<path d="M32 42V16" stroke="#6b4a2f" stroke-width="3"/>' + "".join(put(32, y, a, f'<path d="M0 0C5 -3 5 -7 4 -9C10 -12 11 -20 0 -23C-11 -20 -10 -12 -4 -9C-5 -7 -5 -3 0 0z" fill="{c}"/><path d="M0 -2V-20M0 -12l5 -3M0 -12l-5 -3" stroke="{VEIN}" stroke-width=".9"/>') for y, a, c in ((29, -80, LEAF), (29, 80, LEAF2), (24, -48, LEAF2), (24, 48, LEAF), (23, 0, LEAF2))),
    # 파키라: 땋은 줄기와 손바닥 잎
    "pachira": '<path d="M29 42C35 37 27 33 33 28S28 22 32 18M35 42C29 37 37 33 31 28S36 22 32 18" stroke="#8a6a48" stroke-width="2.600" fill="none"/>' + "".join(leaf(x, y, a + d, 13, 4, c, None) for x, y, a, c in ((18, 18, -40, LEAF2), (46, 18, 40, LEAF2), (32, 14, 0, LEAF)) for d in (-88, -44, 0, 44, 88)) + stem([(32, 19), (24, 20), (18, 18)], 1.600) + stem([(32, 19), (40, 20), (46, 18)], 1.600),
    # 벤자민, 셰플레라, 올리브 같은 둥근 수형
    "tree": tree(),
    "citrus": tree(6.500, berries("#ee9a22", 3.800)),
    "berry": tree(6.500, berries("#c2371f", 2.800)),
    # 율마: 원뿔 수형
    "cone": f'<path d="M32 42v-5" stroke="#6b4a2f" stroke-width="3"/><path d="M32 2C36 10 46 26 46 34c0 5-28 5-28 0C18 26 28 10 32 2z" fill="{LEAF3}"/><path d="M32 8l-3 7M35 14l-3 6M27 20l-2 6M38 22l-3 6M31 25l-2 7M24 29l-1 5M41 29l-1 5" stroke="{LEAF2}" stroke-width="1.800" stroke-linecap="round"/>',
    # 비운 자리에 남는 것: 화분 자국과 흙, 상자 자국. 바닥선은 y=63
    "soil": '<path d="M22 61.500h21" stroke="#5b3d22" stroke-width="3" stroke-linecap="round" opacity=".28"/><path d="M26 63c1-4 5-5 8-3 3-2 6 0 7 3z" fill="#5b3d22"/><g fill="#5b3d22"><circle cx="17" cy="61.500" r="1.500"/><circle cx="21" cy="60" r="1"/><circle cx="46" cy="61.500" r="1.700"/><circle cx="51" cy="62" r="1"/></g>',
    "dust": '<path d="M17 63v-3M47 63v-3" stroke="#5b3d22" stroke-width="1.500" stroke-linecap="round"/><path d="M19 62h26" stroke="#5b3d22" stroke-width="1.800" stroke-dasharray="3 3"/>',
    # 항목 페이지 바닥에 쏟아진 것
    "spillbox": f'<g fill="#fff" stroke="{INK}" stroke-width="1.500">' + "".join(f'<rect x="-7" y="-4" width="14" height="8" rx="4" transform="translate({x} {y})rotate({a})"/>' for x, y, a in ((12, 40, -20), (33, 48, 12), (17, 56, 34), (50, 40, -38), (47, 58, 4))) + "</g>",
    "spillbottle": '<path d="M2 52c4-9 20-10 30-7 12-3 27 0 29 7 1 8-14 10-28 8C18 63 1 61 2 52z" fill="#8f4f1c"/><path d="M12 51c5-3 12-3 17-1" stroke="#fff" opacity=".5" stroke-width="2.200" stroke-linecap="round" fill="none"/>',
    "spillsachet": f'<path d="M4 60c5-10 14-7 20-13 8-3 12 5 20 5 9 1 15 4 17 8z" fill="#fff" stroke="{INK}" stroke-width="1.200"/><g fill="{INK}"><circle cx="19" cy="55" r="1"/><circle cx="29" cy="53" r="1"/><circle cx="39" cy="57" r="1"/></g>',
    "spillbar": "".join(f'<g transform="translate({x} {y})rotate({a})"><rect x="-7" y="-7" width="14" height="14" fill="#4b2a18"/><rect x="-4.500" y="-4.500" width="9" height="9" fill="#6d4027"/></g>' for x, y, a in ((13, 46, -14), (34, 54, 22), (52, 44, 8))),
    # 약 상자, 병, 포, 초콜릿
    "box": f'''<path d="M12 18h34v45H12z" fill="#fff"/><path d="M46 18l7 5v40h-7z" fill="#b9c7c0"/><path d="M12 18h34v14H12z" fill="var(--pot,#c2371f)"/><path d="M17 38h17M17 43h12" stroke="{INK}" stroke-width="2.200" stroke-linecap="round"/><g fill="#dfe8e3" stroke="{INK}" stroke-width="1.200"><rect x="17" y="49" width="10" height="6" rx="3"/><rect x="30" y="49" width="10" height="6" rx="3"/></g><path d="M18 25h14" stroke="#fff" stroke-width="3" stroke-linecap="round"/>''',
    "bottle": f'''<path d="M26 6h12v9H26z" fill="var(--pot,#c2371f)"/><path d="M27 15h10v6c6 3 8 6 8 12v27a3 3 0 0 1-3 3H22a3 3 0 0 1-3-3V33c0-6 2-9 8-12z" fill="#7a4a1e"/><path d="M19 36h26v18H19z" fill="#fff"/><path d="M24 42h16M24 47h10" stroke="{INK}" stroke-width="2.200" stroke-linecap="round"/><path d="M23 30c0-3 2-5 5-6" stroke="#fff" opacity=".5" stroke-width="2" fill="none" stroke-linecap="round"/>''',
    "sachet": f'''<path d="M17 12l3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3v48l-3 3-3-3-3 3-3-3-3 3-3-3-3 3-3-3-3 3-3-3z" fill="#fff"/><path d="M17 20h30v15H17z" fill="var(--pot,#c2371f)"/><path d="M22 42h20M22 47h13" stroke="{INK}" stroke-width="2.200" stroke-linecap="round"/><path d="M23 27h13" stroke="#fff" stroke-width="3" stroke-linecap="round"/>''',
    "bar": '''<path d="M16 6h32v34H16z" fill="#4b2a18"/><path d="M19 9h12v12H19zM33 9h12v12H33zM19 23h12v12H19zM33 23h12v12H33z" fill="#6d4027"/><path d="M13 33l5-3 5 3 5-3 5 3 5-3 5 3 5-3 3 2v28H13z" fill="var(--pot,#c2371f)"/><path d="M20 45h24v10H20z" fill="#fff"/><path d="M25 50h14" stroke="#15241d" stroke-width="2.400" stroke-linecap="round"/>''',
    # 붙이는 약, 연고, 코에 뿌리는 약
    "patch": f'''<g transform="rotate(-7 32 42)"><rect x="11" y="20" width="42" height="40" rx="6" fill="#f3dcc0" stroke="{INK}" stroke-width="1.500"/><rect x="18" y="27" width="28" height="26" rx="3" fill="#fff"/><path d="M32 33v14M25 40h14" stroke="var(--pot,#c2371f)" stroke-width="5"/><path d="M53 48v7a5 5 0 0 1-5 5h-8z" fill="#b9c7c0" stroke="{INK}" stroke-width="1.200"/></g>''',
    "tube": f'''<path d="M17 8h30l-4 42H21z" fill="#fff" stroke="{INK}" stroke-width="1.500"/><path d="M17 8h30v6H17z" fill="#b9c7c0" stroke="{INK}" stroke-width="1.500"/><path d="M19 20h26l-1.200 12H20.200z" fill="var(--pot,#c2371f)"/><path d="M26 38h12M27 43h9" stroke="{INK}" stroke-width="2.200" stroke-linecap="round"/><path d="M23 50h18v13H23z" fill="{INK}"/>''',
    "spray": f'''<path d="M29 4h6l2 17H27z" fill="#fff" stroke="{INK}" stroke-width="1.500"/><path d="M20 21h24v6H20z" fill="#b9c7c0" stroke="{INK}" stroke-width="1.500"/><path d="M19 27h26v33a3 3 0 0 1-3 3H22a3 3 0 0 1-3-3z" fill="#fff" stroke="{INK}" stroke-width="1.500"/><path d="M19 34h26v12H19z" fill="var(--pot,#c2371f)"/><path d="M25 52h14M25 57h8" stroke="{INK}" stroke-width="2.200" stroke-linecap="round"/>''',
    # 확인하지 않은 이름, 포장을 확인할 이름
    "plain": f'''<path d="M12 26h40v37H12z" fill="#eef3f0"/><path d="M12 26h40v37H12z" fill="none" stroke="{INK}" stroke-width="1.800" stroke-dasharray="4 3"/><path d="M27 40c0-7 10-7 10-1 0 4-5 4-5 8M32 52v.5" stroke="{INK}" stroke-width="3" stroke-linecap="round" fill="none"/>''',
    "label": f'''<path d="M10 20h38v43H10z" fill="#fff" stroke="{INK}" stroke-width="1.800"/><path d="M16 28h26M16 35h26M16 42h12M16 49h9M16 56h9" stroke="{INK}" stroke-width="2" stroke-linecap="round"/><path d="M44 52l9 10" stroke="{INK}" stroke-width="5" stroke-linecap="round"/><circle cx="38" cy="45" r="10" fill="#f7e6ab" stroke="{INK}" stroke-width="3"/><path d="M33 45h10" stroke="{INK}" stroke-width="2"/>''',
    # 앉은 고양이(고르는 단추)
    "cat": f'''<path d="M84 118c22 6 34-8 28-26-3-9-12-9-13-2-1 6 5 8 3 13-2 6-11 5-20 1z" fill="#1b211f"/><path d="M60 50c22 0 33 26 35 52 1 12-2 24-9 25H34c-7-1-10-13-9-25 2-26 13-52 35-52z" fill="#1b211f"/><path d="M60 62c10 0 15 12 14 24-1 10-7 17-14 17s-13-7-14-17c-1-12 4-24 14-24z" fill="#fff"/>{HEAD_CAT}<ellipse cx="45" cy="40" rx="7" ry="6.500" fill="#f2c53d"/><ellipse cx="75" cy="40" rx="7" ry="6.500" fill="#f2c53d"/><ellipse cx="46" cy="40" rx="2.400" ry="5.600" fill="#15241d"/><ellipse cx="74" cy="40" rx="2.400" ry="5.600" fill="#15241d"/><path d="M57 49h6l-3 3.500z" fill="#d9727c"/><path d="M60 52.500v2.500M60 55c-1.500 2-4 2-5 .5M60 55c1.500 2 4 2 5 .5" stroke="#15241d" stroke-width="1.400" fill="none" stroke-linecap="round"/><path d="M40 51l-17-2M40 54l-16 4M80 51l17-2M80 54l16 4" stroke="#8c9993" stroke-width="1.200" stroke-linecap="round"/><path d="M42 128c-6 0-8-9-1-10h9c7 1 7 10 0 10zM70 128c-6 0-8-9-1-10h9c7 1 7 10 0 10z" fill="#fff" stroke="#1b211f" stroke-width="2"/><path d="M46 122v5M74 122v5" stroke="#1b211f" stroke-width="1.200" stroke-linecap="round"/>''',
    # 선반에서 앞발로 미는 고양이. 바닥선은 y=84. 떨어진 것이 있을 때만 쓴다
    "catlie": '''<path d="M158 84C178 87 196 80 196 64C196 54 185 54 185 63C185 71 174 73 158 70z" fill="#1b211f"/><path d="M52 84c-4-20 14-38 46-42 38-5 74 8 78 30 1 7-3 12-9 12z" fill="#1b211f"/><path d="M19 84c-1-14 4-26 16-28h45v28z" fill="#1b211f"/><path d="M130 84c-2-14 8-24 21-24 13 1 22 11 21 24z" fill="#2a322f"/><path d="M14 39C12 25 13 12 16 7c5 1 12 6 17 11 7-2 14-2 21 0C59 13 66 8 71 7c3 5 4 18 2 32 0 17-12 28-30 28S14 56 14 39z" fill="#1b211f"/><path d="M19 14c4 2 7 5 10 9-3 2-6 4-8 7-2-5-3-11-2-16zM68 14c-4 2-7 5-10 9 3 2 6 4 8 7 2-5 3-11 2-16z" fill="#e79aa0"/><path d="M43 41c4 0 5 5 8 8 4 3 1 11-8 11s-12-8-8-11c3-3 4-8 8-8z" fill="#fff"/><path d="M22 38c2-6 11-6 13 0-3 3-10 3-13 0zM51 38c2-6 11-6 13 0-3 3-10 3-13 0z" fill="#f2c53d"/><ellipse cx="29" cy="37" rx="2.200" ry="3.200" fill="#15241d"/><ellipse cx="57" cy="37" rx="2.200" ry="3.200" fill="#15241d"/><path d="M40 48h6l-3 3.500z" fill="#d9727c"/><path d="M43 51.500V54M43 54c-1.500 2-4 2-5 .5M43 54c1.500 2 4 2 5 .5" stroke="#15241d" stroke-width="1.400" fill="none" stroke-linecap="round"/><path d="M24 50L8 48M24 53L9 57M62 50l16-2M62 53l15 4" stroke="#8c9993" stroke-width="1.200" stroke-linecap="round"/><path d="M58 66c8 3 10 10 6 18H44c-7-1-7-10 0-11 6 0 10-2 14-7z" fill="#1b211f"/><path d="M49 84h-8c-8 0-8-11 0-11h6z" fill="#fff"/><path d="M20 68c5-3 12-1 12 6l1 26c0 8-12 9-13 1z" fill="#1b211f"/><path d="M20 94h13l.2 7c0 8-12 9-13 1z" fill="#fff"/><path d="M41 77h4M41 80h4M25 102v4M29 102v4" stroke="#1b211f" stroke-width="1.200" stroke-linecap="round"/>''',
    # 바닥 끝에서 눈을 크게 뜨고 위를 노리는 얼굴. 떨어진 것이 없을 때 쓴다
    "catpeek": f'''{HEAD_CAT}<g fill="#f2c53d"><circle cx="45" cy="38" r="8"/><circle cx="75" cy="38" r="8"/></g><g fill="#15241d"><circle cx="45.500" cy="35" r="5"/><circle cx="74.500" cy="35" r="5"/></g><g fill="#fff"><circle cx="47" cy="33" r="1.600"/><circle cx="76" cy="33" r="1.600"/></g><path d="M57 49h6l-3 3.500z" fill="#d9727c"/><path d="M57 57h6" stroke="#15241d" stroke-width="1.600" stroke-linecap="round"/><path d="M40 51l-17-4M40 54l-17 2M80 51l17-4M80 54l17 2" stroke="#8c9993" stroke-width="1.200" stroke-linecap="round"/><path d="M22 80V68c0-9 18-9 18 0v12zM80 80V68c0-9 18-9 18 0v12z" fill="#fff" stroke="#1b211f" stroke-width="2"/><path d="M28 74v6M34 74v6M86 74v6M92 74v6" stroke="#1b211f" stroke-width="1.400"/>''',
    "dog": f'''<path d="M88 112c14-2 22-12 20-24-1-6 6-8 8-2 5 17-8 34-26 36z" fill="#c98a3c"/><path d="M60 56c22 0 32 22 34 46 1 13-2 24-9 25H35c-7-1-10-12-9-25 2-24 12-46 34-46z" fill="#c98a3c"/><path d="M60 64c12 0 17 13 16 26-1 12-8 20-16 20s-15-8-16-20c-1-13 4-26 16-26z" fill="#fff"/>{HEAD_DOG}<circle cx="45" cy="38" r="5" fill="#15241d"/><circle cx="75" cy="38" r="5" fill="#15241d"/><circle cx="46.500" cy="36.500" r="1.500" fill="#fff"/><circle cx="76.500" cy="36.500" r="1.500" fill="#fff"/><path d="M52 47c0-4 16-4 16 0 0 4-5 8-8 8s-8-4-8-8z" fill="#15241d"/><path d="M60 55v3M60 58c-2 4-8 4-10 1M60 58c2 4 8 4 10 1" stroke="#15241d" stroke-width="1.800" fill="none" stroke-linecap="round"/><path d="M28 78c10 8 54 8 64 0l1 7c-12 8-54 8-66 0z" fill="#1c6b45"/><circle cx="60" cy="90" r="5" fill="#f2c53d"/><path d="M41 128c-7 0-9-10-1-11h11c8 1 8 11 0 11zM69 128c-7 0-9-10-1-11h11c8 1 8 11 0 11z" fill="#fff" stroke="#7a4a1e" stroke-width="2"/><path d="M46 122v5M74 122v5" stroke="#7a4a1e" stroke-width="1.200" stroke-linecap="round"/>''',
    "dogpeek": f'''{HEAD_DOG}<circle cx="45" cy="37" r="6" fill="#15241d"/><circle cx="75" cy="37" r="6" fill="#15241d"/><circle cx="46" cy="34.500" r="2" fill="#fff"/><circle cx="76" cy="34.500" r="2" fill="#fff"/><path d="M39 26l9-2M81 26l-9-2" stroke="#15241d" stroke-width="2" stroke-linecap="round"/><path d="M52 47c0-4 16-4 16 0 0 4-5 8-8 8s-8-4-8-8z" fill="#15241d"/><path d="M60 55v5M54 62h12" stroke="#15241d" stroke-width="1.800" stroke-linecap="round"/><path d="M20 80V69c0-9 20-9 20 0v11zM80 80V69c0-9 20-9 20 0v11z" fill="#fff" stroke="#7a4a1e" stroke-width="2"/><path d="M27 74v6M33 74v6M87 74v6M93 74v6" stroke="#7a4a1e" stroke-width="1.400"/>''',
}
VIEW = {"cat": "0 0 120 130", "dog": "0 0 120 130", "catlie": "0 0 200 120", "catpeek": "0 0 120 80", "dogpeek": "0 0 120 80"}
SPILL = ("spillbox", "spillbottle", "spillsachet", "spillbar")
UPRIGHT = ("box", "bottle", "sachet", "bar", "patch", "tube", "spray", "plain", "label", "soil", "dust", *SPILL, *VIEW)
SYMBOLS = {k: v if k in UPRIGHT else v + POT for k, v in SYMBOLS.items()}

# 식물 그림은 hazards.json의 학명 첫 단어(속)로 고른다. 목록에 없으면 tree.
GENUS = {"Sansevieria": "spear", "Zamioculcas": "zz", "Dypsis": "areca", "Chamaedorea": "parlor", "Howea": "kentia", "Zamia": "cycad",
         "Monstera": "monstera", "Strelitzia": "paddle", "Ravenala": "paddle", "Alocasia": "arrow", "Aglaonema": "aglao",
         "Dracaena": "tuft", "Epipremnum": "pothos", "Hedera": "ivy", "Hoya": "hoya", "Platycerium": "antler",
         "Spathiphyllum": "peace", "Anthurium": "anthurium", "Phalaenopsis": "orchid", "Clivia": "clivia", "Ficus": "ficus",
         "Pachira": "pachira", "Citrus": "citrus", "Ardisia": "berry", "Ilex": "berry", "Cupressus": "cone"}
SPECIES = {"Sansevieria (Dracaena) stuckyi": "rod", "Ficus lyrata": "fiddle", "Ficus benjamina": "tree", "Ficus elastica": "rubber", "Ficus benghalensis": "bengal"}


def shape(item):
    if item.get("shape"):
        return item["shape"]
    if item["kind"] in ("chocolate", "xylitol"):
        return "bar"
    if item["kind"] == "plant":
        return SPECIES.get(item["scientific"]) or GENUS.get(item["scientific"].split()[0], "tree")
    if "병" in item["unit"]:
        return "bottle"
    return "sachet" if "포" in item["unit"] else "box"


def view(name):
    return VIEW.get(name, "0 0 64 64")


def sprite(names):
    return '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' + "".join(
        f'<symbol id="a-{k}" viewBox="{view(k)}">{SYMBOLS[k]}</symbol>' for k in SYMBOLS if k in names) + "</svg>"


def use(name, cls="art"):
    return f'<svg class="{cls}" viewBox="{view(name)}" aria-hidden="true" focusable="false"><use href="#a-{name}"/></svg>'
