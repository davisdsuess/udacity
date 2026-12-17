# Predict Customer Churn

- Project **Predict Customer Churn** of ML DevOps Engineer Nanodegree (Udacity)
- **Repository platform:** GitHub
- **Repository URL:** https://github.com/davisdsuess/udacity/tree/main/nd0821-ml-devops-engineer/customer-churn-clean-code

---

## Project Description

A bank wants to know which credit card customers are likely to leave (churn),
so that it can contact them before they cancel. The data-science solution
already existed as an exploratory notebook (`churn_notebook.ipynb`). This
project turns that notebook into a small, production-style Python package
that follows PEP 8, is documented, logged and tested, and can be run from the
command line.

The pipeline in `churn_library.py`:

1. **Imports** `data/bank_data.csv` and adds a binary `Churn` target
   (1 = "Attrited Customer", 0 = "Existing Customer").
2. Runs **EDA** and saves the plots to `images/eda/`.
3. **Encodes** the five categorical columns with their mean churn rate
   (one loop over a list of column names instead of five copied blocks).
4. **Splits** the 19 model features into train (70 %) and test (30 %) sets.
5. **Trains** two models:
   - a random forest, tuned with `RandomizedSearchCV` (12 candidates, 3-fold CV);
   - a logistic regression baseline (standard scaling + `LogisticRegression`).
6. **Evaluates** both models (classification reports, ROC curves, feature
   importance, SHAP summary), saves the plots to `images/results/` and the
   models to `models/`.

### Results on the test set (3,039 customers, 496 churners)

| Model | Accuracy | Churn precision | Churn recall | Churn F1 | ROC AUC |
|---|---|---|---|---|---|
| Random forest (`max_depth=10`, `n_estimators=200`) | 0.95 | 0.93 | 0.76 | 0.84 | 0.99 |
| Logistic regression | 0.90 | 0.77 | 0.55 | 0.64 | 0.92 |

The random forest is clearly better. The most important features are the
total transaction count, the revolving balance and the total transaction
amount (see `images/results/feature_importances.png` and
`images/results/shap_summary.png`).

---

## Files and Data Description

```
.
├── churn_library.py                    # the pipeline (library + CLI entry point)
├── churn_script_logging_and_tests.py   # tests for every function + logging
├── conftest.py                         # pytest fixtures, so the tests also run under pytest
├── constants.py                        # paths, column lists and model settings
├── churn_notebook.ipynb                # original exploratory notebook (given)
├── guide.ipynb                         # setup and troubleshooting tips (given)
├── requirements.txt                    # pinned dependencies
├── data/bank_data.csv                  # input data
├── images/eda/                         # EDA plots (generated)
├── images/results/                     # model-result plots (generated)
├── models/                             # trained models (generated)
└── logs/churn_library.log              # test log (generated)
```

### Main files

- `churn_library.py` contains one function per pipeline step
  (`import_data`, `perform_eda`, `encoder_helper`,
  `perform_feature_engineering`, `classification_report_image`,
  `feature_importance_plot`, `train_models`, plus small helpers for the ROC
  and SHAP plots). `python churn_library.py` runs the whole pipeline.
- `churn_script_logging_and_tests.py` tests each of these functions. Every
  test checks that its output is not empty or that the expected files were
  written, logs `SUCCESS` (INFO) or `ERROR` (ERROR) with the test name, and
  re-raises failures.
- `constants.py` keeps all paths, column names, file names and
  hyper-parameters, so nothing is hard-coded inside the functions.
- `churn_notebook.ipynb` is the original notebook that was refactored. It is
  kept for reference only.

### Data

`data/bank_data.csv` has 10,127 customers and 21 columns (plus an unnamed
index column):

- `CLIENTNUM`: customer ID (not used as a feature);
- `Attrition_Flag`: "Existing Customer" or "Attrited Customer", the source
  of the target `Churn` (16.1 % of customers churned);
- 5 categorical columns: `Gender`, `Education_Level`, `Marital_Status`,
  `Income_Category`, `Card_Category`;
- 14 numeric columns such as `Customer_Age`, `Credit_Limit`,
  `Total_Trans_Amt`, `Total_Trans_Ct` and `Avg_Utilization_Ratio`.

---

## Installation

Python 3.12 was used. Create a virtual environment and install the pinned
dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

---

## Running the Files

### 1. Run the pipeline

```bash
python churn_library.py
```

This reads the data, saves the EDA plots, encodes the categorical columns,
splits the data, trains both models (about 20–60 seconds on a laptop) and
saves the result plots and models.

### 2. Run the tests and write the log

```bash
python churn_script_logging_and_tests.py
```

This runs one test per pipeline function (import, EDA, encoding, feature
engineering, training). Each test logs an INFO `SUCCESS` message or an ERROR
message to `logs/churn_library.log`; the file is recreated on every run.
The same tests also run under pytest:

```bash
pytest churn_script_logging_and_tests.py
```

### 3. Code quality

```bash
autopep8 --in-place --aggressive --aggressive churn_library.py
autopep8 --in-place --aggressive --aggressive churn_script_logging_and_tests.py
pylint churn_library.py churn_script_logging_and_tests.py
```

Both files score 10.00/10 with pylint 4.0.4.

---

## Expected Outputs

| Location | Files |
|---|---|
| `images/eda/` | `churn_distribution.png`, `customer_age_distribution.png` (univariate quantitative), `marital_status_distribution.png` (univariate categorical), `total_transaction_distribution.png`, `churn_by_total_trans_ct.png` (bivariate), `heatmap.png` (bivariate correlations) |
| `images/results/` | `rf_results.png`, `logistic_results.png` (classification reports), `roc_curve_result.png` (ROC curves), `feature_importances.png`, `shap_summary.png` |
| `models/` | `rfc_model.pkl` (best random forest), `logistic_model.pkl` (logistic regression pipeline), saved with joblib |
| `logs/` | `churn_library.log` |

Load a model in production with:

```python
import joblib
model = joblib.load("models/rfc_model.pkl")
```

---

## Notes

- The random seed is fixed (`RANDOM_STATE = 42`), so the split and the
  random search are reproducible.
- As in the original notebook, the churn-rate encoding is computed on the
  full dataset before the split. This leaks a little information from the
  test set into the features. A production version should fit the encoding
  on the training data only (for example with a scikit-learn
  `TargetEncoder` inside a pipeline).
- scikit-learn 1.10 no longer accepts `alpha` in
  `RocCurveDisplay.from_estimator`, so the ROC plot is drawn without
  transparency.
- Matplotlib uses the non-interactive `Agg` backend, so the scripts also run
  on servers without a display.
