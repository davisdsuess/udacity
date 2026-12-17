"""Tiny stand-in for unityagents.UnityEnvironment, used only by the tests.

Several arms each see a random 33-dim state; the best action is clip(state[:4], -1, 1)
and the reward is 0.1 * (1 - squared error / 4), so a perfect policy earns 0.1 per step
like Reacher's "hand in the target" reward.
"""
from types import SimpleNamespace

import numpy as np


class FakeReacherEnv:
    brain_names = ["ReacherBrain"]

    def __init__(self, num_agents=4, seed=0, episode_len=50):
        self.rng = np.random.default_rng(seed)
        self.n = num_agents
        self.brains = {"ReacherBrain": SimpleNamespace(vector_action_space_size=4)}
        self.episode_len = episode_len

    def _info(self, rewards, done):
        self.state = self.rng.standard_normal((self.n, 33)).astype(np.float32) * 0.6
        return {"ReacherBrain": SimpleNamespace(vector_observations=self.state, rewards=list(rewards),
                                                local_done=[done] * self.n, agents=list(range(self.n)))}

    def reset(self, train_mode=True):
        self.t = 0
        return self._info(np.zeros(self.n), False)

    def step(self, actions):
        target = np.clip(self.state[:, :4], -1, 1)
        err = ((np.asarray(actions) - target) ** 2).sum(axis=1)
        self.t += 1
        return self._info(0.1 * (1 - err / 4), self.t >= self.episode_len)

    def close(self):
        pass
