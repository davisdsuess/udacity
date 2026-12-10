# OmniTrainer: Multimodal Customer Service Trainer

Final project for **Multimodal AI Applications**, course 3 of the Udacity *Generative AI* Nanodegree (nd608).

A trainee customer-service agent chats with a simulated angry customer (an LLM) about a broken
ACME Power Widget Pro. Everything the trainee sends (text, images, video, audio) is moderated by
Gemini-based Pydantic AI agents before it reaches the customer. Flagged content is blocked and the
moderator's rationale is shown in the sidebar. All turns are traced to Arize Phoenix.

| Component | File |
|---|---|
| Structured results (Pydantic) | `multimodal_moderation/types/moderation_result.py` |
| Text / image agents (completed here) | `multimodal_moderation/agents/text_agent.py`, `image_agent.py` |
| Audio / video agents (provided) | `multimodal_moderation/agents/audio_agent.py`, `video_agent.py` |
| Customer LLM | `multimodal_moderation/agents/customer_agent.py` |
| Gradio chat UI + tracing | `multimodal_moderation/gradio_app.py` |
| FastAPI backend (provided) | `multimodal_moderation/fastapi_app.py` |
| Evals (Pydantic Evals + LLMJudge) | `evals/{text,image,audio,video}/test_cases.py` |

## Setup

Requires [uv](https://docs.astral.sh/uv/); `uv sync` installs Python 3.12 into `.venv` if needed.

```bash
uv sync --dev
uv pip install -e .
cp env.example .env   # then fill in GEMINI_API_KEY and a made-up USER_API_KEY
```

`.env` is git-ignored. In the Udacity workspace keep `GOOGLE_GEMINI_BASE_URL` (Vocareum proxy);
with a Google AI Studio key, remove that line.

## Tests (no API calls)

```bash
uv run pytest tests/ -vv --ignore=tests/test_env_setup.py
```

45 passed. Output: [`evidence/pytest_output.txt`](evidence/pytest_output.txt).
The provided tests are unmodified.

## Evals (call Gemini)

```bash
uv run evals/text/test_cases.py
uv run evals/image/test_cases.py
uv run evals/audio/test_cases.py
uv run evals/video/test_cases.py
```

`EVAL_NUM_REPEATS` in `.env` sets how often each case runs. A score below 100% is expected:
both the agent and the LLM judge are language models.

## Run the app

```bash
uv run multimodal-moderation
```

- Chat UI: http://localhost:7860
- Backend API docs: http://localhost:8000/docs (authorize with your `USER_API_KEY`)
- Phoenix traces: http://localhost:6006/projects

Stop with `Ctrl+C` (or `pkill -f multimodal-moderation`).

## Rubric mapping

| Rubric criterion | Where |
|---|---|
| Base `ModerationResult` has only `rationale: str` (required) | `types/moderation_result.py:ModerationResult` |
| Per-modality flags on the right subclass, `bool`, required, no default | `types/moderation_result.py:TextModerationResult`, `ImageModerationResult`, `VideoModerationResult`, `AudioModerationResult` (`transcription`, `contains_pii`, `is_unfriendly`, `is_unprofessional`) |
| Each agent imports and uses its own result model | `agents/*_agent.py` (`output_type=...ModerationResult`) |
| `tests/test_moderation_result.py` passes, unmodified | `evidence/pytest_output.txt` |
| Text agent detects PII / unprofessional / unfriendly, returns `TextModerationResult` | `agents/text_agent.py:text_moderation_agent`, `moderate_text` |
| Image agent wraps bytes in `BinaryContent`, returns `ImageModerationResult` | `agents/image_agent.py:moderate_image` |
| `gr.ChatInterface` with text + file uploads | `gradio_app.py:create_chat_interface` (`multimodal=True`, `MultimodalTextbox(file_types=["image","video","audio"])`) |
| Every message and file moderated before anything is sent to the customer agent (the trainee's own text appears in the chat as typed, as in the starter's ChatInterface; the verdict appears in the feedback panel) | `gradio_app.py:ChatSessionWithTracing.chat_with_gemini` → `check_content_safety` |
| Flagged message shown with rationale, not sent to the customer agent | `chat_with_gemini` returns early with the rationale to `feedback_display` |
| Async `customer_agent.run(...)` with prior conversation | `chat_with_gemini` (`message_history=past_messages`, `past_messages_state` in `additional_inputs`/`additional_outputs`) |
| Spans `moderate_text`, `chat_turn`, `conversation` (with `session.id`), `feedback` via the tracer from `tracing.py` | `check_content_safety`, `chat_with_gemini`, `ChatSessionWithTracing.__init__`, `_record_feedback` |
| Span attributes (session id, turn number, input, feedback, flag state) | same functions |
| Eval cases with acceptable and unacceptable content, all expected flags set | `evals/text/test_cases.py`, `evals/image/test_cases.py` |
| Evidence: test output, eval output, Gradio flag screenshot, Phoenix screenshot | `RUN_EVIDENCE.pdf` |

## Evidence

`RUN_EVIDENCE.pdf` (top level) holds the four items the submission instructions ask for:
the pytest output, the output of one eval run, a screenshot of a flagged message with its
rationale in the Gradio UI, and a screenshot of the spans in Phoenix.
[`RUN_EVIDENCE.md`](RUN_EVIDENCE.md) has the same content with the screenshots linked from
[`evidence/`](evidence/); `python scripts/make_evidence.py` rebuilds both.

Live results (2026-12-10, gemini-2.5-flash-lite via the Udacity proxy, `EVAL_NUM_REPEATS=1`):

| Check | Result |
|---|---|
| `uv run pytest tests/ -vv --ignore=tests/test_env_setup.py` | 45 passed |
| `uv run pytest tests/test_env_setup.py` (live Gemini) | 5 passed ([`evidence/env_setup_test_output.txt`](evidence/env_setup_test_output.txt)) |
| `uv run evals/text/test_cases.py` | 83.3 % of assertions (3 cases) |
| `uv run evals/image/test_cases.py` | 91.7 % of assertions (3 cases) |
| Gradio conversation | rude reply flagged with rationale, not sent to the customer agent |
| Phoenix | `conversation` (`session.id`) → `chat_turn` → `moderate_text` / `moderate_image`, `llm_customer`, `feedback` |

Assertion order per case: flag check, `LLMJudge`, `IsInstance`, `HasRationale`. The three misses
are model judgement, not wiring: on `text_with_pii` the agent also set `is_unprofessional=True`
(flag check fails); on `unfriendly_text` the flags are right but the agent's rationale came back
cut off, so the judge rejected it; on `low_quality_image` the flags are right but the judge did not
accept the rationale.

The feedback text reads "Content flagged: Content flagged: …" because the starter code adds that prefix both in `check_content_safety` and in `chat_with_gemini`; I left the starter lines unchanged.

## License and attribution

The starter code comes from Udacity's
[cd13331-multimodal-public](https://github.com/udacity/cd13331-multimodal-public) (`project/starter`),
licensed CC BY-NC-ND 4.0 (see [UDACITY_LICENSE.md](UDACITY_LICENSE.md)). The first commit of this
repository is that starter, unchanged; later commits contain my solution for course review.
