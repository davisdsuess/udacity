# Tennis: Collaboration and Competition with Self-Play DDPG

Project 3 of the Udacity Deep Reinforcement Learning Nanodegree: two rackets learn to keep
a ball in play over a net (Unity ML-Agents Tennis).

**Result:** solved in **767 episodes** (100-episode average +0.510 at episode 867); the saved
actor scores +0.878 on average over 100 greedy evaluation episodes. Details in [Report.md](Report.md).

![Scores](scores.png)

## The environment

| | |
|---|---|
| **Agents** | 2 players, each controlling one racket |
| **Reward** | +0.1 for hitting the ball over the net, −0.01 if the ball hits the ground or goes out of bounds |
| **State** | 24 continuous values per player: 8 variables (position and velocity of ball and racket) stacked over 3 frames, in the player's own frame of reference |
| **Actions** | 2 continuous values per player in [−1, 1]: move towards/away from the net, and jump |
| **Episode** | ends when the ball drops or goes out |
| **Solved** | the episode score (the **maximum** of the two players' returns), averaged over **100 consecutive episodes, is at least +0.5** |

The environment is the Udacity build of Unity ML-Agents 0.4 ("TennisBrain").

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


   - Linux: [Tennis_Linux.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P3/Tennis/Tennis_Linux.zip)
     (headless: [Tennis_Linux_NoVis.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P3/Tennis/Tennis_Linux_NoVis.zip))
   - macOS (Intel): [Tennis.app.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P3/Tennis/Tennis.app.zip)
   - Windows: [32-bit](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P3/Tennis/Tennis_Windows_x86.zip),
     [64-bit](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P3/Tennis/Tennis_Windows_x86_64.zip)

## Training and running the agent

```bash
python train.py --env envs/Tennis_Linux_NoVis/Tennis.x86_64     # train until solved
python train.py --env envs/Tennis.app --watch                     # watch the trained players
python train.py --env envs/Tennis_Linux_NoVis/Tennis.x86_64 --evaluate 100   # greedy score of the actor
python plot_scores.py                                             # scores.csv -> scores.png
```

Training stops when the 100-episode average reaches +0.5. It writes `checkpoint_actor.pth`
and `checkpoint_critic.pth` (the weights at the best 100-episode average) and `scores.csv`.
Useful flags: `--keep-training`, `--episodes`, `--seed`.

### Apple Silicon (what was used for the results here)

The Unity 2017 builds are x86_64-only, and their Mono runtime crashes under Rosetta. The
`docker/` folder holds a sandbox image in which Python runs natively while the headless
Linux build runs under `qemu-user`, plus a tiny `LD_PRELOAD` shim (`docker/map32.c`) that
emulates `MAP_32BIT`, which Mono's JIT needs and qemu ignores:

```bash
docker build -f docker/Dockerfile -t drlnd:qemu .
docker run --rm --network none -v "$PWD":/work drlnd:qemu \
    python train.py --env docker/qemu/Tennis          # needs envs/Tennis_Linux_NoVis/
```

## Repository layout

| File | Content |
|---|---|
| `train.py` | training loop, evaluation and watch mode (command line) |
| `ddpg_agent.py` | self-play DDPG agent: one actor and critic shared by both players, shared replay buffer, decaying Ornstein-Uhlenbeck noise |
| `model.py` | actor and critic networks |
| `checkpoint_actor.pth`, `checkpoint_critic.pth` | weights of the trained agent |
| `scores.csv`, `scores.png` | scores per episode of the training run in the report |
| `train.log` | console log of that training run |
| `Report.md` | algorithm, hyperparameters, results and ideas for future work |
| `tests/` | unit tests on a stand-in environment (`python -m pytest tests`) |
| `Tennis.ipynb`, `Soccer.ipynb`, `python/` | unchanged Udacity starter files |
| `docker/` | Apple Silicon sandbox (see above) |
