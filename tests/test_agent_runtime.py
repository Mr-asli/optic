from __future__ import annotations

import pytest

from optic_core.agent import BoundedAgent
from optic_core.contracts import ModelResponse
from optic_core.tools import ToolRegistry, ToolSpec


class SequenceAdapter:
    def __init__(self, *responses): self.responses = list(responses)
    def complete(self, request):
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value


class Journal:
    def __init__(self, fail_at=None):
        self.events = []
        self.fail_at = fail_at
    def append(self, run_id, sequence, event_type, detail):
        self.events.append((run_id, sequence, event_type, detail))
        if event_type == self.fail_at:
            raise OSError("journal failure")


def response(value):
    return ModelResponse(content=value, provider="test", model="test")


def test_agent_validates_constructor_and_run_contracts():
    for kwargs in ({"max_steps": 0}, {"max_observations": True}, {"max_context_chars": 0}, {"journal": object()}):
        with pytest.raises(ValueError):
            BoundedAgent(SequenceAdapter(), ToolRegistry(), **kwargs)
    agent = BoundedAgent(SequenceAdapter(response('{"action":"finish","answer":"ok"}')), ToolRegistry())
    for goal, approved in (("", frozenset()), ("x", set()), ("x" * 20_001, frozenset())):
        with pytest.raises(ValueError):
            agent.run(goal, approved_tools=approved)
    with pytest.raises(ValueError, match="run_id"):
        BoundedAgent(SequenceAdapter(), ToolRegistry(), journal=Journal()).run("task")


def test_agent_finishes_cleanly_and_rejects_malformed_planner_outputs():
    result = BoundedAgent(SequenceAdapter(response('{"action":"finish","answer":"done"}')), ToolRegistry()).run("task")
    assert result.status == "completed" and result.answer == "done"
    for raw in ('[]', '{"action":"finish","answer":" "}', '{"action":"finish","answer":"ok","extra":1}',
                '{"action":"tool","name":"x","arguments":{},"reason":"r","extra":1}',
                '{"action":"unknown"}', '{"action":"finish","answer":"ok","answer":"dup"}',
                '{"action":"finish","answer":NaN}'):
        result = BoundedAgent(SequenceAdapter(response(raw)), ToolRegistry()).run("task")
        assert result.status == "failed"


def test_agent_requires_approval_before_tool_side_effects():
    calls = []
    tools = ToolRegistry()
    tools.register(ToolSpec("lookup", "read-only", lambda args: calls.append(args) or "result"))
    result = BoundedAgent(SequenceAdapter(response('{"action":"tool","name":"lookup","arguments":{}}')), tools).run("task")
    assert result.status == "approval_required" and calls == []
    result = BoundedAgent(SequenceAdapter(response('{"action":"tool","name":"unknown","arguments":{}}')), tools).run("task")
    assert result.status == "failed" and calls == []


def test_agent_executes_approved_tool_and_reaches_finish():
    calls = []
    tools = ToolRegistry()
    tools.register(ToolSpec("lookup", "read-only", lambda args: calls.append(args) or "result"))
    adapter = SequenceAdapter(
        response('{"action":"tool","name":"lookup","arguments":{"q":"x"}}'),
        response('{"action":"finish","answer":"complete"}'),
    )
    result = BoundedAgent(adapter, tools).run("task", approved_tools=frozenset({"lookup"}))
    assert result.status == "completed" and result.answer == "complete"
    assert calls == [{"q": "x"}]


