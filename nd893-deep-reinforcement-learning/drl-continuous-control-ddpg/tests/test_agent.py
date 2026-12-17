import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ddpg_agent import Agent, OUNoise  # noqa: E402
from fake_env import FakeReacherEnv  # noqa: E402
from train import ddpg, run_greedy  # noqa: E402


def test_actor_output_bounds_and_shapes():
    agent = Agent(33, 4, num_agents=3)
    a = agent.act(np.random.randn(3, 33) * 10)
    assert a.shape == (3, 4) and np.all(np.abs(a) <= 1)


def test_ou_noise_is_mean_reverting():
    n = OUNoise((1000, 4), seed=0)
    for _ in range(200):
        x = n.sample()
    assert abs(x.mean()) < 0.05 and 0.1 < x.std() < 0.6


def test_learns_fake_task(tmp_path):
    env = FakeReacherEnv(num_agents=4, seed=0)
    # small, fast settings for the stand-in task (the Reacher defaults learn too slowly for a unit test)
    agent = Agent(33, 4, num_agents=4, seed=0, learn_every=2, learn_updates=2, batch_size=64,
                  lr_actor=1e-4, lr_critic=1e-3, noise_sigma=0.2, actor_units=(256, 128), critic_units=(256, 128))
    random_score = np.mean(run_greedy(env, Agent(33, 4, num_agents=4, seed=1), "ReacherBrain", 3))
    scores, _ = ddpg(env, agent, "ReacherBrain", n_episodes=60, max_t=50,
                     actor_path=str(tmp_path / "a.pth"), critic_path=str(tmp_path / "c.pth"))
    trained = np.mean(run_greedy(env, agent, "ReacherBrain", 3))
    # a perfect policy scores 5.0 per episode (50 steps x 0.1)
    assert trained > 4.0 and trained > random_score + 0.5, (random_score, trained)
