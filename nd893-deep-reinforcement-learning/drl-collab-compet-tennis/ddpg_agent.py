"""Self-play DDPG (Lillicrap et al., 2016) for the two Tennis players.

Both rackets see a mirrored, player-centric 24-dim observation, so one actor and
one critic can be shared: each player acts with the same actor, both players'
transitions go into one replay buffer, and the critic learns from all of them.
Exploration noise is scaled by a factor that decays after every episode.
"""
import copy
import random
from collections import deque, namedtuple

import numpy as np
import torch
import torch.nn.functional as F
import torch.optim as optim

from model import Actor, Critic

DEFAULTS = dict(
    buffer_size=int(1e6),
    batch_size=256,
    gamma=0.99,
    tau=2e-3,
    lr_actor=1e-4,
    lr_critic=1e-3,
    weight_decay=0.0,
    learn_every=1,        # environment steps between learning phases
    learn_updates=1,      # gradient updates per learning phase
    noise_sigma=0.2,      # Ornstein-Uhlenbeck σ
    noise_theta=0.15,     # Ornstein-Uhlenbeck θ
    noise_start=1.0,      # initial noise scale
    noise_decay=0.995,    # noise scale multiplier after each episode
    noise_min=0.05,       # lower bound of the noise scale
    grad_clip=1.0,        # max-norm clipping of the critic gradient
    actor_units=(256, 128),
    critic_units=(256, 128),
)

device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")


class Agent:
    def __init__(self, state_size, action_size, num_agents=1, seed=0, **hparams):
        self.hp = {**DEFAULTS, **hparams}
        self.state_size, self.action_size, self.num_agents = state_size, action_size, num_agents
        random.seed(seed)
        a1, a2 = self.hp["actor_units"]
        c1, c2 = self.hp["critic_units"]

        self.actor_local = Actor(state_size, action_size, seed, a1, a2).to(device)
        self.actor_target = Actor(state_size, action_size, seed, a1, a2).to(device)
        self.actor_optimizer = optim.Adam(self.actor_local.parameters(), lr=self.hp["lr_actor"])

        self.critic_local = Critic(state_size, action_size, seed, c1, c2).to(device)
        self.critic_target = Critic(state_size, action_size, seed, c1, c2).to(device)
        self.critic_optimizer = optim.Adam(self.critic_local.parameters(), lr=self.hp["lr_critic"],
                                           weight_decay=self.hp["weight_decay"])
        self.hard_update(self.actor_local, self.actor_target)
        self.hard_update(self.critic_local, self.critic_target)

        self.noise = OUNoise((num_agents, action_size), seed, theta=self.hp["noise_theta"],
                             sigma=self.hp["noise_sigma"])
        self.memory = ReplayBuffer(self.hp["buffer_size"], self.hp["batch_size"], seed)
        self.t_step = 0
        self.noise_scale = self.hp["noise_start"]

    def step(self, states, actions, rewards, next_states, dones):
        """Store one transition per player, then learn on schedule."""
        for s, a, r, ns, d in zip(states, actions, rewards, next_states, dones):
            self.memory.add(s, a, r, ns, d)
        self.t_step += 1
        if len(self.memory) > self.hp["batch_size"] and self.t_step % self.hp["learn_every"] == 0:
            for _ in range(self.hp["learn_updates"]):
                self.learn(self.memory.sample(), self.hp["gamma"])

    def act(self, states, add_noise=True):
        states = torch.from_numpy(np.asarray(states, dtype=np.float32)).to(device)
        self.actor_local.eval()
        with torch.no_grad():
            actions = self.actor_local(states).cpu().numpy()
        self.actor_local.train()
        if add_noise:
            actions += self.noise_scale * self.noise.sample()
        return np.clip(actions, -1, 1)

    def reset(self):
        self.noise.reset()

    def decay_noise(self):
        self.noise_scale = max(self.hp["noise_min"], self.noise_scale * self.hp["noise_decay"])

    def learn(self, experiences, gamma):
        states, actions, rewards, next_states, dones = experiences

        # critic: minimise (r + γ Q'(s', μ'(s')) − Q(s, a))²
        with torch.no_grad():
            q_targets_next = self.critic_target(next_states, self.actor_target(next_states))
            q_targets = rewards + gamma * q_targets_next * (1 - dones)
        q_expected = self.critic_local(states, actions)
        critic_loss = F.mse_loss(q_expected, q_targets)
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        if self.hp["grad_clip"]:
            torch.nn.utils.clip_grad_norm_(self.critic_local.parameters(), self.hp["grad_clip"])
        self.critic_optimizer.step()

        # actor: maximise Q(s, μ(s))
        actor_loss = -self.critic_local(states, self.actor_local(states)).mean()
        self.actor_optimizer.zero_grad()
        actor_loss.backward()
        self.actor_optimizer.step()

        self.soft_update(self.critic_local, self.critic_target, self.hp["tau"])
        self.soft_update(self.actor_local, self.actor_target, self.hp["tau"])
        return critic_loss.item(), actor_loss.item()

    @staticmethod
    def soft_update(local_model, target_model, tau):
        for t, l in zip(target_model.parameters(), local_model.parameters()):
            t.data.copy_(tau * l.data + (1.0 - tau) * t.data)

    @staticmethod
    def hard_update(local_model, target_model):
        target_model.load_state_dict(local_model.state_dict())


class OUNoise:
    """Ornstein-Uhlenbeck process, one independent process per player and action dimension."""

    def __init__(self, size, seed, mu=0.0, theta=0.15, sigma=0.2):
        self.size = size
        self.mu = mu * np.ones(size)
        self.theta, self.sigma = theta, sigma
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(self):
        self.state = copy.copy(self.mu)

    def sample(self):
        dx = self.theta * (self.mu - self.state) + self.sigma * self.rng.standard_normal(self.size)
        self.state = self.state + dx
        return self.state


class ReplayBuffer:
    def __init__(self, buffer_size, batch_size, seed):
        self.memory = deque(maxlen=buffer_size)
        self.batch_size = batch_size
        self.experience = namedtuple("Experience", ["state", "action", "reward", "next_state", "done"])
        random.seed(seed)

    def add(self, state, action, reward, next_state, done):
        self.memory.append(self.experience(state, action, reward, next_state, done))

    def sample(self):
        e = random.sample(self.memory, k=self.batch_size)
        states = torch.from_numpy(np.vstack([x.state for x in e])).float().to(device)
        actions = torch.from_numpy(np.vstack([x.action for x in e])).float().to(device)
        rewards = torch.from_numpy(np.vstack([x.reward for x in e])).float().to(device)
        next_states = torch.from_numpy(np.vstack([x.next_state for x in e])).float().to(device)
        dones = torch.from_numpy(np.vstack([x.done for x in e]).astype(np.uint8)).float().to(device)
        return states, actions, rewards, next_states, dones

    def __len__(self):
        return len(self.memory)
