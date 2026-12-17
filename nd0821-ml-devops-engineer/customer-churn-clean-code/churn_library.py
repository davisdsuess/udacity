"""
Library of functions to find credit card customers who are likely to churn.

Purpose: refactored, production-style version of churn_notebook.ipynb. It
imports the bank data, runs exploratory data analysis, encodes categorical
features, trains a random forest and a logistic regression model, and saves
the EDA plots, model-result plots and the trained models.
Run the full pipeline with ``python churn_library.py``.
Author: davisdsuess
Date created: 2026-12-17
"""

import os

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import RocCurveDisplay, classification_report
from sklearn.model_selection import RandomizedSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import constants as const

os.environ["QT_QPA_PLATFORM"] = "offscreen"
plt.switch_backend("Agg")
sns.set()


def create_output_directories():
    """
    Create the output directories used by the project.

    input:
            None
    output:
            None
    """
    for directory in (const.EDA_DIR, const.RESULTS_DIR, const.MODELS_DIR):
        os.makedirs(directory, exist_ok=True)


def import_data(pth):
    """
    Return a dataframe for the csv found at pth and add the binary churn column.

    input:
            pth: a path to the csv
    output:
            df: pandas dataframe with an added ``Churn`` column
                (1 = attrited customer, 0 = existing customer)
    """
    df = pd.read_csv(pth, index_col=0)
    df[const.RESPONSE] = (
        df[const.ATTRITION_COLUMN] != const.EXISTING_CUSTOMER).astype(int)
    return df


def _save_figure(fig, output_dir, file_name):
    """
    Save a matplotlib figure to output_dir/file_name and close it.

    input:
            fig: matplotlib figure
            output_dir: target directory
            file_name: image file name
    output:
            path: full path of the saved image
    """
    path = os.path.join(output_dir, file_name)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def perform_eda(df):
    """
    Perform EDA on df and save the figures to images/eda.

    Saved plots: churn histogram, customer age histogram (univariate
    quantitative), marital status bar chart (univariate categorical), total
    transaction count density, churn vs. total transaction count box plot
    (bivariate) and the correlation heatmap (bivariate).

    input:
            df: pandas dataframe returned by import_data
    output:
            None
    """
    create_output_directories()
    names = const.EDA_IMAGES

    fig = plt.figure(figsize=(20, 10))
    df[const.RESPONSE].hist()
    plt.title("Churn distribution (0 = existing, 1 = attrited)")
    _save_figure(fig, const.EDA_DIR, names["churn"])

    fig = plt.figure(figsize=(20, 10))
    df["Customer_Age"].hist()
    plt.title("Customer age distribution")
    _save_figure(fig, const.EDA_DIR, names["customer_age"])

    fig = plt.figure(figsize=(20, 10))
    df["Marital_Status"].value_counts(normalize=True).plot(kind="bar")
    plt.title("Marital status (share of customers)")
    _save_figure(fig, const.EDA_DIR, names["marital_status"])

    fig = plt.figure(figsize=(20, 10))
    sns.histplot(df["Total_Trans_Ct"], stat="density", kde=True)
    plt.title("Total transaction count distribution")
    _save_figure(fig, const.EDA_DIR, names["total_trans_ct"])

    fig = plt.figure(figsize=(20, 10))
    sns.boxplot(x=const.RESPONSE, y="Total_Trans_Ct", data=df)
    plt.title("Total transaction count by churn")
    _save_figure(fig, const.EDA_DIR, names["churn_by_trans_ct"])

    fig = plt.figure(figsize=(20, 10))
    corr = df.select_dtypes(include="number").corr()
    sns.heatmap(corr, annot=False, cmap="Dark2_r", linewidths=2)
    plt.title("Correlation heatmap")
    _save_figure(fig, const.EDA_DIR, names["heatmap"])


