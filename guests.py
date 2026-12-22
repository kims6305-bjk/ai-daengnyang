"""집들이에 나오는 그림: AI 손님 여섯과 심사위원 고양이·개. 불러오면 art.SYMBOLS에 손님 그림이 더해진다.

손님은 회사 로고를 쓰지 않고, 이름의 뜻이나 하는 일에서 생김새를 따왔다. 표정 네 가지는 symbol 안에 다 그려 두고
밖에서 --ok(들어올 때), --shock(쫓겨남), --glad(받아 줌), --sweat(노려봄, 모르겠음)로 켠다.
"""
import art
from art import HEAD_CAT, HEAD_DOG, INK

RED, GOLD = "#c2371f", "#f2c53d"


def face(x, y, s=1.0):
    line = f'fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"'
    drop = '<path d="M27-13c4 5 5 8 2 10s-7-1-5-5z" fill="#6cc3e8"/>'
    moods = {
        "ok": f'<g fill="{INK}"><ellipse cx="-11" cy="0" rx="3" ry="4"/><ellipse cx="11" cy="0" rx="3" ry="4"/></g><path d="M-6 8q6 6 12 0" {line}/>',
        "shock": f'<g fill="#fff" stroke="{INK}" stroke-width="2"><circle cx="-11" cy="-2" r="7"/><circle cx="11" cy="-2" r="7"/></g>'
                 f'<g fill="{INK}"><circle cx="-11" cy="-2" r="2.2"/><circle cx="11" cy="-2" r="2.2"/><ellipse cx="0" cy="13" rx="5" ry="6.5"/></g><path d="M-18-13l7-3M18-13l-7-3" {line}/>{drop}',
        "glad": f'<path d="M-16 1q5-7 10 0M6 1q5-7 10 0" {line}/><path d="M-8 7h16c0 11-16 11-16 0z" fill="{INK}"/><path d="M-4 14q4-4 8 0q-4 3-8 0z" fill="#f08a7a"/>',
        "sweat": f'<g fill="{INK}"><ellipse cx="-14" cy="0" rx="2.8" ry="3.6"/><ellipse cx="8" cy="0" rx="2.8" ry="3.6"/></g><path d="M-9 10q3-4 6 0t6 0t6 0" {line}/><path d="M-18-8l8 1M14-8l-8 1" {line}/>{drop}',
    }
    out = "".join(f'<g style="opacity:var(--{k},{int(k == "ok")})">{v}</g>' for k, v in moods.items())
    return f'<g transform="translate({x} {y})scale({s})"><g fill="#f08a7a" opacity=".55"><ellipse cx="-19" cy="8" rx="5" ry="3.4"/><ellipse cx="19" cy="8" rx="5" ry="3.4"/></g>{out}</g>'


def person(coat, dark, head, trim="", top=84):
    """외투를 입고 화분을 받쳐 든 손님. 발끝은 y=166, 화분은 (60, 108)쯤에 온다."""
    return (f'<g fill="{INK}"><path d="M42 142h14v22H42zM64 142h14v22H64z"/><path d="M36 166c0-8 20-8 21 0zM63 166c1-8 21-8 21 0z"/></g>'
            f'<path d="M60 {top}c22 0 31 12 33 34l3 30c-20 6-52 6-72 0l3-30c2-22 11-34 33-34z" fill="{coat}"/>'
            f'<path d="M60 {top + 6}v62" stroke="{dark}" stroke-width="2"/>{trim}{head}'
            f'<g fill="none" stroke="{dark}" stroke-width="13" stroke-linecap="round"><path d="M31 104c-3 14 2 24 10 27M89 104c3 14-2 24-10 27"/></g>'
            f'<g fill="#fff" stroke="{INK}" stroke-width="1.6"><circle cx="43" cy="132" r="6.5"/><circle cx="77" cy="132" r="6.5"/></g>')


