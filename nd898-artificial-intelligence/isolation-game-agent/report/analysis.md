# Knights Isolation: Custom Heuristic Report

Udacity AI Nanodegree (nd898), Project 3: Build an Adversarial Game-Playing Agent. Option 1: a custom heuristic.

## Agent

`CustomPlayer` uses **alpha-beta search with iterative deepening**. After every completed depth it puts the best root move on the queue, and the best move of the previous iteration is searched first. The search stops 15 ms before the deadline. The opening move goes to the open cell closest to the centre.

The baseline (`BaselinePlayer`, also in `my_custom_player.py`) is **the same agent with the lecture heuristic** `#my_moves − #opponent_moves`. The only difference between the two agents is the evaluation function, so the experiment measures the heuristic alone.

## Experiment

All runs use `run_match.play_matches`, the procedure of `run_match.py -f`: **fair matches**, 50 rounds = 200 games per row, 150 ms per move. Two parallel processes ran per experiment, and the four experiments ran at the same time, so baseline and custom faced the same machine load. The script is `experiments/evaluate.py`, and the results are in `experiments/results/`. "Normal games" are the first 100 games. "Fair games" replay each of them with the first two moves kept and the players swapped.

{{CHART}}

{{TABLE_WINRATE}}

**Search depth.** Completed iterative-deepening depth per move, recorded in `self.context` over 20 games against MINIMAX per agent (opening moves without search excluded):

{{TABLE_DEPTH}}

**Results.**

- Against the MINIMAX sample agent, the custom heuristic wins 96.5 % of the games and the baseline 92.5 %. Both are near the ceiling, so this comparison separates them only weakly (two-proportion z-test p ≈ 0.08).
- The direct match is clearer: with identical search, the territory heuristic beats the lecture heuristic in **132 of 200 games (66 %, 95 % CI 59–72 %)**, far from a 50/50 split (p < 0.001).
- The advantage is largest in the normal games (78 of 100). In the fair replays, which start from the same first two moves with the players swapped, it shrinks to 54 of 100. Part of the advantage therefore depends on the opening position, but the custom agent also wins the majority of the replays.

## Questions

**What features of the game does your heuristic incorporate, and why do you think those features matter in evaluating states during search?**

The score is `2 × territory + (my_moves − opponent_moves) + 0.25 × centre bonus` (the centre bonus only applies in the first 20 plies).

- **Territory (main feature).** A breadth-first search over knight moves on the open cells runs from both players, up to 3 moves deep. The heuristic counts the cells each player can reach strictly before the opponent and takes the difference. Knights Isolation is decided when the board splits into regions and one player runs out of moves. Counting the cells a player "owns" looks a few moves ahead and estimates who will have more room once that happens, while the move count only looks one move ahead. It also captures cells that both players could reach but one reaches first, which neither move count sees.
- **Mobility.** The difference in immediate moves breaks ties and matters most at the end, when regions are small.
- **Centre bonus.** Early in the game, a knight near the centre has up to eight moves, while one on an edge or corner has only two to four. Staying central keeps options open until the board starts to split.

**Analyze the search depth your agent achieves using your custom heuristic. Does search speed matter more or less than accuracy to the performance of your heuristic?**

The territory heuristic is more expensive: each evaluation runs two small BFS searches instead of counting two move lists. Within the 150 ms limit, the custom agent therefore completes a median depth of **8 plies**, against **10** for the baseline (mean 14.3 vs. 15.7, where the late game, which both agents search to the end, raises the mean). Even two plies shallower, it beats the baseline in 66 % of direct games and wins more often against MINIMAX. In this game, **accuracy matters more than speed**: a better estimate of who controls more of the board outweighs the extra two plies the cheap heuristic buys. Two extra plies mostly add positions in which the board has not yet split. There, counting moves says little about the outcome, while territory already shows which side will be cut off.
