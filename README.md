# Recommendations with IBM Watson Studio

Udacity Data Scientist Nanodegree (nd025), Project: Recommendation System.

Recommendation engines for the articles on the IBM Watson Studio community platform, built from 45,993 user-article interactions (5,149 users, 714 articles).

## What the notebook contains

| Part | Method | Result |
|---|---|---|
| I. Exploratory data analysis | missing emails filled with `unknown_user`, interactions per user and per article | `sol_1_test` passes (median 3 interactions per user, max 364, most viewed article 1429 with 937 views, 714 articles, 5,149 users) |
| II. Rank-based | most-interacted articles | `sol_2_test` passes for top 5/10/20 |
| III. User-user collaborative filtering | 0/1 user-item matrix, cosine similarity between users, recommendations ranked by neighbour activity and article popularity | matrix tests, `get_article_names`/`get_user_articles`/`get_ranked_article_unique_counts` tests, `sol_5_test` and the new-user test pass |
| IV. Content-based | TF-IDF on article titles, LSA (50 components), KMeans with 50 clusters, recommendations from the same cluster ranked by unique readers | `make_content_recs(25, 10)` test passes (8 of 10 reference articles) |
| V. Matrix factorisation | TruncatedSVD of the user-item matrix, metrics by number of latent features, article-article similarity with 200 latent features | `get_svd_similar_article_ids` test passes; discussion of k, an A/B-test design and when to use which method |

In `get_top_sorted_users`, ties in similarity are broken by the number of distinct articles a neighbour has read (the row sum of the user-item matrix), as the docstring asks. The `sol_5_test` values depend on this.

**Data quality note:** 14 articles (817 rows) in `user-item-interactions.csv` store a pandas Series repr (`"502    forgetting the past… \nName: title, dtype: object"`) instead of their title. The notebook cleans these titles after loading. None of the tested articles is affected.

## Files

| File | Description |
|---|---|
| `Recommendations_with_IBM.ipynb` | The completed and executed notebook |
| `Recommendations_with_IBM.html` | HTML export of the executed notebook |
| `project_tests.py`, `top_5.p`, `top_10.p`, `top_20.p` | Udacity test functions and expected results (unchanged) |
| `data/user-item-interactions.csv` | user-article interactions (article id, title, hashed user email) |

## Version note

The first commit is the public version of the project, [`udacity/DSND_Term2`, `project_files/Recommendations_with_IBM`](https://github.com/udacity/DSND_Term2) (MIT, see `LICENSE`). The classroom workspace uses a newer version (`dsnd-recommendation-systems-project`) with different tests: integer article ids, 714 articles on the platform instead of 1,051, the null user counted as a user, and new tasks in Parts IV and V. The commit *Switch to the current classroom version of the starter* copies that notebook and `project_tests.py` unchanged (Udacity license, see `LICENSE-udacity.txt`), and the solution is built on it. The data file and the `top_*.p` files are identical in both versions.

Changes to given code: the TF-IDF/LSA cell gets `random_state=42` so that the clusters are reproducible, and the export cell at the end calls `nbconvert --to html`, because current nbconvert versions require an output format.

## Running

```bash
python -m venv .venv && source .venv/bin/activate
pip install pandas==2.2.3 numpy scikit-learn==1.6.1 matplotlib notebook
jupyter notebook Recommendations_with_IBM.ipynb
```

The notebook runs in about 20 seconds.
