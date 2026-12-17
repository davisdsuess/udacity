# Part-of-Speech Tagging with a Hidden Markov Model (Udacity AI Nanodegree nd898, Project 4)

A most-frequent-class baseline and a bigram hidden Markov model tagger for the
Brown corpus with the 12-tag universal tagset, built with Pomegranate. The first
commit of this repo is the unchanged Udacity starter; `readme.md` is Udacity's
original project readme.

The same project, with an identical notebook and identical accuracy thresholds, is Project 1 ("Part of Speech Tagging") of the Udacity **Natural Language Processing** Nanodegree (nd892), whose starter is [udacity/Project-Part-of-Speech-Tagging](https://github.com/udacity/Project-Part-of-Speech-Tagging). This repository covers both programs.

## Results (from the executed notebook)

| Tagger | Training accuracy | Test accuracy | Rubric threshold (train / test) |
|---|---|---|---|
| Most frequent class (MFC) | 95.72 % | 93.01 % | > 95.5 % / 93 % |
| Basic HMM | 97.54 % | 95.95 % | > 97 % / > 95.5 % |

Corpus split: 45,872 training and 11,468 test sentences. The test set contains 5,521 words that are not in the training vocabulary. They are passed to Viterbi as missing values.

## Files for review

- `HMM Tagger.ipynb`: the notebook with all required cells executed
- `HMM Tagger.html`: HTML export of the executed notebook

Implemented: `pair_counts`, the MFC table, `unigram_counts`, `bigram_counts`,
`starting_counts`, `ending_counts` and the HMM network: 12 states with
P(word | tag) = C(tag, word) / C(tag), start, end and all 144 tag-to-tag transitions,
168 edges in total. No test assertion in the notebook was changed.

## Notes on the environment

- Run with Python 3.9 and `pomegranate==0.15.0` (the 0.x API with `State`,
  `HiddenMarkovModel` and `DiscreteDistribution`; pomegranate 1.x has a different
  API), plus numpy, matplotlib, networkx, pydot, jupyter and nbconvert.
- The starter's first cell runs `%aimport helpers, tests`, but the Udacity repo
  has no `tests` module. `tests.py` is an empty placeholder so the cell imports
  cleanly. Nothing in the notebook uses it.
- The export cell `!!jupyter nbconvert *.ipynb` was changed to
  `!!jupyter nbconvert --to html "HMM Tagger.ipynb"`, because current nbconvert
  requires an explicit output format.
- Step 4 is optional and was not run (its first cell downloads the full Brown corpus with NLTK).
