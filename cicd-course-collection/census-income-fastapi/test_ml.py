"""Unit tests for the data processing, the model functions and the API."""
import os

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelBinarizer, OneHotEncoder

from main import app
from ml.data import apply_label, process_data
from ml.model import (
    compute_model_metrics,
    inference,
    load_model,
    performance_on_categorical_slice,
    save_model,
    train_model,
)

PROJECT_PATH = os.path.dirname(os.path.abspath(__file__))
CAT_FEATURES = [
    "workclass",
    "education",
    "marital-status",
    "occupation",
    "relationship",
    "race",
    "sex",
    "native-country",
]

HIGH_EARNER = {
    "age": 52,
    "workclass": "Self-emp-inc",
    "fnlgt": 287927,
    "education": "HS-grad",
    "education-num": 9,
    "marital-status": "Married-civ-spouse",
    "occupation": "Exec-managerial",
    "relationship": "Wife",
    "race": "White",
    "sex": "Female",
    "capital-gain": 15024,
    "capital-loss": 0,
    "hours-per-week": 40,
    "native-country": "United-States",
}

LOW_EARNER = {
    "age": 19,
    "workclass": "Private",
    "fnlgt": 168294,
    "education": "HS-grad",
    "education-num": 9,
    "marital-status": "Never-married",
    "occupation": "Craft-repair",
    "relationship": "Own-child",
    "race": "White",
    "sex": "Male",
    "capital-gain": 0,
    "capital-loss": 0,
    "hours-per-week": 40,
    "native-country": "United-States",
}


@pytest.fixture(scope="module")
def data():
    """The census data set."""
    return pd.read_csv(os.path.join(PROJECT_PATH, "data", "census.csv"))


@pytest.fixture(scope="module")
def small_split(data):
    """A small stratified train/test split so model tests stay fast."""
    sample = data.sample(n=4000, random_state=0)
    return train_test_split(
        sample, test_size=0.25, random_state=0, stratify=sample["salary"]
    )


@pytest.fixture(scope="module")
def processed(small_split):
    """Processed train/test arrays plus the fitted encoder and label binarizer."""
    train, test = small_split
    X_train, y_train, encoder, lb = process_data(
        train, categorical_features=CAT_FEATURES, label="salary", training=True
    )
    X_test, y_test, _, _ = process_data(
        test,
        categorical_features=CAT_FEATURES,
        label="salary",
        training=False,
        encoder=encoder,
        lb=lb,
    )
    return X_train, y_train, X_test, y_test, encoder, lb


@pytest.fixture(scope="module")
def client():
    """FastAPI test client with the committed model artifacts."""
    return TestClient(app)


def test_process_data_returns_expected_types_and_shapes(small_split, processed):
    """process_data one-hot encodes the features and binarizes the label."""
    train, _ = small_split
    X_train, y_train, X_test, y_test, encoder, lb = processed

    assert isinstance(X_train, np.ndarray)
    assert isinstance(encoder, OneHotEncoder)
    assert isinstance(lb, LabelBinarizer)
    assert X_train.shape[0] == len(train) == y_train.shape[0]
    n_continuous = train.shape[1] - 1 - len(CAT_FEATURES)
    n_one_hot = sum(len(c) for c in encoder.categories_)
    assert X_train.shape[1] == n_continuous + n_one_hot
    # The test data uses the fitted encoder, so it has exactly the same columns.
    assert X_test.shape[1] == X_train.shape[1]
    assert set(np.unique(y_train)) <= {0, 1}
    assert list(lb.classes_) == ["<=50K", ">50K"]


def test_train_test_split_has_expected_size_and_balance(data):
    """The 80/20 stratified split keeps all rows and the class balance."""
    train, test = train_test_split(
        data, test_size=0.20, random_state=42, stratify=data["salary"]
    )
    assert len(train) + len(test) == len(data)
    assert len(test) == pytest.approx(0.20 * len(data), abs=1)
    train_share = (train["salary"] == ">50K").mean()
    test_share = (test["salary"] == ">50K").mean()
    assert train_share == pytest.approx(test_share, abs=0.005)


