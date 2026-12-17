# Image Captioning with a CNN-RNN Model

Project 2 of the Udacity **Computer Vision** Nanodegree (nd891). A CNN encoder and an LSTM decoder generate a caption for an image. The model is trained on the MS COCO 2014 captions (414,113 image-caption pairs).

![Encoder-decoder architecture](images/encoder-decoder.png)

## Graded files

| File | Content |
| --- | --- |
| `model.py` | `EncoderCNN` (pre-trained ResNet-50 with a new linear embedding layer) and `DecoderRNN` (word embedding, LSTM, linear output layer) with `forward` for training and `sample` for greedy decoding |
| `2_Training.ipynb` | Hyperparameters, answers to questions 1 to 4 and the training output of 3 epochs |
| `3_Inference.ipynb` | Test transform, loading of the trained weights, `clean_sentence` and four example captions (two good, two bad) |

HTML exports of both graded notebooks are included. `0_Dataset.ipynb` and `1_Preliminaries.ipynb` are executed starter notebooks and are not graded. `vocab.pkl` is the vocabulary built in the training run, `training_log.txt` the loss of every training step.

## Model and training

- **Encoder:** ResNet-50 pre-trained on ImageNet with frozen weights. Only the new linear layer that maps the 2048 features to the embedding size of 256 is trained.
- **Decoder:** embedding size 256, one LSTM layer with 512 hidden units, vocabulary of 8,853 words (words that occur at least 5 times). The image embedding is the first input of the LSTM, followed by the caption words, as in "Show and Tell" (Vinyals et al., 2015).
- **Training:** 3 epochs with batch size 128 (3,236 steps per epoch), Adam with learning rate 0.001, cross-entropy loss.

The loss fell from 9.09 at the first step to about 2.0 at the end of epoch 3 (perplexity about 7.5).

## Results

Captions of the final model for four test images (see `3_Inference.ipynb` for the images):

| Test image | Caption | Verdict |
| --- | --- | --- |
| A person on cross-country skis | a man on skis standing on a snowy slope. | good |
| A person and a dog on a beach | a man is standing on a beach with a dog. | good |
| Kitchen utensils and glasses on a wall | a large amount of different types of airplanes. | wrong |
| A person riding a skateboard on a road | a woman is playing tennis on a tennis court. | wrong |

The model describes frequent COCO scenes well (skiing, kitchens, bathrooms, beaches). It fails on unusual views and sometimes repeats objects.

## Changes to the starter code

- `data_loader.py` reads the location of the COCO data from the environment variable `COCOAPI_LOC` (default `/opt`, as in the Udacity workspace).
- `2_Training.ipynb`: the keep-alive requests of the Udacity GPU workspace were removed, and the Apple-silicon GPU (MPS) is used when no CUDA GPU is available.
- `3_Inference.ipynb`: a helper `show_prediction(index)` captions a fixed test image, so the four examples are reproducible.
- `% load_ext` was corrected to `%load_ext`, and `1_Preliminaries.ipynb` also downloads `punkt_tab`, which newer NLTK versions need.

## Run

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install torch torchvision pycocotools nltk matplotlib scikit-image tqdm jupyter

# COCO 2014: put the data in $COCOAPI_LOC/cocoapi/{annotations,images/train2014,images/test2014}
export COCOAPI_LOC=/path/to/data
jupyter nbconvert --to notebook --execute --inplace 2_Training.ipynb
jupyter nbconvert --to notebook --execute --inplace 3_Inference.ipynb
```

Training took about 5.5 hours on an Apple-silicon GPU. The trained weights (`models/encoder-3.pkl`, `models/decoder-3.pkl`, about 130 MB) are not part of this repository.

## License

The starter code comes from [udacity/CVND---Image-Captioning-Project](https://github.com/udacity/CVND---Image-Captioning-Project) (MIT, see `LICENSE`). Udacity's original README is kept as `README_udacity.md`.
