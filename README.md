# Recommendations with IBM Watson Studio

Udacity Data Scientist Nanodegree (nd025), Project: Recommendation System.

Recommendation engines for the articles on the IBM Watson Studio community platform, built from 45,993 user-article interactions (5,149 users, 714 articles).

## What the notebook contains

| Part | Method | Result |
|---|---|---|
| I. Exploratory data analysis | interactions per user, duplicates, platform statistics | `sol_1_test` passes (median 3 interactions per user, max 364, most viewed article 1429.0 with 937 views) |
| II. Rank-based | most-interacted articles | `sol_2_test` passes for top 5/10/20 |
| III. User-user collaborative filtering | 0/1 user-item matrix, dot-product similarity, recommendations ranked by neighbour activity and article popularity | matrix tests, `get_article_names`/`get_user_articles` tests, `sol_5_test` and the new-user test pass |
| IV. Content-based | TF-IDF on article titles + KMeans (k from elbow/silhouette curves, k = 50), recommendations from the same cluster ranked by cosine similarity and popularity | `make_content_recs(article_id)`, `make_content_recs_for_user(user_id)` |
| V. Matrix factorisation | SVD of the user-item matrix, train/test evaluation (`sol_4_test` passes), number of latent features chosen from the metrics diagram (k = 75 by test F1), article-article recommendations by cosine similarity in the latent space | discussion of results and an A/B-test design |

**Data quality note:** 14 articles (817 rows) in `user-item-interactions.csv` store a pandas Series repr (`"502    forgetting the past… \nName: title, dtype: object"`) instead of their title. The notebook cleans these titles after loading. None of the tested articles is affected.

## Files

| File | Description |
|---|---|
| `Recommendations_with_IBM.ipynb` | The completed and executed notebook |
| `Recommendations_with_IBM.html` | HTML export of the executed notebook |
| `project_tests.py`, `top_5.p`, `top_10.p`, `top_20.p` | Udacity test functions and expected results (unchanged) |
| `data/user-item-interactions.csv` | user-article interactions (article id, title, hashed user email) |
| `data/articles_community.csv` | article metadata, used in Part I for the number of articles on the platform |

## Version note

This repository starts from the public version of the project, [`udacity/DSND_Term2`, `project_files/Recommendations_with_IBM`](https://github.com/udacity/DSND_Term2) (MIT). The first commit is that starter, unchanged. The classroom workspace has a newer version of the notebook, which is not public. It uses only `user-item-interactions.csv`, and its Part IV/V follow the current rubric (KMeans + TF-IDF content recommendations, SVD article-article similarity). Both are implemented here as well. The value of `total_articles` follows the public test (`articles_community.csv`, 1051 articles). If the workspace test expects a different definition, only that line in Part I has to change.

The public starter loads `user_item_matrix.p` in Part V, but the file is missing from the public repository. The notebook uses the identical matrix `user_item` from Part III instead.

## Running

```bash
python -m venv .venv && source .venv/bin/activate
pip install pandas==2.2.3 numpy scikit-learn==1.6.1 matplotlib notebook
jupyter notebook Recommendations_with_IBM.ipynb
```

The notebook runs in about 10 seconds.
