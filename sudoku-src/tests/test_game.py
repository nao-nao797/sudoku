import sys
import random
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game import Game, consistent, load_puzzles
from tools.verify_puzzles import solutions


class GameTests(unittest.TestCase):
    def setUp(self):
        self.puzzles = load_puzzles()
        self.game = Game(self.puzzles, rng=random.Random(1))

    def fill_correct(self):
        answer = solutions(self.game.puzzles[self.game.current_id], 1)[0]
        for i, n in enumerate(answer):
            self.game.enter(i, n)

    def test_input_protection_and_validation(self):
        g = self.game
        clue = next(i for i, n in enumerate(g.board) if n)
        empty = g.board.index(0)
        self.assertFalse(g.enter(clue, 0))
        for invalid in (True, '1', -1, 10, 1.5):
            self.assertFalse(g.enter(empty, invalid))
        self.assertTrue(g.enter(empty, 5))
        self.assertTrue(g.enter(empty, 9))
        self.assertTrue(g.enter(empty, 0))
        self.assertEqual(g.check(), 'incomplete')

    def test_incorrect_and_correct(self):
        g = self.game
        for i in range(81):
            g.enter(i, 1)
        self.assertEqual(g.check(), 'incorrect')
        self.fill_correct()
        self.assertEqual(g.check(), 'correct')

    def test_each_group_matters(self):
        latin = [(r + c) % 9 + 1 for r in range(9) for c in range(9)]
        self.assertFalse(consistent(latin))  # 行・列は正しいがブロックが不正。
        self.assertFalse(consistent([1] * 81))

    def test_complete_persists_before_locking(self):
        self.fill_correct()
        g, store = self.game, Mock()
        store.save.side_effect = OSError('disk full')
        before = g.board[:]
        with self.assertRaises(OSError):
            g.complete(store)
        self.assertFalse(g.locked)
        self.assertEqual(g.board, before)
        self.assertEqual(g.cleared, set())
        store.save.side_effect = None
        self.assertTrue(g.complete(store))
        self.assertTrue(g.locked)
        self.assertFalse(g.reset())
        self.assertFalse(g.enter(0, 0))
        self.assertFalse(g.complete(store))
        self.assertEqual(len(g.cleared), 1)
        self.assertIsNone(g.snapshot()['current'])

    def test_random_choices_exclude_current_and_cleared(self):
        g = self.game
        g.cleared = {'S001', 'S002', 'S003'}
        self.assertIn('15%', g.progress)
        seen = set()
        for _ in range(60):
            old = g.current_id
            self.assertTrue(g.new_problem())
            self.assertNotEqual(old, g.current_id)
            self.assertNotIn(g.current_id, g.cleared)
            seen.add(g.current_id)
        self.assertGreater(len(seen), 1)

    def test_last_problem_keeps_entries(self):
        g = self.game
        g.cleared = set(self.puzzles) - {g.current_id}
        g.enter(g.board.index(0), 4)
        before = g.snapshot()
        self.assertFalse(g.new_problem())
        self.assertEqual(g.snapshot(), before)

    def test_all_clear_on_restart(self):
        g = Game(self.puzzles, {'cleared_ids': list(self.puzzles), 'current': None})
        self.assertIsNone(g.current_id)
        self.assertTrue(g.locked)
        self.assertFalse(g.new_problem())
        self.assertIn('100%', g.progress)

    def test_reset_and_switch_snapshot(self):
        g = self.game
        g.enter(g.board.index(0), 4)
        g.reset()
        self.assertFalse(any(g.snapshot()['current']['entries']))
        old = g.current_id
        g.new_problem()
        restored = Game(self.puzzles, g.snapshot())
        self.assertNotEqual(old, restored.current_id)
        self.assertEqual(g.board, restored.board)
