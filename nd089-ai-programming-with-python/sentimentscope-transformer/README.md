# SentimentScope: Sentiment Analysis with a Transformer Trained from Scratch

Udacity AI Programming with Python Nanodegree (nd089), Project: Transformers for Movie Review Sentiment Analysis.

| File | Content |
|---|---|
| `SentimentScope_starter.ipynb` | The completed and executed notebook: data loading and exploration, `IMDBDataset`, `DemoGPT` adapted for binary classification, accuracy function, training loop, test evaluation, checkpoint and inference |
| `sentimentscope_model.pt` | Model checkpoint (weights + config) with **77.49 % test accuracy** (target: > 75 %) |

The first commit is the unchanged Udacity starter notebook. As the project instructions require, the IMDB dataset (`aclImdb_v1.tar.gz`, from the starter repo `udacity/cd13905-transformers-project-starter`) is not included.

**Results:** validation accuracy 80.16 % (best of 6 epochs), test accuracy 77.49 % on 25,000 reviews. The reloaded checkpoint reproduces the same test accuracy. Training ran on an Apple-silicon GPU (MPS) with torch 2.3.0, transformers 4.39.3 and Python 3.12. The notebook falls back to CPU, or uses CUDA in the Udacity workspace.

Load the checkpoint for inference (see the last cells of the notebook):

```python
predictor = SentimentPredictor("sentimentscope_model.pt", tokenizer)
predictor.predict(["A boring, badly acted mess."])   # [('negative', 0.99...)]
```
