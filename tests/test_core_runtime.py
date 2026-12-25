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


def test_runtime_factory_uses_sqlite_store_by_default(tmp_path):
    from optic_core.config import Settings
    from optic_core.runtime import create_runtime

    settings = Settings(data_dir=tmp_path, max_wake_items=3, max_context_chars=512)
    components = create_runtime(MockModelAdapter(), settings)
    assert components.orchestrator.wake_memory is components.wake_memory
    assert components.memory_store.path == tmp_path / "memory.sqlite3"
    assert components.wake_memory.max_items == 3
    assert (tmp_path / "memory.sqlite3").exists()
    result = components.orchestrator.execute(TaskRequest("factory", "hello"))
    assert result.status is TaskStatus.SUCCEEDED



def test_settings_from_env_rejects_invalid_values_and_normalizes_provider(tmp_path):
    import pytest
    from optic_core.config import Settings
    from optic_core.errors import ConfigurationError
    for env in ({"OPTIC_LOG_LEVEL": "TRACE"}, {"OPTIC_ENV": "unknown"}, {"OPTIC_DATA_DIR": " "},
                {"OPTIC_MODEL_PROVIDER": "unknown"}, {"OPTIC_MODEL_PROVIDER": "openai-compatible"},
                {"OPTIC_MODEL_PROVIDER": "ollama"}, {"OPTIC_MEMORY_BACKEND": "unknown"},
                {"OPTIC_MAX_WAKE_ITEMS": "0"}, {"OPTIC_MAX_CONTEXT_CHARS": "1"},
                {"OPTIC_MODEL_TIMEOUT_SECONDS": "nan"}, {"OPTIC_MODEL_TIMEOUT_SECONDS": "601"}):
        with pytest.raises(ConfigurationError):
            Settings.from_env(env)
    settings = Settings.from_env({"OPTIC_LOG_LEVEL": "debug", "OPTIC_ENV": "TEST",
                                  "OPTIC_MODEL_PROVIDER": "ollama", "OPTIC_MODEL_NAME": "qwen",
                                  "OPTIC_OLLAMA_API_KEY": " secret ", "OPTIC_DATA_DIR": str(tmp_path)})
    assert settings.log_level == "DEBUG" and settings.model_base_url == "http://127.0.0.1:11434"
    assert settings.model_api_key == "secret"


def test_runtime_factory_requires_provider_and_selects_adapters(tmp_path):
    import pytest
    from optic_core.config import Settings
    from optic_core.errors import ConfigurationError
    from optic_core.runtime import create_runtime
    with pytest.raises(ConfigurationError, match="provide a ModelAdapter"):
        create_runtime(settings=Settings(data_dir=tmp_path))
    ollama_settings = Settings(data_dir=tmp_path / "ollama", model_provider="ollama", model_name="qwen")
    runtime = create_runtime(settings=ollama_settings)
    assert runtime.orchestrator.adapter.__class__.__name__ == "OllamaAdapter"
    openai_settings = Settings(data_dir=tmp_path / "openai", model_provider="openai-compatible",
                               model_name="model", model_base_url="https://api.example.test/v1")
    runtime = create_runtime(settings=openai_settings)
    assert runtime.orchestrator.adapter.__class__.__name__ == "OpenAICompatibleAdapter"
