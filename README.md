# Facial Keypoint Detection

Project 1 of the Udacity **Computer Vision** Nanodegree (nd891). A CNN predicts the 68 facial keypoints (eyes, eyebrows, nose, mouth and jaw line) of a face. Combined with a Haar-cascade face detector, it finds the keypoints on every face in an image.

![Keypoints on detected faces](images/key_pts_example.png)

## Graded files

| File | Content |
| --- | --- |
| `models.py` | `Net`: a NaimishNet-style CNN for 1 x 224 x 224 grayscale input with 5 conv blocks (conv, BatchNorm, ELU, max-pool, dropout), FC 1024 and FC 512, and a linear output of 136 values. Weights are Xavier-initialized. |
| `2. Define the Network Architecture.ipynb` | `data_transform` (Rescale 250, RandomCrop 224, Normalize, ToTensor), SmoothL1 loss, Adam with ReduceLROnPlateau, and 40 epochs on the GPU (MPS) with the best model saved. Also contains the loss curve, the test-set error, the feature maps of `conv1` and the answers to all questions. |
| `3. Facial Keypoint Detection, Complete Pipeline.ipynb` | Haar-cascade face detection, pre-processing of each face into a normalized 224 x 224 grayscale tensor, and keypoint prediction on `obamas.jpg`, `the_beatles.jpg` and `mona_lisa.jpg` |

HTML exports of both notebooks are included. Notebooks 1 and 4 are unchanged starter material and are not graded.

## Result

- Best test loss (SmoothL1 on normalized keypoints): **0.0122**
- Mean keypoint error on the 770 test images: **9.4 px** (median 8.5 px per image) on 224 x 224 crops
- A simple 2-conv baseline stopped improving at a training loss of about 0.07, so it was underfitting (see Question 2).

## Fix in `data_load.py`

Recent matplotlib versions read JPEG files as float32 in [0, 1], while older versions returned uint8 in [0, 255]. The provided `Normalize` transform divides by 255 again, so without a fix the network would be trained on images in [0, 0.004] and would fail on correctly normalized faces in Notebook 3. `FacialKeypointsDataset.__getitem__` now converts float images back to uint8 (a commented 3-line change).

## Run

```bash
git clone https://github.com/udacity/P1_Facial_Keypoints.git tmp && cp -r tmp/data . && rm -rf tmp   # training/test data (not in this repo)
python -m venv .venv && source .venv/bin/activate
pip install torch torchvision "opencv-python-headless<5" matplotlib pandas jupyter
jupyter nbconvert --to notebook --execute --inplace "2. Define the Network Architecture.ipynb"
jupyter nbconvert --to notebook --execute --inplace "3. Facial Keypoint Detection, Complete Pipeline.ipynb"
```

OpenCV 5 moved `CascadeClassifier` out of the main package, so use OpenCV 4.x. The trained weights are in `saved_models/keypoints_model_1.pt`.

## License

The starter code and data come from [udacity/P1_Facial_Keypoints](https://github.com/udacity/P1_Facial_Keypoints) (MIT, see `LICENSE`). Udacity's original README is kept as `README_udacity.md`.
