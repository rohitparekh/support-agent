"""A small local web server for the chat page. It listens on this computer only."""

import json
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from .activity import ActivityLog
from .config import LOG_FILE, MAX_QUESTION_LENGTH, RESULTS_FILE, ROOT, VARIANTS
from .evaluate import compare
from .loop import Agent

MAX_BODY = 10_000


class App:
    """One conversation, shared by everyone using this local server."""

    def __init__(self, model):
        self.model = model
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.agent = Agent(self.model, VARIANTS["standard"], log=ActivityLog(LOG_FILE))

    def state(self, reply=None):
        return {
            "demo": self.model.is_demo,
            "reply": reply.text if reply else "",
            "pending": reply.pending if reply else [],
            "log": self.agent.log.entries,
        }


def make_handler(app: App, port: int):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT / "web"), **kwargs)

        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.headers.get("Host") not in hosts:
                return self._send({"error": "Request not allowed."}, HTTPStatus.FORBIDDEN)
            if self.path == "/api/state":
                return self._send(app.state())
            if self.path == "/api/results":
                report = json.loads(RESULTS_FILE.read_text()) if RESULTS_FILE.exists() else None
                return self._send({"demo": app.model.is_demo, "report": report})
            return super().do_GET()

        def do_POST(self):
            # Stops other websites from sending requests to this server through your browser.
            if self.headers.get("Host") not in hosts or self.headers.get("Content-Type") != "application/json":
                return self._send({"error": "Request not allowed."}, HTTPStatus.FORBIDDEN)
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 <= length <= MAX_BODY:
                    raise ValueError("The request is too large.")
                body = json.loads(self.rfile.read(length) or b"{}")
                with app.lock:
                    return self._send(self._route(body))
            except ValueError as error:
                return self._send({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            except Exception as error:
                self.log_error("%s", error)
                from_model = type(error).__name__ == "ModelError"
                message = str(error) if from_model else "Something went wrong. Try again."
                return self._send({"error": message}, HTTPStatus.BAD_GATEWAY)

        def _route(self, body):
            if self.path == "/api/ask":
                question = str(body.get("question", "")).strip()
                if not question or len(question) > MAX_QUESTION_LENGTH:
                    raise ValueError(f"Type a question of up to {MAX_QUESTION_LENGTH} characters.")
                return app.state(app.agent.ask(question))
            if self.path == "/api/decide":
                if not isinstance(body.get("approved"), bool):
                    raise ValueError("Say whether the action is approved.")
                return app.state(app.agent.decide(body["approved"]))
            if self.path == "/api/reset":
                app.reset()
                return app.state()
            if self.path == "/api/evaluate":
                return {"demo": app.model.is_demo, "report": compare(app.model)}
            raise ValueError("Unknown request.")

        def _send(self, data, status=HTTPStatus.OK):
            payload = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)

    return Handler


def serve(model, port: int = 8000):
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(App(model), port))
    print(f"Open http://127.0.0.1:{port}" + ("  (demo mode: scripted answers, no AI)" if model.is_demo else ""))
    server.serve_forever()
