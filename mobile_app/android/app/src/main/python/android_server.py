"""Embedded Flask server for Kharidino Android. Binds to loopback only."""
import os
import socket
import sys
import threading
import time
from pathlib import Path
from werkzeug.serving import make_server

_server = None
_thread = None


def start(app_root: str, port: int = 8765):
    global _server, _thread
    if _server is not None:
        return "http://127.0.0.1:%s/" % port

    root = Path(app_root).resolve()
    if not (root / "app.py").is_file():
        raise RuntimeError("فایل اصلی سایت خریدینو در بسته برنامه پیدا نشد.")

    os.environ["KHARIDINO_ANDROID_LOCAL"] = "1"
    os.environ["FLASK_DEBUG"] = "0"
    # The user selected sandbox checkout for the Android test build only.
    # Never point this embedded build at a live payment provider.
    os.environ["PAYMENT_TEST_MODE"] = "1"
    os.environ["PAYMENT_PROVIDER"] = "test"
    sys.path.insert(0, str(root))
    os.chdir(str(root))

    import run_kharidino as kharidino_runtime
    kharidino_app = kharidino_runtime.app
    kharidino_app.config["KHARIDINO_ANDROID_LOCAL"] = True

    _server = make_server("127.0.0.1", int(port), kharidino_app, threaded=True)
    _thread = threading.Thread(target=_server.serve_forever, name="KharidinoLocalHost", daemon=True)
    _thread.start()

    # Do not let Android's WebView race the embedded server startup. A fast
    # Activity transition used to load 127.0.0.1 before the socket was ready,
    # leaving a blank/black screen until the user refreshed manually.
    deadline = time.monotonic() + 8.0
    last_error = None
    while time.monotonic() < deadline:
        if not _thread.is_alive():
            raise RuntimeError("سرور داخلی خریدینو پیش از آماده‌شدن متوقف شد.")
        try:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=0.25):
                return "http://127.0.0.1:%s/" % port
        except OSError as exc:
            last_error = exc
            time.sleep(0.05)

    stop()
    raise RuntimeError("سرور داخلی خریدینو در زمان مقرر آماده نشد: %s" % last_error)


def stop():
    global _server, _thread
    if _server is not None:
        _server.shutdown()
        _server.server_close()
        _server = None
        _thread = None
