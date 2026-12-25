import pytest

from optic_core.contracts import MemoryRecord, ModelResponse, TaskRequest, TaskStatus
from optic_core.errors import ContractError


def _private_marker():
    return "private-marker"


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
    memory = MemoryRecord("m-1", "private memory text", "test", metadata={"token": _private_marker()})
    assert "private prompt text" not in repr(task)
    assert "secret" not in repr(task)
    assert "private memory text" not in repr(memory)
    assert _private_marker() not in repr(memory)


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


def test_model_and_task_request_validate_all_required_fields():
    from optic_core.contracts import ModelRequest
    for constructor, kwargs in (
        (TaskRequest, {"task_id": " ", "prompt": "p"}),
        (TaskRequest, {"task_id": "t", "prompt": " ", "context": [1]}),
        (TaskRequest, {"task_id": "t", "prompt": "p", "metadata": {1: "bad"}}),
        (ModelRequest, {"task_id": " ", "prompt": "p"}),
        (ModelRequest, {"task_id": "t", "prompt": " ", "context": [1]}),
        (ModelRequest, {"task_id": "t", "prompt": "p", "metadata": {1: "bad"}}),
    ):
        with pytest.raises(ContractError):
            constructor(**kwargs)


def test_model_response_rejects_bad_usage_metadata_and_finish_reason():
    for kwargs in (
        {"usage": []}, {"usage": {"tokens": True}}, {"usage": {"tokens": -1}},
        {"metadata": {1: "bad"}}, {"finish_reason": " "}, {"provider": " "},
        {"model": " "}, {"content": 5},
    ):
        payload = {"content": "ok", "provider": "p", "model": "m"}
        payload.update(kwargs)
        with pytest.raises(ContractError):
            ModelResponse(**payload)


def test_memory_and_dream_proposal_validate_metadata_and_provenance():
    from optic_core.contracts import DreamProposal, json_compatible
    for kwargs in (
        {"record_id": "", "content": "c", "source": "s"},
        {"record_id": "r", "content": "", "source": "s"},
        {"record_id": "r", "content": "c", "source": "s", "tags": [""]},
        {"record_id": "r", "content": "c", "source": "s", "metadata": {1: "x"}},
    ):
        with pytest.raises(ContractError):
            MemoryRecord(**kwargs)
    with pytest.raises(ContractError):
        DreamProposal("id", ("a",), "hypothesis", "rationale")
    with pytest.raises(ContractError):
        DreamProposal("id", ("a", "a"), "hypothesis", "rationale")
    with pytest.raises(ContractError):
        DreamProposal("id", ("a", "b"), "hypothesis", "rationale", status="validated")
    assert json_compatible({"a": (1, 2)}) == {"a": [1, 2]}
