import math
from types import SimpleNamespace

import pytest

import ragas_evaluator as ev


@pytest.mark.parametrize("q,a,c,needle", [
    ("", "answer", ["ctx"], "question"),
    ("q", "   ", ["ctx"], "answer"),
    (None, "answer", ["ctx"], "question"),
    ("q", "answer", None, "contexts is missing"),
    ("q", "answer", [], "no retrieved context"),
    ("q", "answer", ["", "  "], "no retrieved context"),
    ("q", "answer", 42, "must be a list"),
    ("q", "Error generating response: boom", ["ctx"], "error message"),
])
def test_bad_inputs_return_clear_error(q, a, c, needle):
    out = ev.evaluate_response_quality(q, a, c)
    assert set(out) == {"error"}
    assert needle in out["error"]


def test_metric_selection():
    names = lambda ms: [m.name for m in ms]
    assert names(ev.build_metrics()) == ["answer_relevancy", "faithfulness",
                                         "llm_context_precision_without_reference"]
    with_ref = names(ev.build_metrics(reference="r", reference_contexts=["c"]))
    assert {"bleu_score", "rouge_score", "non_llm_context_precision_with_reference"} <= set(with_ref)


def test_structured_result_and_nan_handling(monkeypatch):
    seen = {}

    def fake_evaluate(dataset, metrics, llm, embeddings, show_progress):
        seen["metrics"] = [m.name for m in metrics]
        seen["sample"] = dataset.samples[0]
        return SimpleNamespace(scores=[{"answer_relevancy": 0.91234, "faithfulness": 1.0,
                                        "llm_context_precision_without_reference": math.nan,
                                        "bleu_score": 0.2, "rouge_score(mode=fmeasure)": 0.4}])

    monkeypatch.setattr(ev, "evaluate", fake_evaluate)
    monkeypatch.setattr(ev, "_evaluator_llm", lambda: None)
    monkeypatch.setattr(ev, "_evaluator_embeddings", lambda: None)
    out = ev.evaluate_response_quality("What happened?", "Tank 2 failed [Source 1].", "single context string",
                                       reference="Oxygen tank 2 failed.")
    assert out["response_relevancy"] == 0.9123 and out["faithfulness"] == 1.0
    assert out["bleu"] == 0.2 and out["rouge_l"] == 0.4
    assert "context_precision" not in out and "context_precision" in out["warning"]
    assert seen["sample"].retrieved_contexts == ["single context string"]
    assert "bleu_score" in seen["metrics"]


def test_evaluation_exception_is_caught(monkeypatch):
    def boom(**kwargs):
        raise RuntimeError("proxy down")
    monkeypatch.setattr(ev, "evaluate", boom)
    monkeypatch.setattr(ev, "_evaluator_llm", lambda: None)
    monkeypatch.setattr(ev, "_evaluator_embeddings", lambda: None)
    out = ev.evaluate_response_quality("q", "a", ["c"])
    assert out == {"error": "Evaluation failed: proxy down"}


def test_real_ragas_column_names_for_reference_metrics():
    """BLEU/ROUGE need no LLM, so this runs real RAGAS offline and checks the column mapping."""
    from ragas import SingleTurnSample, EvaluationDataset, evaluate
    from ragas.metrics import BleuScore, RougeScore
    sample = SingleTurnSample(user_input="q", response="the cat sat on the mat",
                              reference="a cat sat on a mat", retrieved_contexts=["x"])
    row = evaluate(dataset=EvaluationDataset(samples=[sample]),
                   metrics=[BleuScore(), RougeScore(rouge_type="rougeL")], show_progress=False).scores[0]
    assert set(row) <= set(ev.METRIC_LABELS), f"unmapped RAGAS columns: {set(row) - set(ev.METRIC_LABELS)}"