def bulb(x, y, fill):
    return (f'<g transform="translate({x} {y})"><path d="M0-50c26 0 41 18 41 39 0 17-12 23-17 38h-48c-5-15-17-21-17-38 0-21 15-39 41-39z" fill="{fill}"/>'
            f'<path d="M-20 27h40v7h-40zM-16 35h32v6h-32z" fill="#8c9993"/><path d="M-24-29c5-8 12-11 18-11" stroke="#fff" stroke-width="4.5" stroke-linecap="round" fill="none"/>{face(0, -5, 1.1)}</g>')


GUESTS = {
    # 시를 적은 두루마리: 5·7·5로 쓴 세 줄이 앞머리다
    "claude": person("#d99a1c", "#a8720c",
                     '<path d="M26 14h68v62c0 6-5 10-11 10H37c-6 0-11-4-11-10z" fill="#fff8e6"/><rect x="20" y="6" width="80" height="13" rx="6.5" fill="#c98a3c"/><circle cx="20" cy="12.5" r="6.5" fill="#7a4a1e"/><circle cx="100" cy="12.5" r="6.5" fill="#7a4a1e"/>'
                     f'<path d="M42 26h36M34 32h52M42 38h36" stroke="#b9a784" stroke-width="2.6" stroke-linecap="round"/>{face(60, 56, 1.05)}',
                     f'<path d="M40 88c12 9 28 9 40 0l3 8c-14 10-32 10-46 0z" fill="{RED}"/><path d="M74 96l9 26-11 2-6-24z" fill="{RED}"/>'),
    # 꼬마전구 하나
    "gemini": person("#ef8fa0", "#c9596e", bulb(60, 48, "#ffdb5c"), '<circle cx="60" cy="100" r="3" fill="#fff"/><circle cx="60" cy="112" r="3" fill="#fff"/>'),
    # 보름달 얼굴
    "gpt": person("#2f5c94", "#1d3f6b",
                  '<circle cx="60" cy="48" r="40" fill="#e3d28a"/><circle cx="63.500" cy="45.500" r="35.700" fill="#f9f1cb"/>'
                  f'<g fill="#dccb7f"><circle cx="40" cy="22" r="6"/><circle cx="84" cy="30" r="4.5"/><circle cx="82" cy="70" r="6"/><circle cx="60" cy="16" r="3"/></g>{face(60, 48, 1.15)}',
                  f'<g fill="{GOLD}"><path d="M46 104l2 4 4 1-3 3 1 5-4-3-4 3 1-5-3-3 4-1z"/><path d="M76 92l1.500 3 3.500 .5-2.500 2.500 .5 3.500-3-2-3 2 .5-3.500-2.500-2.500 3.500-.5z"/></g>'),
    # 목이 긴 손님: 위에서 내려다본다
    "overview": person(RED, "#8e2413",
                       '<path d="M52 92V52h16v40z" fill="#e9b26a"/><path d="M52 62h16M52 72h16M52 82h16" stroke="#c98a3c" stroke-width="3"/><path d="M42 12L37 2M78 12l5-10" stroke="#c98a3c" stroke-width="4" stroke-linecap="round"/><circle cx="37" cy="1" r="5" fill="#7a4a1e"/><circle cx="83" cy="1" r="5" fill="#7a4a1e"/>'
                       f'<path d="M30 20C18 14 8 20 10 30c8 4 16 2 22-4zM90 20c12-6 22 0 20 10-8 4-16 2-22-4z" fill="#c98a3c"/><rect x="26" y="8" width="68" height="50" rx="24" fill="#e9b26a"/>{face(60, 32)}',
                       '<path d="M42 90c10 7 26 7 36 0v9c-10 7-26 7-36 0z" fill="#fff"/>', 86),
    # 서류철 머리: 위에 탭이 달렸다
    "tab": person("#7a4a1e", "#54300f",
                  '<path d="M24 26V11a6 6 0 0 1 6-6h24a6 6 0 0 1 6 5l1 6h30a6 6 0 0 1 6 6v8z" fill="#3f8f8a"/><path d="M20 24h80a5 5 0 0 1 5 6l-6 47a8 8 0 0 1-8 7H29a8 8 0 0 1-8-7l-6-47a5 5 0 0 1 5-6z" fill="#8fd0c6"/>'
                  f'<path d="M31 12h20" stroke="#fff" stroke-width="3.5" stroke-linecap="round"/>{face(60, 52, 1.1)}', f'<path d="M50 88h20l-10 18z" fill="#fff"/><path d="M57 92h6l3 20-6 7-6-7z" fill="{RED}"/>'),
    # 신문지 모자를 쓴 손님
    "briefing": person("#1c6b45", "#0f4a2e",
                       '<circle cx="60" cy="56" r="34" fill="#f6c9a4"/><path d="M27 52c-7 0-9 6-7 11s7 6 9 4M93 52c7 0 9 6 7 11s-7 6-9 4" fill="#f6c9a4"/><path d="M14 44L60 2l46 42c-26 8-66 8-92 0z" fill="#fff"/><path d="M14 44c26 8 66 8 92 0l-3-9c-26 6-60 6-86 0z" fill="#dfe5e0"/>'
                       f'<path d="M44 26h12M40 32h16M64 26h12M64 32h16" stroke="#8c9993" stroke-width="2.2" stroke-linecap="round"/>{face(60, 63, 1.05)}', f'<path d="M60 97l-15-7v15zM60 97l15-7v15z" fill="{GOLD}"/><circle cx="60" cy="97" r="4" fill="#d99a1c"/>'),
    # 처음 보는 손님: 이삿짐 상자
    "guest": person("#8c9993", "#5f6d66", f'<path d="M26 20h68v60a5 5 0 0 1-5 5H31a5 5 0 0 1-5-5z" fill="#d9a866"/><path d="M26 20l10-14h48l10 14z" fill="#c08c48"/><path d="M52 6h16v26H52z" fill="#f0d9a8"/>{face(60, 54, 1.1)}'),
}
art.VIEW.update({f"g-{k}": "0 -6 120 176" for k in GUESTS})
art.SYMBOLS.update({f"g-{k}": v for k, v in GUESTS.items()})

