"""Use the learner's installed Codex CLI for bounded, text-only generation."""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

from .generated_units import UnitError
from .unit_generation import Reply, UnitGenerator, check_run

MODEL = "gpt-6.1-terra"
MAX_CLI_BYTES = 512 * 1024
_MISSING = "Install or update the Codex CLI and make the codex executable available on your PATH."
_LOGIN = "Run codex login in your terminal and sign in with ChatGPT, not an API key."
_UNAVAILABLE = "Codex could not complete generation. Check your connection, model access and Codex usage limits."
_AUTH_CONFIG = ('-c', 'cli_auth_credentials_store="auto"')
_DISABLED_TOOLS = (
    "shell_tool", "unified_exec", "view_image", "image_generation", "browser_use", "computer_use",
    "apps", "plugins", "hooks", "memories", "multi_agent", "multi_agent_v2",
)


def _find_executable():
    # macOS apps opened from Finder do not inherit shell startup files.
    search_path = [entry for entry in os.get_exec_path() if Path(entry).is_absolute()]
    executable = "codex.exe" if os.name == "nt" else "codex"
    if os.name != "nt":
        search_path += [str(Path.home() / ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin"]
    for directory in search_path:
        found = shutil.which(str(Path(directory) / executable))
        if found:
            return found
    return None


def _run(command, prompt, cancelled, deadline):
    check_run(cancelled, deadline)
    # Retain the normal credential-store location, but not API keys, endpoint overrides or
    # the parent Codex session's configuration environment.
    env = {
        key: value for key, value in os.environ.items()
        if key == "CODEX_HOME" or not key.startswith(("OPENAI_", "CODEX_", "CHATGPT_"))
    }
    with (
        TemporaryDirectory(prefix="daily-dutch-codex-") as cwd,
        TemporaryFile() as prompt_file,
        TemporaryFile() as stdout,
        TemporaryFile() as stderr,
    ):
        prompt_file.write(prompt.encode("utf-8"))
        prompt_file.seek(0)
        try:
            process = subprocess.Popen(
                command, cwd=cwd, env=env, stdin=prompt_file, stdout=stdout, stderr=stderr,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                start_new_session=os.name != "nt",
            )
        except OSError as exc:
            raise UnitError(_MISSING) from exc
        try:
            while True:
                check_run(cancelled, deadline)
                if any(os.fstat(stream.fileno()).st_size > MAX_CLI_BYTES for stream in (stdout, stderr)):
                    raise UnitError("Codex returned too much output. Try a narrower topic.")
                if process.poll() is not None:
                    break
                cancelled.wait(min(0.1, max(0, deadline - time.monotonic())))
            stdout.seek(0)
            stderr.seek(0)
            output, errors = stdout.read(MAX_CLI_BYTES + 1), stderr.read(MAX_CLI_BYTES + 1)
            if max(len(output), len(errors)) > MAX_CLI_BYTES:
                raise UnitError("Codex returned too much output. Try a narrower topic.")
            return process.returncode, output.decode("utf-8", "replace"), errors.decode("utf-8", "replace")
        finally:
            if process.poll() is None:
                if os.name == "nt":
                    process.kill()
                else:
                    # Some CLI installations use a wrapper that spawns the native binary.
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                process.wait()


def _reply(stdout):
    message = None
    usage = None
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except (ValueError, RecursionError) as exc:
            raise UnitError("Codex returned unreadable output. Update the CLI and try again.") from exc
        if not isinstance(event, dict):
            raise UnitError("Codex returned unreadable output. Update the CLI and try again.")
        kind = event.get("type")
        if kind in {"error", "turn.failed"}:
            raise UnitError(_UNAVAILABLE)
        if kind in {"item.started", "item.updated", "item.completed"}:
            item = event.get("item")
            if not isinstance(item, dict):
                raise UnitError("Codex returned unreadable output. Update the CLI and try again.")
            if item.get("type") == "error" and item.get("severity") == "warning":
                continue
            if item.get("type") == "error":
                raise UnitError(_UNAVAILABLE)
            if item.get("type") not in {"agent_message", "reasoning"}:
                raise UnitError("Codex attempted to use a tool. Try a topic in your own words.")
            if kind == "item.completed" and item["type"] == "agent_message":
                message = item.get("text")
        elif kind == "turn.completed":
            usage = event.get("usage")
    if not isinstance(message, str) or not isinstance(usage, dict):
        raise UnitError(_UNAVAILABLE)
    return Reply(message, usage.get("input_tokens", 0), usage.get("output_tokens", 0))


class CodexCLI:
    def __init__(self):
        self.executable = _find_executable()

    def prepare(self, cancelled, deadline):
        if not self.executable:
            raise UnitError(_MISSING)
        status, stdout, stderr = _run(
            [self.executable, *_AUTH_CONFIG, "login", "status"], "",
            cancelled, min(deadline, time.monotonic() + 10),
        )
        lines = (stdout + "\n" + stderr).lower().splitlines()
        if status != 0 or "logged in using chatgpt" not in lines:
            raise UnitError(_LOGIN)

    def complete(self, system, prompt, tokens, cancelled, deadline):
        command = [
            self.executable, "-a", "never", "exec", "--ephemeral", "--ignore-user-config",
            "--ignore-rules", "--skip-git-repo-check", "--sandbox", "read-only", "--json",
            "--model", MODEL, *_AUTH_CONFIG, "-c", 'forced_login_method="chatgpt"',
            "-c", 'model_reasoning_effort="medium"', "-c", 'web_search="disabled"',
            "-c", "project_doc_max_bytes=0", "-c", "mcp_servers={}",
            "-c", "suppress_unstable_features_warning=true", "--enable", "skip_host_skill_discovery",
        ]
        for feature in _DISABLED_TOOLS:
            command.extend(("--disable", feature))
        command.append("-")
        stdin = f"{system}\nDo not use tools. Aim for at most {tokens} output tokens.\n\nInput JSON:\n{prompt}"
        status, stdout, stderr = _run(command, stdin, cancelled, deadline)
        if status != 0:
            if "unexpected argument" in stderr.lower() or "unknown feature" in stderr.lower():
                raise UnitError(_MISSING)
            raise UnitError(_UNAVAILABLE)
        return _reply(stdout)


def generate_unit(mode, submitted, level, *, cancelled, progress=None):
    if mode != "topic":
        raise UnitError("Create a Unit currently accepts topics only.")
    return UnitGenerator(CodexCLI(), compact=True, progress=progress)(
        mode, submitted, level, cancelled=cancelled,
    )
