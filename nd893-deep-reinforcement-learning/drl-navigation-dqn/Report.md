# Report – Banana Navigation with a Double/Dueling DQN

## Result

The environment was **solved in 372 episodes**. The average of the last 100 episode
scores first reached **+13.02 at episode 472**. That is well below the 1,800-episode
mark of the rubric's stand-out suggestion.

Training then continued to episode 1,000. Whenever the 100-episode average reached a new
best, the weights were saved. The best average was **+16.29** (episodes 807–906), and
`checkpoint.pth` holds the weights from that point. Run greedily (ε = 0) for 100 new
episodes, these weights averaged **+14.17** (min 1, max 24).

![Scores per episode and 100-episode average](scores.png)

| Episode | Mean of the last 100 scores |
|---:|---:|
| 100 | 0.54 |
| 200 | 3.99 |
| 300 | 8.03 |
| 400 | 11.02 |
| 472 | **13.02** (solved) |
| 600 | 14.02 |
| 800 | 14.88 |
| 906 | 16.29 (best) |
| 1000 | 15.74 |

**Why training continued after solving.** A first run (`runs/run1_*`) stopped as soon as
the average reached +13 and saved the weights at that episode. Those weights scored only
+10.42 when evaluated greedily. The training average still contains exploratory actions
and averages over 100 different versions of the network, so it is not the same as the
skill of the final network. Training longer and keeping the best 100-episode window gives
weights that reach the target on their own. With seed 0, the two runs are
identical up to episode 472: `scores.csv` and `runs/run1_scores.csv` agree line for line.
`train.log` contains the console log of the reported run.

## Learning algorithm

The agent is a **Deep Q-Network** (Mnih et al., 2015) with two extensions from the
rubric's stand-out list.

- **Q-learning with function approximation.** A neural network Q(s, a; θ) estimates the
  expected discounted return of each action. Actions are chosen ε-greedily. ε starts at
  1.0, is multiplied by 0.995 after every episode and stops at 0.01, which it reaches
  around episode 919.
- **Experience replay.** Transitions (s, a, r, s′, done) go into a buffer of 100,000
  entries. Every 4 environment steps, a minibatch of 64 is sampled uniformly for one
  gradient step. This breaks the correlation between consecutive steps and reuses each
  experience many times.
- **Fixed Q-targets.** The TD targets come from a separate target network θ⁻, which
  follows the online network slowly by soft updates: θ⁻ ← τθ + (1 − τ)θ⁻ with τ = 0.001.
- **Double DQN** (van Hasselt et al., 2016). In vanilla DQN, the target network both
  picks and rates the best next action: max_a′ Q(s′, a′; θ⁻). This overestimates
  values. The Double DQN target separates the two roles:
  y = r + γ · Q(s′, argmax_a′ Q(s′, a′; θ); θ⁻) · (1 − done).
- **Dueling network** (Wang et al., 2016). The last hidden layer splits into a state
  value V(s) and action advantages A(s, a), which are combined as
  Q(s, a) = V(s) + A(s, a) − mean_a′ A(s, a′). In this task, which action is best often
  matters less than the value of the state itself (are bananas in view?). The value
  stream learns that from every update, whichever action was taken.

The loss is the mean squared TD error, minimised with Adam.

### Hyperparameters

| Parameter | Value |
|---|---|
| replay buffer size | 100,000 |
| minibatch size | 64 |
| discount γ | 0.99 |
| soft update τ | 0.001 |
| learning rate | 5e-4 (Adam) |
| learn every | 4 environment steps |
| ε schedule | 1.0 → ×0.995 per episode, floor 0.01 |
| max steps per episode | 1,000 (Banana episodes end after 300) |
| episodes | 1,000, seed 0 |

### Network architecture

```
state(37) → Linear 128 → ReLU → Linear 64 → ReLU ─┬→ Linear 1  (V)
                                                  └→ Linear 4  (A)
Q(s, ·) = V + A − mean(A)        (4 outputs, one per action)
```

## Ideas for future work

- **Prioritised experience replay** (Schaul et al., 2016). Sample transitions in
  proportion to their TD error, with importance-sampling weights. The rare transitions
  near bananas would be replayed more often, which should shorten the slow first 200
  episodes.
- **The remaining Rainbow components** (Hessel et al., 2018). Multi-step returns,
  distributional value learning (C51) and noisy networks instead of ε-greedy. Noisy nets
  would also remove the hand-tuned ε schedule.
- **Tune the exploration schedule.** With decay 0.995, ε is still 0.094 at the moment the
  task is solved. A faster decay (for example 0.98) would probably solve the task in
  fewer episodes. A small sweep over decay, learning rate and update frequency with
  several seeds would show which settings help and how much results vary across seeds.
- **Ablation.** `train.py --no-double --no-dueling` trains plain DQN with otherwise
  identical settings. Comparing the variants would measure what each extension adds here.
- **Learning from pixels.** Solve the optional Visual Banana environment with a
  convolutional Q-network on stacked 84×84 frames, as in the original DQN paper.