# ---------- 심사위원 ----------
# 팔, 고개, 꼬리가 따로 움직이게 symbol이 아니라 그대로 넣는다. 발끝은 y=216이고 화분은 오른쪽에 놓인다.

EYES = {
    "cat": {
        "calm": f'<g fill="{GOLD}"><ellipse cx="45" cy="40" rx="8" ry="7.5"/><ellipse cx="75" cy="40" rx="8" ry="7.5"/></g><g class="pupil" fill="{INK}"><ellipse cx="45.5" cy="40" rx="2.6" ry="6.2"/><ellipse cx="74.5" cy="40" rx="2.6" ry="6.2"/></g>',
        "wide": f'<g fill="{GOLD}"><circle cx="45" cy="39" r="9.5"/><circle cx="75" cy="39" r="9.5"/></g><g fill="{INK}"><circle cx="46" cy="39" r="5.5"/><circle cx="75" cy="39" r="5.5"/></g><g fill="#fff"><circle cx="48" cy="36" r="1.8"/><circle cx="77" cy="36" r="1.8"/></g>',
        "glare": f'<g fill="{GOLD}"><path d="M35 36l20 5c0 9-18 9-20-5zM85 36l-20 5c0 9 18 9 20-5z"/></g><g fill="{INK}"><ellipse cx="49" cy="42.5" rx="2" ry="3.4"/><ellipse cx="78" cy="42" rx="2" ry="3.4"/></g>',
        "glad": f'<path d="M37 42c3-7 13-7 16 0M67 42c3-7 13-7 16 0" fill="none" stroke="{GOLD}" stroke-width="3.2" stroke-linecap="round"/>'},
    "dog": {
        "calm": f'<g class="pupil" fill="{INK}"><circle cx="45" cy="38" r="5.4"/><circle cx="75" cy="38" r="5.4"/></g><g fill="#fff"><circle cx="47" cy="36" r="1.7"/><circle cx="77" cy="36" r="1.7"/></g>',
        "wide": f'<g fill="#fff" stroke="{INK}" stroke-width="1.5"><circle cx="45" cy="37" r="8.5"/><circle cx="75" cy="37" r="8.5"/></g><g fill="{INK}"><circle cx="46" cy="37" r="4.5"/><circle cx="75" cy="37" r="4.5"/></g>',
        "glare": f'<path d="M37 38l15 3c0 7-13 6-15-3zM83 38l-15 3c0 7 13 6 15-3z" fill="{INK}"/><path d="M34 30l18 6M86 30l-18 6" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>',
        "glad": f'<path d="M38 40c3-7 12-7 15 0M67 40c3-7 12-7 15 0" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'},
}
NOSE = {
    "cat": f'<path d="M56.5 49h7l-3.5 4z" fill="#d9727c"/><path d="M60 53v2.5M60 55.5c-1.5 2-4.5 2-5.5 .5M60 55.5c1.5 2 4.500 2 5.500 .5" stroke="{INK}" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
           '<path d="M40 51l-19-3M40 55l-18 4M80 51l19-3M80 55l18 4" stroke="#8c9993" stroke-width="1.2" stroke-linecap="round"/>',
    "dog": f'<path d="M51 47c0-5 18-5 18 0 0 4-6 8.500-9 8.500s-9-4.500-9-8.500z" fill="{INK}"/><path d="M60 55v4M60 59c-2 4-8 4-10 1M60 59c2 4 8 4 10 1" stroke="{INK}" stroke-width="1.9" fill="none" stroke-linecap="round"/>'}
