# Synthetic Handwriting Generator: cGAN vs. Conditional Diffusion for CAPTCHAs

Final project of course 4 (generative models: cGANs and diffusion) of the Udacity **Deep Learning Nanodegree**: *Synthetic Handwriting Generator for CAPTCHA Systems*.

*Scenario:* SuperCognition Labs needs an unlimited supply of new handwritten digits for CAPTCHAs that bots cannot defeat by memorising a fixed image set. Two class-conditional generative models are trained on MNIST and compared for this purpose:

- a **conditional GAN** (`starter/model/cgan.py`, `starter/training/train_cgan.py`);
- a **conditional DDPM** with a U-Net denoiser (`starter/model/diffusion.py`, `starter/training/train_diffusion.py`).

They are compared visually, with the **FID** (Fréchet Inception Distance), and by the **utility** of their synthetic data for training a classifier that is then tested on real handwriting.

## Results

All numbers are from the executed notebook [`starter/03_evaluation.ipynb`](starter/03_evaluation.ipynb). There are 10,000 generated images per model (1,000 per digit), compared with the 10,000 real MNIST test images.

| | FID ↓ | classifier trained only on this data → accuracy on the real test set | label consistency¹ |
|---|---|---|---|
| real MNIST, 10k training images (reference) | 1.56 | 0.986 | — |
| **cGAN** (50 epochs) | 53.41 | **0.939** | **0.969** |
| **conditional diffusion** (40 epochs, T = 200) | **26.57** | 0.929 | 0.691 |

¹ Share of generated images that a CNN trained on real digits assigns to the conditioning label.

- **Diffusion wins on realism and diversity.** Its FID is half that of the cGAN. The strokes are smooth, and the styles vary strongly. The cGAN digits have frayed edges and isolated pixels.
- **The cGAN wins on label correctness.** About 31 % of the diffusion samples look like a different digit to the real-data classifier, for example 6→0 (281 of 1,000) and 1→4 (114). The judge is strict, so this is a lower bound.
- **Both are useful as training data.** A classifier trained only on synthetic images reaches 93.9 % (cGAN) and 92.9 % (diffusion) on real handwriting, against 98.6 % with the same number of real images.
- **Recommendation:** use the diffusion model for CAPTCHAs, but check every generated digit with a real-data classifier and resample it if the check fails (`make_verified_captcha`). 62.7 % of the diffusion samples pass at the first try, against 94.4 % for the cGAN.

| cGAN, 10 samples per digit | conditional diffusion, 10 samples per digit |
|---|---|
| ![cGAN grid](docs/cgan_grid.png) | ![diffusion grid](docs/diffusion_grid.png) |

![Real vs cGAN vs Diffusion](docs/real_vs_cgan_vs_diffusion.png)

![Label-checked CAPTCHAs](docs/captchas_label_checked.png)

## Notebooks

Run them in this order from the `starter/` folder. The HTML exports show all outputs without running anything.

| notebook | content |
|---|---|
| [`00_data_preparation`](starter/00_data_preparation.ipynb) ([HTML](starter/00_data_preparation.html)) | MNIST via `get_mnist_loaders`, normalisation to [-1, 1], sample batch |
| [`01_cGAN_training`](starter/01_cGAN_training.ipynb) ([HTML](starter/01_cGAN_training.html)) | cGAN with BCE loss and separate D and G steps, loss and D(x) curves, 10 × 10 class grid, **latent-space walk** |
| [`02_diffusion_training`](starter/02_diffusion_training.ipynb) ([HTML](starter/02_diffusion_training.html)) | forward process q(x_t \| x_0) with the linear β schedule, MSE noise-prediction training, reverse loop T → 0, class grid, reverse-process snapshots |
| [`03_evaluation`](starter/03_evaluation.ipynb) ([HTML](starter/03_evaluation.html)) | Real vs cGAN vs Diffusion for all 10 digits, FID, classifier trained only on synthetic data, per-class accuracy, label consistency, **multi-digit CAPTCHAs** with and without the label check, conclusion |

Each notebook ends with a written analysis of its results.

## Changes to the starter code

The first commit of this repository is the unchanged starter code from [udacity/cd1823-building-genai-public](https://github.com/udacity/cd1823-building-genai-public) (`project/`). On top of it:

- **`model/cgan.py`:** `nn.Dropout(0.3)` after both hidden layers of the discriminator.
  - Without it, D dominated the training, and the generator partly collapsed on single digits; in the first full run most "7"s looked like "3"s. The FID was 158.8 and the classifier accuracy 58.7 %.
  - The side experiment [`experiments/cgan_dropout_ablation.py`](experiments/cgan_dropout_ablation.py) ([log](experiments/cgan_dropout_ablation.log)) shows the effect. Samples matching their label (as judged by a classifier trained on real data) rise from 84.7 % to 96.6 %, and their diversity reaches the level of real digits.
- **`training/train_cgan.py`:**
  - The checkpoint path wrote G and D into the same file in a non-existent folder. They are now saved separately with `utils.checkpoint.save_checkpoint`.
  - Epoch means of the losses and D outputs are tracked and returned for plotting.
- **`03_evaluation.ipynb`:**
  - Fixed the broken import `src.training…` → `training.train_diffusion`.
  - The FID runs on the CPU when no CUDA device is available, because MPS does not support the float64 that torchmetrics needs.
  - The classifiers are trained on 10,000 synthetic images per model instead of the starter's one image per class.
- The models' forward passes and the diffusion training and sampling code were already complete in the public starter, and they are unchanged.

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd starter
jupyter notebook   # run 00 → 01 → 02 → 03
```

- MNIST is downloaded to `data/`. The Inception weights for the FID (about 91 MB) are downloaded on the first run.
- The two final generator checkpoints are included in `checkpoints/`, so `03_evaluation.ipynb` can run without retraining.
- Runtimes on an Apple-silicon Mac (MPS):

  | step | runtime |
  |---|---|
  | cGAN | ≈ 4 min |
  | diffusion | ≈ 50 min |
  | evaluation | ≈ 1 h |

  Most of the evaluation time is diffusion sampling and the FID on the CPU.

## Repository structure

```text
starter/
  model/            cgan.py (Generator, Discriminator), diffusion.py (ConditionalUNet)
  training/         train_cgan.py, train_diffusion.py
  data_utils/       dataloader.py
  utils/            checkpoint.py, visualize.py
  00–03_*.ipynb     notebooks + HTML exports
checkpoints/        cgan_generator_epochfinal.pt, diffusion_unet_epochfinal.pt
experiments/        cgan_dropout_ablation.py + log + sample grids
docs/               figures used in this README
```

## Credits and license

Starter code, project description and rubric: Udacity, [cd1823-building-genai-public](https://github.com/udacity/cd1823-building-genai-public), licensed under the terms in [LICENSE.md](LICENSE.md). MNIST: Yann LeCun, Corinna Cortes and Christopher J.C. Burges.
