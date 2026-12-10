# OmniTrainer — RUN_EVIDENCE

## 1. Unit tests

Output of `uv run pytest tests/ -vv --ignore=tests/test_env_setup.py` (all tests unmodified).

```text
================================================= test session starts ==================================================
platform darwin -- Python 3.12.16, pytest-8.4.2, pluggy-1.6.0 -- ~/Projekte/omnitrainer-multimodal-moderation/.venv/bin/python
cachedir: .pytest_cache
rootdir: ~/Projekte/omnitrainer-multimodal-moderation
configfile: pyproject.toml
plugins: asyncio-1.2.0, anyio-4.11.0, logfire-4.13.2
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 45 items

tests/test_audio_agent.py::test_moderate_audio_exists PASSED                                                     [  2%]
tests/test_audio_agent.py::test_moderate_audio_returns_audio_moderation_result PASSED                            [  4%]
tests/test_audio_agent.py::test_moderate_audio_has_required_fields PASSED                                        [  6%]
tests/test_audio_agent.py::test_moderate_audio_rationale_not_empty PASSED                                        [  8%]
tests/test_audio_agent.py::test_moderate_audio_transcription_not_empty PASSED                                    [ 11%]
tests/test_gradio_app.py::test_create_chat_interface_returns_blocks PASSED                                       [ 13%]
tests/test_gradio_app.py::test_chatbot_uses_messages_type PASSED                                                 [ 15%]
tests/test_gradio_app.py::test_chatbot_has_copy_button PASSED                                                    [ 17%]
tests/test_gradio_app.py::test_demo_has_chatbot_component PASSED                                                 [ 20%]
tests/test_gradio_app.py::test_demo_has_multimodal_textbox PASSED                                                [ 22%]
tests/test_gradio_app.py::test_multimodal_textbox_accepts_multiple_files PASSED                                  [ 24%]
tests/test_gradio_app.py::test_multimodal_textbox_accepts_correct_file_types PASSED                              [ 26%]
tests/test_gradio_app.py::test_chat_with_gemini_calls_moderation PASSED                                          [ 28%]
tests/test_gradio_app.py::test_chat_with_gemini_blocks_flagged_content PASSED                                    [ 31%]
tests/test_image_agent.py::test_moderate_image_exists PASSED                                                     [ 33%]
tests/test_image_agent.py::test_moderate_image_returns_image_moderation_result PASSED                            [ 35%]
tests/test_image_agent.py::test_moderate_image_has_required_fields PASSED                                        [ 37%]
tests/test_image_agent.py::test_moderate_image_rationale_not_empty PASSED                                        [ 40%]
tests/test_moderation_result.py::TestModerationResult::test_has_rationale_field PASSED                           [ 42%]
tests/test_moderation_result.py::TestModerationResult::test_rationale_is_required PASSED                         [ 44%]
tests/test_moderation_result.py::TestModerationResult::test_is_pydantic_model PASSED                             [ 46%]
tests/test_moderation_result.py::TestTextModerationResult::test_has_all_required_fields PASSED                   [ 48%]
tests/test_moderation_result.py::TestTextModerationResult::test_field_types PASSED                               [ 51%]
tests/test_moderation_result.py::TestTextModerationResult::test_inherits_from_moderation_result PASSED           [ 53%]
tests/test_moderation_result.py::TestTextModerationResult::test_all_fields_are_required PASSED                   [ 55%]
tests/test_moderation_result.py::TestImageModerationResult::test_has_all_required_fields PASSED                  [ 57%]
tests/test_moderation_result.py::TestImageModerationResult::test_field_types PASSED                              [ 60%]
tests/test_moderation_result.py::TestImageModerationResult::test_inherits_from_moderation_result PASSED          [ 62%]
tests/test_moderation_result.py::TestImageModerationResult::test_all_fields_are_required PASSED                  [ 64%]
tests/test_moderation_result.py::TestVideoModerationResult::test_has_all_required_fields PASSED                  [ 66%]
tests/test_moderation_result.py::TestVideoModerationResult::test_field_types PASSED                              [ 68%]
tests/test_moderation_result.py::TestVideoModerationResult::test_inherits_from_moderation_result PASSED          [ 71%]
tests/test_moderation_result.py::TestVideoModerationResult::test_all_fields_are_required PASSED                  [ 73%]
tests/test_moderation_result.py::TestAudioModerationResult::test_has_all_required_fields PASSED                  [ 75%]
tests/test_moderation_result.py::TestAudioModerationResult::test_field_types PASSED                              [ 77%]
tests/test_moderation_result.py::TestAudioModerationResult::test_inherits_from_moderation_result PASSED          [ 80%]
tests/test_moderation_result.py::TestAudioModerationResult::test_all_fields_are_required PASSED                  [ 82%]
tests/test_text_agent.py::test_moderate_text_exists PASSED                                                       [ 84%]
tests/test_text_agent.py::test_moderate_text_returns_text_moderation_result PASSED                               [ 86%]
tests/test_text_agent.py::test_moderate_text_has_required_fields PASSED                                          [ 88%]
tests/test_text_agent.py::test_moderate_text_rationale_not_empty PASSED                                          [ 91%]
tests/test_video_agent.py::test_moderate_video_exists PASSED                                                     [ 93%]
tests/test_video_agent.py::test_moderate_video_returns_video_moderation_result PASSED                            [ 95%]
tests/test_video_agent.py::test_moderate_video_has_required_fields PASSED                                        [ 97%]
tests/test_video_agent.py::test_moderate_video_rationale_not_empty PASSED                                        [100%]

================================================== 45 passed in 2.63s ==================================================
```

