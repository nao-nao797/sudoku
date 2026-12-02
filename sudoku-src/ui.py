"""数独のデスクトップ画面。"""
import tkinter as tk
from tkinter import font, messagebox, ttk


# Windows版Tkでは0x8はAltではなくNumLockを表す。
CONTROL_MASK = 0x0004
ALT_MASK = 0x20000


class App:
    def __init__(self, root, game, store):
        self.root, self.game, self.store = root, game, store
        self.selected = None
        root.title('数独')
        base = font.nametofont('TkDefaultFont')
        base.configure(size=11)
        self.number_font = base.copy()
        self.number_font.configure(size=20)
        self.clue_font = self.number_font.copy()
        self.clue_font.configure(weight='bold')
        self.cell = max(self.number_font.metrics('linespace') + 18,
                        self.number_font.measure('9') + 24)
        self.margin = 4
        self.side = self.cell * 9 + self.margin * 2
        wrapper = ttk.Frame(root, padding=24)
        wrapper.pack()
        ttk.Label(wrapper, text='数独', font=(base.actual('family'), 22, 'bold')).pack(anchor='w')
        self.problem = ttk.Label(wrapper)
        self.problem.pack(anchor='w', pady=(12, 4))
        self.progress = ttk.Label(wrapper)
        self.progress.pack(anchor='w', pady=(0, 16))
        self.canvas = tk.Canvas(wrapper, width=self.side, height=self.side,
                                highlightthickness=0, background='white', takefocus=True)
        self.canvas.pack()
        self.canvas.bind('<Button-1>', self.click)
        self.canvas.bind('<Key>', self.key)
        buttons = ttk.Frame(wrapper)
        buttons.pack(fill='x', pady=(20, 0))
        self.new = ttk.Button(buttons, text='新しい問題', command=self.new_problem)
        self.new.grid(row=0, column=0, padx=(0, 12), sticky='ew')
        self.reset = ttk.Button(buttons, text='入力をリセット', command=self.reset_problem)
        self.reset.grid(row=0, column=1, sticky='ew')
        self.check_button = ttk.Button(buttons, text='答え合わせ', command=self.check)
        self.check_button.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(12, 0))
        buttons.columnconfigure((0, 1), weight=1)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.refresh()
        root.update_idletasks()
        root.geometry(f'{root.winfo_reqwidth()}x{root.winfo_reqheight()}')
        root.resizable(False, False)

    def notify(self, text):
        messagebox.showinfo('数独', text, parent=self.root)

    def confirm(self, text):
        return messagebox.askyesno('数独', text, parent=self.root, default='no')

    def refresh(self):
        g = self.game
        self.problem.configure(text=f'問題ID：{g.current_id}' if g.current_id else '全問クリア！')
        self.progress.configure(text=g.progress)
        self.new.configure(state='disabled' if len(g.cleared) == len(g.puzzles) else 'normal')
        self.reset.configure(state='disabled' if g.locked else 'normal')
        self.check_button.configure(state='disabled' if g.locked else 'normal')
        c = self.canvas
        c.delete('all')
        for i, value in enumerate(g.board):
            row, col = divmod(i, 9)
            x, y = self.margin + col * self.cell, self.margin + row * self.cell
            clue = g.current_id is not None and g.puzzles[g.current_id][i] != 0
            if i == self.selected:
                c.create_rectangle(x + 2, y + 2, x + self.cell - 2, y + self.cell - 2,
                                   fill='#dceeff', outline='#2463a0', width=2)
            if value:
                c.create_text(x + self.cell / 2, y + self.cell / 2, text=str(value),
                              font=self.clue_font if clue else self.number_font,
                              fill='#172637' if clue else '#215f9d')
        for n in range(10):
            p = self.margin + n * self.cell
            width = 3 if n % 3 == 0 else 1
            c.create_line(self.margin, p, self.side - self.margin, p, width=width)
            c.create_line(p, self.margin, p, self.side - self.margin, width=width)

    def click(self, event):
        if self.game.locked:
            return
        col = (event.x - self.margin) // self.cell
        row = (event.y - self.margin) // self.cell
        if 0 <= row < 9 and 0 <= col < 9:
            index = row * 9 + col
            self.selected = None if self.game.puzzles[self.game.current_id][index] else index
            self.canvas.focus_set()
            self.refresh()

    def key(self, event):
        if self.selected is None or self.root.focus_get() is not self.canvas:
            return 'break'
        if event.state & (CONTROL_MASK | ALT_MASK):
            return 'break'
        value = None
        if event.char in '123456789' and len(event.char) == 1:
            value = int(event.char)
        elif event.keysym in ('BackSpace', 'Delete'):
            value = 0
        if value is not None and self.game.enter(self.selected, value):
            self.refresh()
        return 'break'

    def new_problem(self):
        if not self.game.candidates():
            self.notify('切り替えられる未クリア問題はありません。')
            return
        if not self.game.locked and any(self.game.entries):
            if not self.confirm('入力内容を破棄して、新しい問題を開始しますか？'):
                return
        self.game.new_problem()
        self.selected = None
        self.refresh()

    def reset_problem(self):
        if not self.game.locked and self.confirm('入力した数字をすべて消しますか？'):
            self.game.reset()
            self.selected = None
            self.refresh()

    def check(self):
        result = self.game.check()
        if result == 'incomplete':
            self.notify('まだ入力されていないマスがあります。')
        elif result == 'incorrect':
            self.notify('数字の重複があります。入力を見直してください。')
        elif result == 'correct' and not self.game.locked:
            try:
                self.game.complete(self.store)
            except (OSError, ValueError) as exc:
                messagebox.showerror('保存エラー', f'クリア実績を保存できません。再度お試しください。\n{exc}', parent=self.root)
                return
            self.selected = None
            self.refresh()
            self.notify('全20問クリアです！' if len(self.game.cleared) == len(self.game.puzzles) else 'クリアです！')

    def close(self):
        try:
            self.store.save(self.game.snapshot())
        except (OSError, ValueError) as exc:
            messagebox.showerror('保存エラー', f'保存できないため終了を中止しました。\n{exc}', parent=self.root)
            return
        self.root.destroy()
