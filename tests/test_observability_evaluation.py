import json

from optic_core.adapters import MockModelAdapter
from optic_core.evaluation import EvaluationCase, evaluate_adapter
from optic_core.observability import JsonLogFormatter
import logging


def test_structured_log_formatter_emits_json_without_exception_text():
    record = logging.LogRecord("optic", logging.INFO, "x.py", 1, "ready", (), None)
    payload = json.loads(JsonLogFormatter().format(record))
    assert payload["level"] == "INFO"
    assert payload["message"] == "ready"


def test_smoke_evaluation_is_explicitly_phrase_based():
    results = evaluate_adapter(MockModelAdapter(), [EvaluationCase("one", "memory", ("Mock response",))])
    assert results[0].passed is True
