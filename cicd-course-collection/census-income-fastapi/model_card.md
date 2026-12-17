# Model Card

For additional information see the Model Card paper: https://arxiv.org/pdf/1810.03993.pdf

## Model Details

The model is a binary classifier that predicts whether a person's yearly income is above 50,000 USD (`>50K`) or not (`<=50K`) from demographic and employment attributes. It is a scikit-learn 1.5.1 `HistGradientBoostingClassifier`: up to 300 boosting iterations, learning rate 0.1, early stopping on an internal 10 % validation split and `random_state=42`. Categorical features are one-hot encoded with a `OneHotEncoder` (`handle_unknown="ignore"`), and the label is binarized with a `LabelBinarizer`. The model, the encoder and the label binarizer are stored as pickle files in `model/`. The model was trained on 17 December 2026 as part of the Udacity project "Deploying a Machine Learning Model with FastAPI".

## Intended Use

The model is meant for learning and demonstration purposes. It shows how to train, test, document and serve an ML model through a REST API (FastAPI). It can be used to explore which census attributes relate to higher income. It must not be used to make decisions about real people, for example in hiring, lending, insurance or housing, because it is trained on old data and reproduces historical biases (see the ethical considerations).

## Training Data

The data is the UCI "Adult" / Census Income data set, extracted from the 1994 US Census database (https://archive.ics.uci.edu/dataset/20/census+income). The file `data/census.csv` contains 32,561 rows with 14 features (6 continuous, 8 categorical) and the label `salary`. Only 24.1 % of the rows belong to the positive class `>50K`. Unknown values appear as `?` in `workclass` (1,836 rows), `occupation` (1,843 rows) and `native-country` (583 rows), and they are kept as a separate category. The data was split 80/20 into training and test sets with `train_test_split(test_size=0.20, random_state=42)`, stratified on the label. The training set has 26,048 rows.

## Evaluation Data

The evaluation data is the held-out 20 % test split with 6,513 rows and the same class balance as the training data. It is processed with the encoder and label binarizer fitted on the training data only. In addition, the model is evaluated on every value of every categorical feature in the test split (101 slices), and the results are in `slice_output.txt`.

## Metrics

The model is evaluated with precision, recall and F1 score for the positive class `>50K`. On the test set it reaches a **precision of 0.7861**, a **recall of 0.6703** and an **F1 score of 0.7236**. In other words, about 79 % of the people predicted to earn more than 50K actually do, and the model finds about 67 % of all high earners.

Selected slices from `slice_output.txt`:

| Slice | Count | Precision | Recall | F1 |
|---|---|---|---|---|
| sex: Female | 2,158 | 0.8041 | 0.6367 | 0.7107 |
| sex: Male | 4,355 | 0.7830 | 0.6765 | 0.7259 |
| race: White | 5,533 | 0.7888 | 0.6780 | 0.7292 |
| race: Black | 662 | 0.7826 | 0.5806 | 0.6667 |
| race: Amer-Indian-Eskimo | 73 | 0.8000 | 0.4444 | 0.5714 |
| education: HS-grad | 2,120 | 0.7939 | 0.3864 | 0.5198 |
| education: Bachelors | 1,096 | 0.7683 | 0.8421 | 0.8035 |
| education: Masters | 318 | 0.8622 | 0.9286 | 0.8942 |

## Ethical Considerations

The data contains sensitive attributes such as race, sex, marital status and native country, and the model uses them as input features. Performance is not equal across groups: recall is lower for women (0.64) than for men (0.68), and much lower for Black (0.58) and American Indian/Eskimo (0.44) people than for White people (0.68). High earners in these groups are therefore missed more often. Predictions also depend strongly on education level (recall of 0.39 for HS-grad against 0.93 for Masters). Using the model to allocate opportunities would reinforce these patterns, so any real use would require a fairness review, for example of equal opportunity across groups, and probably the removal or mitigation of sensitive features.

## Caveats and Recommendations

The data is from 1994, and the 50K threshold is not adjusted for inflation, so the model does not describe today's income distribution. Some slices are very small (for example `workclass: Never-worked` with 1 row or `race: Other` with 45 rows), and their metrics are unreliable. A value of 1.0 can simply come from `zero_division=1` when a slice has no positive cases. Unknown categories at inference time are encoded as all zeros by the encoder. Recommendations: report confidence intervals or use cross-validation for small slices, tune the decision threshold if recall matters more than precision, evaluate fairness metrics explicitly, and retrain on recent census data before any practical use.
