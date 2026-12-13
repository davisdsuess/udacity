# What drives developer pay in 2025?

Udacity Data Scientist Nanodegree (nd025), Project 1: Data Science Blog Post.

**Blog post:** https://davisdsuess.github.io/developer-pay-insights-2025/ (source: [`docs/index.md`](docs/index.md))

## Motivation

Developers often wonder whether they are paid fairly, and whether experience, remote work, a bigger employer or AI tools make a difference. This project answers five questions with the Stack Overflow Developer Survey 2025, following the CRISP-DM process:

1. How does pay grow with professional experience, and when does it level off?
2. Do remote developers earn more than in-person developers, once country and experience are taken into account?
3. Do developers who use AI tools daily earn more, or are they more satisfied with their job?
4. How accurately can a model predict whether a developer earns more than the median, and which features drive it?
5. Scenario: what does the model predict for a mid-level developer who changes country, role or company size?

## Results

- **Experience pays, mostly early.** Median pay rises from about \$32k (0–2 years) to \$75k (6–10 years), about 2.4×, and then only about 46 % over the next twenty years.
- **Remote developers earn more** than in-person developers with the same experience in the same country: pay index 1.10 vs. 0.83 at 6–10 years, where 1.0 is the country median. Beginners do best in hybrid jobs.
- **AI tools:** half of all developers use them daily. Job satisfaction is the same in every group (7.0–7.3 / 10). Experienced daily users earn more than experienced non-users, while for beginners the pattern is reversed.
- **Model:** gradient boosting predicts above-median pay (\$80k) with 82.8 % accuracy, 84.0 % precision, 81.0 % recall and ROC AUC 0.913 on a held-out test set (logistic regression: 82.4 %, AUC 0.908; baseline: 50 %). Permutation importance ranks country far ahead of experience, company size and remote work.
- **Scenario:** a full-stack developer in Germany with 6 years of experience has a 48 % predicted chance of above-median pay: 81 % at a 10,000+ employee company, 73 % as an engineering manager, 95 % with the same job in the USA and 10 % in India.

All findings are correlations from a self-selected survey.

## Files

| File | Description |
|---|---|
| `developer_pay_2025.ipynb` | The analysis: data understanding, cleaning, questions 1–3, model, evaluation and scenario (questions 4–5), executed with outputs |
| `get_data.py` | Downloads the survey results and schema into `data/` and verifies the checksum (the data is not committed) |
| `make_hero.py` | Draws the title image of the blog post |
| `docs/index.md` | The blog post (published with GitHub Pages) |
| `docs/images/` | Charts used in the blog post, written by the notebook |
| `requirements.txt` | Python packages |

## How to run

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python get_data.py            # ~140 MB
jupyter notebook developer_pay_2025.ipynb
```

## Libraries

Python 3.12 with pandas, NumPy, scikit-learn, matplotlib and seaborn (Jupyter for the notebook). Exact versions are in `requirements.txt`.

## Acknowledgements

- Data: [Stack Overflow Developer Survey 2025](https://survey.stackoverflow.co/), published in the [StackExchange/Survey](https://github.com/StackExchange/Survey) repository. Stack Overflow publishes the survey data under the Open Database License (ODbL).
- Udacity, for the project structure and the CRISP-DM framework.
