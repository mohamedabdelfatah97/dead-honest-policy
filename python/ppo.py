"""PPO for an agent with or without memory. Tables are always turn x game."""
import numpy as np
import torch
from torch import nn

settings = {
    "updates": 60,           # how often we learn
    "games": 2048,           # games played before each update
    "learning_rate": 0.001,  # falls to a tenth of this
    "clip": 0.2,             # how far one update may change the policy
    "passes": 3,             # how often each batch of games is reused
    "parts": 4,              # each pass is split into this many groups of games
    "gamma": 1.0,            # a win counts the same whenever it comes
    "gae_lambda": 0.95,      # balances noise and bias when judging actions
    "entropy": 0.02,         # bonus for trying different things, falls to a quarter
    "max_gradient": 0.5,     # prevents sudden jumps
    "pull": 0.2,             # how strongly a player is held close to an older copy of itself
}


class Network(nn.Module):
    """One layer of 64, then a second one. With memory, the second one is a GRU."""

    def __init__(self, inputs, outputs, memory):
        super().__init__()
        self.memory = memory
        self.first = nn.Linear(inputs, 64)
        self.second = nn.GRU(64, 64) if memory else nn.Linear(64, 64)
        self.last = nn.Linear(64, outputs)

    def forward(self, view, state=None):
        """Without a state, the GRU starts empty, as at the start of a game."""
        x = torch.tanh(self.first(view))
        if self.memory:
            x, state = self.second(x, state)
        else:
            x = torch.tanh(self.second(x))
        return self.last(x), state


class Agent(nn.Module):
    """The policy chooses. The value network guesses how the game will end.

    With value_view, the value network sees that many numbers from "everything" instead.
    The policy never does.
    """

    def __init__(self, view_size, actions, memory, value_view=None):
        super().__init__()
        self.policy = Network(view_size, actions, memory)
        self.value = Network(value_view or view_size, 1, memory)
        self.value_sees = "everything" if value_view else "view"


def choices(scores, legal):
    """The chance of each action. Illegal ones get chance 0."""
    return torch.distributions.Categorical(logits=scores.masked_fill(~legal, -torch.inf))


def judge(data):
    """GAE: was each action better or worse than the value network expected?"""
    advantage = torch.zeros_like(data["value"])
    later = torch.zeros_like(data["value"][0])
    next_value = torch.zeros_like(later)
    for t in reversed(range(len(advantage))):
        running = data["running"][t].float()
        surprise = data["reward"][t] + settings["gamma"] * next_value - data["value"][t]
        later = running * (surprise + settings["gamma"] * settings["gae_lambda"] * later)
        next_value = running * data["value"][t]
        advantage[t] = later
    return advantage, advantage + data["value"]


def learn(agent, optimizer, data, left, older=None):
    """One PPO update. left falls from 1 to 0 during training.

    older is an older copy of the policy. If given, moving far away from it costs something.
    """
    optimizer.param_groups[0]["lr"] = settings["learning_rate"] * (0.1 + 0.9 * left)
    entropy_bonus = settings["entropy"] * (0.25 + 0.75 * left)

    with torch.no_grad():
        data["value"] = agent.value(data[agent.value_sees])[0].squeeze(-1)
        advantage, target = judge(data)
        if older is not None:                            # what the older copy would have done
            before = choices(older(data["view"])[0], data["legal"]).logits.masked_fill(~data["legal"], 0)
        kept = advantage[data["running"]]                # finished games don't count
        advantage = (advantage - kept.mean()) / (kept.std() + 1e-8)

    log = []
    for _ in range(settings["passes"]):
        # Split by game, never by turn, so the memory always sees a game from its start.
        for games in torch.randperm(advantage.shape[1]).to(advantage.device).chunk(settings["parts"]):
            view, keep = data["view"][:, games], data["running"][:, games]
            now = choices(agent.policy(view)[0], data["legal"][:, games])
            change = (now.log_prob(data["action"][:, games]) - data["chance"][:, games]).exp()[keep]
            better = advantage[:, games][keep]
            small = change.clamp(1 - settings["clip"], 1 + settings["clip"])
            policy_loss = -torch.min(change * better, small * better).mean()
            value_loss = (agent.value(data[agent.value_sees][:, games])[0].squeeze(-1) - target[:, games])[keep].square().mean()
            entropy = now.entropy()[keep].mean()
            loss = policy_loss + 0.5 * value_loss - entropy_bonus * entropy
            if older is not None:                        # KL: how different the two have become
                after = now.logits.masked_fill(~data["legal"][:, games], 0)
                different = (now.probs * (after - before[:, games])).sum(-1)[keep].mean()
                loss = loss + settings["pull"] * different

            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(agent.parameters(), settings["max_gradient"])
            optimizer.step()
            log.append([policy_loss.item(), value_loss.item(), entropy.item()])
    return np.mean(log, axis=0)
