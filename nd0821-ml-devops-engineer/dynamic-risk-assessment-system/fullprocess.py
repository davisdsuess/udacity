"""Step 5 - Process automation (run every 10 minutes by cron).

1. Compare the CSV files in ``input_folder_path`` with the deployed
   ``ingestedfiles.txt``. No new files -> stop (no drift check, no reports).
2. New files -> ingest them (ingestion.py).
3. Drift check: score the *deployed* model on the newly ingested data and
   compare with the deployed ``latestscore.txt``. Neither file is modified.
4. Drift (new F1 < baseline) -> retrain (training.py), score the replacement
   on testdata.csv into ``output_model_path/latestscore.txt`` and deploy it
   (deployment.py). No drift -> keep the deployed model and baseline.
5. In both cases run reporting.py (confusionmatrix2.png) and apicalls.py
   (apireturns2.txt) against the current deployed model. The first-run files
   confusionmatrix.png / apireturns.txt are never touched.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

import pandas as pd
import requests

import deployment
import diagnostics  # noqa: F401  (used indirectly by reporting / the API)
import ingestion
import reporting
import scoring
import training

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
API_URL = 'http://127.0.0.1:8000'

with open('config.json', 'r') as f:
    config = json.load(f)

input_folder_path = config['input_folder_path']
output_folder_path = config['output_folder_path']
output_model_path = config['output_model_path']
prod_deployment_path = config['prod_deployment_path']


def log(message):
    print(f'[{datetime.now().isoformat(timespec="seconds")}] {message}', flush=True)


def api_is_up():
    try:
        requests.get(f'{API_URL}/summarystats', timeout=5)
        return True
    except requests.RequestException:
        return False


def run_apicalls(output_name):
    """Run apicalls.py against the API, starting app.py temporarily if it is not running."""
    server = None
    if not api_is_up():
        log('API not reachable - starting app.py for this run')
        server = subprocess.Popen([sys.executable, 'app.py'], cwd=PROJECT_ROOT,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  start_new_session=True)
        for _ in range(60):
            if api_is_up():
                break
            time.sleep(0.5)
    try:
        subprocess.run([sys.executable, 'apicalls.py', output_name], cwd=PROJECT_ROOT,
                       check=True)
    finally:
        if server is not None:
            os.killpg(server.pid, 15)  # stops the Flask reloader and its child
            server.wait()


def main():
    ################## Check and read new data
    deployed_record = ingestion.read_ingested_record(
        os.path.join(prod_deployment_path, 'ingestedfiles.txt'))
    available = ingestion.list_csv_files(input_folder_path)
    new_files = [name for name in available if name not in deployed_record]
    log(f'deployed record: {deployed_record}; files in {input_folder_path!r}: {available}')

    ################## Deciding whether to proceed, part 1
    if not new_files:
        log('no new data - stopping before drift check and reporting')
        return 'no_new_data'
    log(f'new data found: {new_files} - ingesting')
    ingestion.merge_multiple_dataframe()

    ################## Checking for model drift
    with open(os.path.join(prod_deployment_path, 'latestscore.txt')) as f:
        baseline_f1 = float(f.read().strip())
    deployed_model = scoring.load_model(prod_deployment_path)
    new_data = pd.read_csv(os.path.join(output_folder_path, 'finaldata.csv'))
    new_f1 = scoring.score_model(deployed_model, new_data)  # no score_path: baseline kept
    log(f'deployed baseline F1 = {baseline_f1:.4f}; deployed model F1 on new data = '
        f'{new_f1:.4f}')

    ################## Deciding whether to proceed, part 2
    drift = new_f1 < baseline_f1
    if drift:
        ################## Re-deployment
        log('model drift detected - retraining, scoring and redeploying')
        training.train_model()
        replacement = scoring.load_model(output_model_path)
        replacement_f1 = scoring.score_model(
            replacement, scoring.load_test_data(),
            score_path=os.path.join(output_model_path, 'latestscore.txt'))
        log(f'replacement model F1 on testdata.csv = {replacement_f1:.4f}')
        deployment.store_model_into_pickle()
    else:
        log('no model drift - keeping the deployed model and baseline score')

    ################## Diagnostics and reporting
    reporting.score_model('confusionmatrix2.png')
    run_apicalls('apireturns2.txt')
    log('reporting complete: confusionmatrix2.png and apireturns2.txt written to '
        f'{output_model_path!r}')
    return 'drift' if drift else 'no_drift'


if __name__ == '__main__':
    main()
