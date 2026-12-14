"""A text-only, loopback-only Ollama client. It cannot change server configuration."""

from __future__ import annotations

import http.client
import json
import socket
import time
from threading import Event, Thread

from .generated_units import UnitError
from .unit_generation import Reply, UnitGenerator, check_run

PRODUCTION_MODELS = ("qwen3.5:4b", "qwen3.5:4b-q4_K_M")
EVALUATION_MODELS = (*PRODUCTION_MODELS, "qwen3.5:2b", "qwen3.5:2b-q4_K_M")
CONTEXT_TOKENS = 4096
MAX_RESPONSE_BYTES = 2 * 1024 * 1024


class _InvalidEnvelope(UnitError):
    pass


def _is_remote(entry: dict) -> bool:
    return bool(entry.get("remote_host") or entry.get("remote_model") or "cloud" in entry.get("name", "").lower())


def _interrupt(sock, stopped: Event, cancelled: Event, deadline: float):
    while not stopped.wait(max(0, min(0.1, deadline - time.monotonic()))):
        if cancelled.is_set() or time.monotonic() >= deadline:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            return


class Ollama:
    def __init__(self, models=PRODUCTION_MODELS, *, cpu_only=True):
        if not models or any(model not in EVALUATION_MODELS for model in models):
            raise UnitError("Use an allowed, locally installed Qwen model.")
        self.models = models
        self.cpu_only = cpu_only
        self.model = None
        self.details = None

    def _request(self, path, body, cancelled, deadline):
        check_run(cancelled, deadline)
        # http.client does not follow redirects or read proxy/environment configuration.
        connect_timeout = max(0.001, min(4, deadline - time.monotonic()))
        connection = http.client.HTTPConnection("127.0.0.1", 11434, timeout=connect_timeout)
        stopped = Event()
        watchdog = None
        try:
            connection.connect()
            check_run(cancelled, deadline)
            sock = connection.sock
            remaining = max(0.001, deadline - time.monotonic())
            sock.settimeout(remaining)
            watchdog = Thread(target=_interrupt, args=(sock, stopped, cancelled, deadline), daemon=True)
            watchdog.start()
            if body is None:
                connection.request("GET", path)
            else:
                connection.request("POST", path, json.dumps(body, ensure_ascii=False).encode(),
                                   {"Content-Type": "application/json"})
            with connection.getresponse() as response:
                if response.status in (401, 403):
                    raise UnitError("Ollama refused local access. Start a local Ollama server without a cloud sign-in.")
                if response.status == 404:
                    raise UnitError("Ollama could not find the model. Install the local Qwen 3.5 4B model and retry.")
                if response.status != 200:
                    raise UnitError(f"Ollama returned HTTP {response.status}. Check the local server and model, then retry.")
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except (OSError, http.client.HTTPException) as exc:
            check_run(cancelled, deadline)
            if isinstance(exc, TimeoutError):
                raise UnitError("Ollama did not respond in time. Try again when the local server is idle.") from exc
            raise UnitError("Could not reach local Ollama. Start Ollama on this computer and try again.") from exc
        finally:
            stopped.set()
            connection.close()
            if watchdog is not None:
                watchdog.join()
        check_run(cancelled, deadline)
        try:
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError("Body too large")
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("Expected an object")
        except (ValueError, RecursionError) as exc:
            raise _InvalidEnvelope("Ollama returned an unreadable response. Restart or update Ollama and try again.") from exc
        return data

    def prepare(self, cancelled, deadline):
        self.model = None
        self.details = None
        deadline = min(deadline, time.monotonic() + 10)
        inventory = self._request("/api/tags", None, cancelled, deadline).get("models")
        if not isinstance(inventory, list):
            raise UnitError("Ollama did not return its local model list. Restart or update Ollama.")
        for model in self.models:
            entry = next((entry for entry in inventory if isinstance(entry, dict) and entry.get("name") == model), None)
            if entry is None or _is_remote(entry):
                continue
            shown = self._request("/api/show", {"model": model}, cancelled, deadline)
            details = shown.get("details", {})
            capabilities = shown.get("capabilities", [])
            if _is_remote(shown) or not isinstance(details, dict) or not isinstance(capabilities, list):
                continue
            if details.get("family") not in ("qwen35", "qwen3_5") or "completion" not in capabilities:
                continue
            formats = ("gguf",) if self.cpu_only else ("gguf", "safetensors")
            if details.get("format") not in formats or not entry.get("digest"):
                continue
            self.model = model
            self.details = {**details, "digest": entry["digest"]}
            return
        raise UnitError("No matching local Qwen model is installed. In Ollama, download "
                        "qwen3.5:4b-q4_K_M (CPU-compatible), then try again.")

    def complete(self, system, prompt, tokens, cancelled, deadline):
        if self.model is None:
            raise UnitError("Check the installed local model before generating a lesson.")
        options = {
            "num_ctx": CONTEXT_TOKENS, "num_predict": tokens, "temperature": 0.2,
            "seed": 42, "presence_penalty": 1.2,
        }
        if self.cpu_only:
            options["num_gpu"] = 0
        try:
            data = self._request("/api/chat", {
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                "stream": False, "think": False, "keep_alive": "2m", "options": options,
            }, cancelled, deadline)
        except _InvalidEnvelope:
            return Reply("")
        message = data.get("message", {})
        if not isinstance(message, dict):
            message = {}
        content = message.get("content")
        answered = data.get("done") is True and data.get("done_reason") == "stop" and not message.get("tool_calls")
        prompt_tokens, output_tokens = data.get("prompt_eval_count", 0), data.get("eval_count", 0)
        return Reply(
            content if answered and isinstance(content, str) else "",
            prompt_tokens if type(prompt_tokens) is int else 0,
            output_tokens if type(output_tokens) is int else 0,
        )


def generate_unit(mode, submitted, level, *, cancelled, progress=None):
    return UnitGenerator(Ollama(), strategy="split", progress=progress)(mode, submitted, level, cancelled=cancelled)
