"""Experiments for the report (Option 1: custom heuristic).

1. Win rate against the MINIMAX sample agent with fair matches, for
   - baseline: alpha-beta + iterative deepening with #my_moves - #opponent_moves
   - custom:   the same search with the territory heuristic (CustomPlayer)
   using run_match.play_matches, i.e. exactly the procedure of run_match.py -f.
2. Head-to-head custom vs baseline (fair matches).
3. Search depth: the deepest completed iterative-deepening depth per move,
   collected from the agents' self.context over a set of games.

Usage: python experiments/evaluate.py winrate|headtohead|depth [options]
"""
import argparse
import json
import os
import statistics
import sys
import time
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from isolation import Isolation, Agent, fork_get_action  # noqa: E402
from my_custom_player import CustomPlayer, BaselinePlayer  # noqa: E402
from run_match import play_matches, TEST_AGENTS  # noqa: E402
from sample_players import MinimaxPlayer  # noqa: E402

RESULTS = ROOT / "experiments" / "results"
PLAYERS = {"baseline": BaselinePlayer, "custom": CustomPlayer}


def winrate(args):
    out = {}
    for name in args.players:
        start = time.time()
        agent = Agent(PLAYERS[name], "Custom Agent")
        cli = Namespace(rounds=args.rounds, time_limit=args.time_limit, processes=args.processes,
                        debug=False, fair_matches=True)
        wins, games = play_matches(agent, TEST_AGENTS[args.opponent], cli)
        out[name] = dict(opponent=args.opponent, wins=wins, games=games, win_rate=wins / games,
                         rounds=args.rounds, time_limit_ms=args.time_limit, fair_matches=True,
                         wall_seconds=round(time.time() - start))
        print(name, out[name], flush=True)
    path = RESULTS / f"winrate_{args.opponent.lower()}_{args.time_limit}ms_{'_'.join(args.players)}.json"
    path.write_text(json.dumps(out, indent=2))


def headtohead(args):
    start = time.time()
    custom = Agent(CustomPlayer, "Custom Agent")
    baseline = Agent(BaselinePlayer, "Baseline Agent")
    cli = Namespace(rounds=args.rounds, time_limit=args.time_limit, processes=args.processes,
                    debug=False, fair_matches=True)
    wins, games = play_matches(custom, baseline, cli)
    out = dict(custom_wins=wins, games=games, custom_win_rate=wins / games, rounds=args.rounds,
               time_limit_ms=args.time_limit, fair_matches=True, wall_seconds=round(time.time() - start))
    print(out)
    (RESULTS / f"headtohead_{args.time_limit}ms.json").write_text(json.dumps(out, indent=2))


def depth(args):
    """Play games against MINIMAX and read each agent's completed depths from self.context."""
    out = {}
    for name in args.players:
        depths = []
        for g in range(args.games):
            players = [PLAYERS[name](player_id=0), MinimaxPlayer(player_id=1)]
            if g % 2:  # alternate who moves first
                players = [MinimaxPlayer(player_id=0), PLAYERS[name](player_id=1)]
            ours = 0 if g % 2 == 0 else 1
            state = Isolation()
            while not state.terminal_test():
                active = state.player()
                action = fork_get_action(state, players[active], args.time_limit)
                state = state.result(action)
            ctx = players[ours].context or {}
            depths += [d for d in ctx.get("depths", []) if d > 0]  # skip opening moves (no search)
        out[name] = dict(games=args.games, moves=len(depths), mean=round(statistics.mean(depths), 2),
                         median=statistics.median(depths), min=min(depths), max=max(depths),
                         time_limit_ms=args.time_limit)
        print(name, out[name], flush=True)
    (RESULTS / f"depth_{args.time_limit}ms.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    # Keep the platform default start method (spawn on macOS). "fork" is faster, but
    # forking from run_match's thread pool deadlocked here after ~20 games.
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=["winrate", "headtohead", "depth"])
    ap.add_argument("--players", nargs="+", default=["baseline", "custom"])
    ap.add_argument("--opponent", default="MINIMAX")
    ap.add_argument("--rounds", type=int, default=50)
    ap.add_argument("--games", type=int, default=10)
    ap.add_argument("--processes", type=int, default=2)
    ap.add_argument("--time_limit", type=int, default=150)
    args = ap.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    globals()[args.experiment](args)
