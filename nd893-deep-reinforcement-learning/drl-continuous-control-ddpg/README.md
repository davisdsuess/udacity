# Reacher Continuous Control with DDPG

Project 2 of the Udacity Deep Reinforcement Learning Nanodegree: twenty double-jointed
robot arms learn to keep their hands inside moving target spheres (Unity ML-Agents Reacher).

**Result:** solved in **60 episodes** (100-episode average +30.15 at episode 160); the saved actor
scores +35.76 on average over 100 evaluation episodes without exploration noise. Details in [Report.md](Report.md).

![Scores](scores.png)

## The environment

| | |
|---|---|
| **Version** | version 2: **20 identical arms** acting in parallel |
| **Reward** | +0.1 for each step in which an arm's hand is inside its target sphere |
| **State** | 33 continuous values per arm: position, rotation, velocity and angular velocity of the two arm segments, plus the target position |
| **Actions** | 4 continuous values per arm in [−1, 1]: the torques applied to the two joints |
| **Episode** | 1,000 steps |
| **Solved** | the episode score (the mean of the 20 arms' returns), averaged over **100 consecutive episodes, is at least +30** |

The environment is the Udacity build of Unity ML-Agents 0.4 ("ReacherBrain").

## Getting started

1. **Python 3.10** and the dependencies:

   ```bash
   python3.10 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   pip install --no-deps ./python      # Udacity's unityagents 0.4 package (bundled)
   ```

   `unityagents` is installed without its pinned 2018 dependencies (TensorFlow 1.7,
   protobuf 3.5); it only needs `protobuf<4`, `grpcio`, `numpy` and `Pillow`, which
   `requirements.txt` provides.

2. **Download the environment** for your operating system and unzip it into `envs/`:

   (version 2, 20 arms)

   - Linux: [Reacher_Linux.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P2/Reacher/Reacher_Linux.zip)
     (headless: [Reacher_Linux_NoVis.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P2/Reacher/Reacher_Linux_NoVis.zip))
   - macOS (Intel): [Reacher.app.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P2/Reacher/Reacher.app.zip)
   - Windows: [32-bit](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P2/Reacher/Reacher_Windows_x86.zip),
     [64-bit](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P2/Reacher/Reacher_Windows_x86_64.zip)

## Training and running the agent

```bash
python train.py --env envs/Reacher_Linux_NoVis/Reacher.x86_64     # train until solved
python train.py --env envs/Reacher.app --watch                      # watch the trained arms
python train.py --env envs/Reacher_Linux_NoVis/Reacher.x86_64 --evaluate 100   # greedy score of the actor
python plot_scores.py                                               # scores.csv -> scores.png
```

Training stops when the 100-episode average reaches +30. It writes `checkpoint_actor.pth`
and `checkpoint_critic.pth` (the weights at the best 100-episode average) and `scores.csv`.
Useful flags: `--keep-training`, `--episodes`, `--seed`, and `--set '{"lr_actor": 1e-3}'` to override
any hyperparameter of `ddpg_agent.DEFAULTS` (also needed with `--watch`/`--evaluate` if the network sizes differ).

### Apple Silicon (what was used for the results here)

The Unity 2017 builds are x86_64-only, and their Mono runtime crashes under Rosetta. The
`docker/` folder holds a sandbox image in which Python runs natively while the headless
Linux build runs under `qemu-user`, plus a tiny `LD_PRELOAD` shim (`docker/map32.c`) that
emulates `MAP_32BIT`, which Mono's JIT needs and qemu ignores:

```bash
docker build -f docker/Dockerfile -t drlnd:qemu .
docker run --rm --network none -v "$PWD":/work drlnd:qemu \
    python train.py --env docker/qemu/Reacher          # needs envs/Reacher_Linux_NoVis/
```

## Repository layout

| File | Content |
|---|---|
| `train.py` | training loop, evaluation and watch mode (command line) |
| `ddpg_agent.py` | DDPG agent: shared replay buffer, Ornstein-Uhlenbeck noise, soft target updates |
| `model.py` | actor and critic networks |
| `checkpoint_actor.pth`, `checkpoint_critic.pth` | weights of the trained agent |
| `scores.csv`, `scores.png` | scores per episode of the training run in the report |
| `train.log` | console log of that run |
| `runs/` | logs and scores of the hyperparameter comparison in the report (run b is the reported one) |
| `Report.md` | algorithm, hyperparameters, results and ideas for future work |
| `tests/` | unit tests on a stand-in environment (`python -m pytest tests`) |
| `Continuous_Control.ipynb`, `Crawler.ipynb`, `python/` | unchanged Udacity starter files |
| `docker/` | Apple Silicon sandbox (see above) |
