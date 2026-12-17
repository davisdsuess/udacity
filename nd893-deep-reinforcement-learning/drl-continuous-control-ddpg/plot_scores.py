"""Plot the per-episode scores in scores.csv with their 100-episode moving average."""
import argparse
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

TARGET = 30.0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scores", default="scores.csv")
    p.add_argument("--out", default="scores.png")
    args = p.parse_args()
    with open(args.scores) as f:
        scores = np.array([float(r["score"]) for r in csv.DictReader(f)])
    episodes = np.arange(1, len(scores) + 1)
    avg = np.array([scores[max(0, i - 99):i + 1].mean() for i in range(len(scores))])
    full = np.arange(len(scores)) >= 99
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(episodes, scores, color="#9db4d0", lw=0.8, label="score per episode")
    ax.plot(episodes[full], avg[full], color="#1f4e8c", lw=2, label="mean of last 100 episodes")
    ax.axhline(TARGET, color="#c0392b", ls="--", lw=1.2, label=f"target +{TARGET:g}")
    solved = np.flatnonzero(full & (avg >= TARGET))
    if solved.size:
        e = solved[0] + 1
        ax.axvline(e, color="#555", ls=":", lw=1)
        # the early episodes score near zero, so the text goes into that empty area with an arrow
        ax.annotate(f"solved at episode {e}\n= {e - 100} episodes + the 100-episode window", xy=(e, TARGET),
                    xytext=(0.04, 0.45), textcoords="axes fraction", fontsize=9,
                    arrowprops=dict(arrowstyle="->", color="#555", lw=0.8))
    ax.set_xlabel("episode")
    ax.set_ylabel("score")
    ax.set_title("Reacher (20 arms) – DDPG")
    ax.legend(loc="upper left", frameon=False)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.out, dpi=120)
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
