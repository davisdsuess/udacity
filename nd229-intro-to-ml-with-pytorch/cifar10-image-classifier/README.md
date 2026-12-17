# CIFAR-10 Image Classifier: Build or Buy?

Project 2 ("Create Your Own Image Classifier") of the Udacity **Introduction to Machine Learning with PyTorch** Nanodegree (nd229).

A self-driving-car start-up has to decide whether to buy Detectocorp's object classifier, which claims 70 % accuracy on CIFAR-10, or to build its own. This repository builds a convolutional network in PyTorch, evaluates it on the CIFAR-10 test set and makes a recommendation.

## Result

| | Test accuracy (10,000 images) |
| --- | ---: |
| Rubric minimum | 45 % |
| Detectocorp (claimed) | 70 % |
| **This model** | **91.97 %** |

Accuracy per class: plane 93.0, car 97.0, bird 86.8, cat 79.3, deer 92.6, dog 89.5, frog 95.2, horse 95.9, ship 95.3, truck 95.1 (%).

**Recommendation: build.** The in-house model beats the vendor's claim by about 22 percentage points. It is small (3.25 M parameters) and trains in about 10 minutes on a laptop GPU. The full reasoning is at the end of the notebook.

## What's in the notebook

- **Data:** torchvision `CIFAR10`, split into 45,000 training, 5,000 validation and 10,000 test images. Augmentation uses `RandomCrop(32, padding=4)` and `RandomHorizontalFlip`, followed by `ToTensor` and per-channel `Normalize`. `DataLoader`s are created for the train, validation and test sets.
- **Exploration:** dataset sizes and shapes, the batch shape, the class balance, and test images shown with `show5` / `plt.imshow`.
- **Model:** a VGG-style CNN with 3 × 2 conv layers, batch normalization, max-pooling and dropout, followed by a fully connected head. `forward` returns `log_softmax`, so `exp` of the output gives the softmax probabilities for the 10 classes.
- **Training:** `NLLLoss`, SGD with Nesterov momentum and weight decay, a one-cycle learning-rate schedule, and 30 epochs. The average training and validation loss is recorded for every epoch and plotted.
- **Evaluation:** test accuracy computed from the test `DataLoader`, plus accuracy per class.
- **Saving:** `torch.save` writes the weights to `cifar10_cnn.pth`, which is reloaded and checked again.

## Files

| File | Content |
| --- | --- |
| `CIFAR-10_Image_Classifier-STARTER.ipynb` | Completed and executed notebook (the starter notebook, filled in) |
| `CIFAR-10_Image_Classifier.html` | HTML export of the executed notebook |
| `cifar10_cnn.pth` | Trained weights (state_dict plus class names and normalization) |

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install torch torchvision matplotlib numpy jupyter
jupyter nbconvert --to notebook --execute --inplace CIFAR-10_Image_Classifier-STARTER.ipynb
```

The notebook downloads CIFAR-10 into `data/`, which is git-ignored. It uses CUDA or Apple MPS when available and falls back to the CPU otherwise.
