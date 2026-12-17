# Machine Translation with RNNs

Project 2 of the Udacity **Natural Language Processing** Nanodegree (nd892). A recurrent neural network translates English sentences into French. The notebook builds the full pipeline: tokenizing and padding the text, four baseline architectures and a final model that combines them.

## Graded files

| File | Content |
| --- | --- |
| `machine_translation.ipynb` | The completed notebook with all outputs: `tokenize`, `pad`, the models `simple_model`, `embed_model`, `bd_model`, `encdec_model` and `model_final`, and the final predictions |
| `machine_translation.html` | HTML export of the executed notebook |
| `helper.py` | Unchanged data loader from the starter |

All unit tests in `project_tests.py` pass.

## Models and results

Each baseline was trained for 10 epochs with Adam (learning rate 1e-3, batch size 1024) on 80 % of the 137,861 sentence pairs. The accuracy is the per-word accuracy on the remaining 20 %.

| Model | Architecture | Validation accuracy |
| --- | --- | --- |
| 1 Simple RNN | GRU(256), TimeDistributed Dense | 69.1 % |
| 2 Embedding | Embedding(128), GRU(256), Dense | 90.5 % |
| 3 Bidirectional | Bidirectional GRU(128), Dense | 70.0 % |
| 4 Encoder-decoder | GRU(256) encoder, RepeatVector, GRU(256) decoder | 64.5 % |
| **5 Final** | Embedding(256), bidirectional GRU(512) encoder, RepeatVector, bidirectional GRU(512) decoder, Dense(512, ReLU), Dropout(0.3), Dense | **98.6 %** |

The final model was trained for 25 epochs. It translates both test sentences correctly:

```
he saw a old yellow truck
-> il a vu un vieux camion jaune

new jersey is sometimes quiet during autumn , and it is snowy in april .
-> new jersey est parfois calme pendant l' automne et il est neigeux en avril
```

## Notes on the implementation

- **Vocabulary size + 1.** The Keras tokenizer numbers words from 1 and padding uses id 0. The output layer therefore needs `len(word_index) + 1` classes, otherwise the highest word id falls outside the softmax.
- **Learning-rate decay in the final model.** With a constant learning rate the last word of long sentences still flipped from epoch to epoch (for example `en avril` became `en` in some epochs), although the validation accuracy was already about 98 %. The final model therefore trains with 2e-3 for 10 epochs and then lowers the rate by 20 % per epoch.
- **Seed.** `tf.keras.utils.set_random_seed(42)` fixes weight initialization and shuffling.

## Run

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install "tensorflow==2.14.*" jupyter
jupyter nbconvert --to notebook --execute --inplace machine_translation.ipynb
```

The full run takes about three hours on a laptop CPU; a GPU is much faster. The notebook was executed with Python 3.11 and TensorFlow/Keras 2.14.

## License

The starter code and data come from [udacity/cd0379-computing-with-natural-language](https://github.com/udacity/cd0379-computing-with-natural-language) (folder `project-machine-translation`, see `LICENSE.md`). Udacity's original README is kept as `README_udacity.md`.
