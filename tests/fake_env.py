"""Tiny stand-in for unityagents.UnityEnvironment, used only by the tests.

Each state is 37 random numbers; the action whose index equals argmax(state[:4])
earns +1, any other action -0.1. An episode lasts 300 steps like Banana, so the
interface (reset/step/BrainInfo fields) matches what train.py expects.
"""
from types import SimpleNamespace

import numpy as np


class FakeBananaEnv:
    brain_names = ["BananaBrain"]

    def __init__(self, seed=0, episode_len=300):
        self.rng = np.random.default_rng(seed)
        self.brains = {"BananaBrain": SimpleNamespace(vector_action_space_size=4)}
        self.episode_len = episode_len

    def _info(self, reward=0.0, done=False):
        self.state = self.rng.standard_normal(37).astype(np.float32)
        return {"BananaBrain": SimpleNamespace(vector_observations=self.state[None, :], rewards=[reward],
                                               local_done=[done], agents=[0])}

    def reset(self, train_mode=True):
        self.t = 0
        return self._info()

    def step(self, action):
        reward = 1.0 if int(action) == int(np.argmax(self.state[:4])) else -0.1
        self.t += 1
        return self._info(reward, self.t >= self.episode_len)

    def close(self):
        pass
