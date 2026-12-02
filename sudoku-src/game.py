"""GUIに依存しない数独の状態とルール。"""
import json
import random
from pathlib import Path


GROUPS = ([list(range(r * 9, r * 9 + 9)) for r in range(9)]
          + [list(range(c, 81, 9)) for c in range(9)]
          + [[(r + dr) * 9 + c + dc for dr in range(3) for dc in range(3)]
             for r in (0, 3, 6) for c in (0, 3, 6)])


def consistent(board):
    return all(len(values := [board[i] for i in group if board[i]]) == len(set(values))
               for group in GROUPS)


def load_puzzles():
    records = json.loads((Path(__file__).parent / 'data' / 'puzzles.json').read_text(encoding='utf-8'))
    if (len(records) != 20 or {p['id'] for p in records} != {f'S{i:03}' for i in range(1, 21)}
            or len({tuple(p['board']) for p in records}) != 20):
        raise ValueError('問題の個数またはID・盤面が不正です。')
    for p in records:
        b = p['board']
        if (len(b) != 81 or any(type(n) is not int or not 0 <= n <= 9 for n in b)
                or not consistent(b) or not any(n == 0 for n in b)):
            raise ValueError('問題の初期配置が不正です。')
    return {p['id']: p['board'] for p in records}


class Game:
    def __init__(self, puzzles, state=None, rng=None):
        self.puzzles = puzzles
        self.rng = rng or random.Random()
        self.cleared = set((state or {}).get('cleared_ids', []))
        self.current_id = None
        self.entries = [0] * 81
        current = (state or {}).get('current')
        if current:
            self.current_id = current['problem_id']
            self.entries = current['entries'][:]
        else:
            self.new_problem()

    @property
    def locked(self):
        return self.current_id is None or self.current_id in self.cleared

    @property
    def board(self):
        if self.current_id is None:
            return [0] * 81
        return [a or b for a, b in zip(self.puzzles[self.current_id], self.entries)]

    @property
    def progress(self):
        return f'クリア：{len(self.cleared)} / {len(self.puzzles)}問（{len(self.cleared) * 100 // len(self.puzzles)}%）'

    def candidates(self):
        return [pid for pid in self.puzzles if pid not in self.cleared and pid != self.current_id]

    def new_problem(self):
        choices = self.candidates()
        if not choices:
            return False
        self.current_id = self.rng.choice(choices)
        self.entries = [0] * 81
        return True

    def enter(self, index, value):
        if (self.locked or type(index) is not int or not 0 <= index < 81
                or type(value) is not int or not 0 <= value <= 9
                or self.puzzles[self.current_id][index]):
            return False
        self.entries[index] = value
        return True

    def reset(self):
        if self.locked:
            return False
        self.entries = [0] * 81
        return True

    def check(self):
        if self.current_id is None:
            return 'all_clear'
        if 0 in self.board:
            return 'incomplete'
        return 'correct' if consistent(self.board) else 'incorrect'

    def snapshot(self, completing=False):
        cleared = self.cleared | ({self.current_id} if completing else set())
        current = None if self.current_id is None or self.current_id in cleared else {
            'problem_id': self.current_id, 'entries': self.entries[:]}
        return {'version': 1, 'cleared_ids': sorted(cleared), 'current': current}

    def complete(self, store):
        if self.check() != 'correct' or self.locked:
            return False
        store.save(self.snapshot(completing=True))
        self.cleared.add(self.current_id)
        return True
