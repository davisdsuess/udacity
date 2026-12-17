"""DQN agent with experience replay, a soft-updated target network,
Double DQN targets and an optional dueling network."""
import random
from collections import deque, namedtuple

import numpy as np
import torch
import torch.nn.functional as F
import torch.optim as optim

from model import QNetwork

DEFAULTS = dict(
    buffer_size=int(1e5),  # replay buffer size
    batch_size=64,         # minibatch size
    gamma=0.99,            # discount factor
    tau=1e-3,              # soft update of target parameters
    lr=5e-4,               # learning rate
    update_every=4,        # learn every N environment steps
    double_dqn=True,       # use the online net to pick a', the target net to rate it
    dueling=True,          # dueling value/advantage heads
)

device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")


class Agent:
    """Interacts with and learns from the environment."""

    def __init__(self, state_size, action_size, seed=0, **hparams):
        self.hp = {**DEFAULTS, **hparams}
        self.state_size = state_size
        self.action_size = action_size
        random.seed(seed)

        self.qnetwork_local = QNetwork(state_size, action_size, seed, dueling=self.hp["dueling"]).to(device)
        self.qnetwork_target = QNetwork(state_size, action_size, seed, dueling=self.hp["dueling"]).to(device)
        self.qnetwork_target.load_state_dict(self.qnetwork_local.state_dict())
        self.optimizer = optim.Adam(self.qnetwork_local.parameters(), lr=self.hp["lr"])

        self.memory = ReplayBuffer(action_size, self.hp["buffer_size"], self.hp["batch_size"], seed)
        self.t_step = 0

    def step(self, state, action, reward, next_state, done):
        self.memory.add(state, action, reward, next_state, done)
        self.t_step = (self.t_step + 1) % self.hp["update_every"]
        if self.t_step == 0 and len(self.memory) > self.hp["batch_size"]:
            self.learn(self.memory.sample(), self.hp["gamma"])

    def act(self, state, eps=0.0):
        """Epsilon-greedy action for the given state."""
        if random.random() < eps:
            return random.randrange(self.action_size)
        state = torch.from_numpy(np.asarray(state, dtype=np.float32)).unsqueeze(0).to(device)
        self.qnetwork_local.eval()
        with torch.no_grad():
            action_values = self.qnetwork_local(state)
        self.qnetwork_local.train()
        return int(action_values.argmax(dim=1).item())

    def learn(self, experiences, gamma):
        states, actions, rewards, next_states, dones = experiences

        with torch.no_grad():
            if self.hp["double_dqn"]:
                best_next = self.qnetwork_local(next_states).argmax(dim=1, keepdim=True)
                q_next = self.qnetwork_target(next_states).gather(1, best_next)
            else:
                q_next = self.qnetwork_target(next_states).max(dim=1, keepdim=True)[0]
            q_targets = rewards + gamma * q_next * (1 - dones)

        q_expected = self.qnetwork_local(states).gather(1, actions)
        loss = F.mse_loss(q_expected, q_targets)
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        self.soft_update(self.qnetwork_local, self.qnetwork_target, self.hp["tau"])
        return loss.item()

    @staticmethod
    def soft_update(local_model, target_model, tau):
        """θ_target = τ·θ_local + (1 − τ)·θ_target"""
        for target_param, local_param in zip(target_model.parameters(), local_model.parameters()):
            target_param.data.copy_(tau * local_param.data + (1.0 - tau) * target_param.data)


class ReplayBuffer:
    """Fixed-size buffer of experience tuples, sampled uniformly."""

    def __init__(self, action_size, buffer_size, batch_size, seed):
        self.action_size = action_size
        self.memory = deque(maxlen=buffer_size)
        self.batch_size = batch_size
        self.experience = namedtuple("Experience", ["state", "action", "reward", "next_state", "done"])
        random.seed(seed)

    def add(self, state, action, reward, next_state, done):
        self.memory.append(self.experience(state, action, reward, next_state, done))

    def sample(self):
        experiences = random.sample(self.memory, k=self.batch_size)
        states = torch.from_numpy(np.vstack([e.state for e in experiences])).float().to(device)
        actions = torch.from_numpy(np.vstack([e.action for e in experiences])).long().to(device)
        rewards = torch.from_numpy(np.vstack([e.reward for e in experiences])).float().to(device)
        next_states = torch.from_numpy(np.vstack([e.next_state for e in experiences])).float().to(device)
        dones = torch.from_numpy(np.vstack([e.done for e in experiences]).astype(np.uint8)).float().to(device)
        return states, actions, rewards, next_states, dones

    def __len__(self):
        return len(self.memory)
