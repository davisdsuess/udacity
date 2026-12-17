# Diabetes Risk Prediction with PyTorch

Final project of the Udacity course **Constructing and Training Neural Networks** (Deep Learning Nanodegree, course 1).

This project builds a multi-layer perceptron (MLP) in PyTorch that pre-screens patients for diabetes risk. It uses the CDC Diabetes Health Indicators data (BRFSS 2015): a balanced subset of 50,000 patients with 21 self-reported features. The scenario is UdaciHealth helping a regional hospital network decide which patients to send for diagnostic testing. **Recall is the key metric**, because a missed diabetic patient costs far more than an extra lab test.

All work is in [`starter-kit/diabetes_prediction_mlp.ipynb`](starter-kit/diabetes_prediction_mlp.ipynb). Every cell has been executed, and all outputs and plots are saved in the notebook.

## Results (held-out test set, 10,000 patients)

| Model | Recall | Precision | F1 | F2 | ROC-AUC |
|---|---|---|---|---|---|
| Baseline MLP 64-32, Adam lr 1e-3, 100 epochs | 0.765 | 0.706 | 0.734 | 0.753 | 0.794 |
| Best at threshold 0.5: 128-64 + Dropout 0.5, lr 1e-4 | 0.819 (**+7.0%**) | 0.720 | 0.766 | 0.797 | 0.826 |
| Final screening model: + weight decay, LR schedule, early stopping, threshold 0.39 (chosen on validation) | **0.891 (+16.4%)** | 0.676 | 0.769 | 0.838 | 0.825 |

- The baseline overfits after about 4 epochs: validation loss climbs from 0.495 to 0.567 while training loss keeps falling.
- Dropout and a lower learning rate close the train–validation gap (0.128 → 0.010). They lift recall by **7.0%**, above the project's ≥ 5% goal.
- A decision threshold chosen on the *validation* set (the highest threshold that still gives ≥ 90% recall) cuts missed diabetic patients from **1,174 to 547 (−53%)**. In exchange there are 539 more follow-up tests.
- Every well-regularized model plateaus at ROC-AUC ≈ 0.825. More gains need richer features (for example lab values), not a bigger network.

## What the notebook covers

| Step | Content | Rubric TODOs |
|---|---|---|
| 1. Data exploration | Dataset info, missing values, class balance, statistics, correlations with the target, multicollinearity, prevalence by risk group, 9 written observations | 1–6 |
| 2. Preprocessing | Separate X and y; stratified 60/20/20 split; `StandardScaler` fit on the training set only; float/long tensors; DataLoaders (batch size 64, shuffled training loader with a seeded generator) | 7–11 |
| 3. Model | `DiabetesClassifier(nn.Module)`: 21 → 64 → 32 → 1, ReLU activations and a sigmoid output; parameter count; forward-pass shape check | 12–14 |
| 4. Training | `BCELoss` + Adam; full training loop (zero_grad → forward → loss → backward → step) with validation under `torch.no_grad()`, loss and accuracy logged per epoch; optional LR scheduler and early stopping (off by default); loss-curve diagnosis | 15–17 |
| 5. Evaluation | `evaluate_model()` reports accuracy, precision, recall, specificity, F1, F2 and ROC-AUC; labeled confusion matrix; ROC curve with AUC and the random-guess line; threshold trade-off on the validation set; clinical interpretation | 18–22 |
| 6. Improvement | Dropout (p = 0.2/0.3/0.5), learning rate (1e-4/3e-4/1e-3/1e-2), architecture (narrow 16-8, deep 128-64-32, tailored 128-64 + dropout), comparison table, relative-improvement table, written reflection and proposals | 23–28 |
| 6.6–6.7 Student choice | Weight decay, early stopping, a combined run (dropout + weight decay + `ReduceLROnPlateau` + early stopping) and threshold tuning, all added to the comparison table; final recommendation; the final model is saved to `starter-kit/models/diabetes_mlp_final.pt` | "stand out" suggestions |

Every experiment resets the random seeds (weights, dropout masks and batch order), so the whole notebook reproduces exactly.

## Repository structure

```
├── starter-kit/
│   ├── diabetes_prediction_mlp.ipynb   # completed and executed project notebook
│   ├── data/
│   │   ├── diabetes_data.csv           # CDC Diabetes Health Indicators (balanced 50k subset)
│   │   └── data_dictionary.md          # feature descriptions
│   └── models/
│       └── diabetes_mlp_final.pt       # final model: weights, scaler parameters, decision threshold
├── requirements.txt                    # Udacity environment (Python 3.10, CUDA 12.1 wheels)
├── LICENSE.md
└── README.md
```

## How to run

In the Udacity workspace, open the notebook and choose *Run All*.

Locally (tested with Python 3.12 on CPU; a full run takes about 4 minutes):

```sh
python -m venv .venv && source .venv/bin/activate
# requirements.txt pins CUDA wheels (torch==2.5.1+cu121). On a machine without CUDA, install the same versions as CPU builds instead:
pip install torch==2.5.1 numpy==2.1.2 pandas==2.3.3 scikit-learn==1.7.2 matplotlib==3.10.7 jupyter==1.1.1 ipykernel==6.29.5
cd starter-kit
jupyter nbconvert --to notebook --execute --inplace diabetes_prediction_mlp.ipynb
```

The notebook uses a CUDA GPU when one is available and the CPU otherwise.

## Credits and license

- The starter kit (notebook template, data subset, data dictionary) comes from Udacity's [cd1818-intro-to-deep-learning-public](https://github.com/udacity/cd1818-intro-to-deep-learning-public) repository. The first commit of this repository contains it unchanged. Udacity educational content is licensed under CC BY-NC-ND (see [LICENSE.md](LICENSE.md)).
- The data comes from the CDC Behavioral Risk Factor Surveillance System (BRFSS) 2015, a U.S. government work in the public domain, via the [Kaggle Diabetes Health Indicators dataset](https://www.kaggle.com/datasets/alexteboul/diabetes-health-indicators-dataset).
