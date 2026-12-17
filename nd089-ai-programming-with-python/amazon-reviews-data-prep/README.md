# Transformational AI: Analyzing Ecommerce Large Datasets for Machine Learning

Udacity AI Programming with Python Nanodegree (nd089), Project: A Data-Driven Approach to AI and Python (PCEP project).

The notebook streams the first 100 items of two Amazon Reviews 2023 datasets (Electronics reviews and product metadata, from Hugging Face), compares and cleans them, exports the top-rated products and visualises price vs. rating. The first commit of this repo is the unchanged starter from `udacity/CD13568-Project`.

## Deliverables

| File | Content |
|---|---|
| `Udacity - PCEP Project.ipynb` | The completed notebook with all cell outputs |
| `user_inputs.txt` | Answers to the seven reflection questions (written by the last cell) |
| `top_products.csv` | Cleaned products: title, average rating ≥ 4.5, valid price |
| `top_products.parquet` | The same data as Parquet |

## Results

- 100 reviews (10 columns) and 100 product metadata rows (16 columns) were loaded with `streaming=True` and a loop that stops at 100 samples.
- 56 of the 100 products have no valid price. After filtering for a title, an average rating ≥ 4.5 and a valid price, **21 products (21.00 %)** remain.
- 12 of these 21 products (57.14 %) have a rating of 4.7 or higher. They are shown sorted by rating in the final dashboard.
- Prices of the highly rated products are right-skewed (median \$24.63, 14 of 21 at \$30 or less, maximum \$909.99). There is no visible relationship between price and rating in this small sample.

## Environment

Python 3.12 with `datasets==3.0.1` (must stay below 4 for the dataset loading script), `pandas==2.2.3`, `matplotlib==3.9.2`, `seaborn==0.13.2`, `pyarrow==17.0.0` and Jupyter Notebook 7. The reflection questions use `input()`. The notebook was executed top to bottom in one kernel, and the answers were entered at the prompts.
