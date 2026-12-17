# StyleSense: Predicting Product Recommendations from Customer Reviews

Udacity Data Scientist Nanodegree (nd025), Project: Data Science Pipeline.

StyleSense, an online women's clothing retailer, has many reviews that lack the "would you recommend this product?" answer. This project trains a scikit-learn pipeline that predicts the recommendation from the review text, the customer's age, the product category and the review's feedback count, using the 18,442 reviews that have complete information.

## Approach

All steps run inside one `Pipeline` (`starter/starter.ipynb`):

| Data | Processing |
|---|---|
| Numeric (`Age`, `Positive Feedback Count`) | median imputation, `log1p` for the skewed feedback count, standard scaling |
| Categorical (`Clothing ID`, `Division/Department/Class Name`) | most-frequent imputation, one-hot encoding (rare clothing IDs grouped, unknown categories ignored) |
| Text (`Title` + `Review Text`) | spaCy normalisation (tokenisation, lower-casing, lemmatisation, stop-word and punctuation removal, negations kept), then TF-IDF on unigrams and bigrams |
| Engineered text features | characters, words, `!`, `?`, negations, share of capitals, share of adjectives and adverbs (spaCy POS tags), scaled |
| Model | logistic regression |

Fine-tuning ran `GridSearchCV` with 5-fold stratified cross-validation on the training data. It searched 32 combinations of n-gram range, `min_df`, `C` and class weights and was scored by macro F1, because only 18 % of reviews are "not recommended". The test set (10 %, split by the starter code) is used once, for the final evaluation.

## Results (held-out test set, 1,845 reviews)

| Metric | Untuned pipeline | Fine-tuned pipeline |
|---|---|---|
| Accuracy | 89.4 % | **89.8 %** |
| Macro F1 | 0.791 | **0.832** |
| ROC AUC | 0.935 | **0.945** |
| Recall "not recommended" | 0.54 | **0.77** |
| Precision "not recommended" | 0.80 | 0.69 |

Best parameters: unigrams + bigrams, `min_df=2`, `C=10`, `class_weight="balanced"` (cross-validated macro F1 0.841). The strongest signals are words like *disappointed*, *return*, *not flattering* and *cheap* for "not recommended", and *love*, *perfect*, *soft* and *comfortable* for "recommended".

## Files

| File | Description |
|---|---|
| `starter/starter.ipynb` | The project notebook: data exploration, pipeline, cross-validation, grid search, test evaluation, feature importance, predictions for new reviews (executed, with outputs) |
| `starter/data/reviews.csv` | The provided, anonymised review data |
| `requirements.txt` | Python packages (versions used for the executed notebook) |

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cd starter && jupyter notebook starter.ipynb
```

On Apple-silicon Macs, `pip install 'spacy[apple]'` adds faster ops (optional). Running the whole notebook takes about 2–3 minutes on a laptop. spaCy processes each review once, and the transformer caches the result, so the 160 grid-search fits reuse it.

## Acknowledgements

The dataset and starter notebook come from Udacity ([dsnd-pipelines-project](https://github.com/udacity/dsnd-pipelines-project)). The reviews are an anonymised version of the public *Women's E-Commerce Clothing Reviews* dataset.
