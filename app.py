"""Step 4b - Flask API for predictions, scores and diagnostics.

Endpoints (all return HTTP 200 on success):

* POST /prediction    body/query ``filelocation`` -> deployed-model predictions
* GET  /scoring       F1 of the deployed model on test_data_path/testdata.csv
* GET  /summarystats  mean / median / std of each numeric ingested column
* GET  /diagnostics   timings, missing-data percentages and dependency table
"""
import json
import os
import pickle

import pandas as pd
from flask import Flask, jsonify, request

import diagnostics
import scoring


###################### Set up variables for use in our script
app = Flask(__name__)
app.secret_key = '1652d576-484a-49fd-913a-6879acfa6ba4'

with open('config.json', 'r') as f:
    config = json.load(f)

dataset_csv_path = os.path.join(config['output_folder_path'])
test_data_path = os.path.join(config['test_data_path'])
prod_deployment_path = os.path.join(config['prod_deployment_path'])

prediction_model = None


def _load_deployed_model():
    # Loaded per request so a redeployed model is picked up without a restart.
    with open(os.path.join(prod_deployment_path, 'trainedmodel.pkl'), 'rb') as f:
        return pickle.load(f)


####################### Prediction Endpoint
@app.route("/prediction", methods=['POST', 'OPTIONS'])
def predict():
    """Load the dataset at the supplied location and return deployed-model predictions."""
    payload = request.get_json(silent=True) or {}
    filelocation = (payload.get('filelocation') or request.form.get('filelocation')
                    or request.args.get('filelocation'))
    if not filelocation:
        return jsonify({'error': 'filelocation is required'}), 400
    dataframe = pd.read_csv(filelocation)
    return jsonify(diagnostics.model_predictions(dataframe)), 200


####################### Scoring Endpoint
@app.route("/scoring", methods=['GET', 'OPTIONS'])
def scoring_endpoint():
    """F1 score of the deployed model on testdata.csv (baseline file untouched)."""
    test_df = pd.read_csv(os.path.join(test_data_path, 'testdata.csv'))
    return jsonify(scoring.score_model(_load_deployed_model(), test_df)), 200


####################### Summary Statistics Endpoint
@app.route("/summarystats", methods=['GET', 'OPTIONS'])
def summarystats_endpoint():
    """Means, medians and standard deviations for numeric ingested columns."""
    return jsonify(diagnostics.dataframe_summary()), 200


####################### Diagnostics Endpoint
@app.route("/diagnostics", methods=['GET', 'OPTIONS'])
def diagnostics_endpoint():
    """Timings, missing-value percentages and the dependency version table."""
    return jsonify({
        'execution_time_seconds': diagnostics.execution_time(),
        'missing_data_percent': diagnostics.missing_data(),
        'outdated_packages': diagnostics.outdated_packages_list(),
    }), 200


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8000, debug=True, threaded=True)
