# Teaching an LLM to Count — GRPO fine-tuning of Qwen2.5-3B-Instruct

Project 1 of the Udacity **Generative AI** Nanodegree (nd608, course *Generative AI Fundamentals*).

A LoRA adapter for `Qwen/Qwen2.5-3B-Instruct` is trained with **GRPO** (TRL + Unsloth + vLLM). With it, the model
answers "How many of the letter X are there in the word Y?" by spelling the word line by line with a running count.

**Submission:** [`starter/gen_ai_fundamentals_project_starter.ipynb`](starter/gen_ai_fundamentals_project_starter.ipynb).
All TODOs are completed, and the notebook was run top to bottom on the Udacity Vocareum workspace (Tesla T4 16 GB, kernel *Python (venv2)*).
All outputs are kept. Markdown cells after the key outputs explain the results.

## Results (run of 2026-12-10)

| | Base model | Fine-tuned (LoRA, 100 GRPO steps) |
|---|---|---|
| `ds[0]`: "a" in "idea" | 3 (miscounts) | **1** (correct) |
| Accuracy, 40 dataset items, greedy | 32 % | **90 %** |
| Accuracy, 12 unseen words, greedy | 33 % | **58 %** |
| "What is the capital of the Philippines?" | Manila | Manila (no forgetting) |

![Rewards over the 100-step run](docs/reward_curve.png)

Mean correctness reward per 10-step block: 0.65 → 1.21 → 1.53 → 1.72 → 1.36 → 1.68 → 1.79 → 1.61 → 1.68 → 1.63 (maximum 2.0).
The total reward rises from 2.0 to 5.2–5.9 (maximum 7.5). Quick train: 5 steps in 1 min 27 s. Long run: 100 steps in 22 min 49 s.

An earlier full run with a two-example prompt gave almost the same numbers (correctness 0.76 → 1.53; accuracy 32 % → 92 % and 33 % → 58 %).
In that run the baseline answer was cut off by the 384-token context, so the prompt was reduced to the single required example and the notebook was run again.
The submitted notebook is that second run.

## Rubric mapping

| Rubric criterion | Where in the notebook |
|---|---|
| LoRA applied with valid hyperparameters: `lora_rank` ∈ {8,16,32,64,128}, attention and MLP target modules, model instantiates without errors | *Set up the notebook*, model cell: `lora_rank = 64` and all seven `q/k/v/o/gate/up/down_proj`, with the reasoning in code comments. The model loads and trains without errors |
| Baseline with a single-example CoT prompt, step-by-step reasoning visible | *Try Prompt Engineering*: blank prompt (wrong, "only one g"), then a one-shot CoT prompt (the `room` example). The full step-by-step output is shown, followed by a markdown analysis |
| Rewards positive for desired, negative for undesired behaviour; cover numbering, spelling, counting, formatting, correctness; validation shows a better sample scores higher | *Create Reward Functions*: five functions, each followed by its validation cell. All `assert res[1] > res[0]` pass (outputs `[-0.5, 0.25]`, `[-1.5, 2.0]`, `[-1.2, 2.0]`, `[0.0, 1.0]`, `[-1.0, 2.0]`) |
| Longer training than the quick pass; mean correctness reward reported over time; increasing trend | *Quick train*: 5 steps. *Slower train*: 100 steps, with the log table, the plot including a 10-step rolling mean, a block table, and the analysis cell. Correctness rises from 0.65 to about 1.6 |
| Base and fine-tuned model shown on at least one dataset example | *Compare the old and new models*: `compare_old_and_new_model(ds[0]["prompt"])`, plus the extra greedy accuracy check and the forgetting check |

GRPO settings as recommended in the instructions: `learning_rate=10e-6`, `beta=0.0001`, `per_device_train_batch_size=16`,
`num_generations=4`, `gradient_accumulation_steps=1`, `save_steps=20`, `save_total_limit=2`, `max_steps=100`.

## Reproduce

Open the notebook in the Udacity workspace, select *Python (venv2)* and run all cells. For other setups, see the course page
*Environment Setup* (Colab T4 or a local NVIDIA GPU with ≥ 16 GB, `pip install -r requirements.txt --no-deps`).
The run above was executed headless with papermill (`papermill <notebook> <out> -k venv2`); papermill metadata was removed afterwards.

---
Starter code © Udacity, licensed CC BY-NC-ND 4.0 (see [UDACITY_LICENSE.md](UDACITY_LICENSE.md)). The first commit is the unchanged
starter from `udacity/cd13303-genai-c1-classroom` (`project/`). Later commits contain my solution for course review.
