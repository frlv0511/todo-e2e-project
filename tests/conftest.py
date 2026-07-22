import os
import socket
import tempfile
import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app import db as db_module


def _find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _ServerThread(threading.Thread):
    """Запускает Flask-приложение в отдельном потоке как настоящий HTTP-сервер."""

    def __init__(self, app, host, port):
        super().__init__(daemon=True)
        self.server = make_server(host, port, app)

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()


@pytest.fixture()
def live_server():
    """
    Поднимает настоящий HTTP-сервер приложения на отдельном порту с чистой
    временной SQLite БД под каждый тест — нужен для Playwright (браузер должен
    открывать реальный URL) и для requests (реальные HTTP-запросы к API).
    """
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    app = create_app(config={"TESTING": True, "DB_PATH": db_path})

    port = _find_free_port()
    server = _ServerThread(app, "127.0.0.1", port)
    server.start()

    yield {"url": f"http://127.0.0.1:{port}", "db_path": db_path}

    server.shutdown()
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture()
def live_server_url(live_server):
    return live_server["url"]


@pytest.fixture()
def db_path(live_server):
    return live_server["db_path"]
