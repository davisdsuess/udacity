"""Step 1 - Data ingestion.

Discovers every CSV file in ``input_folder_path`` (from config.json), merges
them into a single de-duplicated DataFrame and writes

* ``<output_folder_path>/finaldata.csv``     - the compiled training dataset
* ``<output_folder_path>/ingestedfiles.txt`` - the record of ingested files
"""
import json
import os
from datetime import datetime

import pandas as pd


############# Load config.json and get input and output paths
with open('config.json', 'r') as f:
    config = json.load(f)

input_folder_path = config['input_folder_path']
output_folder_path = config['output_folder_path']


def list_csv_files(folder):
    """Return the sorted names of all .csv files in ``folder`` (no hard-coded names)."""
    return sorted(name for name in os.listdir(folder)
                  if name.lower().endswith('.csv')
                  and os.path.isfile(os.path.join(folder, name)))


def read_ingested_record(record_path):
    """Read an ingestedfiles.txt record and return the list of file names in it."""
    with open(record_path, 'r') as f:
        return [line.strip() for line in f if line.strip()]


############# Function for data ingestion
def merge_multiple_dataframe(input_folder=None, output_folder=None):
    """Check for datasets, compile them together, and write to an output file.

    Returns the de-duplicated DataFrame.
    """
    input_folder = input_folder or input_folder_path
    output_folder = output_folder or output_folder_path
    os.makedirs(output_folder, exist_ok=True)

    csv_files = list_csv_files(input_folder)
    if not csv_files:
        raise FileNotFoundError(f'No CSV files found in {input_folder!r}')

    frames = [pd.read_csv(os.path.join(input_folder, name)) for name in csv_files]
    compiled = pd.concat(frames, ignore_index=True)
    rows_before = len(compiled)
    final_df = compiled.drop_duplicates().reset_index(drop=True)

    final_df.to_csv(os.path.join(output_folder, 'finaldata.csv'), index=False)

    # Record of the ingestion: one ingested file name per line.
    with open(os.path.join(output_folder, 'ingestedfiles.txt'), 'w') as f:
        for name in csv_files:
            f.write(name + '\n')

    print(f'{datetime.now().isoformat(timespec="seconds")} ingested {csv_files} '
          f'from {input_folder!r}: {rows_before} rows -> {len(final_df)} unique rows '
          f'written to {os.path.join(output_folder, "finaldata.csv")}')
    return final_df


if __name__ == '__main__':
    merge_multiple_dataframe()
