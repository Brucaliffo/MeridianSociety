import json
import subprocess
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "Content/MeridianAI"
docs = {n: json.loads((DATA / (n+".json")).read_text(encoding="utf-8-sig"))
        for n in ("Characters", "Conversation", "Objects", "AIConfig")}
cfg = docs["AIConfig"]
server = cfg["server"]
model = next(m for m in cfg["models"] if m["id"] == "qwen3-8b")
weights = ROOT / cfg["models_dir"] / model["file"]
exe = ROOT / server["dir"] / server["exe"]
url = "http://127.0.0.1:" + str(server["port"])
host = "127.0.0.1:8765"


def ready():
    try:
        with urllib.request.urlopen(url+"/v1/models", timeout=2) as r:
            return any(Path(m["id"]).name == weights.name for m in json.load(r)["data"])
    except OSError:
        return False


def infer(body):
    if not ready():
        raise ValueError("Qwen3 8B non verificato. Controlla llama-server e la porta configurata.")
    req = urllib.request.Request(url+"/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    start = time.monotonic()
    raw = ""
    with urllib.request.urlopen(req, timeout=cfg["generation"]["timeout_s"]) as stream:
        for line in stream:
            if line.startswith(b"data: "):
                data = line[6:].strip()
                if data == b"[DONE]":
                    break
                chunk = json.loads(data)
                if "error" in chunk:
                    raise ValueError(str(chunk["error"]))
                for choice in chunk.get("choices", []):
                    raw += choice["delta"].get("content") or ""
    if not raw:
        raise ValueError("Risposta vuota")
    return dict(raw=raw, ms=round(1000*(time.monotonic()-start)))


class Handler(BaseHTTPRequestHandler):
    def send(self, data, mime="application/json"):
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != host:
            return self.send_error(403)
        if self.path == "/":
            self.send((HERE/"index.html").read_bytes(), "text/html")
        elif self.path == "/data":
            self.send(dict(**docs, model=model, online=ready(), files=weights.is_file() and exe.is_file()))
        else:
            self.send_error(404)

    def do_POST(self):
        if (self.path != "/infer" or self.headers.get("Origin") != "http://"+host
                or self.headers.get("Host") != host):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 262144:
                raise ValueError("Dimensione richiesta non valida")
            body = json.loads(self.rfile.read(size))
            if body.get("stream") is not True or not 1 <= body["max_tokens"] <= 1024:
                raise ValueError("Richiesta streaming non valida")
            self.send(infer(body))
        except Exception as error:
            self.send(dict(error=str(error)))


if __name__ == "__main__":
    import sys
    import socket
    process = None
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as http:
        try:
            if "--start" in sys.argv and not ready():
                with socket.socket() as sock:
                    if sock.connect_ex(("127.0.0.1", server["port"])) == 0:
                        sys.exit("Porta occupata. Verifica il modello attivo.")
                process = subprocess.Popen([str(exe), "-m", str(weights), "--host", "127.0.0.1",
                    "--port", str(server["port"]), "-c", str(server["ctx"]), "-np",
                    str(server["parallel"]), "-ngl", str(server["gpu_layers"]), *server["extra"].split()],
                    cwd=HERE)
            print("http://"+host, flush=True)
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if process and process.poll() is None:
                process.terminate()
                process.wait()
