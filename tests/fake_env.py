"""Tiny stand-in for unityagents.UnityEnvironment, used only by the tests.

Each of the two players see a random 24-dim state; the best action is clip(state[:2], -1, 1)
and the reward is 0.1 * (1 - squared error / 2), so a perfect policy earns 0.1 per step
(stand-in only; the real Tennis rewards differ).
"""
from types import SimpleNamespace

import numpy as np


class FakeTennisEnv:
    brain_names = ["TennisBrain"]

    def __init__(self, num_agents=2, seed=0, episode_len=50):
        self.rng = np.random.default_rng(seed)
        self.n = num_agents
        self.brains = {"TennisBrain": SimpleNamespace(vector_action_space_size=2)}
        self.episode_len = episode_len

    def _info(self, rewards, done):
        self.state = self.rng.standard_normal((self.n, 24)).astype(np.float32) * 0.6
        return {"TennisBrain": SimpleNamespace(vector_observations=self.state, rewards=list(rewards),
                                                local_done=[done] * self.n, agents=list(range(self.n)))}

    def reset(self, train_mode=True):
        self.t = 0
        return self._info(np.zeros(self.n), False)

    def step(self, actions):
        target = np.clip(self.state[:, :2], -1, 1)
        err = ((np.asarray(actions) - target) ** 2).sum(axis=1)
        self.t += 1
        return self._info(0.1 * (1 - err / 2), self.t >= self.episode_len)

    def close(self):
        pass
