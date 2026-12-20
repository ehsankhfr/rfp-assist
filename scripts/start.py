"""Mac launcher. Only Python's standard library is needed on the host."""

import _thread
import argparse
import contextlib
import http.client
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("gemma4:26b", "embeddinggemma-2:740m")
STATE = Path.home() / ".rfp-assist"
PIN = STATE / "models.lock"
LOOP = "127.0.0.1"
API = 11537
WEB = 0
COMPOSE = ["docker", "compose", "-f", str(ROOT / "compose.yaml"), "-p", "rfp-assist"]


class Halt(Exception):
    pass


def updates(folder=STATE):
    # An explicitly provisioned organisation pack always has priority.
    if not (folder / "library.json").exists() and (folder / "public").exists():
        folder = folder / "public"
        if not (folder / "library.json").is_file():
            raise Halt(
                "Public snapshot incomplete. Finish make knowledge before starting."
            )
    pack = folder / "library.json"
    if not pack.exists():
        return None
    if pack.stat().st_size > 5 * 1024**2:
        raise Halt("Knowledge pack exceeds 5 MiB.")
    content = pack.read_bytes()
    subprocess.run(
        [
            "ssh-keygen",
            "-Y",
            "verify",
            "-f",
            str(folder / "allowed_signers"),
            "-I",
            "rfp-library",
            "-n",
            "rfp-assist",
            "-s",
            str(folder / "library.json.sig"),
        ],
        input=content,
        check=True,
    )
    print("Using verified offline pack", pack, flush=True)
    return json.loads(content)


def connected(info):
    blocks = re.split(r"(?m)^(?=\S)", info)
    if not any(b.startswith("lo0:") for b in blocks):
        return True
    for block in blocks:
        if not block or block.startswith("lo0:"):
            continue
        if re.search(r"\binet\s+|\binet6\s+(?!fe80:)", block):
            return True
        if re.match(r"(?:en|bridge|pdp_ip)\d+:", block) and "status: active" in block:
            return True
    return False


def check_offline():
    if sys.platform == "darwin":
        if not connected(
            subprocess.check_output(["/sbin/ifconfig", "-a"], text=True, timeout=3)
        ):
            return
    elif sys.platform == "linux" and set(os.listdir("/sys/class/net")) == {"lo"}:
        return
    raise Halt(
        "Disable Wi-Fi, Ethernet, tethering and VPNs before starting. This workspace requires an offline host."
    )


def ollama(path, payload=None, *, diagnostics=False):
    conn = http.client.HTTPConnection(LOOP, API, timeout=900 if payload else 3)
    try:
        conn.request(
            "GET" if payload is None else "POST",
            path,
            None if payload is None else json.dumps(payload).encode(),
            {"Content-Type": "application/json"},
        )
        resp = conn.getresponse()
        if resp.status != 200:
            message = (
                f"Local Ollama rejected {path} (HTTP {resp.status}). "
                "Check model availability, memory and Ollama version."
            )
            if diagnostics:
                try:
                    error = json.loads(resp.read(8192)).get("error")
                except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
                    error = None
                if isinstance(error, str) and error:
                    message += " Ollama: " + " ".join(error.split())[:1000]
            raise Halt(message)
        return json.loads(resp.read())
    finally:
        conn.close()


def digests():
    local = {
        m["name"]: m["digest"]
        for m in ollama("/api/tags")["models"]
        if m["name"] in MODELS
        and not m.get("remote_host")
        and not m.get("remote_model")
    }
    for name in MODELS:
        if not re.fullmatch(r"(sha256:)?[0-9a-f]{64}", local.get(name, "")):
            raise Halt(
                "Missing local model "
                + name
                + ". Finish downloading in the preparation step."
            )
    return local


def inference(method, data, *, diagnostics=False):
    if method == "embed":
        if (
            not isinstance(data, list)
            or not 1 <= len(data) <= 8
            or any(not isinstance(t, str) or len(t) > 5000 for t in data)
        ):
            raise Halt("Invalid embedding batch.")
        return ollama(
            "/api/embed",
            {"model": MODELS[1], "input": data, "truncate": False, "keep_alive": "3m"},
            diagnostics=diagnostics,
        )["embeddings"]
    if method == "chat":
        result = ollama(
            "/api/chat",
            {
                "model": MODELS[0],
                "stream": False,
                "think": False,
                "messages": [
                    {"role": "system", "content": data["system"]},
                    {"role": "user", "content": data["input"]},
                ],
                "format": data["schema"],
                "options": {"num_ctx": 24576, "temperature": 0.15, "num_predict": 4096},
                "keep_alive": "5m",
            },
            diagnostics=diagnostics,
        )
        if (
            result.get("done_reason") == "length"
            or result.get("prompt_eval_count", 0) >= 20480
        ):
            raise Halt("The review exceeded the context budget. Try a shorter section.")
        return result["message"]["content"]
    raise Halt("Unknown inference operation.")


