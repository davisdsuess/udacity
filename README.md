# Transformer-Based Semantic Retrieval: From BM25 to Transformers

Final project of the Udacity course **Creating Sequence Models and Transformers** (Deep Learning Nanodegree, course 3): *Build a Transformer-Based Q&A System*.

An internal company assistant has to answer employee questions from company documents. Before an LLM can answer, the assistant needs a retriever that finds the right documents. This project builds that **semantic retriever**, the retrieval stage of a RAG system, and compares it with two earlier generations of search:

| Generation | Retriever | Module |
|---|---|---|
| Keyword search | BM25 (`rank-bm25`) | [`src/bm25_retriever.py`](src/bm25_retriever.py) |
| Static embeddings | Word2Vec (`gensim`) trained on the corpus, document vector = mean of its word vectors, hyperparameter search | [`src/word2vec_retriever.py`](src/word2vec_retriever.py) |
| Contextual embeddings | Sentence transformers (`all-MiniLM-L6-v2`, `all-mpnet-base-v2`, `bge-small-en-v1.5`) + cosine similarity | [`src/transformer_retriever.py`](src/transformer_retriever.py) |

The metrics **Recall@k, Precision@k and MRR** are implemented from scratch in [`src/evaluator.py`](src/evaluator.py).

## Results

The benchmark is the BEIR Natural Questions test set: 2,000 randomly sampled Google questions (seed 42) and the 2,440 Wikipedia passages relevant to them. Each retriever returns its top 20 passages per question.

| Retriever | Recall@1 | Recall@5 | Recall@10 | Precision@5 | MRR | MRR vs. BM25 |
|---|---|---|---|---|---|---|
| BM25 (keywords) | 0.5328 | 0.7266 | 0.7740 | 0.1751 | 0.6738 | — |
| Word2Vec (static, tuned) | 0.5443 | 0.7713 | 0.8131 | 0.1892 | 0.6936 | +2.9% |
| Transformer: MiniLM-L6-v2 | 0.7760 | 0.9298 | 0.9497 | 0.2263 | 0.9044 | +34.2% |
| Transformer: MPNet-base | **0.8039** | **0.9587** | **0.9705** | **0.2333** | **0.9297** | **+38.0%** |
| Transformer: BGE-small | 0.7739 | 0.9320 | 0.9501 | 0.2264 | 0.8996 | +33.5% |

- **The transformer wins where the words differ.** For questions that share less than 30% of their words with the answer passage, BM25 ranks a relevant passage first for 9.0% of the questions and MiniLM for 68.6%. In 238 cases, BM25 has no relevant passage in its top 10 while the transformer ranks one first. The reverse happens only 3 times.
- **Word2Vec needs tuning.** With the starter parameters (CBOW, 10 epochs), it reaches MRR 0.024. A random grid search over 10 configurations found skip-gram, window 20, min_count 2 and 100 epochs (MRR 0.694). Even then, it is only 2.9% better than BM25.
- **Embedding space:** in a t-SNE map of 300 questions and their answer passages, each question sits right next to its passage in the transformer space. In the Word2Vec space, many pairs are far apart.
- Most questions have a single relevant passage, so the highest Precision@5 possible on this data is 0.244.

The notebook [`notebooks/unified_retrieval_comparison.ipynb`](notebooks/unified_retrieval_comparison.ipynb) contains all of this: metrics, comparison charts, example queries, the embedding visualisation, the full analysis and the written explanation of the retriever's role in RAG. An [HTML export](notebooks/unified_retrieval_comparison.html) is included.

## The retriever in a RAG system (short version)

RAG = **retrieval, then generation**. The documents are embedded once and stored in an index. For each question, the retriever selects the top-k passages, and these passages are inserted into the prompt of a generator (an LLM). The LLM then writes an answer grounded in them. If the retriever misses the right passage, the LLM cannot answer correctly, or it hallucinates. This is why Recall@k and MRR matter so much. The same architecture powers **Perplexity** (web search + cited answers), **ChatGPT** (web and file search) and **GitHub Copilot** (retrieved code context). The comparison shows how search has evolved: from exact keyword matching (BM25), through learned but context-free word vectors (Word2Vec), to contextual sentence embeddings that match meaning and paraphrases (transformers). The full explanation is at the end of the notebook.

## Streamlit demo

[`streamlit/app.py`](streamlit/app.py) runs BM25, Word2Vec and a transformer (MPNet) side by side on a small fictional company corpus (TechFlow AI). It shows the top documents for each method together with precision and recall. I ran the app locally, and all three retrievers work together:

![Streamlit demo: the three retrievers answer the same query side by side](docs/streamlit_demo.jpg)

The optional RAG answers need an OpenAI API key in `streamlit/.env` (see `.env.example`). Without a key, the app shows the retrieval comparison only, as in the screenshot.

## Repository structure

```
├── src/
│   ├── bm25_retriever.py          # implemented: tokenization, BM25Okapi index, top-k retrieval
│   ├── word2vec_retriever.py      # implemented: training, averaged doc vectors, cosine retrieval, grid search
│   ├── transformer_retriever.py   # implemented: sentence-transformer encoding, cosine top-k retrieval
│   ├── evaluator.py               # implemented: Recall@k, Precision@k, MRR from scratch
│   ├── data_loader.py             # provided: BEIR NQ download and sampling
│   └── utils.py                   # provided: comparison tables and charts
├── notebooks/
│   ├── unified_retrieval_comparison.ipynb   # executed analysis notebook
│   └── unified_retrieval_comparison.html    # HTML export
├── streamlit/                     # provided demo app (app.py, rag_system.py, demo_data.py)
├── tests/                         # provided unit tests (20) + test_results/ from the final run (20/20 passed)
├── docs/streamlit_demo.jpg
└── requirements.txt
```

## How to run

```sh
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest

# Unit tests (20 tests, all passing)
python -m pytest tests/ -v

# Notebook: downloads BEIR NQ (~500 MB) into dataset/ on the first run
cd notebooks
PYTHONHASHSEED=0 jupyter nbconvert --to notebook --execute --inplace unified_retrieval_comparison.ipynb

# Demo app
cd ../streamlit && streamlit run app.py
```

The notebook was run on Python 3.12 with torch 2.15, sentence-transformers 6.3, gensim 4.4 and rank-bm25 on a Mac. Sentence-transformers automatically used the Apple-silicon GPU (MPS). A full run takes about 5 minutes. `PYTHONHASHSEED=0` makes the Word2Vec results reproducible; without it, they vary slightly from run to run. Transformer and BM25 results do not depend on it. The dataset is not part of the repository.

## Credits and license

- The starter code (data loader, utils, tests, Streamlit app and notebook template) comes from Udacity's [cd1822-seq-models-transformers-public](https://github.com/udacity/cd1822-seq-models-transformers-public) repository (`project/starter`). The first commit of this repository contains it unchanged. Udacity educational content is licensed under CC BY-NC-ND (see [LICENSE.md](LICENSE.md)).
- Data: [BEIR](https://github.com/beir-cellar/beir) Natural Questions (Kwiatkowski et al., 2019; Thakur et al., 2021).
- Models: [sentence-transformers](https://www.sbert.net/) `all-MiniLM-L6-v2` and `all-mpnet-base-v2`, and [BAAI](https://huggingface.co/BAAI/bge-small-en-v1.5) `bge-small-en-v1.5`.
