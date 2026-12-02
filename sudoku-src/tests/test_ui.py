"""ウィンドウや保存ファイルを使わないキー入力の回帰テスト。"""
import random
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game import Game, load_puzzles
from ui import App


class KeyInputTests(unittest.TestCase):
    def setUp(self):
        self.game = Game(load_puzzles(), rng=random.Random(3))
        self.index = self.game.board.index(0)
        self.app = App.__new__(App)
        self.app.game = self.game
        self.app.canvas = object()
        self.app.root = Mock()
        self.app.root.focus_get.return_value = self.app.canvas
        self.app.refresh = Mock()
        self.app.selected = self.index

    def key(self, char='', keysym='', state=0):
        result = self.app.key(SimpleNamespace(char=char, keysym=keysym, state=state))
        self.assertEqual(result, 'break')

    def test_digits_with_lock_and_keypad_states(self):
        # Windows Tk: NumLock=0x8、CapsLock=0x2、ScrollLock=0x20。
        for state in (0, 0x8, 0x40008, 0x2, 0x20, 0x2A):
            for digit in '123456789':
                with self.subTest(state=state, digit=digit):
                    self.game.entries[self.index] = 0
                    self.key(digit, digit, state)
                    self.assertEqual(self.game.entries[self.index], int(digit))

    def test_overwrite_and_delete_with_numlock(self):
        for state in (0, 0x8, 0x40008):
            with self.subTest(state=state):
                self.key('3', '3', state)
                self.key('7', '7', state)
                self.assertEqual(self.game.entries[self.index], 7)
                for keysym in ('BackSpace', 'Delete'):
                    self.game.enter(self.index, 7)
                    self.key(keysym=keysym, state=state)
                    self.assertEqual(self.game.entries[self.index], 0)

    def test_control_and_alt_shortcuts_are_rejected(self):
        for state in (0x4, 0xC, 0x20000, 0x20008, 0x20004, 0x60008):
            for char, keysym in (('5', '5'), ('', 'Delete'), ('', 'BackSpace'), ('\x16', 'v')):
                with self.subTest(state=state, keysym=keysym):
                    self.game.enter(self.index, 3)
                    self.key(char, keysym, state)
                    self.assertEqual(self.game.entries[self.index], 3)
        self.app.refresh.assert_not_called()

    def test_invalid_characters_do_not_change_entry(self):
        self.game.enter(self.index, 3)
        for char in ('0', 'a', '!', '', '５', '12', '\x16'):
            with self.subTest(char=char):
                self.key(char, char, 0x8)
                self.assertEqual(self.game.entries[self.index], 3)
        self.app.refresh.assert_not_called()

    def test_unselected_or_unfocused_does_not_change_board(self):
        before = self.game.board[:]
        self.app.selected = None
        self.key('5', '5')
        self.app.selected = self.index
        self.app.root.focus_get.return_value = object()
        self.key('5', '5')
        self.assertEqual(self.game.board, before)
        self.app.refresh.assert_not_called()

    def test_clues_cannot_be_edited_or_deleted(self):
        self.app.selected = next(i for i, clue in enumerate(self.game.board) if clue)
        before = self.game.board[:]
        for state in (0, 0x8):
            self.key('5', '5', state)
            self.key(keysym='Delete', state=state)
        self.assertEqual(self.game.board, before)
        self.app.refresh.assert_not_called()

    def test_cleared_board_cannot_be_edited_or_deleted(self):
        self.game.cleared.add(self.game.current_id)
        before = self.game.board[:]
        for state in (0, 0x8):
            self.key('5', '5', state)
            self.key(keysym='Delete', state=state)
        self.assertEqual(self.game.board, before)
        self.app.refresh.assert_not_called()
