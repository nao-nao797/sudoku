"""開発用の一意解検証と解答一覧。アプリからは使用しない。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game import GROUPS, consistent, load_puzzles

PEERS = [set().union(*(set(g) for g in GROUPS if i in g)) - {i} for i in range(81)]


def solutions(board, limit=2):
    board = list(board)
    found = []
    if not consistent(board):
        return found

    def search():
        best, choices = None, None
        for i, value in enumerate(board):
            if value:
                continue
            available = set(range(1, 10)) - {board[j] for j in PEERS[i]}
            if not available:
                return
            if choices is None or len(available) < len(choices):
                best, choices = i, available
                if len(choices) == 1:
                    break
        if best is None:
            found.append(board[:])
            return
        for n in sorted(choices):
            board[best] = n
            search()
            if len(found) >= limit:
                break
        board[best] = 0

    search()
    return found


def main():
    lines = ['# 問題の検証結果・解答一覧', '', '問題数：20。各問題の解を最大2個まで探索して一意性を検証。', '']
    for pid, board in load_puzzles().items():
        result = solutions(board)
        if len(result) != 1:
            raise ValueError(f'{pid}: 一意解ではありません。')
        lines += [f'## {pid}', '', '検証：初期配置に矛盾なし・解は1個。', '', '~~~text']
        lines += [' '.join(map(str, result[0][r:r + 9])) for r in range(0, 81, 9)]
        lines += ['~~~', '']
    output = Path(__file__).resolve().parents[1] / 'build' / 'verification.md'
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(('\r\n'.join(lines) + '\r\n').encode('utf-8'))
    print(f'20問すべて一意解です。解答一覧: {output}')


if __name__ == '__main__':
    main()
