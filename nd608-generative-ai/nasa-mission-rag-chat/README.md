# NASA Mission Intelligence: RAG chat with real-time evaluation

Udacity Generative AI Nanodegree (nd608), course 2 "Large Language Models and Retrieval Augmented Generation", final project.

A question-answering system over NASA archive documents for **Apollo 11**, **Apollo 13** and **Challenger (STS-51L)**: the text files are chunked and embedded with OpenAI into ChromaDB, questions are answered by an LLM grounded in the retrieved chunks, and every answer is scored with RAGAS.

```
data_text/*.txt ──► embedding_pipeline.py ──► ChromaDB (chroma_db_openai/)
                                                   │
question ──► rag_client.py (embed, top-k, mission filter, dedupe, context)
                                                   │
                     llm_client.py (NASA expert prompt, history) ──► answer
                                                   │
                     ragas_evaluator.py (relevancy, faithfulness, …) ──► scores
                                                   │
                     chat.py (Streamlit UI)  ·  batch_evaluate.py (test set)
```

## Setup

Python 3.10+ (tested with 3.12).

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate   # or python -m venv .venv
uv pip install -r requirements.txt -r requirements-dev.txt   # or pip install ...
cp env.example .env    # then put your key into .env (never commit it)
```

`.env` holds `OPENAI_API_KEY` and, for the Udacity/Vocareum key, `OPENAI_BASE_URL=https://openai.vocareum.com/v1`.
All scripts read `.env`; the key never has to appear on the command line.

**RAGAS 0.4.3 import fix.** RAGAS 0.4.3 imports `ChatVertexAI`/`VertexAI` from old `langchain_community` paths. As the course README describes, patch the installed package once per virtual environment:

```bash
RAGAS_BASE=$(python -c "import importlib.util, os; print(os.path.join(os.path.dirname(importlib.util.find_spec('ragas').origin), 'llms', 'base.py'))")
sed -i.bak 's/from langchain_community.chat_models.vertexai import ChatVertexAI/from langchain_google_vertexai import ChatVertexAI/; s/from langchain_community.llms import VertexAI/from langchain_google_vertexai import VertexAI/' "$RAGAS_BASE"
python -W ignore -c "import ragas; print('RAGAS:', ragas.__version__)"   # RAGAS: 0.4.3
```

This only touches the local `.venv`, not the repository.

## 1. Build the vector store

```bash
python embedding_pipeline.py --data-path ./data_text \
    --chroma-dir ./chroma_db_openai --collection-name nasa_space_missions_text \
    --chunk-size 500 --chunk-overlap 100 --batch-size 100 --update-mode skip \
    --test-query "What happened to the oxygen tank on Apollo 13?"

python embedding_pipeline.py --stats-only \
    --chroma-dir ./chroma_db_openai --collection-name nasa_space_missions_text
```

| Option | Meaning |
|---|---|
| `--chunk-size`, `--chunk-overlap` | characters per chunk and shared characters between consecutive chunks (overlap must be smaller than size) |
| `--update-mode skip` | keep chunks whose ID already exists, add new ones |
| `--update-mode update` | re-embed and overwrite existing chunks |
| `--update-mode replace` | delete every chunk of a file, then add it again (removes stale chunks after re-chunking) |
| `--stats-only` | print collection size and counts per mission, data type, category, plus chunk length aggregates |
| `--delete-source PATTERN` | delete chunks whose source matches |

Chunk IDs are stable (`<mission>_<source>_chunk_0001`), so re-running is idempotent. With 500/100 the 12 text files give about 17,900 chunks.

## 2. Chat

```bash
streamlit run chat.py
```

The sidebar selects the collection, the answer model (`gpt-4.1-mini` default), the number of chunks (top-k) and a mission filter. Each answer shows its sources; RAGAS scores for the last answer appear in the sidebar.

## 3. Batch evaluation

```bash
python batch_evaluate.py --dataset evaluation_dataset.txt --n-results 5
```

[`evaluation_dataset.txt`](evaluation_dataset.txt) holds 9 questions covering overview, emergency, disaster analysis, crew, technical and timeline, each with the expected answer and the place in `data_text/` that states it. The script retrieves, answers and scores every question, prints one line per question and the mean/min/max of every metric, and writes `results/batch_eval.json` and `results/batch_eval.md`.

## Metrics

| Metric | Needs | Source |
|---|---|---|
| `response_relevancy` | question, answer (LLM + embeddings) | RAGAS `ResponseRelevancy` |
| `faithfulness` | question, answer, retrieved contexts | RAGAS `Faithfulness` |
| `context_precision` | question, answer, retrieved contexts | RAGAS `LLMContextPrecisionWithoutReference` |
| `bleu`, `rouge_l` | expected answer (`reference=`) | RAGAS `BleuScore`, `RougeScore(rougeL)` |
| `context_precision_vs_reference` | reference contexts (`reference_contexts=`) | RAGAS `NonLLMContextPrecisionWithReference` |

The chat computes the first three; the batch run adds BLEU and ROUGE-L against the expected answers (RAGAS reports ROUGE as `rouge_score(mode=fmeasure)`; both column names map to `rouge_l`). Evaluator model: `gpt-4.1-mini`, embeddings: `text-embedding-3-small`. Bad input (empty question or answer, missing or non-list contexts, an error message instead of an answer) returns `{"error": "..."}` instead of raising.

