# A Dynamic Risk Assessment System

Completed project for **A Dynamic Risk Assessment System** (Udacity *ML Model Scoring and Monitoring*, `cd0583`, part of the Machine Learning DevOps Engineer Nanodegree `nd0821`).

The system predicts the attrition risk of corporate clients and keeps that model up to date. It ingests new data, checks the deployed model for drift, retrains and redeploys when needed, runs diagnostics, publishes predictions and diagnostics through a Flask API, and runs the whole process on a schedule with cron.

Built from the starter repository [udacity/cd0583-project-starter-file](https://github.com/udacity/cd0583-project-starter-file). The starter's history is kept, so the first commits are the unchanged templates.

> **Submission format:** this project is submitted to Udacity as a **ZIP file** (see [Submission](#submission)). This GitHub repository is a public mirror of the same work.

## Environment

* Python **3.13** (macOS ARM64), with exactly the versions pinned in `requirements.txt` (`pip check`: no broken requirements).
* Run every script **from the repository root**: all paths in `config.json` are relative to it.

```bash
uv venv -p 3.13 .venv            # or: python3.13 -m venv .venv
uv pip install -p .venv/bin/python -r requirements.txt pip
source .venv/bin/activate
```

`pip` is installed into the venv on purpose, because `diagnostics.outdated_packages_list()` asks pip for the latest package versions.

## Configuration (`config.json`)

| Key | Practice run (Steps 1–4) | Final run (Step 5, committed) |
| --- | --- | --- |
| `input_folder_path` | `practicedata` | `sourcedata` |
| `output_folder_path` | `ingesteddata` | `ingesteddata` |
| `test_data_path` | `testdata` | `testdata` |
| `output_model_path` | `practicemodels` | `models` |
| `prod_deployment_path` | `production_deployment` | `production_deployment` |

## Scripts

| Step | Script | What it does |
| --- | --- | --- |
| 1 | `ingestion.py` | Finds **every** `*.csv` in `input_folder_path` (no hard-coded names), concatenates them, drops duplicate rows, and writes `finaldata.csv` and `ingestedfiles.txt` (one ingested file name per line) to `output_folder_path`. |
| 2 | `training.py` | Trains the prescribed `LogisticRegression` (settings unchanged from the starter) on `lastmonth_activity`, `lastyear_activity` and `number_of_employees`, with target `exited`; `corporation` is not used. Pickles the model to `output_model_path/trainedmodel.pkl`. |
| 2 | `scoring.py` | `score_model(model, dataframe, score_path=None)` returns the F1 score. It writes `latestscore.txt` **only** when `score_path` is given. Run as a script, it scores `output_model_path/trainedmodel.pkl` on `testdata.csv` and writes `output_model_path/latestscore.txt`. |
| 2 | `deployment.py` | Copies `trainedmodel.pkl` and `latestscore.txt` (from `output_model_path`) and `ingestedfiles.txt` (from `output_folder_path`) to `production_deployment/`. It creates no new files. |
| 3 | `diagnostics.py` | `model_predictions(df)` uses the **deployed** model. `dataframe_summary()` returns `[column, mean, median, std]` for each numeric column of `finaldata.csv`. `missing_data()` returns the NA percentage per column. `execution_time()` returns `[ingestion s, training s]`. `outdated_packages_list()` returns `[package, installed, latest]` for every package in `requirements.txt`, using pip and upgrading nothing. |
| 4 | `reporting.py` | Plots the confusion matrix of the deployed model on `testdata.csv` and saves it as `output_model_path/confusionmatrix.png`. An optional argument sets a different file name. |
| 4 | `app.py` | Flask API on port 8000: `POST /prediction` (`{"filelocation": "testdata/testdata.csv"}`), `GET /scoring`, `GET /summarystats` and `GET /diagnostics`. Every endpoint returns HTTP 200. |
| 4 | `apicalls.py` | Sends real HTTP requests to all four endpoints, combines the responses (each with its status code) and writes them to `output_model_path/apireturns.txt`. An optional argument sets a different file name. |
| 4 | `wsgi.py` | WSGI entry point (`gunicorn wsgi:app`). |
| 5 | `fullprocess.py` | The automated monitoring process, described below. |
| 5 | `cronjob.txt` | One-line cron entry that runs `fullprocess.py` every 10 minutes. |

### Design decisions

* **The baseline score is never overwritten by accident.** The `/scoring` endpoint and the drift check call `score_model` without `score_path`. Only Step 2 and replacement training write `latestscore.txt`, and always for the model that is deployed next to it.
* **Timing never touches production.** `execution_time()` runs `ingestion.py` and `training.py` as subprocesses inside a temporary copy of the project (`config.json`, the two scripts and the input folder). Their outputs never reach `ingesteddata/`, the model folders or `production_deployment/`.
* **The API always serves the current model.** It loads the deployed model on every request, so a redeployment takes effect without restarting the API.
* **`fullprocess.py` works under cron.** If the API is not reachable, `fullprocess.py` starts `app.py` for that run and stops it afterwards. That way the second reports are always produced through real HTTP calls.

### `fullprocess.py` logic

1. Read `production_deployment/ingestedfiles.txt` and compare it with the CSV files in `input_folder_path`. If there are **no new files, it stops** before the drift check and before any reports.
2. If there are new files, run the ingestion.
3. **Drift check:** score the *deployed* model on the newly ingested `finaldata.csv` and compare the result with the deployed `latestscore.txt`. Neither file is modified.
4. If the new F1 is **lower**, that is drift: retrain, score the replacement on `testdata.csv` into `models/latestscore.txt`, and deploy (model, new score, current `ingestedfiles.txt`). If the new F1 is **equal or higher**, keep the deployed model and the baseline unchanged.
5. In both cases, run reporting (`models/confusionmatrix2.png`) and the API calls (`models/apireturns2.txt`) against the current deployed model. The first-run `confusionmatrix.png` and `apireturns.txt` are left as they are.

## How to run

```bash
# Steps 1–4: practice configuration
python ingestion.py
python training.py
python scoring.py
python deployment.py
python diagnostics.py
python reporting.py
python app.py &          # API on http://127.0.0.1:8000
python apicalls.py       # -> practicemodels/apireturns.txt

# Step 5: set input_folder_path=sourcedata, output_model_path=models, then
python fullprocess.py    # -> models/confusionmatrix2.png, models/apireturns2.txt

# Scheduling (Udacity Workspace)
service cron start
crontab -e               # paste the line from cronjob.txt (adapt the absolute paths)
crontab -l
```

`cronjob.txt` holds the entry with this project's absolute paths. It was written to the file only and was not installed as a live crontab on the development machine.

## Results

All values below are copied from the generated files.

### Practice run (`practicedata`, `practicemodels`)

* Ingestion: `dataset1.csv` (17 rows) and `dataset2.csv` (19 rows) gave 36 rows, or **26 unique rows** in `ingesteddata/finaldata.csv`.
* Test-set F1 of the trained model (`practicemodels/latestscore.txt`): **0.5714285714285714**.
* Confusion matrix on `testdata.csv` (`practicemodels/confusionmatrix.png`): TN 0, FP 2, FN 1, TP 2. That gives precision 0.5, recall 0.667 and F1 0.571.
* Deployed-model predictions on the 5 test rows: `[0, 1, 1, 1, 1]`.
* Summary statistics of the practice data `[column, mean, median, std]`:
  * `lastmonth_activity`: 165.65, 73.0, 284.03
  * `lastyear_activity`: 1502.92, 955.0, 2192.64
  * `number_of_employees`: 26.88, 14.0, 31.35
  * `exited`: 0.577, 1.0, 0.504
* Missing data: 0 % in every column.

### Final automated run (`sourcedata`, `models`)

* The deployed record held `dataset1.csv` and `dataset2.csv`. **`dataset3.csv` and `dataset4.csv` are new**, so they were ingested (26 rows, all unique).
* Drift check: the deployed model scores **F1 0.6923** on the new data against a deployed baseline of **0.5714**. The new score is not lower, so there is **no drift**. The deployed model and `latestscore.txt` were left unchanged, as checked byte for byte against `practicemodels/trainedmodel.pkl`.
* Reports were generated against the unchanged deployed model. `models/confusionmatrix2.png` and the predictions and score in `models/apireturns2.txt` therefore match the first run, which the project instructions say is expected. The summary statistics in `apireturns2.txt` now describe the ingested source data (for example, mean `lastmonth_activity` is 5625.92). Timings and dependency results vary from run to run.

### Branch validation

The starter ships synthetic fixtures for checking each branch. Each scenario ran in its own copy of the project, starting from the practice deployment:

| `input_folder_path` | Deployed model F1 on scenario data | Behaviour observed |
| --- | --- | --- |
| `practicedata` | not evaluated | Stopped: no new data, no reports. |
| `validation_data/no_drift` | 1.0 | Kept the model and baseline (0.5714); both second reports written. |
| `validation_data/drift` | 0.0 | Retrained, scored the replacement on test data (F1 0.5), deployed it and wrote both second reports. |

These results match the expected values in the starter README.

## Notes

* scikit-learn 1.8 emits a `FutureWarning` about `penalty='l2'` for the logistic-regression settings that `training.py` prescribes. The settings were kept unchanged, as the instructions require. The warning has no effect on the results.
* The dependency check reports newer releases for several pinned packages, such as pandas, numpy and scikit-learn. These are reported only and not upgraded.
* Because `ingestedfiles.txt` in `production_deployment/` changes only on redeployment, a no-drift run detects the same "new" files again on the next cron run and regenerates the second reports. The deployed model and baseline stay untouched. This follows the rubric's flow exactly.

## Submission

The ZIP (`dynamic_risk_assessment_submission.zip`) contains everything on the rubric checklist, in the repository's folder layout:

* the 10 scripts, `config.json` (final paths), `requirements.txt` and `cronjob.txt`
* `ingesteddata/finaldata.csv` and `ingesteddata/ingestedfiles.txt` **from the practice data**, as the checklist requires (taken from the practice-run commit)
* `practicemodels/trainedmodel.pkl`, `latestscore.txt`, `confusionmatrix.png` and `apireturns.txt`
* `models/confusionmatrix2.png` and `models/apireturns2.txt`
* `production_deployment/`, the final deployed state, included as additional evidence

At the repository's HEAD, `ingesteddata/` holds the state after the final `sourcedata` run. The practice-data version is in the commit "Practice run: …".

## License

See [LICENSE](LICENSE).