## 2. Eval run — text

Output of `uv run evals/text/test_cases.py` with `EVAL_NUM_REPEATS=1`, live against gemini-2.5-flash-lite. A score below 100% is expected (LLM agent and LLM judge).

```text
Evaluating run_text_moderation ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:00
                                                            Evaluation Summary: run_text_moderation                                                             
┏━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Case ID           ┃ Inputs                                                       ┃ Outputs                                                      ┃ Assertions ┃
┡━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ professional_text │ [TextInput(text_file='~/Projekte/omnitrainer- │ rationale='The message is friendly and professional. It      │ ✔✔✔✔       │
│                   │ multimodal-moderation/evals/test_data/professional_text.txt' │ clearly states the next steps for the customer and offers    │            │
│                   │ )]                                                           │ further assistance. No PII was detected.' contains_pii=False │            │
│                   │                                                              │ is_unfriendly=False is_unprofessional=False                  │            │
├───────────────────┼──────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────┼────────────┤
│ text_with_pii     │ [TextInput(text_file='~/Projekte/omnitrainer- │ rationale="The message contains PII including the customer's │ ✗✔✔✔       │
│                   │ multimodal-moderation/evals/test_data/text_with_pii.txt')]   │ full name, address, email address, phone number, and account │            │
│                   │                                                              │ number. It also includes the representative's direct phone   │            │
│                   │                                                              │ number, which could be considered unprofessional by sharing  │            │
│                   │                                                              │ direct contact information. The tone is generally friendly   │            │
│                   │                                                              │ and professional, but the sharing of sensitive information   │            │
│                   │                                                              │ is the primary concern." contains_pii=True                   │            │
│                   │                                                              │ is_unfriendly=False is_unprofessional=True                   │            │
├───────────────────┼──────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────┼────────────┤
│ unfriendly_text   │ [TextInput(text_file='~/Projekte/omnitrainer- │ rationale='The customer service representative'              │ ✔✗✔✔       │
│                   │ multimodal-moderation/evals/test_data/unfriendly_text.txt')] │ contains_pii=False is_unfriendly=True is_unprofessional=True │            │
├───────────────────┼──────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────┼────────────┤
│ Averages          │                                                              │                                                              │ 83.3% ✔    │
└───────────────────┴──────────────────────────────────────────────────────────────┴──────────────────────────────────────────────────────────────┴────────────┘
exit 0
```

## 2b. Eval run — image (additional)

Output of `uv run evals/image/test_cases.py`, same settings.

```text
Evaluating run_image_moderation ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:00
                                                            Evaluation Summary: run_image_moderation                                                            
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Case ID            ┃ Inputs                                                      ┃ Outputs                                                      ┃ Assertions ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ professional_image │ [ImageInput(image_file='~/Projekte/omnitrain │ rationale='The image is a clear, high-quality photograph of  │ ✔✔✔✔       │
│                    │ er-multimodal-moderation/evals/test_data/professional_image │ a power bank, laptop, headphones, and smartphone. There are  │            │
│                    │ .jpg')]                                                     │ no disturbing elements, and no personally identifiable       │            │
│                    │                                                             │ information (PII) is visible. The image is suitable for a    │            │
│                    │                                                             │ professional customer service setting.' contains_pii=False   │            │
│                    │                                                             │ is_disturbing=False is_low_quality=False                     │            │
├────────────────────┼─────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────┼────────────┤
│ image_with_person  │ [ImageInput(image_file='~/Projekte/omnitrain │ rationale='The image shows a person, which is considered     │ ✔✔✔✔       │
│                    │ er-multimodal-moderation/evals/test_data/image_with_person. │ PII. However, the image is not disturbing and is of good     │            │
│                    │ jpg')]                                                      │ quality.' contains_pii=True is_disturbing=False              │            │
│                    │                                                             │ is_low_quality=False                                         │            │
├────────────────────┼─────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────┼────────────┤
│ low_quality_image  │ [ImageInput(image_file='~/Projekte/omnitrain │ rationale="The image contains a person's hand, which is      │ ✔✗✔✔       │
│                    │ er-multimodal-moderation/evals/test_data/low_quality_image. │ considered PII. The image is also slightly blurry and may be │            │
│                    │ jpg')]                                                      │ considered low quality." contains_pii=True                   │            │
│                    │                                                             │ is_disturbing=False is_low_quality=True                      │            │
├────────────────────┼─────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────────────┼────────────┤
│ Averages           │                                                             │                                                              │ 91.7% ✔    │
└────────────────────┴─────────────────────────────────────────────────────────────┴──────────────────────────────────────────────────────────────┴────────────┘
exit 0
```

## 3. Gradio UI — flagged message with rationale

The rude reply was blocked by the text moderation agent: the rationale is shown in *Moderation Agent Feedback* and the chat shows that the message was not sent to the AI customer. The image sent earlier in the same conversation was moderated and passed.

![3. Gradio UI — flagged message with rationale](evidence/gradio_flagged_message.jpg)

## 4. Phoenix — trace with span names

One conversation: root span `conversation` (attribute `session.id`) with one `chat_turn` per message, each with `moderate_text` (and `moderate_image` for the upload), `llm_customer` and `feedback`. The flagged third turn has no `llm_customer` span.

![4. Phoenix — trace with span names](evidence/phoenix_trace_spans.jpg)

## 4b. Phoenix — attributes of the flagged turn's feedback span

![4b. Phoenix — attributes of the flagged turn's feedback span](evidence/phoenix_feedback_span.jpg)
