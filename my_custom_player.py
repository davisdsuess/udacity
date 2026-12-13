import time

from sample_players import DataPlayer

from isolation.isolation import Action, _WIDTH, _HEIGHT

# Board geometry of knight's Isolation: an 11 x 9 grid stored in a bitboard with
# two padding bits after every row (see isolation/isolation.py).
_ROW = _WIDTH + 2
_CELLS = [r * _ROW + c for r in range(_HEIGHT) for c in range(_WIDTH)]
_CELL_SET = set(_CELLS)
# Knight neighbours of every real cell, computed once (padding cells excluded).
_NEIGHBOURS = {cell: tuple(cell + a for a in Action if (cell + a) in _CELL_SET) for cell in _CELLS}
_CENTER = ((_WIDTH - 1) / 2, (_HEIGHT - 1) / 2)
_DIST_TO_CENTER = {cell: abs(cell % _ROW - _CENTER[0]) + abs(cell // _ROW - _CENTER[1]) for cell in _CELLS}

_INF = float("inf")


class SearchTimeout(Exception):
    """Raised internally to unwind the search when the move budget is spent."""


class CustomPlayer(DataPlayer):
    """ Knight's Isolation agent: alpha-beta search with iterative deepening and
    a custom "territory" evaluation function.

    Search
        Alpha-beta minimax with iterative deepening. After every completed depth
        the best root move is sent with self.queue.put(), so a move is always
        available when the time limit cuts the search off. The best move of the
        previous iteration is searched first (move ordering), which makes alpha-
        beta prune more.

    Evaluation (score)
        The territory heuristic runs a breadth-first search over knight moves on
        the open cells for both players (bounded to TERRITORY_DEPTH moves) and
        counts the cells each player reaches strictly before the opponent. This
        approximates which part of the board each knight "owns" once the board
        starts to split, which matters more than the number of moves available
        right now. Ties are broken with the mobility difference and, early in the
        game, a small bonus for staying near the centre of the board.

    **********************************************************************
    NOTES:
    - The test cases will NOT be run on a machine with GPU access, nor be
      suitable for using any other machine learning techniques.

    - You can pass state forward to your agent on the next turn by assigning
      any pickleable object to the self.context attribute.
    **********************************************************************
    """
    TERRITORY_DEPTH = 3     # knight moves explored by the territory BFS
    MAX_DEPTH = 60          # hard stop for iterative deepening
    DEFAULT_TIME_LIMIT = 0.150  # seconds, used if the queue does not expose its deadline
    SAFETY_MARGIN = 0.015       # stop searching this long before the deadline

    def get_action(self, state):
        """ Employ an adversarial search technique to choose an action
        available in the current state calls self.queue.put(ACTION) at least

        This method must call self.queue.put(ACTION) at least once, and may
        call it as many times as you want; the caller will be responsible
        for cutting off the function after the search time limit has expired.
        """
        actions = state.actions()
        if not actions:
            # Terminal state: there is no legal move, but the caller still expects
            # something on the queue, so return None instead of timing out.
            self.queue.put(None)
            return

        # Opening move on an empty board (or first move of player 2): take the
        # open cell closest to the centre; no search is needed for this.
        if state.locs[self.player_id] is None:
            self.queue.put(min(actions, key=lambda a: (_DIST_TO_CENTER[a], a)))
            return

        self._deadline = self._search_deadline()
        best = actions[0]
        self._record(depth=0, move=best)
        self.queue.put(best)
        try:
            for depth in range(1, self.MAX_DEPTH + 1):
                best = self.alpha_beta(state, depth, first=best)
                self._record(depth=depth, move=best)
                self.queue.put(best)
                if depth >= self._remaining_plies(state):
                    break  # deeper search cannot change the result
        except SearchTimeout:
            pass  # the best move of the last completed depth is already queued

    def _search_deadline(self):
        # The TimedQueue keeps its stop time in a private attribute; use it when
        # present so the agent also adapts to other time limits (-t flag).
        stop = getattr(self.queue, "_TimedQueue__stop_time", None)
        if not stop:
            stop = time.perf_counter() + self.DEFAULT_TIME_LIMIT
        return stop - self.SAFETY_MARGIN

    def _check_time(self):
        if time.perf_counter() > self._deadline:
            raise SearchTimeout()

    # ------------------------------------------------------------------ search
    def alpha_beta(self, state, depth, first=None):
        """ Return the best root move found with a depth-limited alpha-beta search """
        alpha, beta = -_INF, _INF
        best_move, best_value = None, -_INF
        for action in self._ordered(state.actions(), first):
            value = self._min_value(state.result(action), depth - 1, alpha, beta)
            if best_move is None or value > best_value:
                best_move, best_value = action, value
            alpha = max(alpha, best_value)
        return best_move

    def _max_value(self, state, depth, alpha, beta):
        self._check_time()
        if state.terminal_test():
            return state.utility(self.player_id)
        if depth <= 0:
            return self.score(state)
        value = -_INF
        for action in state.actions():
            value = max(value, self._min_value(state.result(action), depth - 1, alpha, beta))
            if value >= beta:
                return value
            alpha = max(alpha, value)
        return value

    def _min_value(self, state, depth, alpha, beta):
        self._check_time()
        if state.terminal_test():
            return state.utility(self.player_id)
        if depth <= 0:
            return self.score(state)
        value = _INF
        for action in state.actions():
            value = min(value, self._max_value(state.result(action), depth - 1, alpha, beta))
            if value <= alpha:
                return value
            beta = min(beta, value)
        return value

    @staticmethod
    def _ordered(actions, first):
        if first in actions:
            return [first] + [a for a in actions if a != first]
        return actions

    @staticmethod
    def _remaining_plies(state):
        # upper bound on the number of plies left in the game
        return bin(state.board).count("1")

    def _record(self, depth, move):
        """ Keep the deepest completed search depth of each turn in self.context
        (used by experiments/ to report the search depth; not needed for play). """
        if not isinstance(self.context, dict):
            self.context = {"depths": []}
        depths = self.context["depths"]
        if depth == 0 or not depths:
            depths.append(depth)
        else:
            depths[-1] = depth

    # -------------------------------------------------------------- heuristic
    def score(self, state):
        own_loc = state.locs[self.player_id]
        opp_loc = state.locs[1 - self.player_id]
        board = state.board
        own_dist = _knight_distances(board, own_loc, self.TERRITORY_DEPTH)
        opp_dist = _knight_distances(board, opp_loc, self.TERRITORY_DEPTH)

        territory = 0
        for cell, d in own_dist.items():
            if d < opp_dist.get(cell, _INF):
                territory += 1
        for cell, d in opp_dist.items():
            if d < own_dist.get(cell, _INF):
                territory -= 1

        own_moves = sum(1 for c in _NEIGHBOURS.get(own_loc, ()) if board & (1 << c))
        opp_moves = sum(1 for c in _NEIGHBOURS.get(opp_loc, ()) if board & (1 << c))
        centre = 0.0
        if state.ply_count < 20:
            centre = _DIST_TO_CENTER.get(opp_loc, 0) - _DIST_TO_CENTER.get(own_loc, 0)
        return 2.0 * territory + (own_moves - opp_moves) + 0.25 * centre


class BaselinePlayer(CustomPlayer):
    """ Same search as CustomPlayer, but with the lecture heuristic
    #my_moves - #opponent_moves. Used only as the experiment baseline. """
    def score(self, state):
        own_loc = state.locs[self.player_id]
        opp_loc = state.locs[1 - self.player_id]
        return len(state.liberties(own_loc)) - len(state.liberties(opp_loc))


def _knight_distances(board, start, max_depth):
    """ Breadth-first search over knight moves on open cells.

    Returns a dict {cell: number of knight moves from start} for every open
    cell reachable within max_depth moves (the start cell itself is blocked,
    because the knight stands on it, and is not included).
    """
    if start is None:
        return {}
    dist = {}
    frontier = [start]
    for d in range(1, max_depth + 1):
        nxt = []
        for cell in frontier:
            for n in _NEIGHBOURS.get(cell, ()):
                if n not in dist and board & (1 << n):
                    dist[n] = d
                    nxt.append(n)
        if not nxt:
            break
        frontier = nxt
    return dist
