"""
Tests and logging for churn_library.py.

Purpose: test every step of the churn pipeline (import, EDA, encoding,
feature engineering, training) and log the outcome of each test to
logs/churn_library.log. INFO messages record successful steps, ERROR
messages record failures.
Run with ``python churn_script_logging_and_tests.py`` (or ``pytest
churn_script_logging_and_tests.py``; the fixtures live in conftest.py).
Author: davisdsuess
Date created: 2026-12-17
"""

import logging
import os

import churn_library as cls
import constants as const

os.makedirs(const.LOGS_DIR, exist_ok=True)
logging.basicConfig(
    filename=const.LOG_FILE,
    level=logging.INFO,
    filemode="w",
    format="%(asctime)s %(name)s - %(levelname)s - %(message)s",
    force=True,
)
logging.getLogger("matplotlib").setLevel(logging.WARNING)
LOGGER = logging.getLogger("churn_tests")


def _check_files_exist(directory, file_names):
    """
    Assert that every file in file_names exists in directory and is not empty.

    input:
            directory: folder to look in
            file_names: iterable of file names
    output:
            None
    """
    for file_name in file_names:
        path = os.path.join(directory, file_name)
        assert os.path.isfile(path), f"missing file {path}"
        assert os.path.getsize(path) > 0, f"empty file {path}"


def _encoded_data():
    """
    Load the data and add the mean-response encoded columns.

    input:
            None
    output:
            df: pandas dataframe ready for feature engineering
    """
    df = cls.import_data(const.DATA_PATH)
    return cls.encoder_helper(df, const.CAT_COLUMNS, const.RESPONSE)


def test_import(import_data):
    """
    Test data import: the file loads, is not empty and has the churn column.

    input:
            import_data: function under test
    output:
            None
    """
    try:
        df = import_data(const.DATA_PATH)
        LOGGER.info("Testing import_data: SUCCESS - file loaded")
    except FileNotFoundError as err:
        LOGGER.error("Testing import_data: ERROR - the file wasn't found")
        raise err

    try:
        assert df.shape[0] > 0
        assert df.shape[1] > 0
        assert const.RESPONSE in df.columns
        assert set(df[const.RESPONSE].unique()) == {0, 1}
        LOGGER.info("Testing import_data: SUCCESS - shape %s with %s column",
                    df.shape, const.RESPONSE)
    except AssertionError as err:
        LOGGER.error(
            "Testing import_data: ERROR - the file has no rows/columns "
            "or the %s column is missing or not binary", const.RESPONSE)
        raise err


def test_eda(perform_eda):
    """
    Test perform_eda: every EDA image is written to images/eda.

    input:
            perform_eda: function under test
    output:
            None
    """
    try:
        df = cls.import_data(const.DATA_PATH)
        perform_eda(df)
        _check_files_exist(const.EDA_DIR, const.EDA_IMAGES.values())
        LOGGER.info("Testing perform_eda: SUCCESS - %d EDA images saved in %s",
                    len(const.EDA_IMAGES), const.EDA_DIR)
    except AssertionError as err:
        LOGGER.error("Testing perform_eda: ERROR - %s", err)
        raise err
    except Exception as err:
        LOGGER.error("Testing perform_eda: ERROR - EDA failed: %s", err)
        raise err


def test_encoder_helper(encoder_helper):
    """
    Test encoder_helper: one numeric churn-rate column per categorical column.

    input:
            encoder_helper: function under test
    output:
            None
    """
    try:
        df = cls.import_data(const.DATA_PATH)
        encoded = encoder_helper(df, const.CAT_COLUMNS, const.RESPONSE)
        assert encoded.shape[0] == df.shape[0]
        for column in const.CAT_COLUMNS:
            new_column = f"{column}_{const.RESPONSE}"
            assert new_column in encoded.columns, f"missing {new_column}"
            assert encoded[new_column].notna().all(), f"NaN in {new_column}"
            assert encoded[new_column].between(0, 1).all(), \
                f"{new_column} is not a rate between 0 and 1"
        LOGGER.info("Testing encoder_helper: SUCCESS - %d columns encoded",
                    len(const.CAT_COLUMNS))
    except AssertionError as err:
        LOGGER.error("Testing encoder_helper: ERROR - %s", err)
        raise err
    except Exception as err:
        LOGGER.error("Testing encoder_helper: ERROR - encoding failed: %s",
                     err)
        raise err


def test_perform_feature_engineering(perform_feature_engineering):
    """
    Test perform_feature_engineering: non-empty, consistent 70/30 split.

    input:
            perform_feature_engineering: function under test
    output:
            None
    """
    try:
        df = _encoded_data()
        x_train, x_test, y_train, y_test = perform_feature_engineering(
            df, const.RESPONSE)
        assert x_train.shape[0] > 0 and x_test.shape[0] > 0
        assert x_train.shape[0] == y_train.shape[0]
        assert x_test.shape[0] == y_test.shape[0]
        assert list(x_train.columns) == const.KEEP_COLUMNS
        assert x_train.shape[0] + x_test.shape[0] == df.shape[0]
        LOGGER.info(
            "Testing perform_feature_engineering: SUCCESS - train %s, test %s",
            x_train.shape, x_test.shape)
    except AssertionError as err:
        LOGGER.error(
            "Testing perform_feature_engineering: ERROR - the split is empty "
            "or inconsistent: %s", err)
        raise err
    except Exception as err:
        LOGGER.error("Testing perform_feature_engineering: ERROR - %s", err)
        raise err


def test_train_models(train_models):
    """
    Test train_models: both models and all result images are saved.

    input:
            train_models: function under test
    output:
            None
    """
    try:
        df = _encoded_data()
        x_train, x_test, y_train, y_test = cls.perform_feature_engineering(
            df, const.RESPONSE)
        train_models(x_train, x_test, y_train, y_test)
        _check_files_exist(const.MODELS_DIR, const.MODEL_FILES.values())
        _check_files_exist(const.RESULTS_DIR, const.RESULT_IMAGES.values())
        LOGGER.info(
            "Testing train_models: SUCCESS - models saved in %s, result "
            "images saved in %s", const.MODELS_DIR, const.RESULTS_DIR)
    except AssertionError as err:
        LOGGER.error("Testing train_models: ERROR - %s", err)
        raise err
    except Exception as err:
        LOGGER.error("Testing train_models: ERROR - training failed: %s", err)
        raise err


if __name__ == "__main__":
    test_import(cls.import_data)
    test_eda(cls.perform_eda)
    test_encoder_helper(cls.encoder_helper)
    test_perform_feature_engineering(cls.perform_feature_engineering)
    test_train_models(cls.train_models)
    LOGGER.info("All tests finished: SUCCESS")
    print(f"Tests completed. Check {const.LOG_FILE} for details.")
