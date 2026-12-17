# Landmark Detection & Robot Tracking (SLAM)

Project 3 of the Udacity **Computer Vision** Nanodegree (nd891). A robot moves through a 2D world and senses landmarks. Graph SLAM rebuilds the robot's whole path and the landmark map from noisy motion and measurement data alone.

## Graded files

| File | What was implemented |
| --- | --- |
| `robot_class.py` | `sense()`: noisy (dx, dy) to every landmark within `measurement_range`, as `[landmark_index, dx, dy]` (`measurement_range = -1` means every landmark is visible) |
| `3. Landmark Detection and Tracking.ipynb` | `initialize_constraints()` (Ω and ξ for interlaced x/y poses and landmarks, start pose fixed at the world centre), `slam()` (motion and measurement constraints weighted with 1/noise, μ = Ω⁻¹ξ), the answer to the final-pose question, and both test cases |

Notebook 1 (moving and sensing) also contains the completed `sense()` and has been executed. Notebook 2 is unchanged exploration material.

## Result (generated world, seed 5, N = 20, 5 landmarks, noise 2.0)

- Final pose: true (78.545, 63.323), estimated (80.249, 60.785), so the error is 3.06 units.
- Landmarks: mean error 0.65 units, maximum 1.00.
- Provided test cases: every pose and landmark is close to the reference. The largest absolute difference is 0.40 for test 1 and 1.29 for test 2; other published correct solutions produce the same values.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install numpy matplotlib seaborn pandas jupyter
jupyter nbconvert --to notebook --execute --inplace "3. Landmark Detection and Tracking.ipynb"
```

## License

The starter code comes from [udacity/P3_Implement_SLAM](https://github.com/udacity/P3_Implement_SLAM) (MIT, see `LICENSE`). Udacity's original project README is kept as `README_udacity.md`.
