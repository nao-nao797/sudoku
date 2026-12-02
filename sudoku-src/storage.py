"""保存データの検証と置換による保存。"""
import json
import os
import tempfile
from pathlib import Path


def state_path():
    return Path(os.environ['LOCALAPPDATA']) / 'Sudoku' / 'state.json'


class Store:
    def __init__(self, puzzles, path=None):
        self.puzzles = puzzles
        self.path = Path(path) if path is not None else state_path()

    def validate(self, data):
        if not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] != 1:
            raise ValueError('保存データの形式バージョンが不正です。')
        cleared = data.get('cleared_ids')
        if (not isinstance(cleared, list) or any(not isinstance(p, str) for p in cleared)
                or len(set(cleared)) != len(cleared) or not set(cleared) <= self.puzzles.keys()
                or 'current' not in data):
            raise ValueError('クリア実績が不正です。')
        current = data['current']
        if current is not None:
            if not isinstance(current, dict):
                raise ValueError('再開データが不正です。')
            pid, entries = current.get('problem_id'), current.get('entries')
            if (not isinstance(pid, str) or pid not in self.puzzles or pid in cleared
                    or not isinstance(entries, list) or len(entries) != 81
                    or any(type(n) is not int or not 0 <= n <= 9 for n in entries)
                    or any(n and clue for n, clue in zip(entries, self.puzzles[pid]))):
                raise ValueError('再開する問題IDまたは入力内容が不正です。')
        return data

    def load(self):
        try:
            content = self.path.read_text(encoding='utf-8')
        except FileNotFoundError:
            return None
        return self.validate(json.loads(content))

    def save(self, data):
        self.validate(data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                             dir=self.path.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()
