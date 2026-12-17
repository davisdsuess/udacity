# Banana Navigation with a Double/Dueling DQN

Project 1 of the Udacity Deep Reinforcement Learning Nanodegree: an agent learns,
from scratch, to collect yellow bananas and avoid blue ones in a Unity ML-Agents world.

**Result:** solved in **372 episodes** (100-episode average +13.02 at episode 472). After training
to episode 1,000, the saved weights (best 100-episode average +16.29) score +14.17 on average over 100
greedy evaluation episodes. Details in [Report.md](Report.md).

![Scores](scores.png)

## The environment

| | |
|---|---|
| **Reward** | +1 for a yellow banana, −1 for a blue banana |
| **State** | 37 continuous values: the agent's velocity plus ray-based perception of objects in front of it |
| **Actions** | 4 discrete actions: `0` forward, `1` backward, `2` turn left, `3` turn right |
| **Episode** | 300 steps |
| **Solved** | average score of **+13 over 100 consecutive episodes** |

The environment is the Udacity build of Unity ML-Agents 0.4 ("BananaBrain").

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

   - Linux: [Banana_Linux.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P1/Banana/Banana_Linux.zip)
     (headless: [Banana_Linux_NoVis.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P1/Banana/Banana_Linux_NoVis.zip))
   - macOS (Intel): [Banana.app.zip](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P1/Banana/Banana.app.zip)
   - Windows: [32-bit](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P1/Banana/Banana_Windows_x86.zip),
     [64-bit](https://s3-us-west-1.amazonaws.com/udacity-drlnd/P1/Banana/Banana_Windows_x86_64.zip)

## Training and running the agent

```bash
python train.py --env envs/Banana_Linux_NoVis/Banana.x86_64     # train until solved
python train.py --env envs/Banana.app --watch                    # watch the trained agent
python train.py --env envs/Banana_Linux_NoVis/Banana.x86_64 --evaluate 100   # greedy score of checkpoint.pth
python plot_scores.py                                            # scores.csv -> scores.png
```

Training stops when the 100-episode average reaches +13. It writes `checkpoint.pth`
(the weights at the best 100-episode average) and `scores.csv`. Useful flags:
`--keep-training`, `--no-double` (vanilla DQN target), `--no-dueling`, `--seed`.

### Apple Silicon (what was used for the results here)

The Unity 2017 builds are x86_64-only, and their Mono runtime crashes under Rosetta. The
`docker/` folder holds a sandbox image in which Python runs natively while the headless
Linux build runs under `qemu-user`, plus a tiny `LD_PRELOAD` shim (`docker/map32.c`) that
emulates `MAP_32BIT`, which Mono's JIT needs and qemu ignores:

```bash
docker build -f docker/Dockerfile -t drlnd:qemu .
docker run --rm --network none -v "$PWD":/work drlnd:qemu \
    python train.py --env docker/qemu/Banana          # needs envs/Banana_Linux_NoVis/
```

## Repository layout

| File | Content |
|---|---|
| `train.py` | training loop, evaluation and watch mode (command line) |
| `dqn_agent.py` | DQN agent: replay buffer, soft target updates, Double DQN target |
| `model.py` | Q-network (dueling value/advantage heads) |
| `checkpoint.pth` | weights of the trained agent |
| `scores.csv`, `scores.png` | scores per episode of the training run in the report |
| `train.log` | console log of that run (`python train.py --env … --episodes 1000 --keep-training`) |
| `runs/` | the first run, which stopped as soon as the task was solved (see Report.md) |
| `Report.md` | algorithm, hyperparameters, results and ideas for future work |
| `tests/` | unit tests on a stand-in environment (`python -m pytest tests`) |
| `Navigation.ipynb`, `Navigation_Pixels.ipynb`, `python/` | unchanged Udacity starter files |
| `docker/` | Apple Silicon sandbox (see above) |
