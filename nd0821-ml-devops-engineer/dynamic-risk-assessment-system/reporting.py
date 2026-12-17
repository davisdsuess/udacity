"""Step 4a - Model reporting.

Plots the confusion matrix of the deployed model on the configured test data
and saves it in ``output_model_path``. The file name defaults to
``confusionmatrix.png``; fullprocess.py passes ``confusionmatrix2.png``.

Usage: python reporting.py [output_file_name]
"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')  # headless backend (cron / API runs have no display)
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from sklearn import metrics  # noqa: E402

from diagnostics import model_predictions  # noqa: E402


############### Load config.json and get path variables
with open('config.json', 'r') as f:
    config = json.load(f)

dataset_csv_path = os.path.join(config['output_folder_path'])
test_data_path = os.path.join(config['test_data_path'])
model_path = os.path.join(config['output_model_path'])


############## Function for reporting
def score_model(output_name='confusionmatrix.png'):
    """Calculate a confusion matrix using the test data and the deployed model
    and write the confusion matrix plot to output_model_path."""
    test_df = pd.read_csv(os.path.join(test_data_path, 'testdata.csv'))
    y_true = test_df['exited'].astype(int).tolist()
    y_pred = model_predictions(test_df)

    matrix = metrics.confusion_matrix(y_true, y_pred, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(5, 4))
    sns.heatmap(matrix, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax,
                xticklabels=['0 (stayed)', '1 (exited)'],
                yticklabels=['0 (stayed)', '1 (exited)'])
    ax.set_xlabel('Predicted')
    ax.set_ylabel('Actual')
    ax.set_title('Deployed model - confusion matrix on testdata.csv')
    fig.tight_layout()

    os.makedirs(model_path, exist_ok=True)
    output_file = os.path.join(model_path, output_name)
    fig.savefig(output_file, dpi=120)
    plt.close(fig)
    print(f'confusion matrix {matrix.tolist()} saved to {output_file}')
    return matrix


if __name__ == '__main__':
    score_model(sys.argv[1] if len(sys.argv) > 1 else 'confusionmatrix.png')
