import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game import Game, load_puzzles
from storage import Store


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.puzzles = load_puzzles()
        self.store = Store(self.puzzles, Path(self.temp.name) / 'state.json')
        self.game = Game(self.puzzles)

    def test_missing_and_roundtrip_with_wrong_entry(self):
        self.assertIsNone(self.store.load())
        self.game.enter(self.game.board.index(0), 1)
        self.game.cleared = set(self.puzzles) - {self.game.current_id}
        self.store.save(self.game.snapshot())
        restored = Game(self.puzzles, self.store.load())
        self.assertEqual(restored.board, self.game.board)
        self.assertEqual(restored.current_id, self.game.current_id)
        self.assertEqual(restored.cleared, self.game.cleared)

    def test_failed_replace_preserves_old_file(self):
        self.store.save(self.game.snapshot())
        original = self.store.path.read_bytes()
        self.game.enter(self.game.board.index(0), 3)
        with patch('storage.os.replace', side_effect=PermissionError('blocked')):
            with self.assertRaises(OSError):
                self.store.save(self.game.snapshot())
        self.assertEqual(self.store.path.read_bytes(), original)
        self.assertEqual(list(self.store.path.parent.iterdir()), [self.store.path])

    def test_corrupt_does_not_overwrite(self):
        self.store.path.write_text('{broken', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.store.load()
        self.assertEqual(self.store.path.read_text(), '{broken')

    def test_invalid_data(self):
        original = self.game.snapshot()
        bad_states = []
        for version in (True, 2, '1'):
            state = copy.deepcopy(original)
            state['version'] = version
            bad_states.append(state)
        for cleared in (['unknown'], ['S001', 'S001'], [True], {}):
            state = copy.deepcopy(original)
            state['cleared_ids'] = cleared
            bad_states.append(state)
        for entries in ([0], [True] * 81, [10] * 81):
            state = copy.deepcopy(original)
            state['current']['entries'] = entries
            bad_states.append(state)
        state = copy.deepcopy(original)
        state['cleared_ids'] = [self.game.current_id]
        bad_states.append(state)
        state = copy.deepcopy(original)
        clue = next(i for i, n in enumerate(self.game.board) if n)
        state['current']['entries'][clue] = 1
        bad_states.append(state)
        for state in bad_states:
            with self.subTest(state=state):
                with self.assertRaises(ValueError):
                    self.store.validate(state)

    def test_permission_error_is_not_missing(self):
        with patch.object(Path, 'read_text', side_effect=PermissionError('blocked')):
            with self.assertRaises(PermissionError):
                self.store.load()
