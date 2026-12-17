# Report – Tennis with Self-Play DDPG

## Result

The environment was **solved in 767 episodes**. The average of the last 100 episode
scores first reached **+0.510 at episode 867**. An episode's score is the larger of the
two players' returns, as the project defines it.

The saved actor (`checkpoint_actor.pth`) was then run greedily, without exploration
noise, for 100 new episodes. It averaged **+0.878** (min 0.10, max 2.60).

![Scores per episode and 100-episode average](scores.png)

| Episode | Mean of the last 100 scores |
|---:|---:|
| 200 | 0.000 |
| 400 | 0.019 |
| 600 | 0.072 |
| 700 | 0.206 |
| 800 | 0.356 |
| 867 | 0.510 |

For a long time there is almost no reward signal: an untrained racket rarely hits the
ball. In the run above, the 100-episode average was below 0.1 until episode 630.
After that, rallies get longer and the average climbs quickly. `train.log` contains the
full training log.

## Learning algorithm

**Deep Deterministic Policy Gradient (DDPG)** (Lillicrap et al., 2016) is an off-policy
actor-critic method for continuous actions:

- The **actor** μ(s) maps a state to a deterministic action in [−1, 1]². It is trained
  to maximise the critic's estimate Q(s, μ(s)).
- The **critic** Q(s, a) is trained on the TD target
  y = r + γ · Q′(s′, μ′(s′)) · (1 − done). Q′ and μ′ are target copies that follow the
  learned networks by soft updates: θ′ ← τθ + (1 − τ)θ′.
- Transitions are stored in a **replay buffer** and sampled uniformly. This breaks the
  correlation between consecutive steps.
- Exploration adds **Ornstein-Uhlenbeck noise** to the actor's output, one process per
  player and action dimension.

**Self-play.** Each player observes the court in its own frame of reference, and the two
observations are mirror images of each other. The task is therefore symmetric, so both
players use **one shared actor and one shared critic**. Each step adds two transitions to
a common replay buffer, one per player. The critic sees only the player's own
observation and action, so this is independent learners with shared parameters, not
MADDPG with a centralised critic.

**Noise decay.** Early on, large noise helps the rackets find the ball at all. Later, the
same noise ruins rallies that are already good. The noise is therefore multiplied by a
scale that starts at 1.0 and is multiplied by 0.995 after every episode. The scale stops
at a floor of 0.05, which it reaches at about episode 600.

### Hyperparameters

| Parameter | Value |
|---|---|
| replay buffer size | 1,000,000 |
| minibatch size | 256 |
| discount γ | 0.99 |
| soft update τ | 2e-3 |
| actor learning rate | 1e-4 (Adam) |
| critic learning rate | 1e-3 (Adam), no weight decay |
| learning schedule | 1 gradient update per environment step |
| critic gradient clipping | max-norm 1.0 |
| OU noise | θ = 0.15, σ = 0.2 |
| noise scale | 1.0 → ×0.995 per episode, floor 0.05 |
| episodes | stop as soon as solved (limit 3,000), seed 0 |

The actor's learning rate was chosen before training on the real environment. On the
stand-in task in `tests/`, an actor learning rate of 1e-3 learned clearly worse than 1e-4.

### Network architectures

```
Actor:  state(24) → Linear 256 → BatchNorm → ReLU → Linear 128 → ReLU → Linear 2 → tanh
Critic: state(24) → Linear 256 → BatchNorm → ReLU ─┐
                                   action(2) ───────┴→ concat(258) → Linear 128 → ReLU → Linear 1
```

Hidden layers use fan-in uniform initialisation. The output layers are initialised in
±3·10⁻³, so the initial actions and Q-values start near zero.

## Ideas for future work

- **MADDPG** (Lowe et al., 2017): each player gets a centralised critic that also sees
  the other player's observation and action. The environment then stays stationary from
  the critic's point of view while both policies change. This matters more in competitive
  settings such as the Soccer environment.
- **Prioritised experience replay.** Early on, almost all transitions have zero reward,
  so the rare hits are sampled too seldom. Prioritising by TD error would shorten the
  long flat phase before episode 600.
- **TD3** (Fujimoto et al., 2018): twin critics, delayed actor updates and target-policy
  smoothing reduce DDPG's overestimation bias and make training less sensitive to seeds.
- **Exploration schedule.** Gaussian noise instead of OU noise, or noise that decays per
  step instead of per episode, could reach the first rallies sooner. A sweep over
  `noise_decay` and `tau` with several seeds would show how robust the result is.
- **Train longer and keep the best weights.** The average was still rising steeply at
  episode 867, and the greedy policy already scores +0.88. Training with
  `--keep-training` would show where performance levels off.
