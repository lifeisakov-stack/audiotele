import json
import logging
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.webapp import AppError, handle  # noqa: E402

logging.basicConfig(level=logging.INFO)


class handler(BaseHTTPRequestHandler):
    """API сайта-помощника: POST /api/app с JSON {"action": ...}."""

    def _reply(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 100_000)
            payload = json.loads(self.rfile.read(length) or b"{}")
            session = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            self._reply(200, handle(payload, session))
        except AppError as e:
            self._reply(e.status, {"error": e.message})
        except Exception:
            logging.exception("Ошибка сайта")
            self._reply(500, {"error": "Сервис временно недоступен, попробуйте позже."})
