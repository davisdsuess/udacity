"""Train (or watch) a DQN agent in the Unity Banana environment.

Examples
--------
    python train.py --env envs/Banana_Linux_NoVis/Banana.x86_64
    python train.py --env envs/Banana.app --watch --checkpoint checkpoint.pth
"""
import argparse
import csv
import json
import time
from collections import deque

import numpy as np
import torch

from dqn_agent import DEFAULTS, Agent

SOLVED_SCORE = 13.0
WINDOW = 100


def dqn(env, agent, brain_name, n_episodes=2000, max_t=1000, eps_start=1.0, eps_end=0.01,
        eps_decay=0.995, checkpoint="checkpoint.pth", stop_when_solved=True, target=SOLVED_SCORE):
    """Run the training loop and return (scores, episode at which the 100-episode mean first reached +13)."""
    scores = []
    window = deque(maxlen=WINDOW)
    eps = eps_start
    solved_at = None
    best_mean = -np.inf
    t0 = time.time()
    for i_episode in range(1, n_episodes + 1):
        env_info = env.reset(train_mode=True)[brain_name]
        state = env_info.vector_observations[0]
        score = 0.0
        for _ in range(max_t):
            action = agent.act(state, eps)
            env_info = env.step(action)[brain_name]
            next_state = env_info.vector_observations[0]
            reward = env_info.rewards[0]
            done = env_info.local_done[0]
            agent.step(state, action, reward, next_state, done)
            state = next_state
            score += reward
            if done:
                break
        scores.append(score)
        window.append(score)
        eps = max(eps_end, eps_decay * eps)
        mean = float(np.mean(window))
        print(f"\rEpisode {i_episode}\tAverage Score: {mean:.2f}\teps {eps:.3f}", end="")
        if i_episode % 100 == 0:
            print(f"\rEpisode {i_episode}\tAverage Score: {mean:.2f}\t({time.time() - t0:.0f}s)")
        if len(window) == WINDOW and mean >= target and solved_at is None:
            solved_at = i_episode
            print(f"\nEnvironment solved in {i_episode - WINDOW:d} episodes "
                  f"(episode {i_episode}, average score {mean:.2f})")
        if len(window) == WINDOW and mean > best_mean and solved_at is not None:
            best_mean = mean
            torch.save(agent.qnetwork_local.state_dict(), checkpoint)
        if solved_at is not None and stop_when_solved:
            break
    return scores, solved_at


def watch(env, agent, brain_name, episodes=5):
    scores = []
    for _ in range(episodes):
        env_info = env.reset(train_mode=False)[brain_name]
        state, score = env_info.vector_observations[0], 0.0
        while True:
            env_info = env.step(agent.act(state, eps=0.0))[brain_name]
            state, score = env_info.vector_observations[0], score + env_info.rewards[0]
            if env_info.local_done[0]:
                break
        scores.append(score)
        print(f"score {score:.0f}")
    return scores


def evaluate(env, agent, brain_name, episodes=100):
    """Greedy evaluation of a trained agent over `episodes` episodes in fast (train) mode."""
    scores = []
    for _ in range(episodes):
        env_info = env.reset(train_mode=True)[brain_name]
        state, score = env_info.vector_observations[0], 0.0
        while True:
            env_info = env.step(agent.act(state, eps=0.0))[brain_name]
            state, score = env_info.vector_observations[0], score + env_info.rewards[0]
            if env_info.local_done[0]:
                break
        scores.append(score)
    return scores


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env", required=True, help="path to the Banana Unity build")
    p.add_argument("--episodes", type=int, default=2000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--checkpoint", default="checkpoint.pth")
    p.add_argument("--scores", default="scores.csv")
    p.add_argument("--keep-training", action="store_true",
                   help="keep training after the +13 threshold is reached (best 100-episode mean is saved)")
    p.add_argument("--no-double", action="store_true", help="vanilla DQN target instead of Double DQN")
    p.add_argument("--no-dueling", action="store_true", help="plain Q-network instead of a dueling one")
    p.add_argument("--watch", action="store_true", help="load --checkpoint and play 5 episodes at normal speed")
    p.add_argument("--evaluate", type=int, default=0, metavar="N",
                   help="load --checkpoint and report the greedy mean score over N episodes")
    args = p.parse_args()

    from unityagents import UnityEnvironment  # imported late so --help works without it

    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    env = UnityEnvironment(file_name=args.env, seed=args.seed, no_graphics=not args.watch)
    brain_name = env.brain_names[0]
    brain = env.brains[brain_name]
    state_size = env.reset(train_mode=True)[brain_name].vector_observations.shape[1]
    action_size = brain.vector_action_space_size
    agent = Agent(state_size, action_size, seed=args.seed,
                  double_dqn=not args.no_double, dueling=not args.no_dueling)
    try:
        if args.watch or args.evaluate:
            agent.qnetwork_local.load_state_dict(torch.load(args.checkpoint, map_location="cpu"))
            if args.watch:
                watch(env, agent, brain_name)
            else:
                s = evaluate(env, agent, brain_name, args.evaluate)
                print(json.dumps({"episodes": len(s), "mean": float(np.mean(s)), "min": float(np.min(s)),
                                  "max": float(np.max(s))}))
            return
        print("hyperparameters:", json.dumps({**DEFAULTS, **agent.hp}))
        scores, solved_at = dqn(env, agent, brain_name, n_episodes=args.episodes, checkpoint=args.checkpoint,
                                stop_when_solved=not args.keep_training)
        with open(args.scores, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["episode", "score"])
            w.writerows(enumerate(scores, start=1))
        print(json.dumps({"episodes_run": len(scores), "solved_at_episode": solved_at,
                          "episodes_to_solve": None if solved_at is None else solved_at - WINDOW}))
    finally:
        env.close()


if __name__ == "__main__":
    main()
