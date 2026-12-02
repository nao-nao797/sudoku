"""数独アプリのエントリーポイント。"""
import ctypes
from ctypes import wintypes
import hashlib
import os
import tkinter as tk
from tkinter import messagebox

from game import Game, load_puzzles
from storage import Store, state_path
from ui import App


class InstanceLock:
    def __init__(self):
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        self.kernel.CreateMutexW.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL
        digest = hashlib.sha256(str(state_path()).casefold().encode()).hexdigest()
        self.handle = self.kernel.CreateMutexW(None, False, 'Local\\Sudoku-' + digest)
        error = ctypes.get_last_error()
        if not self.handle:
            raise ctypes.WinError(error)
        self.existing = error == 183

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def main():
    root = tk.Tk()
    root.withdraw()
    lock = None
    try:
        if os.name != 'nt':
            raise OSError('このアプリはWindows用です。')
        lock = InstanceLock()
        if lock.existing:
            messagebox.showinfo('数独', '数独は既に起動しています。', parent=root)
            return
        puzzles = load_puzzles()
        store = Store(puzzles)
        game = Game(puzzles, store.load())
        App(root, game, store)
        root.deiconify()
        root.mainloop()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        messagebox.showerror('起動エラー', f'起動できません。保存データは初期化していません。\n{exc}', parent=root)
    finally:
        if lock:
            lock.close()
        try:
            root.destroy()
        except tk.TclError:
            pass


if __name__ == '__main__':
    main()
