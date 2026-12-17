"""Step 2b - Model scoring.

``score_model(model, dataframe, score_path=None)`` returns the F1 score of the
supplied model on the supplied DataFrame and writes it to ``score_path`` only
when a path is given (Step 2 / replacement training). The API and the drift
check call it without ``score_path`` so the deployed baseline is never
overwritten.

Run as a script it scores ``<output_model_path>/trainedmodel.pkl`` on
``<test_data_path>/testdata.csv`` and writes ``<output_model_path>/latestscore.txt``.
"""
import json
import os
import pickle

import pandas as pd
from sklearn import metrics

from training import split_features_target


################# Load config.json and get path variables
with open('config.json', 'r') as f:
    config = json.load(f)

dataset_csv_path = os.path.join(config['output_folder_path'])
test_data_path = os.path.join(config['test_data_path'])
model_path = os.path.join(config['output_model_path'])


def load_model(folder):
    """Load trainedmodel.pkl from ``folder``."""
    with open(os.path.join(folder, 'trainedmodel.pkl'), 'rb') as f:
        return pickle.load(f)


def load_test_data():
    """Load test_data_path/testdata.csv."""
    return pd.read_csv(os.path.join(test_data_path, 'testdata.csv'))


################# Function for model scoring
def score_model(model, dataframe, score_path=None):
    """Calculate and return the supplied model's F1 score on the supplied DataFrame.

    Writes the score to ``score_path`` (latestscore.txt) only when it is supplied.
    """
    X, y = split_features_target(dataframe)
    predictions = model.predict(X)
    f1 = float(metrics.f1_score(y, predictions))

    if score_path is not None:
        os.makedirs(os.path.dirname(score_path) or '.', exist_ok=True)
        with open(score_path, 'w') as f:
            f.write(str(f1))
    return f1


if __name__ == '__main__':
    f1_score = score_model(load_model(model_path), load_test_data(),
                           score_path=os.path.join(model_path, 'latestscore.txt'))
    print(f'F1 score of {os.path.join(model_path, "trainedmodel.pkl")} on test data: '
          f'{f1_score}')
