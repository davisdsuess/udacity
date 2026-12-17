# Finding Donors for CharityML

Project 1 ("Finding Donors: Supervised Learning") of the Udacity **Introduction to Machine Learning with PyTorch** Nanodegree (nd229).

CharityML wants to send letters only to Californians who most likely earn more than $50,000 a year. The notebook trains and compares supervised learners on the 1994 U.S. census data (45,222 records) and tunes the best one for the F-score with β = 0.5, which weights precision more than recall.

## Submission files (folder `finding_donors/`)

| File | Content |
| --- | --- |
| `finding_donors.ipynb` | Completed notebook: every question answered and every cell run, with its output |
| `report.html` | HTML export of the executed notebook |
| `visuals.py`, `census.csv` | Unchanged starter files from Udacity |

## Results (test set, 9,045 records)

| Model | Accuracy | F-score (β = 0.5) |
| --- | ---: | ---: |
| Naive predictor (always ">50K") | 0.2478 | 0.2917 |
| Logistic Regression (default) | 0.8417 | 0.6826 |
| Random Forest (default) | 0.8405 | 0.6769 |
| Gradient Boosting (default) | 0.8630 | 0.7395 |
| **Gradient Boosting, tuned** (`learning_rate=0.05, max_depth=5, n_estimators=200`) | **0.8687** | **0.7481** |
| Tuned model, top-5 features only | 0.8588 | 0.7254 |

The five most important features are marital status (Married-civ-spouse), education-num, capital-gain, capital-loss and age. Together they carry 91 % of the importance.

## How to run

Python 3.10 with the package versions of the Udacity workspace:

```bash
python3.10 -m venv .venv && source .venv/bin/activate
pip install scikit-learn==1.4.0 pandas==2.1.4 numpy==1.26.3 matplotlib==3.8.2 jupyter
cd finding_donors
jupyter nbconvert --to notebook --execute --inplace finding_donors.ipynb   # about 4 minutes, mostly the grid search
jupyter nbconvert --to html finding_donors.ipynb --output report
```

## License

The starter code and data come from [udacity/cd0025-supervised-learning](https://github.com/udacity/cd0025-supervised-learning) under the [CC BY-NC-ND 4.0](http://creativecommons.org/licenses/by-nc-nd/4.0/) license (see `LICENSE.txt`). The census data originate from the [UCI Adult data set](https://archive.ics.uci.edu/ml/datasets/Census+Income).
