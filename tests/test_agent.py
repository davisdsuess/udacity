import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ddpg_agent import Agent  # noqa: E402
from fake_env import FakeTennisEnv  # noqa: E402
from train import run_greedy, train  # noqa: E402


def test_noise_decays_to_floor():
    agent = Agent(24, 2, num_agents=2, noise_decay=0.5, noise_min=0.1)
    for _ in range(10):
        agent.decay_noise()
    assert agent.noise_scale == 0.1


def test_actions_bounded():
    a = Agent(24, 2, num_agents=2).act(np.random.randn(2, 24) * 10)
    assert a.shape == (2, 2) and np.all(np.abs(a) <= 1)


def test_learns_fake_task(tmp_path):
    env = FakeTennisEnv(num_agents=2, seed=0)
    agent = Agent(24, 2, num_agents=2, seed=0, batch_size=64, noise_decay=0.95)
    before = np.mean(run_greedy(env, Agent(24, 2, num_agents=2, seed=1), "TennisBrain", 3))
    train(env, agent, "TennisBrain", n_episodes=60, max_t=50, actor_path=str(tmp_path / "a.pth"),
          critic_path=str(tmp_path / "c.pth"), log_every=1000)
    after = np.mean(run_greedy(env, agent, "TennisBrain", 3))
    assert after > 4.0 and after > before + 0.3, (before, after)
