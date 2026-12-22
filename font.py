"""제목 글꼴 Jua(SIL OFL)에서 필요한 글자만 골라 static/jua.woff2를 만든다. 빌드에는 필요 없고, 글꼴을 바꿀 때만 돌린다.

python3 -m pip install fonttools brotli
python3 build.py && python3 font.py Jua-Regular.ttf

화면에 나오는 글자 전부에, 동물 이름과 새 식물 이름에 나올 만한 받침 없는 글자와 흔한 받침 글자를 더한다. 없는 글자는 기본 글꼴로 보인다.
"""
import re
import subprocess
import sys
import tempfile
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "static/jua.woff2"


def used():
    """제목 글꼴이 쓰이는 홈과 쪽 제목, 스크립트가 만드는 문장의 글자."""
    text = "".join(p.read_text() for p in (ROOT / "static").glob("*.js")) + (ROOT / "dist/index.html").read_text()
    for p in (ROOT / "dist").rglob("*.html"):
        text += "".join(re.findall(r"<h[12][^>]*>(.*?)</h[12]>", p.read_text(), re.S))
    return {c for c in unescape(text) if " " <= c <= "힣" and c.isprintable()}


def spare():
    """KS X 1001 완성형 가운데 받침이 없거나 ㄴ, ㄹ, ㅁ, ㅇ인 글자."""
    ks = (bytes([a, b]).decode("euc-kr") for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF))
    return {c for c in ks if (ord(c) - 0xAC00) % 28 in (0, 4, 8, 16, 21)}


if __name__ == "__main__":
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
        f.write("".join(sorted(used() | spare())))
        f.flush()
        subprocess.run([sys.executable, "-m", "fontTools.subset", sys.argv[1], f"--text-file={f.name}", "--flavor=woff2", "--layout-features=kern", "--no-hinting", f"--output-file={OUT}"], check=True)
    print(f"{OUT.name} {OUT.stat().st_size / 1024:.0f}KB")
