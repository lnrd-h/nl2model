"""Minimal web interface: scenario in, clarification, run, file and protocol out."""

from __future__ import annotations

import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path

from .clarify import Clarification, clarify, with_clarification
from .llm import load_env, load_models
from .package import load_package
from .run import run, write_protocol


class App:
    def __init__(self, languages: Path, models: Path, runs: Path):
        self.packages = {p.name: p for p in sorted(languages.iterdir()) if (p / "package.yaml").exists()}
        self.models = {k: v for k, v in load_models(models).items() if not k.startswith("judge")}
        self.runs = runs.resolve()
        self.pending: dict[str, Clarification] = {}
        self.lock = threading.Lock()

    def config(self) -> dict:
        langs = []
        for name, root in self.packages.items():
            pkg = load_package(root)
            langs.append({"name": name, "title": pkg.title, "routes": pkg.routes})
        return {"languages": langs, "models": list(self.models)}

    def clarify(self, body: dict) -> dict:
        pkg = load_package(self.packages[body["language"]])
        c = clarify(pkg, self.models[body["model"]], body["scenario"].strip(), "ask")
        token = uuid.uuid4().hex
        with self.lock:
            self.pending[token] = c
        return {"token": token, "questions": c.questions, "assumptions": c.assumptions}

    def run(self, body: dict) -> dict:
        pkg = load_package(self.packages[body["language"]])
        model_name, route = body["model"], body["route"]
        scenario = body["scenario"].strip()
        message, extra = scenario, {"interface": "ui"}
        if body.get("token"):
            with self.lock:
                c = self.pending.pop(body["token"])
            c.answers = {int(i): a.strip() for i, a in (body.get("answers") or {}).items() if a and a.strip()}
            message = with_clarification(scenario, c)
            extra |= {"clarification": c.protocol(), "user_message": message}
        result, system = run(pkg, model_name, self.models[model_name], message, route)
        folder = write_protocol(self.runs, pkg, model_name, self.models[model_name], route, scenario, system,
                                result, extra=extra)
        return {"status": result.status, "reason": result.reason, "calls": len(result.rounds),
                "seconds": result.seconds, "run": folder.name,
                "file": f"model{pkg.file_extension}" if result.output else None}

    def run_file(self, run_id: str, name: str) -> Path | None:
        path = (self.runs / run_id / name).resolve()
        return path if path.is_file() and path.parent.parent == self.runs else None


def _handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str, headers: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, data):
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            parts = self.path.split("?")[0].strip("/").split("/")
            if parts == [""]:
                page = files("nl2model").joinpath("static/ui.html").read_bytes()
                return self._send(200, page, "text/html; charset=utf-8")
            if parts == ["api", "config"]:
                return self._json(200, app.config())
            if len(parts) == 4 and parts[:2] == ["api", "runs"]:
                path = app.run_file(parts[2], parts[3])
                if path is None:
                    return self._json(404, {"error": "not found"})
                headers = {"Content-Disposition": f'attachment; filename="{path.name}"'} if path.suffix != ".json" else {}
                ctype = "application/json; charset=utf-8" if path.suffix == ".json" else "application/octet-stream"
                return self._send(200, path.read_bytes(), ctype, headers)
            self._json(404, {"error": "not found"})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            action = {"/api/clarify": app.clarify, "/api/run": app.run}.get(self.path)
            if action is None:
                return self._json(404, {"error": "not found"})
            try:
                self._json(200, action(body))
            except Exception as exc:
                self._json(500, {"error": f"{type(exc).__name__}: {exc}"})

        def log_message(self, format, *args):
            print(f"{self.address_string()} {format % args}")

    return Handler


def serve(port: int, languages: Path, models: Path, env_file: Path, runs: Path) -> None:
    load_env(env_file)
    runs.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler(App(languages, models, runs)))
    print(f"nl2model UI on http://127.0.0.1:{port}")
    server.serve_forever()