## Tests

```bash
pytest
```

The offline tests (no network, OpenAI replaced by fakes) cover chunk size limits and overlap, metadata, the three update modes, `--stats-only`, top-k, mission filtering, dedupe and sorting, context formatting, prompt and history handling, evaluator error paths and the dataset loader.

## Rubric mapping

| Rubric criterion | Where |
|---|---|
| Configurable chunk size/overlap, chunks never exceed size, consistent overlap | `embedding_pipeline.py`: `main()` (`--chunk-size`, `--chunk-overlap`), `ChromaEmbeddingPipelineTextOnly.chunk_text`; `tests/test_embedding_pipeline.py` |
| OpenAI embedding per chunk | `get_embeddings` / `get_embedding` (`text-embedding-3-small`, batched) |
| Metadata incl. source/file path and mission | `process_text_file` + `chunk_text` (`source`, `file_path`, `mission`, `chunk_index`, …) |
| `--update-mode` skip / update / replace | `add_documents_to_collection` |
| Persist to `--chroma-dir` / `--collection-name`, `--stats-only` with size and aggregates | `__init__`, `get_collection_stats`, `main()` |
| Similarity query with the question embedding, runtime top-k, mission filter | `rag_client.py`: `retrieve_documents`, `embed_query`, `build_where_filter`; `chat.py` sidebar (top-k slider, mission filter) |
| Context with separators and source attribution, dedupe / sort by score | `rag_client.format_context`, `rag_client.dedupe_and_sort` |
| NASA expert system prompt that cites sources; conversation history | `llm_client.SYSTEM_PROMPT`, `llm_client.build_messages` (last 6 turns, role + content, context only for the current turn) |
| Grounded answers, uncertainty when context is insufficient | `SYSTEM_PROMPT` rules 1 and 3, empty-context branch in `build_messages`; `generate_response` |
| Response Relevancy and Faithfulness per answer, additional metrics | `ragas_evaluator.evaluate_response_quality`, `build_metrics`; called per answer in `chat.py` |
| Structured result, clear errors on bad input | `ragas_evaluator.validate_inputs`, return value `{metric: score}` / `{"error": ...}` |
| Batch evaluation with per-question summary and aggregate | `batch_evaluate.py` (`main`, `aggregate`) → `results/batch_eval.md` |
| Evaluation dataset, ≥ 5 questions across categories, referenced | `evaluation_dataset.txt` (9 questions, 6 categories), this README, `batch_evaluate.py --dataset` |

## Live results

Run on 2026-12-10 against the Udacity Vocareum OpenAI endpoint (`gpt-4.1-mini`, `text-embedding-3-small`). Raw output in [`results/`](results/).

**Vector store** ([`results/pipeline_run.txt`](results/pipeline_run.txt), [`results/stats_only.txt`](results/stats_only.txt)): 12 files → 17,872 chunks (Apollo 11: 9,598, Apollo 13: 7,101, Challenger: 1,173), average chunk length 448 characters, maximum exactly 500. A second run with `--update-mode skip` ([`results/pipeline_rerun_skip.txt`](results/pipeline_rerun_skip.txt)) skipped all 17,872 chunks and made no embedding calls.

**Batch evaluation** ([`results/batch_eval.md`](results/batch_eval.md), top-k 5, mission filter on, 9 questions):

| Metric | Mean | Min | Max |
|---|---|---|---|
| faithfulness | 0.871 | 0.700 | 1.000 |
| context_precision | 0.691 | 0.000 | 1.000 |
| response_relevancy | 0.582 | 0.000 | 1.000 |
| rouge_l | 0.269 | 0.139 | 0.641 |
| bleu | 0.108 | 0.000 | 0.495 |

Reading the numbers:
- Faithfulness stays high: answers stick to the retrieved chunks.
- Response relevancy is 0 for q03, q05 and q07. In those cases the top-5 chunks did not contain the full answer (landing time and place, the "we've had a problem" call, the complete crew list), and the model said so instead of guessing, as the system prompt requires. RAGAS scores an answer it judges *noncommittal* as 0, so these zeros show the uncertainty rule working on a retrieval gap. Context precision does not catch that gap (q03: 1.000, q07: 0.806): the chunks were on-topic, just not complete. Larger top-k or a re-ranker would be the next step.
- BLEU/ROUGE are low because the answers paraphrase and cite sources rather than repeat the expected wording.

**Chat** (`streamlit run chat.py`, top-k 3, all missions): answer with `[Source N]` citations, the retrieved chunks in the *Sources* panel (kept with each answer in the history) and live RAGAS scores in the sidebar.

![Chat with RAGAS scores](docs/chat_apollo11_alarm.jpg)

When the retrieved chunks do not cover the question, the answer says what the documents do and do not show (relevancy 0 as above): [`docs/chat_apollo13_noncommittal.jpg`](docs/chat_apollo13_noncommittal.jpg).

## Credits and license

The starter code (first commit of this repository) and the NASA text data in `data_text/` come from Udacity's [cd13318-exercises-project](https://github.com/udacity/cd13318-exercises-project) and are licensed under CC BY-NC-ND 4.0, see [UDACITY_LICENSE.md](UDACITY_LICENSE.md). The original course README is in the first commit. This repository is a non-commercial course submission.
