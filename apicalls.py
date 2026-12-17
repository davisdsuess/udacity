"""Step 4c - Call every API endpoint and save the combined responses.

The API (``python app.py``) must be running. Responses are written to
``<output_model_path>/apireturns.txt`` by default; fullprocess.py passes
``apireturns2.txt``.

Usage: python apicalls.py [output_file_name]
"""
import json
import os
import sys

import requests

# Specify a URL that resolves to your workspace
URL = "http://127.0.0.1:8000"

with open('config.json', 'r') as f:
    config = json.load(f)

model_path = os.path.join(config['output_model_path'])
test_file = os.path.join(config['test_data_path'], 'testdata.csv')
output_name = sys.argv[1] if len(sys.argv) > 1 else 'apireturns.txt'

# Call each API endpoint and store the responses
response1 = requests.post(f'{URL}/prediction', json={'filelocation': test_file}, timeout=60)
response2 = requests.get(f'{URL}/scoring', timeout=60)
response3 = requests.get(f'{URL}/summarystats', timeout=60)
response4 = requests.get(f'{URL}/diagnostics', timeout=300)

# Combine all API responses
responses = {}
for name, response in [('prediction', response1), ('scoring', response2),
                       ('summarystats', response3), ('diagnostics', response4)]:
    response.raise_for_status()
    responses[name] = {'status_code': response.status_code, 'response': response.json()}

# Write the responses to your workspace
os.makedirs(model_path, exist_ok=True)
output_file = os.path.join(model_path, output_name)
with open(output_file, 'w') as f:
    json.dump(responses, f, indent=2)
print(f'combined API responses written to {output_file}')