def encoder_helper(df, category_lst, response):
    """
    Turn each categorical column into a new column with the churn rate
    (mean response) of its category.

    input:
            df: pandas dataframe
            category_lst: list of columns that contain categorical features
            response: name of the response column; the new columns are
                      named "<column>_<response>"
    output:
            df: pandas dataframe with the new encoded columns
    """
    df = df.copy()
    for column in category_lst:
        category_means = df.groupby(column)[response].mean()
        df[f"{column}_{response}"] = df[column].map(category_means)
    return df


def perform_feature_engineering(df, response):
    """
    Select the model features and split the data into train and test sets.

    input:
              df: pandas dataframe that already contains the encoded columns
              response: name of the response column
    output:
              x_train: X training data
              x_test: X testing data
              y_train: y training data
              y_test: y testing data
    """
    x_data = df[const.KEEP_COLUMNS]
    y_data = df[response]
    return train_test_split(
        x_data,
        y_data,
        test_size=const.TEST_SIZE,
        random_state=const.RANDOM_STATE,
    )


def _report_image(title_train, report_train, title_test, report_test,
                  file_name):
    """
    Write two classification reports as text into one image.

    input:
            title_train: heading for the training report
            report_train: training classification report (string)
            title_test: heading for the test report
            report_test: test classification report (string)
            file_name: image file name inside images/results
    output:
            None
    """
    fig = plt.figure(figsize=(6, 6))
    font = {"fontsize": 10}
    plt.text(0.01, 1.25, title_train, font, fontproperties="monospace")
    plt.text(0.01, 0.7, report_train, font, fontproperties="monospace")
    plt.text(0.01, 0.6, title_test, font, fontproperties="monospace")
    plt.text(0.01, 0.05, report_test, font, fontproperties="monospace")
    plt.axis("off")
    _save_figure(fig, const.RESULTS_DIR, file_name)


def classification_report_image(  # pylint: disable=R0913,R0917
        y_train,
        y_test,
        y_train_preds_lr,
        y_train_preds_rf,
        y_test_preds_lr,
        y_test_preds_rf):
    """
    Produce the classification reports for training and testing results and
    store them as images in images/results.

    input:
            y_train: training response values
            y_test:  test response values
            y_train_preds_lr: training predictions from logistic regression
            y_train_preds_rf: training predictions from random forest
            y_test_preds_lr: test predictions from logistic regression
            y_test_preds_rf: test predictions from random forest
    output:
            None
    """
    create_output_directories()
    _report_image(
        "Random Forest Train",
        classification_report(y_train, y_train_preds_rf),
        "Random Forest Test",
        classification_report(y_test, y_test_preds_rf),
        const.RESULT_IMAGES["rf_report"],
    )
    _report_image(
        "Logistic Regression Train",
        classification_report(y_train, y_train_preds_lr),
        "Logistic Regression Test",
        classification_report(y_test, y_test_preds_lr),
        const.RESULT_IMAGES["lr_report"],
    )


def feature_importance_plot(model, x_data, output_pth):
    """
    Create and store the feature importances of a tree model.

    input:
            model: fitted model object with a ``feature_importances_``
                   attribute
            x_data: pandas dataframe of X values (used for column names)
            output_pth: path (including file name) to store the figure
    output:
            None
    """
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    names = [x_data.columns[i] for i in indices]

    fig = plt.figure(figsize=(20, 5))
    plt.title("Feature Importance")
    plt.ylabel("Importance")
    plt.bar(range(x_data.shape[1]), importances[indices])
    plt.xticks(range(x_data.shape[1]), names, rotation=45, ha="right")
    fig.savefig(output_pth, bbox_inches="tight")
    plt.close(fig)


