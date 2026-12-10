# Teaching an LLM to Count — GRPO fine-tuning of Qwen2.5-3B-Instruct

Project 1 of the Udacity **Generative AI** Nanodegree (nd608, course *Generative AI Fundamentals*).

A LoRA adapter for `Qwen/Qwen2.5-3B-Instruct` is trained with **GRPO** (TRL + Unsloth + vLLM) so the model
answers "How many of the letter X are there in the word Y?" by spelling the word line by line with a running count.

**Submission:** [`starter/gen_ai_fundamentals_project_starter.ipynb`](starter/gen_ai_fundamentals_project_starter.ipynb) — all TODOs completed, run top to bottom on the Udacity workspace GPU (Tesla T4, kernel *Python (venv2)*), all outputs kept.

_Results and rubric mapping follow after the GPU run._

---
Starter code © Udacity, licensed CC BY-NC-ND 4.0 (see [UDACITY_LICENSE.md](UDACITY_LICENSE.md)); the first commit is the unchanged starter from `udacity/cd13303-genai-c1-classroom` (`project/`).
