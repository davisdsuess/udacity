"""
Pytest fixtures for churn_script_logging_and_tests.py.

Purpose: hand each test the churn_library function it tests, so the same
test functions run under pytest and as a plain script.
Author: davisdsuess
Date created: 2026-12-17
"""

import pytest

import churn_library as cls


@pytest.fixture(name="import_data")
def fixture_import_data():
    """
    Provide churn_library.import_data.

    input:
            None
    output:
            the import_data function
    """
    return cls.import_data


@pytest.fixture(name="perform_eda")
def fixture_perform_eda():
    """
    Provide churn_library.perform_eda.

    input:
            None
    output:
            the perform_eda function
    """
    return cls.perform_eda


@pytest.fixture(name="encoder_helper")
def fixture_encoder_helper():
    """
    Provide churn_library.encoder_helper.

    input:
            None
    output:
            the encoder_helper function
    """
    return cls.encoder_helper


@pytest.fixture(name="perform_feature_engineering")
def fixture_perform_feature_engineering():
    """
    Provide churn_library.perform_feature_engineering.

    input:
            None
    output:
            the perform_feature_engineering function
    """
    return cls.perform_feature_engineering


@pytest.fixture(name="train_models")
def fixture_train_models():
    """
    Provide churn_library.train_models.

    input:
            None
    output:
            the train_models function
    """
    return cls.train_models
