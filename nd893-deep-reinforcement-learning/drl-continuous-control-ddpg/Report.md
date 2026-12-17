# Report – Reacher (20 arms) with DDPG

## Result

The 20-arm version of the environment was **solved in 60 episodes**. The 100-episode
average first reached **+30.15 at episode 160**. An episode's score is the mean of the 20
arms' undiscounted returns.

The saved actor (`checkpoint_actor.pth`, weights at episode 160) was then run without
exploration noise for 100 new episodes. It averaged **+35.76** (min 32.83, max 38.18). Every one of the 100 evaluation episodes scored above +30.

![Scores per episode and 100-episode average](scores.png)

| Episode | Score (mean over 20 arms) | Mean of the last 100 scores |
|---:|---:|---:|
| 20 | 0.78 | – |
| 40 | 2.75 | – |
| 60 | 8.25 | – |
| 80 | 20.38 | – |
| 100 | 29.08 | 9.60 |
| 120 | 37.53 | 16.60 |
| 140 | 36.15 | 23.85 |
| 160 | 35.95 | **30.15** (solved) |

The per-episode score first passed +30 at episode 98. From episode 101 on, it stayed above +30 in every episode, with a maximum of 38.64. The
100-episode average lags behind, because it still contains the slow first 60 episodes.
`train.log` contains the full log.

## Learning algorithm

**Deep Deterministic Policy Gradient (DDPG)** (Lillicrap et al., 2016) is an off-policy
actor-critic method for continuous action spaces:

- The **actor** μ(s) outputs a deterministic action in [−1, 1]⁴, the four joint torques.
  It is trained to maximise the critic's estimate, i.e. to minimise −Q(s, μ(s)).
- The **critic** Q(s, a) is trained on the TD target
  y = r + γ · Q′(s′, μ′(s′)) · (1 − done).
- **Target networks** μ′ and Q′ follow the learned networks by soft updates,
  θ′ ← τθ + (1 − τ)θ′. This keeps the targets stable.
- **Experience replay.** All 20 arms act with the same actor and write their transitions
  into one shared replay buffer. The 20 parallel arms therefore provide 20 transitions per
  environment step from different, decorrelated situations.
- **Exploration** adds Ornstein-Uhlenbeck noise to the actor's output, one independent
  process per arm and joint. The result is clipped to [−1, 1].

The project's benchmark notes suggest two changes for stability, and both are used here:

- **Learning in bursts.** Instead of one update every step, the agent runs 10 gradient
  updates every 20 environment steps, i.e. 500 updates per 1,000-step episode.
- **Gradient clipping.** The critic's gradient is clipped to a norm of 1.

### Hyperparameters

| Parameter | Value |
|---|---|
| replay buffer size | 1,000,000 |
| minibatch size | 128 |
| discount γ | 0.99 |
| soft update τ | 1e-3 |
| actor learning rate | 2e-4 (Adam) |
| critic learning rate | 2e-4 (Adam), no weight decay |
| learning schedule | 10 updates every 20 environment steps |
| critic gradient clipping | max-norm 1.0 |
| OU noise | θ = 0.15, σ = 0.1 |
| max steps per episode | 1,000 |
| seed | 0 |

### How these values were found

The first run, `runs/run0_baseline.log`, used a common starting point: 256-128 networks,
learning rates 1e-4 (actor) and 1e-3 (critic), and σ = 0.2. After 29 episodes it still
scored only about 1.2 per episode, so it was stopped. A DDPG test on Gymnasium's
Pendulum-v1 with the same agent code raised the average return from −1,503
(episodes 1–20) to −356 (episodes 61–80). That ruled out a bug in the implementation. Three variants then ran in
parallel. They differ only in the values shown:

| Run | Networks | lr actor / critic | σ | Result |
|---|---|---|---|---|
| run0 (baseline) | 256-128 | 1e-4 / 1e-3 | 0.2 | 1.2 per episode after 29 episodes (stopped) |
| a | 256-128 | 1e-3 / 1e-3 | 0.1 | solved in 112 episodes (episode 212) |
| **b (reported)** | **400-300** | **2e-4 / 2e-4** | **0.1** | **solved in 60 episodes (episode 160)** |
| c | 400-300 | 1e-3 / 1e-3 | 0.2 | solved in 97 episodes (episode 197) |

Run b's settings are now the defaults in `ddpg_agent.py`. Other values can be tried
without editing the code: `train.py --set '{"lr_actor": 1e-3}'`. The logs and score
files of all runs are in `runs/`.

### Network architectures

```
Actor:  state(33) → Linear 400 → BatchNorm → ReLU → Linear 300 → ReLU → Linear 4 → tanh
Critic: state(33) → Linear 400 → BatchNorm → ReLU ─┐
                                   action(4) ───────┴→ concat(404) → Linear 300 → ReLU → Linear 1
```

Hidden layers use fan-in uniform initialisation. The output layers are initialised in
±3·10⁻³, so the initial actions and Q-values start near zero. Batch normalisation of the
first layer evens out the very different scales of the 33 inputs: positions, velocities
and quaternion components.

## Ideas for future work

- **Shorten the slow start.** In all runs, the first 40–60 episodes gain little, while
  the buffer holds mostly random experience. Possible remedies: prioritised experience
  replay, more updates per step early on, or a few hundred steps of random warm-up
  before learning starts.
- **TD3** (Fujimoto et al., 2018): twin critics, delayed actor updates and target-policy
  smoothing reduce DDPG's overestimation and its sensitivity to hyperparameters. That
  sensitivity is plain in the comparison table above.
- **On-policy alternatives that suit parallel arms:** PPO or A2C/A3C, and **D4PG**
  (distributional critic, N-step returns, distributed actors). These methods are designed
  for many parallel workers like the 20 arms here.
- **Simpler exploration.** Uncorrelated Gaussian noise that decays over training instead
  of OU noise, and parameter-space noise.
- **Robustness.** Repeat run b with several seeds to measure the spread of
  episodes-to-solve, and solve the harder Crawler environment (`Crawler.ipynb`) with the
  same code.
