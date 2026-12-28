"""Local contract lab. Both endpoints are synthetic and bind only to loopback."""
from contextlib import contextmanager
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from threading import Thread

SAMPLE = {"model": "lab-chat", "messages": [{"role": "user", "content": "ping"}]}


class JSONHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def reply(self, status, data):
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def accepts(self, value):
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") or len(lengths) != 1:
                return False
            size = int(lengths[0])
            return (0 < size <= 2048 and self.headers.get_content_type() == "application/json"
                    and json.loads(self.rfile.read(size)) == value)
        except (ValueError, OSError):
            return False


class ExampleProvider(JSONHandler):
    def do_POST(self):
        if self.path != "/generate" or not self.accepts({"input": "ping"}):
            return self.reply(400, {})
        self.server.attempts += 1
        if self.server.exhausted:
            return self.reply(429, {"error": "quota"})
        self.reply(200, {"answer": "pong"})


def request(port, path, payload=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        if payload is None:
            conn.request("GET", path)
        else:
            conn.request("POST", path, json.dumps(payload), {"Content-Type": "application/json"})
        result = conn.getresponse()
        return result.status, json.loads(result.read(4096))
    finally:
        conn.close()


class ExampleAdapter(JSONHandler):
    def do_GET(self):
        if self.path == "/ready":
            return self.reply(200, {"capability": "lab-chat", "streaming": False, "tools": False})
        self.reply(404, {})

    def do_POST(self):
        # No alternate origin, credentials or arbitrary content are consumed.
        if self.path != "/v1/chat/completions" or not self.accepts(SAMPLE):
            return self.reply(400, {"error": "unsupported"})
        try:
            status, data = request(self.server.provider_port, "/generate", {"input": "ping"})
        except (OSError, ValueError, http.client.HTTPException):
            return self.reply(502, {"error": "unknown outcome"})
        if status == 429:
            return self.reply(429, {"error": "quota"})
        if status != 200 or data != {"answer": "pong"}:
            return self.reply(502, {"error": "unsupported outcome"})
        self.reply(200, {"object": "chat.completion", "model": "lab-chat", "choices": [
            {"index": 0, "message": {"role": "assistant", "content": data["answer"]}, "finish_reason": "stop"}
        ]})


@contextmanager
def serve(handler, **settings):
    with HTTPServer(("127.0.0.1", 0), handler) as server:
        for name, value in settings.items():
            setattr(server, name, value)
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def demo():
    with serve(ExampleProvider, attempts=0, exhausted=False) as provider, serve(
        ExampleAdapter, provider_port=provider.server_port
    ) as adapter:
        result = []
        def record(name, path, data=None):
            status, _ = request(adapter.server_port, path, data)
            result.append((name, status, provider.attempts))
        record("ready", "/ready")
        record("unsupported-stream", "/v1/chat/completions", dict(SAMPLE, stream=True))
        record("unsupported-tools", "/v1/chat/completions", dict(SAMPLE, tools=[]))
        record("inference", "/v1/chat/completions", SAMPLE)
        provider.exhausted = True
        record("quota-stop", "/v1/chat/completions", SAMPLE)
        return result


if __name__ == "__main__":
    print("operation,HTTP,cumulative_mock_calls")
    for row in demo():
        print(*row, sep=",")
