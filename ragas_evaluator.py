import math
import os
import warnings

from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_openai import ChatOpenAI
from langchain_openai import OpenAIEmbeddings
from typing import Dict, List, Optional

# RAGAS imports
try:
    from ragas import SingleTurnSample, EvaluationDataset
    from ragas.metrics import (BleuScore, NonLLMContextPrecisionWithReference, ResponseRelevancy,
                               Faithfulness, RougeScore, LLMContextPrecisionWithoutReference)
    from ragas import evaluate
    RAGAS_AVAILABLE = True
except ImportError:
    RAGAS_AVAILABLE = False

EVALUATOR_MODEL = "gpt-4.1-mini"
EVALUATOR_EMBEDDING_MODEL = "text-embedding-3-small"

# RAGAS column name -> name shown in the UI / reports
METRIC_LABELS = {
    "answer_relevancy": "response_relevancy",        # ResponseRelevancy (LLM + embeddings)
    "faithfulness": "faithfulness",                  # Faithfulness (LLM)
    "llm_context_precision_without_reference": "context_precision",  # LLM, no reference needed
    "bleu_score": "bleu",                            # needs a reference answer
    "rouge_score": "rouge_l",                        # needs a reference answer
    "rouge_score(mode=fmeasure)": "rouge_l",         # column name RAGAS 0.4 uses in evaluate() results
    "non_llm_context_precision_with_reference": "context_precision_vs_reference",  # needs reference contexts
}


class EvaluationInputError(ValueError):
    """Raised when the (question, answer, contexts) triple cannot be evaluated"""


def validate_inputs(question, answer, contexts) -> List[str]:
    """Check the evaluation triple and return a cleaned list of context strings"""
    if not isinstance(question, str) or not question.strip():
        raise EvaluationInputError("question is empty or not a string")
    if not isinstance(answer, str) or not answer.strip():
        raise EvaluationInputError("answer is empty or not a string")
    if answer.startswith("Error generating response"):
        raise EvaluationInputError("answer is an error message from the LLM call, not a model answer")
    if contexts is None:
        raise EvaluationInputError("contexts is missing (expected a list of retrieved text chunks)")
    if isinstance(contexts, str):
        contexts = [contexts]
    if not isinstance(contexts, (list, tuple)):
        raise EvaluationInputError(f"contexts must be a list of strings, got {type(contexts).__name__}")
    cleaned = [c for c in contexts if isinstance(c, str) and c.strip()]
    if not cleaned:
        raise EvaluationInputError("no retrieved context to evaluate against (faithfulness needs at least one chunk)")
    return cleaned


def _evaluator_llm():
    return LangchainLLMWrapper(ChatOpenAI(
        model=EVALUATOR_MODEL, temperature=0,
        base_url=os.getenv("OPENAI_BASE_URL") or None))


def _evaluator_embeddings():
    return LangchainEmbeddingsWrapper(OpenAIEmbeddings(
        model=EVALUATOR_EMBEDDING_MODEL,
        base_url=os.getenv("OPENAI_BASE_URL") or None))


def build_metrics(reference: Optional[str] = None,
                  reference_contexts: Optional[List[str]] = None) -> list:
    """Always: Response Relevancy, Faithfulness, Context Precision (no reference).
    With a reference answer: BLEU and ROUGE-L. With reference contexts: non-LLM context precision."""
    metrics = [ResponseRelevancy(), Faithfulness(), LLMContextPrecisionWithoutReference()]
    if reference:
        metrics += [BleuScore(), RougeScore(rouge_type="rougeL")]
    if reference_contexts:
        metrics.append(NonLLMContextPrecisionWithReference())
    return metrics


def _to_float(value) -> Optional[float]:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(value) else round(value, 4)


def evaluate_response_quality(question: str, answer: str, contexts: List[str],
                              reference: Optional[str] = None,
                              reference_contexts: Optional[List[str]] = None) -> Dict[str, float]:
    """Evaluate response quality using RAGAS metrics

    Returns {metric_name: score} with scores in [0, 1]. On bad input or a failed
    evaluation it returns {"error": "<clear message>"} instead of raising.
    """
    if not RAGAS_AVAILABLE:
        return {"error": "RAGAS not available"}

    try:
        contexts = validate_inputs(question, answer, contexts)
    except EvaluationInputError as e:
        return {"error": f"Invalid evaluation input: {e}"}

    try:
        # Evaluator LLM (gpt-4.1-mini) and embeddings (text-embedding-3-small)
        evaluator_llm = _evaluator_llm()
        evaluator_embeddings = _evaluator_embeddings()

        # One metric instance per metric to evaluate
        metrics = build_metrics(reference, reference_contexts)

        sample = SingleTurnSample(
            user_input=question,
            response=answer,
            retrieved_contexts=contexts,
            reference=reference or None,
            reference_contexts=reference_contexts or None,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = evaluate(
                dataset=EvaluationDataset(samples=[sample]),
                metrics=metrics,
                llm=evaluator_llm,
                embeddings=evaluator_embeddings,
                show_progress=False,
            )
        row = result.scores[0]
    except Exception as e:
        return {"error": f"Evaluation failed: {e}"}

    # Return the evaluation results as {metric: score}
    scores: Dict[str, float] = {}
    failed = []
    for raw_name, label in METRIC_LABELS.items():
        if raw_name in row:
            value = _to_float(row[raw_name])
            if value is None:
                failed.append(label)
            else:
                scores[label] = value
    if failed:
        scores["warning"] = f"metric(s) could not be computed: {', '.join(failed)}"
    if not any(isinstance(v, float) for v in scores.values()):
        return {"error": "Evaluation returned no scores: " + scores.get("warning", "unknown reason")}
    return scores
