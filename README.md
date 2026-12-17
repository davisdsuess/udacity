# DNN Speech Recognizer

Project 3 of the Udacity **Natural Language Processing** Nanodegree (nd892). The notebook builds the acoustic model of a speech recognition pipeline: a deep neural network that maps audio features (spectrograms) to characters and is trained with the CTC loss on LibriSpeech.

![ASR pipeline](images/pipeline.png)

## Graded files

| File | Content |
| --- | --- |
| `sample_models.py` | The completed architectures `rnn_model`, `cnn_rnn_model`, `deep_rnn_model`, `bidirectional_rnn_model` and `final_model` |
| `vui_notebook.ipynb` | The executed notebook: training of all models, loss comparison, answers to questions 1 and 2, and the predictions of the final model |
| `vui_notebook.html` | HTML export of the executed notebook |
| `results/` | Loss history (`.pickle`) and weights (`.h5`) of every model |

## Results

All models were trained for 20 epochs on `dev-clean` (validation on `test-clean`) with spectrogram features.

| Model | Architecture | Training loss | Validation loss (last) | Validation loss (best) |
| --- | --- | --- | --- | --- |
| 0 | GRU(29) | 750.7 | 728.5 | 714.9 |
| 1 | GRU(200), batch normalization, Dense | 130.4 | 131.5 | 131.5 |
| 2 | Conv1D, SimpleRNN(200), batch normalization, Dense | 88.8 | 136.3 | 129.8 |
| 3 | 2 x GRU(200) with batch normalization, Dense | 77.3 | 130.9 | 125.0 |
| 4 | Bidirectional GRU(200), Dense | 97.9 | 131.7 | 128.5 |
| **Final** | Conv1D, 2 x bidirectional GRU(200), batch normalization and dropout 0.2 after each block, Dense | **53.5** | **102.7** | **99.1** |

Example prediction of the final model on a validation utterance:

```
True:      young fitzooth had been commanded to his mother's chamber so soon as he had come out from his converse with the squire
Predicted: ong its o tha bee comanded to hish mother champersos yo n his he at comout from his conprs with thes fuirt
```

The output is phonetic and has many spelling errors, which is expected for an acoustic model trained on about five hours of audio without a language model.

## Changes to the starter code

The starter targets Keras 2.0 on TensorFlow 1. It was ported to TensorFlow/Keras 2.14:

- `train_utils.py`: `fit` replaces `fit_generator`, and the checkpoint saves weights only, because the CTC wrapper uses Python lambdas that cannot be serialized as a full model. Weights and loss histories are written to `results/`.
- `train_utils.py`: the default optimizer is `Adam(learning_rate=0.001, clipnorm=1.0)`. With the original `SGD(lr=0.02, momentum=0.9, clipnorm=5)` the models with ReLU recurrent layers produced NaN losses after a few epochs.
- `vui_notebook.ipynb`: the TF 1 session setup was replaced by a seed, the weight paths point to `results/`, and the padding value that `ctc_decode` returns in TF 2 is removed before decoding the text.

## Run

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install "tensorflow==2.14.*" librosa soundfile python_speech_features seaborn matplotlib jupyter

# data: LibriSpeech dev-clean and test-clean, converted to wav (needs ffmpeg)
wget https://www.openslr.org/resources/12/dev-clean.tar.gz && tar -xzf dev-clean.tar.gz
wget https://www.openslr.org/resources/12/test-clean.tar.gz && tar -xzf test-clean.tar.gz
cp flac_to_wav.sh LibriSpeech && (cd LibriSpeech && ./flac_to_wav.sh)
python create_desc_json.py LibriSpeech/dev-clean/ train_corpus.json
python create_desc_json.py LibriSpeech/test-clean/ valid_corpus.json

jupyter nbconvert --to notebook --execute --inplace vui_notebook.ipynb
```

The full run takes about five hours on a laptop CPU. `requirements.txt` is the original file of the starter and lists the old versions.

## License

The starter code comes from [udacity/AIND-VUI-Capstone](https://github.com/udacity/AIND-VUI-Capstone) (MIT, see `LICENSE.txt`). Udacity's original README is kept as `README_udacity.md`.
