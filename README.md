# Landmark Classification with CNNs (PyTorch)

Final project of the Udacity course **Building CNNs for Computer Vision** (Deep Learning Nanodegree, course 2).

Photo-sharing services want to know where a photo was taken, but many uploads have no GPS metadata. This project builds an app that predicts the location from the **landmark visible in the image**: given any photo, it returns the top-5 most likely of 50 landmarks from around the world. It has three parts:

1. A CNN trained **from scratch**.
2. A **transfer-learning** model based on a pretrained ResNet50.
3. A simple **app** that uses the exported (TorchScript) model.

All notebooks have been executed with all outputs saved, and every unit test passes inside the notebooks. HTML exports of all three notebooks are included.

## Results (test set: 1,250 images, 25 per class)

| Model | Trainable parameters | Epochs | Test accuracy | Rubric minimum |
|---|---|---|---|---|
| CNN from scratch (`src/model.py`) | 1.71 M | 100 | **68%** (858/1250) | 50% |
| ResNet50 (ImageNet weights, frozen) + new linear head (`src/transfer.py`) | 102,450 | 30 | **79%** (990/1250) | 60% |

- Both models are exported with `torch.jit.script` as `checkpoints/original_exported.pt` and `checkpoints/transfer_exported.pt`. Reloading the exports reproduces the accuracies: 0.687 and 0.792.
- The app classifies an Eiffel Tower photo from Wikimedia Commons as *Eiffel Tower* with 99.3% probability. That photo is in neither the training nor the test set, which a perceptual-hash check against all 6,246 dataset images confirms.
- Each notebook contains the written answers: preprocessing and architecture choices, the experiments behind them, and an analysis of results and errors.

## Notebooks

| Part | Notebook | HTML export |
|---|---|---|
| 1. CNN from scratch | [Project_Landmarks_Part1_CNNfromScratch__starter.ipynb](Project_Landmarks_Part1_CNNfromScratch__starter.ipynb) | [HTML](Project_Landmarks_Part1_CNNfromScratch__starter.html) |
| 2. Transfer learning | [Project_Landmarks_Part2_TransferLearning__starter.ipynb](Project_Landmarks_Part2_TransferLearning__starter.ipynb) | [HTML](Project_Landmarks_Part2_TransferLearning__starter.html) |
| 3. App | [Project_Landmarks_Part3_App__starter.ipynb](Project_Landmarks_Part3_App__starter.ipynb) | [HTML](Project_Landmarks_Part3_App__starter.html) |

## What was implemented

| File | Content |
|---|---|
| `src/data.py` | Transforms: Resize(256) → RandomCrop(224) + horizontal flip + RandAugment for training, CenterCrop(224) for validation/test, both normalized with the dataset mean/std. Datasets, samplers and data loaders (80/20 train/validation split). `visualize_one_batch`. |
| `src/model.py` | `MyModel`: 5 × [Conv3×3 → BatchNorm → ReLU → MaxPool] with 32 → 512 channels, global average pooling, and a classifier head with dropout and BatchNorm. |
| `src/optimization.py` | `CrossEntropyLoss`; SGD (with momentum) or Adam, both with weight decay. |
| `src/train.py` | Training, validation and test loops, `ReduceLROnPlateau` scheduler, saving the checkpoint with the best validation loss. |
| `src/predictor.py` | TorchScript-compatible `Predictor` wrapper: preprocessing → model → softmax. |
| `src/transfer.py` | Frozen pretrained backbone with a new `Linear(in_features, n_classes)` layer. |
| `experiments/` | Exploration scripts and logs for choosing the architectures (validation set only). |

In Part 3, the starter's upload callback used the ipywidgets 7 attribute `FileUpload.data`. I adapted it to `FileUpload.value`, so that it works with the pinned ipywidgets 8.1.7 and with ipywidgets 7.

## How to run

1. Download the [landmark images](https://udacity-dlnfd.s3-us-west-1.amazonaws.com/datasets/landmark_images.zip) into `landmark_images/`. The first notebook does this automatically through `setup_env()`.
2. Install the packages listed in `requirements.txt`.
3. Run the three notebooks in order.

The code uses a CUDA GPU when one is available. The executed notebooks in this repository were run on a CPU (Python 3.12, torch 2.8.0, torchvision 0.23.0, ipywidgets 8.1.7). On a CPU, training takes about 3 h for Part 1 and about 2.5 h for Part 2.

Neither the dataset nor the model checkpoints are part of the repository, following the starter's `.gitignore`. Running the notebooks recreates the checkpoints.

## Credits and license

- The starter code comes from Udacity's [cd1821-vision-CNNs-public](https://github.com/udacity/cd1821-vision-CNNs-public) repository (`project/`). The first commit of this repository contains it unchanged. Udacity educational content is licensed under CC BY-NC-ND (see [LICENSE.md](LICENSE.md)).
- The landmark images are a subset of the [Google Landmarks Dataset v2](https://github.com/cvdfoundation/google-landmark).
- Demo image for the app: "Tour Eiffel Wikimedia Commons.jpg" by Benh LIEU SONG, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Tour_Eiffel_Wikimedia_Commons.jpg), public domain.
