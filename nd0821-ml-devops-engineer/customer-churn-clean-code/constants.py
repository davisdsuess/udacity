"""
Project-wide constants for the customer churn pipeline.

Purpose: keep paths, column lists and model settings in one place so that
churn_library.py and churn_script_logging_and_tests.py do not hard-code them.
Author: davisdsuess
Date created: 2026-12-17
"""

DATA_PATH = "./data/bank_data.csv"

EDA_DIR = "./images/eda"
RESULTS_DIR = "./images/results"
MODELS_DIR = "./models"
LOGS_DIR = "./logs"
LOG_FILE = LOGS_DIR + "/churn_library.log"

RESPONSE = "Churn"
ATTRITION_COLUMN = "Attrition_Flag"
EXISTING_CUSTOMER = "Existing Customer"

CAT_COLUMNS = [
    "Gender",
    "Education_Level",
    "Marital_Status",
    "Income_Category",
    "Card_Category",
]

QUANT_COLUMNS = [
    "Customer_Age",
    "Dependent_count",
    "Months_on_book",
    "Total_Relationship_Count",
    "Months_Inactive_12_mon",
    "Contacts_Count_12_mon",
    "Credit_Limit",
    "Total_Revolving_Bal",
    "Avg_Open_To_Buy",
    "Total_Amt_Chng_Q4_Q1",
    "Total_Trans_Amt",
    "Total_Trans_Ct",
    "Total_Ct_Chng_Q4_Q1",
    "Avg_Utilization_Ratio",
]

# Model features: all quantitative columns plus one mean-response column
# per categorical column, named "<column>_<response>".
KEEP_COLUMNS = QUANT_COLUMNS + [f"{col}_{RESPONSE}" for col in CAT_COLUMNS]

TEST_SIZE = 0.3
RANDOM_STATE = 42

RF_PARAM_DIST = {
    "n_estimators": [200, 300],
    "max_features": ["sqrt"],
    "max_depth": [5, 8, 10],
    "min_samples_split": [5, 10],
    "min_samples_leaf": [2, 4],
    "criterion": ["gini"],
}
RF_SEARCH_ITERATIONS = 12
RF_SEARCH_CV = 3
LR_MAX_ITER = 3000

# Output file names
EDA_IMAGES = {
    "churn": "churn_distribution.png",
    "customer_age": "customer_age_distribution.png",
    "marital_status": "marital_status_distribution.png",
    "total_trans_ct": "total_transaction_distribution.png",
    "churn_by_trans_ct": "churn_by_total_trans_ct.png",
    "heatmap": "heatmap.png",
}
RESULT_IMAGES = {
    "rf_report": "rf_results.png",
    "lr_report": "logistic_results.png",
    "roc": "roc_curve_result.png",
    "feature_importance": "feature_importances.png",
    "shap": "shap_summary.png",
}
MODEL_FILES = {
    "rfc": "rfc_model.pkl",
    "lr": "logistic_model.pkl",
}
