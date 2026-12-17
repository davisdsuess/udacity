# Census Income Prediction API (FastAPI)

**GitHub repository:** https://github.com/davisdsuess/udacity/tree/main/cicd-course-collection/census-income-fastapi

Udacity project *Deploying a Machine Learning Model with FastAPI* (cd12902). A gradient-boosting classifier predicts whether income exceeds 50K from 1994 US Census data. It is evaluated on data slices, documented in a model card and served by a FastAPI REST API. GitHub Actions runs flake8 and pytest on every push.

## Results

| | |
|---|---|
| Model | `HistGradientBoostingClassifier` (scikit-learn 1.5.1), stratified 80/20 split |
| Test metrics | Precision **0.7861**, Recall **0.6703**, F1 **0.7236** |
| Slice metrics | 101 slices (every value of every categorical feature) in [`slice_output.txt`](slice_output.txt) |
| Tests | 13 tests in `test_ml.py` (data, model, metrics, slices, API), 100 % line coverage of `ml/` and `main.py` |
| Model card | [`model_card.md`](model_card.md) |

## Quick start

```bash
python3.10 -m venv fastapi && source fastapi/bin/activate
pip install -r requirements.txt flake8 pytest-cov httpx

python train_model.py          # trains, writes model/*.pkl and slice_output.txt
pytest test_ml.py -v           # unit and API tests
flake8 .                       # style check (config in .flake8)
uvicorn main:app --reload      # API on http://127.0.0.1:8000 (docs at /docs)
python local_api.py            # one GET and one POST against the running API
```

API:

- `GET /` returns `{"message": "Hello from the API!"}`
- `POST /data/` takes one census record (hyphenated field names, as in `local_api.py`) and returns `{"result": ">50K"}` or `{"result": "<=50K"}`

## Repository layout

| Path | Content |
|---|---|
| `ml/data.py` | `process_data` (one-hot encoding, label binarizer), `apply_label` |
| `ml/model.py` | `train_model`, `inference`, `compute_model_metrics`, `save_model`, `load_model`, `performance_on_categorical_slice` |
| `train_model.py` | the pipeline: load, split, process, train, save, evaluate, slices |
| `main.py` | FastAPI app |
| `local_api.py` | requests client for the running API |
| `model/` | `model.pkl`, `encoder.pkl`, `lb.pkl` |
| `screenshots/` | `continuous_integration.png`, `unit_test.png`, `local_api.png` |
| `.github/workflows/python-app.yml` | CI: flake8 + pytest on Python 3.10 |

`unit_test.png` and `local_api.png` are rendered from the real terminal output of `pytest test_ml.py -v` and `python local_api.py`. `continuous_integration.png` is a browser screenshot of the GitHub Actions run.

---

## Original starter instructions

Working in a command line environment is recommended for ease of use with git and dvc. If on Windows, WSL1 or 2 is recommended.

# Environment Set up (pip or conda)
* Option 1: use the supplied file `environment.yml` to create a new environment with conda
* Option 2: use the supplied file `requirements.txt` to create a new environment with pip
    
## Repositories
* Create a directory for the project and initialize git.
    * As you work on the code, continually commit changes. Trained models you want to use in production must be committed to GitHub.
* Connect your local git repo to GitHub.
* Setup GitHub Actions on your repo. You can use one of the pre-made GitHub Actions if at a minimum it runs pytest and flake8 on push and requires both to pass without error.
    * Make sure you set up the GitHub Action to have the same version of Python as you used in development.

# Data
* Download census.csv and commit it to dvc.
* This data is messy, try to open it in pandas and see what you get.
* To clean it, use your favorite text editor to remove all spaces.

# Model
* Using the starter code, write a machine learning model that trains on the clean data and saves the model. Complete any function that has been started.
* Write unit tests for at least 3 functions in the model code.
* Write a function that outputs the performance of the model on slices of the data.
    * Suggestion: for simplicity, the function can just output the performance on slices of just the categorical features.
* Write a model card using the provided template.

# API Creation
*  Create a RESTful API using FastAPI this must implement:
    * GET on the root giving a welcome message.
    * POST that does model inference.