COLLAR = {"cat": f'<path d="M66 108c20 11 58 11 78 0l2 9c-22 12-60 12-82 0z" fill="{RED}"/><circle cx="105" cy="122" r="7.5" fill="{GOLD}"/><path d="M99 122h12M105 123v5" stroke="{INK}" stroke-width="1.6"/>',
          "dog": f'<path d="M62 110c24 13 62 13 86 0l2 10c-26 13-64 13-90 0z" fill="#1c6b45"/><circle cx="105" cy="126" r="7.5" fill="{GOLD}"/>'}


def host(kind):
    fur, line, tail = ("#1b211f", "#46504b", 15) if kind == "cat" else ("#c98a3c", "#7a4a1e", 13)
    paw = f'<g fill="#fff" stroke="{line}" stroke-width="1.8">'
    eyes = "".join(f'<g class="e e-{k}">{v}</g>' for k, v in EYES[kind].items())
    return f'''<svg class="judge j-{kind}" viewBox="0 0 210 220" aria-hidden="true" focusable="false"><g class="tail"><path d="M58 200C22 208 4 176 20 146" fill="none" stroke="{fur}" stroke-width="{tail}" stroke-linecap="round"/></g>
<path d="M105 90C142 90 160 130 166 168C171 202 160 216 142 216H68C50 216 39 202 44 168C50 130 68 90 105 90z" fill="{fur}"/><path d="M105 108c17 0 25 22 23 44-2 18-12 30-23 30s-21-12-23-30c-2-22 6-44 23-44z" fill="#fff"/>{COLLAR[kind]}
{paw}<path d="M74 216c-10 0-12-17 1-17h11c13 0 12 17 2 17z"/><path d="M78 209v5M84 209v5"/></g>
<g class="arm"><path d="M140 134C146 156 144 176 138 196" fill="none" stroke="{fur}" stroke-width="25" stroke-linecap="round"/>{paw}<path d="M122 216c-10 0-12-19 2-19h15c14 0 13 19 2 19z"/><path d="M127 208v6M135 208v6"/></g></g>
<g class="head"><g transform="translate(9 -4)scale(1.6)">{HEAD_CAT if kind == "cat" else HEAD_DOG}{eyes}{NOSE[kind]}</g></g></svg>'''