def test_train_model_uses_expected_algorithm(processed):
    """train_model returns a fitted HistGradientBoostingClassifier."""
    X_train, y_train, *_ = processed
    model = train_model(X_train, y_train)
    assert isinstance(model, HistGradientBoostingClassifier)
    assert model.n_features_in_ == X_train.shape[1]


def test_inference_returns_binary_predictions_better_than_baseline(processed):
    """inference returns one 0/1 prediction per row and beats the majority class."""
    X_train, y_train, X_test, y_test, *_ = processed
    model = train_model(X_train, y_train)
    preds = inference(model, X_test)

    assert isinstance(preds, np.ndarray)
    assert preds.shape == (X_test.shape[0],)
    assert set(np.unique(preds)) <= {0, 1}
    majority_accuracy = max(y_test.mean(), 1 - y_test.mean())
    assert (preds == y_test).mean() > majority_accuracy


def test_compute_model_metrics_returns_expected_values():
    """Precision, recall and F1 match a hand-calculated example."""
    y = np.array([1, 1, 0, 0, 1])
    preds = np.array([1, 0, 0, 1, 1])
    # TP = 2, FP = 1, FN = 1
    precision, recall, fbeta = compute_model_metrics(y, preds)
    assert precision == pytest.approx(2 / 3)
    assert recall == pytest.approx(2 / 3)
    assert fbeta == pytest.approx(2 / 3)


def test_compute_model_metrics_handles_no_positive_predictions():
    """zero_division=1 avoids errors when the model predicts no positives."""
    precision, recall, fbeta = compute_model_metrics(np.array([0, 0]), np.array([0, 0]))
    assert (precision, recall, fbeta) == (1.0, 1.0, 1.0)


def test_save_and_load_model_round_trip(tmp_path, processed):
    """A saved model loads back and gives identical predictions."""
    X_train, y_train, X_test, *_ = processed
    model = train_model(X_train, y_train)
    path = tmp_path / "model.pkl"
    save_model(model, str(path))
    loaded = load_model(str(path))
    np.testing.assert_array_equal(inference(model, X_test), inference(loaded, X_test))


def test_performance_on_categorical_slice_matches_manual_slice(small_split, processed):
    """Slice metrics equal the metrics computed on the manually filtered rows."""
    _, test = small_split
    X_train, y_train, _, _, encoder, lb = processed
    model = train_model(X_train, y_train)

    p, r, fb = performance_on_categorical_slice(
        test, "sex", "Female", CAT_FEATURES, "salary", encoder, lb, model
    )

    female = test[test["sex"] == "Female"]
    X_f, y_f, _, _ = process_data(
        female, CAT_FEATURES, label="salary", training=False, encoder=encoder, lb=lb
    )
    assert (p, r, fb) == compute_model_metrics(y_f, inference(model, X_f))


def test_apply_label_maps_binary_prediction_to_text():
    """apply_label turns 1/0 into the two salary classes."""
    assert apply_label([1]) == ">50K"
    assert apply_label([0]) == "<=50K"


def test_get_root_returns_welcome_message(client):
    """GET / answers 200 with the welcome message."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello from the API!"}


def test_post_predicts_high_income(client):
    """POST /data/ returns >50K for a clear high-income profile."""
    response = client.post("/data/", json=HIGH_EARNER)
    assert response.status_code == 200
    assert response.json() == {"result": ">50K"}


def test_post_predicts_low_income(client):
    """POST /data/ returns <=50K for a clear low-income profile."""
    response = client.post("/data/", json=LOW_EARNER)
    assert response.status_code == 200
    assert response.json() == {"result": "<=50K"}


def test_post_rejects_incomplete_payload(client):
    """POST /data/ validates the body and answers 422 when a field is missing."""
    payload = {k: v for k, v in LOW_EARNER.items() if k != "age"}
    response = client.post("/data/", json=payload)
    assert response.status_code == 422
