import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game import load_puzzles
from tools.verify_puzzles import solutions


class PuzzleTests(unittest.TestCase):
    def test_twenty_distinct_ids_and_boards(self):
        puzzles = load_puzzles()
        self.assertEqual(set(puzzles), {f'S{i:03}' for i in range(1, 21)})
        self.assertEqual(len({tuple(b) for b in puzzles.values()}), 20)

    def test_every_puzzle_has_exactly_one_solution(self):
        for pid, board in load_puzzles().items():
            with self.subTest(problem=pid):
                answers = solutions(board)
                self.assertEqual(len(answers), 1)
                self.assertTrue(all(not clue or clue == value for clue, value in zip(board, answers[0])))

    def test_solver_detects_multiple_and_no_solutions(self):
        self.assertEqual(len(solutions([0] * 81)), 2)
        self.assertEqual(solutions([1, 1] + [0] * 79), [])
