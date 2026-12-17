"""Step 2a - Model training.

Reads ``<output_folder_path>/finaldata.csv``, fits the prescribed logistic
regression on the three numeric predictors and pickles the fitted model to
``<output_model_path>/trainedmodel.pkl``.
"""
import json
import os
import pickle

import pandas as pd
from sklearn.linear_model import LogisticRegression


################### Load config.json and get path variables
with open('config.json', 'r') as f:
    config = json.load(f)

dataset_csv_path = os.path.join(config['output_folder_path'])
model_path = os.path.join(config['output_model_path'])

# "corporation" is an identifier and is not used for modelling.
FEATURES = ['lastmonth_activity', 'lastyear_activity', 'number_of_employees']
TARGET = 'exited'


def split_features_target(dataframe):
    """Return (X, y) using the project's predictor columns and target."""
    return dataframe[FEATURES], dataframe[TARGET].astype(int)


################# Function for training the model
def train_model(data_folder=None, model_folder=None):
    """Train the logistic regression on finaldata.csv and save trainedmodel.pkl.

    Returns the fitted model.
    """
    data_folder = data_folder or dataset_csv_path
    model_folder = model_folder or model_path

    data = pd.read_csv(os.path.join(data_folder, 'finaldata.csv'))
    X, y = split_features_target(data)

    # use this logistic regression for training
    model = LogisticRegression(C=1.0, class_weight=None, dual=False, fit_intercept=True,
                               intercept_scaling=1, l1_ratio=None, max_iter=100,
                               n_jobs=None, penalty='l2', random_state=0,
                               solver='liblinear', tol=0.0001, verbose=0,
                               warm_start=False)

    # Fit the logistic regression to your data
    model.fit(X, y)

    # Write the trained model to your workspace in a file called trainedmodel.pkl
    os.makedirs(model_folder, exist_ok=True)
    with open(os.path.join(model_folder, 'trainedmodel.pkl'), 'wb') as f:
        pickle.dump(model, f)

    print(f'trained LogisticRegression on {len(data)} rows; model saved to '
          f'{os.path.join(model_folder, "trainedmodel.pkl")}')
    return model


if __name__ == '__main__':
    train_model()
