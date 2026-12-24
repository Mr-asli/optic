import pytest

from optic_core.contracts import MemoryRecord, ModelResponse, TaskRequest, TaskStatus
from optic_core.errors import ContractError


def test_task_contract_rejects_empty_prompt():
    with pytest.raises(ContractError):
        TaskRequest(task_id="t-1", prompt=" ")


def test_model_response_requires_provider_identity_and_valid_usage():
    with pytest.raises(ContractError):
        ModelResponse(content="ok", provider="", model="m")
    with pytest.raises(ContractError):
        ModelResponse(content="ok", provider="p", model="m", usage={"tokens": -1})


def test_memory_record_digest_normalizes_whitespace_and_case():
    a = MemoryRecord("a", "A useful   fact", "test")
    b = MemoryRecord("b", " a USEFUL fact ", "test")
    assert a.content_digest == b.content_digest
    assert TaskStatus.PENDING.value == "pending"


def test_task_and_memory_repr_do_not_expose_prompt_or_content():
    task = TaskRequest("t-1", "private prompt text", metadata={"private": "secret"})
    memory = MemoryRecord("m-1", "private memory text", "test", metadata={"token": "secret"})
    assert "private prompt text" not in repr(task)
    assert "secret" not in repr(task)
    assert "private memory text" not in repr(memory)
    assert "secret" not in repr(memory)


def test_model_response_rejects_oversized_content():
    from optic_core.contracts import MAX_MODEL_RESPONSE_CHARS
    with pytest.raises(ContractError):
        ModelResponse(content="x" * (MAX_MODEL_RESPONSE_CHARS + 1), provider="mock", model="mock")


def test_contract_metadata_is_recursively_immutable_and_detached():
    original = {"nested": {"items": ["a", "b"]}}
    task = TaskRequest("immutable", "prompt", metadata=original)
    original["nested"]["items"].append("c")
    assert task.metadata["nested"]["items"] == ("a", "b")
    with pytest.raises(TypeError):
        task.metadata["nested"]["changed"] = True
    with pytest.raises(AttributeError):
        task.metadata["nested"]["items"].append("d")


def test_contract_metadata_rejects_non_finite_numbers():
    with pytest.raises(ContractError):
        MemoryRecord("m", "fact", "test", metadata={"score": float("nan")})
