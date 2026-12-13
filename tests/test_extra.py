"""Extra checks beyond the starter tests, aimed at the hidden Project Assistant suite."""
import unittest

import solution
from utils import boxes, grid2values

DIAG_GRID = '2.............62....1....7...6..8...3...9...7...6..4...4....8....52.............3'


def is_valid_diagonal_solution(values):
    if any(len(values[b]) != 1 for b in boxes):
        return False
    return all(sorted(values[b] for b in unit) == list('123456789')
               for unit in solution.unitlist)


class TestUnits(unittest.TestCase):
    def test_unitlist_has_both_diagonals(self):
        self.assertEqual(len(solution.unitlist), 29)
        self.assertIn(['A1', 'B2', 'C3', 'D4', 'E5', 'F6', 'G7', 'H8', 'I9'], solution.unitlist)
        self.assertIn(['A9', 'B8', 'C7', 'D6', 'E5', 'F4', 'G3', 'H2', 'I1'], solution.unitlist)

    def test_peer_counts(self):
        # off-diagonal box: 20 peers; one diagonal: 26; centre (both diagonals): 32
        self.assertEqual(len(solution.peers['A2']), 20)
        self.assertEqual(len(solution.peers['A1']), 26)
        self.assertEqual(len(solution.peers['E5']), 32)


class TestNakedTwinsExtra(unittest.TestCase):
    def test_does_not_mutate_input(self):
        before = dict(solution.grid2values(DIAG_GRID))
        before.update({'A2': '13', 'A3': '13'})
        snapshot = dict(before)
        solution.naked_twins(before)
        self.assertEqual(before, snapshot)

    def test_processes_all_pairs_from_original_input(self):
        # Two independent pairs in row A: eliminating one must not hide the other.
        values = {b: '123456789' for b in boxes}
        values.update({'A2': '13', 'A3': '13', 'A5': '45', 'A6': '45', 'A4': '1345', 'A7': '134567'})
        out = solution.naked_twins(values)
        self.assertEqual(out['A4'], '')          # all four digits removed by the two pairs
        self.assertEqual(out['A7'], '67')
        self.assertEqual(out['A2'], '13')        # the twins keep their digits
        self.assertEqual(out['A5'], '45')

    def test_only_two_digit_twins_count(self):
        values = {b: '123456789' for b in boxes}
        values.update({'A2': '123', 'A3': '123'})
        out = solution.naked_twins(values)
        self.assertEqual(out['A4'], '123456789')

    def test_diagonal_twins(self):
        values = {b: '123456789' for b in boxes}
        values.update({'A1': '89', 'I9': '89'})   # same unit only through the main diagonal
        out = solution.naked_twins(values)
        self.assertEqual(out['E5'], '1234567')
        self.assertEqual(out['A9'], '1234567')    # sees A1 (row) and I9 (column): pseudocode removes too
        self.assertEqual(out['A5'], '123456789')  # sees A1 only, so it keeps both digits


class TestSolveExtra(unittest.TestCase):
    def test_solution_is_valid_and_keeps_givens(self):
        result = solution.solve(DIAG_GRID)
        self.assertTrue(is_valid_diagonal_solution(result))
        for box, given in grid2values(DIAG_GRID).items():
            if len(given) == 1:
                self.assertEqual(result[box], given)

    def test_empty_grid_has_diagonal_solution(self):
        self.assertTrue(is_valid_diagonal_solution(solution.solve('.' * 81)))

    def test_contradiction_returns_false(self):
        # Two 1s on the main diagonal (A1 and B2) cannot be solved
        self.assertFalse(solution.solve('1.........1' + '.' * 70))


if __name__ == '__main__':
    unittest.main()
