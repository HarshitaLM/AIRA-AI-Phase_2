"""AIRA Phase 2 Offline Web Server — 100% Pure Python 3 Standard Library.

Zero external packages, zero pip installs, zero AI APIs, zero internet required.
Serves the frontend website and offline JSON API endpoints on http://0.0.0.0:3000.
"""

import datetime
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List
from urllib.parse import unquote, urlparse

# Ensure UTF-8 console output on Windows PyCharm consoles (avoids UnicodeEncodeError for □ / —)
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure project root is on sys.path regardless of PyCharm's working directory setting
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from phase2.dialogue import (  # noqa: E402
    get_proof_presets,
    process_turn,
    prove_goal,
    run_benchmark_suite,
)
from phase2.knowledge_base import BASE_FACTS, FOL_RULES, TOPIC_UNITS  # noqa: E402

FRONTEND_DIR = ROOT_DIR / "frontend"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "3000"))

# In-memory session stores for dialogue memory and logs
_session_states: Dict[str, dict] = {}
_logged_sessions: Dict[str, dict] = {}
_next_message_id = 1


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()[:19]


def _get_session_state(session_id: str) -> dict:
    if session_id not in _session_states:
        _session_states[session_id] = {
            "sessionFacts": [],
            "pendingFollowUp": None,
            "lastProof": None,
            "lastTopic": None,
        }
    return _session_states[session_id]


def _log_message(session_id: str, role: str, content: str, latency_ms=None) -> None:
    global _next_message_id
    if session_id not in _logged_sessions:
        _logged_sessions[session_id] = {"created_at": _now_iso(), "messages": []}
    _logged_sessions[session_id]["messages"].append(
        {
            "id": _next_message_id,
            "role": role,
            "content": content,
            "timestamp": _now_iso(),
            "latency_ms": latency_ms,
        }
    )
    _next_message_id += 1


class AiraHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Keep logs clean during normal preview operation
        return

    def _send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        try:
            body = self.rfile.read(length).decode("utf-8")
            parsed = json.loads(body)
            return parsed if isinstance(parsed, dict) else {}
        except (ValueError, UnicodeDecodeError):
            return {}

    def _serve_static(self, req_path: str) -> None:
        if req_path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        rel = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
        candidate = (FRONTEND_DIR / rel).resolve()

        # Prevent path traversal outside frontend/
        if not str(candidate).startswith(str(FRONTEND_DIR.resolve())) or not candidate.is_file():
            self.send_response(404)
            self.end_headers()
            return

        mime, _ = mimetypes.guess_type(str(candidate))
        content_type = mime or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript",):
            content_type += "; charset=utf-8"

        data = candidate.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self) -> None:
        path = unquote(urlparse(self.path).path)

        if path == "/api/health":
            self._send_json(
                {
                    "status": "AIRA Phase 2 offline Python logic backend is running",
                    "mode": "offline-rules-only-python",
                }
            )
            return

        if path == "/api/kb":
            self._send_json(
                {
                    "facts": [list(f) for f in BASE_FACTS],
                    "rules": [r.to_dict() for r in FOL_RULES],
                    "topics": TOPIC_UNITS,
                }
            )
            return

        if path == "/api/proofs":
            self._send_json({"presets": get_proof_presets()})
            return

        if path == "/api/benchmark":
            self._send_json({"results": run_benchmark_suite()})
            return

        if path in ("/report", "/report.html"):
            report_file = (ROOT_DIR / "report_internal" / "report.html").resolve()
            if report_file.is_file():
                data = report_file.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass
                return
            self._send_json({"error": "Internal report is local-only and not included."}, status=404)
            return

        if path.startswith("/api/history/"):
            session_id = path[len("/api/history/") :]
            record = _logged_sessions.get(session_id)
            messages: List[dict] = (
                [
                    {
                        "id": m["id"],
                        "role": m["role"],
                        "content": m["content"],
                        "timestamp": m["timestamp"],
                    }
                    for m in record["messages"]
                ]
                if record
                else []
            )
            self._send_json({"session_id": session_id, "messages": messages})
            return

        self._serve_static(path)

    def do_POST(self) -> None:
        path = unquote(urlparse(self.path).path)

        if path == "/api/chat":
            body = self._read_json()
            session_id = body.get("session_id") if isinstance(body.get("session_id"), str) else ""
            raw_message = body.get("message") if isinstance(body.get("message"), str) else ""

            if not session_id:
                self._send_json({"reply": "Missing session_id."}, status=400)
                return

            state = _get_session_state(session_id)
            text = raw_message.strip()
            if text:
                _log_message(session_id, "user", text)

            result = process_turn(raw_message, state)
            if text:
                _log_message(session_id, "assistant", result["reply"], result["latency_ms"])

            self._send_json(
                {
                    "reply": result["reply"],
                    "latency_ms": result["latency_ms"],
                    "intentInfo": result["intentInfo"],
                    "proof": result.get("proof"),
                }
            )
            return

        if path.startswith("/api/reset/"):
            session_id = path[len("/api/reset/") :]
            _session_states.pop(session_id, None)
            self._send_json({"status": "Conversation memory cleared"})
            return

        if path == "/api/prove":
            body = self._read_json()
            goal = body.get("goal")
            if not isinstance(goal, list) or len(goal) == 0:
                self._send_json(
                    {"error": "Provide a goal array like ['optimal', 'BFS', 'EightPuzzle']"},
                    status=400,
                )
                return
            self._send_json(prove_goal(goal))
            return

        self._send_json({"error": "Not found"}, status=404)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    try:
        server = ReusableThreadingHTTPServer((HOST, PORT), AiraHandler)
    except OSError as exc:
        print(
            f"Could not start AIRA on port {PORT} ({exc}). "
            f"Stop any running copy of server.py or set PORT to another number (e.g. PORT=3001).",
            flush=True,
        )
        return

    print(f"AIRA Phase 2 Python server is running (100% offline, zero external APIs).", flush=True)
    print(f"Open in your browser: http://localhost:{PORT}", flush=True)
    print("Press Stop (or Ctrl+C) to shut down the server.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAIRA server stopped.", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
