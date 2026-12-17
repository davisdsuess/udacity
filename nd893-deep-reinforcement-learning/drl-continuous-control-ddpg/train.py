"""Train (or watch) a DDPG agent in the Unity Reacher environment (version 2: 20 arms).

Examples
--------
    python train.py --env envs/Reacher_Linux_NoVis/Reacher.x86_64
    python train.py --env envs/Reacher.app --watch
"""
import argparse
import csv
import json
import time
from collections import deque

import numpy as np
import torch

from ddpg_agent import Agent

SOLVED_SCORE = 30.0
WINDOW = 100


def ddpg(env, agent, brain_name, n_episodes=500, max_t=1000, actor_path="checkpoint_actor.pth",
         critic_path="checkpoint_critic.pth", stop_when_solved=True, target=SOLVED_SCORE):
    """Each episode's score is the mean over all arms of their undiscounted returns.
    Returns (scores, episode at which the mean of the last 100 episode scores first reached the target)."""
    scores, window = [], deque(maxlen=WINDOW)
    solved_at, best_mean, t0 = None, -np.inf, time.time()
    for i_episode in range(1, n_episodes + 1):
        env_info = env.reset(train_mode=True)[brain_name]
        states = env_info.vector_observations
        agent.reset()
        ep_scores = np.zeros(len(env_info.agents))
        for _ in range(max_t):
            actions = agent.act(states)
            env_info = env.step(actions)[brain_name]
            next_states, rewards, dones = env_info.vector_observations, env_info.rewards, env_info.local_done
            agent.step(states, actions, rewards, next_states, dones)
            states = next_states
            ep_scores += rewards
            if np.any(dones):
                break
        score = float(np.mean(ep_scores))
        scores.append(score)
        window.append(score)
        mean = float(np.mean(window))
        print(f"Episode {i_episode}\tscore {score:.2f}\tavg100 {mean:.2f}\t"
              f"min/max arm {ep_scores.min():.1f}/{ep_scores.max():.1f}\t({time.time() - t0:.0f}s)", flush=True)
        if len(window) == WINDOW and mean >= target and solved_at is None:
            solved_at = i_episode
            print(f"Environment solved in {i_episode - WINDOW} episodes "
                  f"(episode {i_episode}, average score {mean:.2f})", flush=True)
        if solved_at is not None and mean > best_mean:
            best_mean = mean
            torch.save(agent.actor_local.state_dict(), actor_path)
            torch.save(agent.critic_local.state_dict(), critic_path)
        if solved_at is not None and stop_when_solved:
            break
    return scores, solved_at


def run_greedy(env, agent, brain_name, episodes, train_mode=True):
    scores = []
    for _ in range(episodes):
        env_info = env.reset(train_mode=train_mode)[brain_name]
        states = env_info.vector_observations
        ep = np.zeros(len(env_info.agents))
        while True:
            env_info = env.step(agent.act(states, add_noise=False))[brain_name]
            states, ep = env_info.vector_observations, ep + env_info.rewards
            if np.any(env_info.local_done):
                break
        scores.append(float(np.mean(ep)))
    return scores


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env", required=True, help="path to the Reacher Unity build (20-arm version)")
    p.add_argument("--episodes", type=int, default=500)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--actor", default="checkpoint_actor.pth")
    p.add_argument("--critic", default="checkpoint_critic.pth")
    p.add_argument("--scores", default="scores.csv")
    p.add_argument("--keep-training", action="store_true")
    p.add_argument("--set", default="{}", metavar="JSON",
                   help='override agent hyperparameters, e.g. \'{"lr_actor": 1e-3, "noise_sigma": 0.1}\'')
    p.add_argument("--watch", action="store_true", help="load --actor and play 1 episode at normal speed")
    p.add_argument("--evaluate", type=int, default=0, metavar="N",
                   help="load --actor and report the greedy mean score over N episodes")
    args = p.parse_args()

    from unityagents import UnityEnvironment

    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    env = UnityEnvironment(file_name=args.env, seed=args.seed, no_graphics=not args.watch)
    brain_name = env.brain_names[0]
    brain = env.brains[brain_name]
    env_info = env.reset(train_mode=True)[brain_name]
    num_agents = len(env_info.agents)
    state_size = env_info.vector_observations.shape[1]
    action_size = brain.vector_action_space_size
    print(f"arms {num_agents}, state {state_size}, action {action_size}")
    agent = Agent(state_size, action_size, num_agents=num_agents, seed=args.seed, **json.loads(args.set))
    try:
        if args.watch or args.evaluate:
            agent.actor_local.load_state_dict(torch.load(args.actor, map_location="cpu"))
            s = run_greedy(env, agent, brain_name, 1 if args.watch else args.evaluate, train_mode=not args.watch)
            print(json.dumps({"episodes": len(s), "mean": float(np.mean(s)), "min": float(np.min(s)),
                              "max": float(np.max(s))}))
            return
        print("hyperparameters:", json.dumps(agent.hp))
        scores, solved_at = ddpg(env, agent, brain_name, n_episodes=args.episodes, actor_path=args.actor,
                                 critic_path=args.critic, stop_when_solved=not args.keep_training)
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