class Session:
    def __init__(self, proc, model, guard):
        self.proc = proc
        self.model = model
        self.guard = guard
        self.lock = threading.Lock()

    def run(self, data):
        with self.lock:
            while True:
                self.guard()
                self.proc.stdin.write(json.dumps(data) + "\n")
                self.proc.stdin.flush()
                line = self.proc.stdout.readline()
                if not line:
                    raise Halt("The isolated worker stopped. Restart the workspace.")
                msg = json.loads(line)
                if "call" not in msg:
                    return msg
                self.guard()
                try:
                    data = {"value": self.model(msg["call"], msg["payload"])}
                except (OSError, KeyError, ValueError, http.client.HTTPException):
                    data = {
                        "error": "Local model unavailable. Check memory and restart the workspace."
                    }
                except Halt as err:
                    data = {"error": str(err)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, body=b"", mime="text/plain"):
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        pages = {
            "/": ("index.html", "text/html"),
            "/app.js": ("app.js", "text/javascript"),
            "/style.css": ("style.css", "text/css"),
            "/mark.svg": ("mark.svg", "image/svg+xml"),
        }
        if self.headers.get("Host") != self.server.address or self.path not in pages:
            return self.send(404)
        name, mime = pages[self.path]
        self.send(200, (ROOT / "web" / name).read_bytes(), mime + "; charset=utf-8")

    def do_POST(self):
        s = self.server
        if (
            self.path != "/api"
            or self.headers.get("Host") != s.address
            or self.headers.get("Origin") != "http://" + s.address
            or self.headers.get_content_type() != "application/json"
            or not secrets.compare_digest(
                self.headers.get("X-Session", "").encode(), s.secret.encode()
            )
        ):
            return self.send(403)
        try:
            count = int(self.headers.get("Content-Length", "0"))
            if not 0 < count <= 18 * 1024**2:
                return self.send(413)
            data = json.loads(self.rfile.read(count))
            if not isinstance(data, dict) or data.get("op") == "init":
                return self.send(400)
            result = s.session.run(data)
            self.send(200, json.dumps(result).encode(), "application/json")
        except Exception:
            self.send(503, b"Workspace stopped or unavailable.")


def server(session):
    httpd = ThreadingHTTPServer((LOOP, WEB), Handler)
    httpd.secret = secrets.token_urlsafe(32)
    httpd.session = session
    httpd.address = f"{LOOP}:{httpd.server_port}"
    return httpd


