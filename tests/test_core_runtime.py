from optic_core.adapters.mock import MockModelAdapter
from optic_core.contracts import TaskRequest, TaskStatus
from optic_core.runtime import Orchestrator


def test_orchestrator_uses_provider_neutral_contract():
    result = Orchestrator(MockModelAdapter()).execute(TaskRequest("t-1", "hello"))
    assert result.status is TaskStatus.SUCCEEDED
    assert result.response.content == "Mock response: hello"


def test_orchestrator_normalizes_adapter_failure_without_leaking_exception():
    def fail(_request):
        raise RuntimeError("private provider detail")
    result = Orchestrator(MockModelAdapter(fail)).execute(TaskRequest("t-2", "hello"))
    assert result.status is TaskStatus.FAILED
    assert result.error_code == "RuntimeError"
    assert "private provider detail" not in result.error_message


def test_orchestrator_rejects_oversized_prompt():
    result = Orchestrator(MockModelAdapter(), max_context_chars=5).execute(TaskRequest("t-3", "123456"))
    assert result.status is TaskStatus.FAILED
    assert result.error_code == "context_limit_exceeded"


def test_orchestrator_can_read_bounded_wake_context():
    from optic_core.contracts import MemoryRecord
    from optic_core.memory import WakeMemory
    wake = WakeMemory(max_items=4, max_chars=100)
    wake.add(MemoryRecord("m1", "remember this", "test"))
    seen = {}
    def responder(request):
        seen["context"] = request.context
        return "ok"
    result = Orchestrator(MockModelAdapter(responder), wake_memory=wake).execute(TaskRequest("t-4", "continue"))
    assert result.status is TaskStatus.SUCCEEDED
    assert seen["context"] == ("remember this",)


def test_orchestrator_preserves_explicit_context_before_older_wake_context():
    from optic_core.contracts import MemoryRecord
    from optic_core.memory import WakeMemory
    wake = WakeMemory(max_items=4, max_chars=100)
    wake.add(MemoryRecord("old", "old wake", "test"))
    seen = {}
    def responder(request):
        seen["context"] = request.context
        return "ok"
    runtime = Orchestrator(MockModelAdapter(responder), max_context_chars=16, wake_memory=wake)
    runtime.execute(TaskRequest("t-5", "prompt", context=("explicit",)))
    assert seen["context"] == ("explicit",)


def test_runtime_factory_wires_components_without_writing_files(tmp_path):
    from optic_core.config import Settings
    from optic_core.runtime import create_runtime

    settings = Settings(data_dir=tmp_path, max_wake_items=3, max_context_chars=512)
    components = create_runtime(MockModelAdapter(), settings)
    assert components.orchestrator.wake_memory is components.wake_memory
    assert components.memory_store.path == tmp_path / "memory.json"
    assert components.wake_memory.max_items == 3
    assert not (tmp_path / "memory.json").exists()
    result = components.orchestrator.execute(TaskRequest("factory", "hello"))
    assert result.status is TaskStatus.SUCCEEDED
