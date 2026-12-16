import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.webhook import set_webhook  # noqa: E402


class handler(BaseHTTPRequestHandler):
    """Открыть один раз в браузере: подключает Telegram к этому сайту."""

    def do_GET(self):
        host = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or self.headers.get("Host")
        try:
            result = set_webhook(host)
            ok = result.get("ok")
            text = "Готово! Бот подключён. Напишите ему в Telegram." if ok else f"Ошибка: {result}"
        except Exception as e:
            ok, text = False, f"Ошибка: {e}. Проверьте TELEGRAM_BOT_TOKEN в настройках Vercel."
        self.send_response(200 if ok else 500)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(text, ensure_ascii=False).strip('"').encode())