def test_agent_journal_failures_prevent_or_report_side_effects():
    tools = ToolRegistry()
    tools.register(ToolSpec("lookup", "read-only", lambda args: "result"))
    start_failed = BoundedAgent(SequenceAdapter(response('{"action":"finish","answer":"ok"}')), tools, journal=Journal("run_started"))
    assert start_failed.run("task", run_id="run").status == "failed"
    before_tool = BoundedAgent(SequenceAdapter(response('{"action":"tool","name":"lookup","arguments":{}}')), tools, journal=Journal("tool_started"))
    assert before_tool.run("task", approved_tools=frozenset({"lookup"}), run_id="run").status == "failed"
    after_tool = BoundedAgent(SequenceAdapter(response('{"action":"tool","name":"lookup","arguments":{}}')), tools, journal=Journal("tool_completed"))
    assert after_tool.run("task", approved_tools=frozenset({"lookup"}), run_id="run").status == "outcome_unknown"


def test_agent_handles_adapter_memory_and_tool_failures_without_leaking_details():
    class BadMemory:
        def search(self, *args, **kwargs): raise RuntimeError("private memory path")
    agent = BoundedAgent(SequenceAdapter(response('{"action":"finish","answer":"ok"}')), ToolRegistry())
    assert agent.run("task", memory=BadMemory()).status == "failed"
    assert BoundedAgent(SequenceAdapter(RuntimeError("secret")), ToolRegistry()).run("task").status == "failed"
    tools = ToolRegistry()
    tools.register(ToolSpec("bad", "bad", lambda args: (_ for _ in ()).throw(RuntimeError("secret"))))
    result = BoundedAgent(SequenceAdapter(
        response('{"action":"tool","name":"bad","arguments":{}}'),
        response('{"action":"finish","answer":"done"}'),
    ), tools).run("task", approved_tools=frozenset({"bad"}))
    assert result.status == "completed"
    assert all("secret" not in step.detail for step in result.steps)


def test_agent_step_limit_and_context_guard():
    tool = ToolRegistry()
    adapter = SequenceAdapter(*[response('{"action":"tool","name":"none","arguments":{}}') for _ in range(2)])
    result = BoundedAgent(adapter, tool, max_steps=2).run("task")
    assert result.status == "failed"  # unknown tool is rejected before the step budget
    with pytest.raises(ValueError):
        BoundedAgent(SequenceAdapter(), ToolRegistry(), max_context_chars=500).run("x" * 100)


def test_tool_registry_validates_registration_and_execution_contracts():
    from optic_core.tools import ToolRegistry, ToolSpec
    for kwargs in ({"max_tools": True}, {"max_output_chars": 0}, {"max_argument_chars": 200_001}):
        with pytest.raises(ValueError):
            ToolRegistry(**kwargs)
    registry = ToolRegistry(max_tools=1, max_output_chars=3)
    for spec in ("bad", ToolSpec("bad-name", "description", lambda args: "ok"),
                 ToolSpec("bad", " ", lambda args: "ok"), ToolSpec("bad", "description", None),
                 ToolSpec("bad", "description", lambda args: "ok", requires_approval="yes")):
        with pytest.raises(ValueError):
            registry.register(spec)
    spec = ToolSpec("good", "description", lambda args: "result")
    registry.register(spec)
    with pytest.raises(ValueError, match="full"):
        registry.register(ToolSpec("other", "description", lambda args: "ok"))
    assert registry.is_registered("good") is True
    assert registry.is_registered(None) is False
    assert registry.describe() == (("good", "description", True),)
    assert registry.requires_approval("good") is True
    with pytest.raises(ValueError):
        registry.requires_approval("missing")
    with pytest.raises(ValueError):
        registry.execute("missing", {})
    with pytest.raises(ValueError):
        registry.execute("good", [])
    with pytest.raises(ValueError):
        registry.execute("good", {}, approved="yes")
    with pytest.raises(ValueError, match="finite JSON"):
        registry.execute("good", {"x": float("nan")})
    with pytest.raises(PermissionError):
        registry.execute("good", {})
    assert registry.execute("good", {}, approved=True) == "res"
    bad_return = ToolRegistry()
    bad_return.register(ToolSpec("bad", "description", lambda args: 1, requires_approval=False))
    with pytest.raises(TypeError):
        bad_return.execute("bad", {})