def shap_summary_plot(model, x_data, output_pth):
    """
    Create and store a SHAP bar summary plot for a tree model.

    input:
            model: fitted tree-based model
            x_data: pandas dataframe of X values to explain
            output_pth: path (including file name) to store the figure
    output:
            None
    """
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(x_data)
    shap_list = [shap_values[:, :, 0], shap_values[:, :, 1]]

    shap.summary_plot(shap_list, x_data, plot_type="bar", show=False)
    axis = plt.gca()
    axis.set_xlabel("Mean |SHAP value| (feature importance)")
    handles, _ = axis.get_legend_handles_labels()
    axis.legend(handles, ["Non-Churn (0)", "Churn (1)"], loc="lower right")
    fig = plt.gcf()
    fig.savefig(output_pth, bbox_inches="tight")
    plt.close(fig)


def roc_curve_plot(rfc_model, lr_model, x_test, y_test, output_pth):
    """
    Plot the ROC curves of both models on the test set into one figure.

    input:
            rfc_model: fitted random forest classifier
            lr_model: fitted logistic regression pipeline
            x_test: X testing data
            y_test: y testing data
            output_pth: path (including file name) to store the figure
    output:
            None
    """
    fig = plt.figure(figsize=(15, 8))
    axis = plt.gca()
    RocCurveDisplay.from_estimator(
        rfc_model, x_test, y_test, ax=axis, name="Random Forest")
    RocCurveDisplay.from_estimator(
        lr_model, x_test, y_test, ax=axis, name="Logistic Regression")
    plt.title("ROC curves (test set)")
    fig.savefig(output_pth, bbox_inches="tight")
    plt.close(fig)


def train_models(x_train, x_test, y_train, y_test):
    """
    Train the models, store the model-result images and save the models.

    A random forest is tuned with RandomizedSearchCV and a scaled logistic
    regression is trained as a baseline. Results go to images/results and
    the models to models/rfc_model.pkl and models/logistic_model.pkl.

    input:
              x_train: X training data
              x_test: X testing data
              y_train: y training data
              y_test: y testing data
    output:
              None
    """
    create_output_directories()

    cv_rfc = RandomizedSearchCV(
        estimator=RandomForestClassifier(random_state=const.RANDOM_STATE),
        param_distributions=const.RF_PARAM_DIST,
        n_iter=const.RF_SEARCH_ITERATIONS,
        cv=const.RF_SEARCH_CV,
        random_state=const.RANDOM_STATE,
        n_jobs=-1,
        error_score="raise",
    )
    lrc = Pipeline([
        ("scaler", StandardScaler()),
        ("model", LogisticRegression(max_iter=const.LR_MAX_ITER)),
    ])

    cv_rfc.fit(x_train, y_train)
    lrc.fit(x_train, y_train)
    rfc_model = cv_rfc.best_estimator_

    classification_report_image(
        y_train,
        y_test,
        lrc.predict(x_train),
        rfc_model.predict(x_train),
        lrc.predict(x_test),
        rfc_model.predict(x_test),
    )

    images = const.RESULT_IMAGES
    roc_curve_plot(rfc_model, lrc, x_test, y_test,
                   os.path.join(const.RESULTS_DIR, images["roc"]))
    feature_importance_plot(
        rfc_model, x_test,
        os.path.join(const.RESULTS_DIR, images["feature_importance"]))
    shap_summary_plot(rfc_model, x_test,
                      os.path.join(const.RESULTS_DIR, images["shap"]))

    joblib.dump(rfc_model,
                os.path.join(const.MODELS_DIR, const.MODEL_FILES["rfc"]))
    joblib.dump(lrc, os.path.join(const.MODELS_DIR, const.MODEL_FILES["lr"]))


def main():
    """
    Run the complete churn pipeline from the raw csv to the saved models.

    input:
            None
    output:
            None
    """
    create_output_directories()
    df = import_data(const.DATA_PATH)
    perform_eda(df)
    df = encoder_helper(df, const.CAT_COLUMNS, const.RESPONSE)
    x_train, x_test, y_train, y_test = perform_feature_engineering(
        df, const.RESPONSE)
    train_models(x_train, x_test, y_train, y_test)


if __name__ == "__main__":
    main()
