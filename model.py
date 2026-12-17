"""Q-network architectures for the Banana navigation agent."""
import torch
import torch.nn as nn
import torch.nn.functional as F


class QNetwork(nn.Module):
    """Maps a 37-dim state to one Q-value per action.

    With ``dueling=True`` the last hidden layer feeds two heads, a state value
    V(s) and action advantages A(s, a), combined as
    Q(s, a) = V(s) + A(s, a) - mean_a' A(s, a')  (Wang et al., 2016).
    """

    def __init__(self, state_size, action_size, seed=0, fc1_units=128, fc2_units=64, dueling=True):
        super().__init__()
        torch.manual_seed(seed)
        self.dueling = dueling
        self.fc1 = nn.Linear(state_size, fc1_units)
        self.fc2 = nn.Linear(fc1_units, fc2_units)
        if dueling:
            self.value = nn.Linear(fc2_units, 1)
            self.advantage = nn.Linear(fc2_units, action_size)
        else:
            self.out = nn.Linear(fc2_units, action_size)

    def forward(self, state):
        x = F.relu(self.fc1(state))
        x = F.relu(self.fc2(x))
        if not self.dueling:
            return self.out(x)
        value = self.value(x)
        advantage = self.advantage(x)
        return value + advantage - advantage.mean(dim=1, keepdim=True)