@contextlib.contextmanager
def service():
    path = shutil.which("ollama")
    if not path:
        raise Halt("Install the Ollama CLI first.")
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((LOOP, API))
    env = {
        k: os.environ[k]
        for k in ("HOME", "PATH", "USER", "TMPDIR", "OLLAMA_MODELS")
        if k in os.environ
    }
    env.update(
        OLLAMA_NO_CLOUD="1",
        OLLAMA_HOST=f"{LOOP}:{API}",
        OLLAMA_MAX_LOADED_MODELS="1",
        OLLAMA_NUM_PARALLEL="1",
        OLLAMA_NOPRUNE="1",
    )
    with subprocess.Popen(
        [path, "serve"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    ) as proc:
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise Halt(
                        "Private Ollama could not start. Check port 11537 and quit the Ollama app."
                    )
                try:
                    pins = digests()
                    break
                except OSError:
                    time.sleep(0.25)
            else:
                raise Halt("Timed out starting local Ollama.")
            yield proc, pins
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(4)
                except subprocess.TimeoutExpired:
                    proc.kill()


def local_engine():
    endpoint = (
        os.environ.get("DOCKER_HOST")
        or subprocess.check_output(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
            text=True,
        ).strip()
    )
    if (
        not endpoint.startswith("unix://")
        or os.environ.get("DOCKER_CONTEXT")
        and os.environ.get("DOCKER_HOST")
    ):
        raise Halt(
            "Select a local Docker-compatible context with a Unix socket "
            "(for Colima, run `colima start --runtime docker`)."
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--pin",
        action="store_true",
        help="Record the two installed digests without opening any project.",
    )
    parser.add_argument(
        "--check", action="store_true", help="Test both models on synthetic text only."
    )
    args = parser.parse_args()
    os.chdir(ROOT)
    # Do not allow two launchers to stop one another's containers.
    import fcntl

    STATE.mkdir(mode=0o700, exist_ok=True)
    lock = (STATE / "session.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise Halt("Another workspace is running.") from None
    os.umask(0o077)
    if not args.pin:
        check_offline()
        local_engine()
        subprocess.run(
            ["docker", "image", "inspect", "rfp-assist-worker:local"],
            stdout=subprocess.DEVNULL,
            check=True,
        )
    with service() as (proc, pins):
        if args.pin:
            PIN.write_text(json.dumps(pins, indent=2))
            print("Recorded local model identities in", PIN)
            return
        if not PIN.is_file() or pins != json.loads(PIN.read_text()):
            raise Halt(
                "Model lock missing or changed. Verify the models and run make pin."
            )

        stopping = threading.Event()

        def guard():
            check_offline()
            if stopping.is_set():
                raise Halt("The workspace has stopped.")
            if proc.poll() is not None:
                raise Halt("Ollama stopped.")

        def watchdog():
            while not stopping.wait(1):
                try:
                    guard()
                except Exception:
                    print(
                        "Network state changed or Ollama stopped. Closing.",
                        file=sys.stderr,
                        flush=True,
                    )
                    if proc.poll() is None:
                        proc.terminate()
                    _thread.interrupt_main()
                    return

        thread = threading.Thread(target=watchdog, daemon=True)
        thread.start()
        signal.signal(signal.SIGTERM, signal.default_int_handler)
        if args.check:
            vector = inference(
                "embed", ["task: search result | query: sample"], diagnostics=True
            )[0]
            schema = {
                "type": "object",
                "properties": {"ok": {"type": "boolean"}},
                "required": ["ok"],
            }
            result = inference(
                "chat",
                dict(system="Return JSON.", input="Set ok to true.", schema=schema),
                diagnostics=True,
            )
            if not vector or json.loads(result).get("ok") is not True:
                raise Halt("Model self-test failed.")
            stopping.set()
            print(f"Both models responded. Embedding dimensions: {len(vector)}.")
            return
        subprocess.run(
            COMPOSE + ["up", "--pull", "never", "--no-build", "--wait", "database"],
            check=True,
        )
        try:
            cmd = COMPOSE + [
                "run",
                "--rm",
                "--name",
                "rfp-assist-processor",
                "--pull",
                "never",
                "--no-deps",
                "-T",
                "worker",
            ]
            with subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8"
            ) as worker:
                indexed = 0
                loading = True

                def verified_inference(method, payload):
                    nonlocal indexed
                    if loading and method == "embed":
                        indexed += len(payload)
                        print(f"Embedding passages through {indexed}…", flush=True)
                    if pins != digests():
                        raise Halt(
                            "Installed models changed. Stop and verify before continuing."
                        )
                    return inference(method, payload)

                session = Session(worker, verified_inference, guard)
                print(
                    "Opening the local library. First indexing can take several minutes.",
                    flush=True,
                )
                init = session.run({"op": "init", "digest": pins, "notes": updates()})
                if not init.get("value"):
                    raise Halt(init.get("error", "Indexing failed."))
                loading = False
                print(
                    "Index ready. Run make knowledge-status in a second terminal.",
                    flush=True,
                )
                with server(session) as s:
                    print(
                        f"Open in a private window: http://{s.address}/#{s.secret}",
                        flush=True,
                    )
                    print("Stay disconnected. Press Ctrl+C to close.", flush=True)
                    try:
                        s.serve_forever()
                    finally:
                        stopping.set()
                        if worker.poll() is None:
                            worker.terminate()
        finally:
            stopping.set()
            subprocess.run(
                ["docker", "stop", "-t", "3", "rfp-assist-processor"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(COMPOSE + ["stop", "database"], check=False)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (Halt, OSError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
