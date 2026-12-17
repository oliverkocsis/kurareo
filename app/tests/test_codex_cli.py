import json
import os
import sys
import time
from threading import Event, Timer

import pytest

from src import codex_cli
from src.generated_units import UnitError
from tests.test_generated_units import appointment
from tests.test_unit_generation import drafts, review


def codex_events(value):
    return "\n".join(json.dumps(event) for event in (
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(value)}},
        {"type": "turn.completed", "usage": {"input_tokens": 20, "output_tokens": 10}},
    ))


def test_codex_generation_uses_fresh_draft_and_review(monkeypatch):
    goal, cards, task = drafts()
    responses = iter([{"goal": goal, "cards": cards, "task": task}, review()])
    calls = []

    def run(command, prompt, _cancelled, _deadline):
        calls.append((command, prompt))
        if command[-2:] == ["login", "status"]:
            assert not prompt
            return 0, "", "Logged in using ChatGPT"
        return 0, codex_events(next(responses)), ""

    monkeypatch.setattr(codex_cli, "_find_executable", lambda: "/usr/local/bin/codex")
    monkeypatch.setattr(codex_cli, "_run", run)
    unit = codex_cli.generate_unit("topic", "reschedule an appointment", "B1", cancelled=Event())
    assert unit == appointment()
    assert len(calls) == 3
    for command, prompt in calls[1:]:
        assert command == calls[1][0]
        assert "gpt-6.1-terra" in command
        assert 'model_reasoning_effort="medium"' in command
        assert 'forced_login_method="chatgpt"' in command
        assert "--ephemeral" in command
        assert "--ignore-user-config" in command
        assert "reschedule an appointment" in prompt
        assert not any("reschedule an appointment" in argument for argument in command)
    assert "Write one object" in calls[1][1]
    assert "critical Dutch teacher" in calls[2][1]
    assert task["sample_nl"] in calls[2][1]


def test_codex_generation_rechecks_once_after_a_substantive_repair(monkeypatch):
    goal, cards, task = drafts()
    finding = {"id": "v1", "severity": "substantive", "issue": "Wrong meaning", "fix": "Use reschedule"}
    cards[0]["english"] = "to cancel an appointment"
    responses = [
        {"goal": goal, "cards": cards, "task": task},
        review(findings=[finding]),
        {"v1": {"english": appointment()["cards"][0]["english"]}},
        review(findings=[finding]),
    ]
    calls = []

    def run(command, prompt, _cancelled, _deadline):
        if command[-2:] == ["login", "status"]:
            return 0, "Logged in using ChatGPT", ""
        calls.append(prompt)
        return 0, codex_events(responses[len(calls) - 1]), ""

    monkeypatch.setattr(codex_cli, "_find_executable", lambda: "/usr/local/bin/codex")
    monkeypatch.setattr(codex_cli, "_run", run)
    with pytest.raises(UnitError, match="still found issues"):
        codex_cli.generate_unit("topic", "reschedule", "B1", cancelled=Event())
    assert len(calls) == 4
    assert "Fix every finding" in calls[2]
    assert "to cancel an appointment" not in calls[3]


def test_codex_rejects_api_key_login_before_sending_topic(monkeypatch):
    monkeypatch.setattr(codex_cli, "_find_executable", lambda: "/usr/local/bin/codex")

    def check_only(command, prompt, _cancelled, _deadline):
        assert command[-2:] == ["login", "status"]
        assert not prompt
        return 0, "", "Logged in using an API key"

    monkeypatch.setattr(codex_cli, "_run", check_only)
    with pytest.raises(UnitError, match="sign in with ChatGPT"):
        codex_cli.generate_unit("topic", "reschedule", "B1", cancelled=Event())


def test_codex_rejects_tool_events_even_with_a_valid_final_message():
    event = {"type": "item.started", "item": {"type": "command_execution"}}
    with pytest.raises(UnitError, match="attempted to use a tool"):
        codex_cli._reply(json.dumps(event) + "\n" + codex_events(review()))


def test_codex_ignores_cli_warnings_but_requires_a_successful_turn():
    warning = {"type": "item.completed", "item": {"type": "error", "severity": "warning"}}
    assert json.loads(codex_cli._reply(json.dumps(warning) + "\n" + codex_events(review())).content) == review()
    with pytest.raises(UnitError, match="could not complete"):
        codex_cli._reply(codex_events(review()).splitlines()[0])


def test_codex_reports_a_missing_cli_without_running_generation(monkeypatch):
    monkeypatch.setattr(codex_cli, "_find_executable", lambda: None)
    with pytest.raises(UnitError, match="on your PATH"):
        codex_cli.generate_unit("topic", "reschedule", "B1", cancelled=Event())
    with pytest.raises(UnitError, match="topics only"):
        codex_cli.generate_unit("source", "some excerpt", "B1", cancelled=Event())


def test_codex_process_keeps_prompt_off_arguments_and_api_keys_out_of_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic")
    monkeypatch.setenv("CODEX_API_KEY", "synthetic")
    script = (
        'import os, sys; '
        'assert not any(key in os.environ for key in ("CODEX_API_KEY", "OPENAI_API_KEY")); '
        'assert "synthetic topic" not in repr(sys.argv[1:]); '
        'assert not os.path.exists("AGENTS.md"); '
        'print(sys.stdin.read())'
    )
    code, stdout, stderr = codex_cli._run(
        [os.path.abspath(sys.executable), "-c", script],
        "synthetic topic", Event(), time.monotonic() + 5,
    )
    assert (code, stdout.strip(), stderr) == (0, "synthetic topic", "")


def test_codex_process_cancellation_interrupts_a_blocked_turn():
    cancelled = Event()
    timer = Timer(0.1, cancelled.set)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(UnitError, match="cancelled"):
            codex_cli._run(
                [os.path.abspath(sys.executable), "-c", "import time; time.sleep(10)"],
                "", cancelled, started + 5,
            )
    finally:
        timer.cancel()
    assert time.monotonic() - started < 2
