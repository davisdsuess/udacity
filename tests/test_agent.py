import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dqn_agent import Agent  # noqa: E402
from fake_env import FakeBananaEnv  # noqa: E402
from model import QNetwork  # noqa: E402
from train import dqn, evaluate  # noqa: E402


def test_dueling_shapes_and_mean_zero_advantage():
    net = QNetwork(37, 4, dueling=True)
    q = net(torch.randn(5, 37))
    assert q.shape == (5, 4)
    x = torch.relu(net.fc2(torch.relu(net.fc1(torch.randn(3, 37)))))
    a = net.advantage(x)
    assert torch.allclose((a - a.mean(1, keepdim=True)).mean(1), torch.zeros(3), atol=1e-6)


def test_soft_update_interpolates():
    a = QNetwork(37, 4, seed=1)
    b = QNetwork(37, 4, seed=2)
    before = b.fc1.weight.detach().clone()
    Agent.soft_update(a, b, 0.25)
    assert torch.allclose(b.fc1.weight, 0.25 * a.fc1.weight + 0.75 * before)


def test_learns_fake_task_and_saves_checkpoint(tmp_path):
    env = FakeBananaEnv(seed=0)
    agent = Agent(37, 4, seed=0)
    ckpt = tmp_path / "ckpt.pth"
    # random play scores ~ 300*(0.25*1 - 0.75*0.1) = 52.5; a perfect policy scores 300
    scores, solved_at = dqn(env, agent, "BananaBrain", n_episodes=250, eps_decay=0.97,
                            checkpoint=str(ckpt), target=200.0)
    assert solved_at is not None, f"last mean {np.mean(scores[-100:]):.1f}"
    assert ckpt.exists()
    agent.qnetwork_local.load_state_dict(torch.load(ckpt))
    assert np.mean(evaluate(env, agent, "BananaBrain", episodes=5)) > 200
