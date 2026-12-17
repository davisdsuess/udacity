"""Step 3 - Model and data diagnostics.

* ``model_predictions(df)``     - predictions of the deployed model
* ``dataframe_summary()``       - mean / median / std of every numeric column
* ``missing_data()``            - percent of NA values per column
* ``execution_time()``          - seconds taken by ingestion.py and training.py
* ``outdated_packages_list()``  - installed vs. latest version of each requirement
"""
import json
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
import timeit
from importlib import metadata

import pandas as pd

from training import FEATURES


################## Load config.json and get environment variables
with open('config.json', 'r') as f:
    config = json.load(f)

dataset_csv_path = os.path.join(config['output_folder_path'])
test_data_path = os.path.join(config['test_data_path'])
prod_deployment_path = os.path.join(config['prod_deployment_path'])

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


def _load_ingested_data():
    return pd.read_csv(os.path.join(dataset_csv_path, 'finaldata.csv'))


################## Function to get model predictions
def model_predictions(dataframe):
    """Predict with the deployed model for every row of ``dataframe``.

    Returns a list with one prediction per input row.
    """
    with open(os.path.join(prod_deployment_path, 'trainedmodel.pkl'), 'rb') as f:
        model = pickle.load(f)
    predictions = model.predict(dataframe[FEATURES])
    return [int(p) for p in predictions]


################## Function to get summary statistics
def dataframe_summary():
    """Return [[column, mean, median, std], ...] for each numeric ingested column."""
    data = _load_ingested_data()
    numeric = data.select_dtypes(include='number')
    summary = []
    for column in numeric.columns:
        summary.append([column,
                        float(numeric[column].mean()),
                        float(numeric[column].median()),
                        float(numeric[column].std())])
    return summary


################## Function to check missing data
def missing_data():
    """Return the percentage of NA values for every ingested column, in column order."""
    data = _load_ingested_data()
    return [float(data[column].isna().mean() * 100) for column in data.columns]


##################Function to get timings
def execution_time():
    """Time ingestion.py and training.py (in that order) in seconds.

    Both scripts run as subprocesses inside a throw-away copy of the project
    (config.json, the two scripts and the input data), so their outputs never
    touch the real ingesteddata/, model or production_deployment/ directories.
    """
    timings = []
    with tempfile.TemporaryDirectory() as sandbox:
        for name in ('config.json', 'ingestion.py', 'training.py'):
            shutil.copy2(os.path.join(PROJECT_ROOT, name), sandbox)
        shutil.copytree(os.path.join(PROJECT_ROOT, config['input_folder_path']),
                        os.path.join(sandbox, config['input_folder_path']))
        for script in ('ingestion.py', 'training.py'):
            start = timeit.default_timer()
            subprocess.run([sys.executable, script], cwd=sandbox, check=True,
                           stdout=subprocess.DEVNULL)
            timings.append(timeit.default_timer() - start)
    return timings


################## Function to check dependencies
def _requirement_names(path=os.path.join(PROJECT_ROOT, 'requirements.txt')):
    names = []
    with open(path) as f:
        for line in f:
            line = line.split('#')[0].strip()
            if line:
                names.append(line.split('==')[0].strip())
    return names


def outdated_packages_list():
    """Return [[package, installed version, latest version], ...] for requirements.txt.

    Latest versions come from pip (``pip list --outdated``); packages pip does
    not list as outdated are already at their latest version. Nothing is upgraded.
    """
    result = subprocess.run(
        [sys.executable, '-m', 'pip', 'list', '--outdated', '--format=json',
         '--disable-pip-version-check'],
        capture_output=True, text=True, check=True)
    outdated = {item['name'].lower(): item['latest_version']
                for item in json.loads(result.stdout or '[]')}
    table = []
    for name in _requirement_names():
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            installed = 'not installed'
        latest = outdated.get(name.lower(), installed)
        table.append([name, installed, latest])
    return table


if __name__ == '__main__':
    test_df = pd.read_csv(os.path.join(test_data_path, 'testdata.csv'))
    print('predictions on test data:', model_predictions(test_df))
    print('summary [column, mean, median, std]:', dataframe_summary())
    print('missing data % per column:', missing_data())
    print('execution time [ingestion s, training s]:', execution_time())
    print(pd.DataFrame(outdated_packages_list(),
                       columns=['package', 'installed', 'latest']).to_string(index=False))
