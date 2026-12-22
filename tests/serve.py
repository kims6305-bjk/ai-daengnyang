"""확인용 서버. python3 -m http.server와 같고 연결 대기 수만 5에서 128로 늘렸다.
브라우저가 한꺼번에 여러 파일을 부르면 5로는 가끔 연결이 끊긴다. 사용: python3 tests/serve.py [포트]"""
import functools
import http.server
import sys
from pathlib import Path


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent / "dist"
    Server(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8000), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))).serve_forever()
