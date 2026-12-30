"""Main window for Hodoku Qt."""

from __future__ import annotations

import sys

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import engine
from .board import BoardWidget
from .style import DARK, LIGHT, qss, theme_for_scheme

DIFFICULTIES = ["easy", "medium", "hard", "expert"]


class WinDialog(QDialog):
    def __init__(self, difficulty: str, colors: dict[str, str],
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Solved")
        self.setModal(True)
        self.setFixedWidth(340)
        self.setStyleSheet(qss(colors))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 26, 28, 24)
        lay.setSpacing(8)

        icon = QLabel("✓")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            f"font-size: 34px; font-weight: 800; color: {colors['good']};"
        )
        lay.addWidget(icon)

        title = QLabel("Puzzle solved")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: 800;")
        lay.addWidget(title)

        sub = QLabel(difficulty.capitalize())
        sub.setObjectName("muted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(sub)
        lay.addSpacing(12)

        row = QHBoxLayout()
        row.setSpacing(10)
        again = QPushButton("New puzzle")
        again.setObjectName("primary")
        again.clicked.connect(self.accept)
        close = QPushButton("Close")
        close.clicked.connect(self.reject)
        row.addWidget(again)
        row.addWidget(close)
        lay.addLayout(row)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Hodoku")
        self.setMinimumSize(980, 720)
        self.resize(1080, 760)

        self.dark = self._system_is_dark()
        self.colors = theme_for_scheme(self.dark)

        self.difficulty = "medium"
        self.puzzle = [0] * 81
        self.solution = [0] * 81
        self.grid = [0] * 81
        self.notes: list[set[int]] = [set() for _ in range(81)]
        self.notes_edited: set[int] = set()
        self.notes2: list[set[int]] = [set() for _ in range(81)]
        self.notes2_edited: set[int] = set()
        self.givens = [False] * 81
        self.selected: int | None = None
        self.highlight_digit = 0
        self.show_notes1 = False
        self.show_notes2 = False
        self.note_set = 1
        self._alt_down = False
        self.show_candidates = False
        self.paused = False
        self.solved = False
        self.wrong: set[int] = set()
        self.undo_stack: list[tuple] = []
        self.redo_stack: list[tuple] = []

        self._build_ui()
        self._apply_theme()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.new_game()

    # ------------------------------------------------------------------ setup
    def _system_is_dark(self) -> bool:
        try:
            hints = QApplication.styleHints()
            scheme = hints.colorScheme()
            return scheme == Qt.ColorScheme.Dark
        except Exception:
            return True

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(24)

        # Left side: header and board.
        left = QVBoxLayout()
        left.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        wordmark = QLabel("Hodoku")
        wordmark.setObjectName("title")
        subtitle = QLabel("Sudoku solver, trainer and generator")
        subtitle.setObjectName("subtitle")
        titles.addWidget(wordmark)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch(1)

        self.diff_pill = QFrame()
        self.diff_pill.setObjectName("pill")
        pill_lay = QHBoxLayout(self.diff_pill)
        pill_lay.setContentsMargins(12, 7, 12, 7)
        self.diff_label = QLabel("Medium")
        self.diff_label.setObjectName("pillText")
        pill_lay.addWidget(self.diff_label)
        header.addWidget(self.diff_pill)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setObjectName("tool")
        self.pause_btn.setFixedWidth(84)
        self.pause_btn.clicked.connect(self.toggle_pause)
        header.addWidget(self.pause_btn)

        self.theme_btn = QPushButton("Light")
        self.theme_btn.setObjectName("tool")
        self.theme_btn.setFixedWidth(72)
        self.theme_btn.clicked.connect(self.toggle_theme)
        self.theme_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        header.addWidget(self.theme_btn)

        left.addLayout(header)

        self.board = BoardWidget(self.colors)
        self.board.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.board.cellClicked.connect(self.select_cell)
        left.addWidget(self.board, 1)

        outer.addLayout(left, 1)

        # Right side: control panel.
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(320)
        panel_lay = QVBoxLayout(panel)
        panel_lay.setContentsMargins(20, 20, 20, 20)
        panel_lay.setSpacing(14)

        # Difficulty selector.
        self._section(panel_lay, "NEW GAME")
        seg_wrap = QFrame()
        seg_wrap.setObjectName("segWrap")
        seg_layout = QGridLayout(seg_wrap)
        seg_layout.setContentsMargins(4, 4, 4, 4)
        seg_layout.setSpacing(4)
        self.diff_group = QButtonGroup(self)
        self.diff_group.setExclusive(True)
        self.diff_buttons: dict[str, QPushButton] = {}
        for i, name in enumerate(DIFFICULTIES):
            btn = QPushButton(name.capitalize())
            btn.setObjectName("seg")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.clicked.connect(lambda _=False, d=name: self.set_difficulty(d))
            self.diff_group.addButton(btn)
            self.diff_buttons[name] = btn
            seg_layout.addWidget(btn, 0, i)
        self.diff_buttons[self.difficulty].setChecked(True)
        panel_lay.addWidget(seg_wrap)

        new_btn = QPushButton("New puzzle")
        new_btn.setObjectName("primary")
        new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_btn.clicked.connect(self.new_game)
        panel_lay.addWidget(new_btn)

        # Number pad.
        self._section(panel_lay, "DIGITS")
        pad = QGridLayout()
        pad.setSpacing(8)
        self.num_buttons: list[QPushButton] = []
        for n in range(1, 10):
            btn = QPushButton(str(n))
            btn.setObjectName("num")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda _=False, v=n: self.enter_digit(v, as_note=self._alt_held()))
            pad.addWidget(btn, (n - 1) // 3, (n - 1) % 3)
            self.num_buttons.append(btn)
        self._num_shortcuts = []
        for n in range(1, 10):
            self._num_shortcuts.append((n, self.num_buttons[n - 1]))
        panel_lay.addLayout(pad)

        # Tools.
        self._section(panel_lay, "TOOLS")
        tools = QGridLayout()
        tools.setSpacing(8)
        self.note_btn = self._tool("Notes 1  N", lambda: self.toggle_notes(1), checkable=True)
        self.note2_btn = self._tool("Notes 2  ⇧N", lambda: self.toggle_notes(2), checkable=True)
        self.erase_btn = self._tool("Erase  ⌫", self.erase, False)
        self.undo_btn = self._tool("Undo  ⌃Z", self.undo, False)
        self.redo_btn = self._tool("Redo  ⌃Y", self.redo, False)
        self.hint_btn = self._tool("Hint  H", self.show_hint, False)
        self.check_btn = self._tool("Check", self.check_board, False)
        tools.addWidget(self.note_btn, 0, 0)
        tools.addWidget(self.note2_btn, 0, 1)
        tools.addWidget(self.erase_btn, 1, 0)
        tools.addWidget(self.hint_btn, 1, 1)
        tools.addWidget(self.undo_btn, 2, 0)
        tools.addWidget(self.redo_btn, 2, 1)
        tools.addWidget(self.check_btn, 3, 0, 1, 2)
        panel_lay.addLayout(tools)

        panel_lay.addStretch(1)

        self.status = QLabel("Use the number pad or your keyboard to place digits.")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        panel_lay.addWidget(self.status)

        hint = QLabel("Arrows move · 1–9 place · Alt+1–9 note · N notes 1 · ⇧N notes 2")
        hint.setObjectName("muted")
        panel_lay.addWidget(hint)

        outer.addWidget(panel)

    def _section(self, layout: QVBoxLayout, text: str) -> None:
        label = QLabel(text)
        label.setObjectName("section")
        layout.addWidget(label)

    def _tool(self, text: str, slot, checkable: bool) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("tool")
        btn.setCheckable(checkable)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.clicked.connect(slot)
        return btn

    def _apply_theme(self) -> None:
        self.colors = theme_for_scheme(self.dark)
        self.setStyleSheet(qss(self.colors))
        self.board.set_colors(self.colors)
        self.theme_btn.setText("Light" if self.dark else "Dark")

    # ------------------------------------------------------------------ game
    def set_difficulty(self, name: str) -> None:
        self.difficulty = name
        self.diff_buttons[name].setChecked(True)
        self.new_game()

    def new_game(self) -> None:
        self.status.setText("Generating puzzle…")
        QApplication.processEvents()
        puzzle, solution = engine.generate(self.difficulty)
        self.puzzle = puzzle
        self.solution = solution
        self.grid = puzzle[:]
        self.givens = [v != 0 for v in puzzle]
        self.notes = [set() for _ in range(81)]
        self.notes_edited = set()
        self.notes2 = [set() for _ in range(81)]
        self.notes2_edited = set()
        self.wrong = set()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.selected = None
        self.highlight_digit = 0
        self.solved = False
        self.paused = False
        self.pause_btn.setText("Pause")
        self.diff_label.setText(self.difficulty.capitalize())
        self.show_notes1 = False
        self.show_notes2 = False
        self.note_set = 1
        self.note_btn.setChecked(False)
        self.note2_btn.setChecked(False)
        self.show_candidates = False
        self.board.hint_cell = None
        self._refresh()
        self.status.setText(f"New {self.difficulty} puzzle. Good luck!")
        self.setFocus()

    def select_cell(self, idx: int) -> None:
        if self.paused or self.solved:
            return
        self.selected = idx
        self.board.hint_cell = None
        self._refresh()
        self.setFocus()

    def _snapshot(self) -> tuple:
        return (
            self.grid[:],
            [set(s) for s in self.notes],
            set(self.notes_edited),
            [set(s) for s in self.notes2],
            set(self.notes2_edited),
        )

    def _push_undo(self) -> None:
        self.undo_stack.append(self._snapshot())
        if len(self.undo_stack) > 300:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def _restore(self, state: tuple) -> None:
        self.grid = state[0][:]
        self.notes = [set(s) for s in state[1]]
        self.notes_edited = set(state[2])
        self.notes2 = [set(s) for s in state[3]]
        self.notes2_edited = set(state[4])
        self.wrong = set()

    def enter_digit(self, value: int, as_note: bool = False) -> None:
        if self.paused or self.solved or self.selected is None:
            return
        idx = self.selected
        if self.givens[idx]:
            self.status.setText("That cell is a given. Pick an empty cell.")
            return
        if as_note and not (self.show_notes1 or self.show_notes2):
            self.status.setText("Turn on Notes 1 or Notes 2, then hold Alt and type a digit.")
            return
        self.board.hint_cell = None
        self._push_undo()
        if as_note:
            if self.grid[idx]:
                self.grid[idx] = 0
            if self.note_set == 2:
                marks = self.notes2[idx]
                edited = self.notes2_edited
                label = "Notes 2"
            else:
                marks = self.notes[idx]
                edited = self.notes_edited
                label = "Notes 1"
            if value in marks:
                marks.discard(value)
                self.status.setText(f"Removed {value} from {label}.")
            else:
                marks.add(value)
                self.status.setText(f"Added {value} to {label}.")
            edited.add(idx)
        else:
            if self.grid[idx] == value:
                self.grid[idx] = 0
            else:
                self.grid[idx] = value
                self.notes[idx].clear()
                self.notes_edited.discard(idx)
                self.notes2[idx].clear()
                self.notes2_edited.discard(idx)
        self.wrong = set()
        self._refresh()
        self._check_win()

    def toggle_highlight(self, value: int) -> None:
        """Ctrl+digit: highlight all cells with that value, like a cell selection."""
        if self.paused or self.solved:
            return
        self.highlight_digit = 0 if self.highlight_digit == value else value
        if self.highlight_digit:
            self.status.setText(f"Highlighting {value}s.")
        else:
            self.status.setText("Highlight off.")
        self._refresh()

    def erase(self) -> None:
        if self.paused or self.solved or self.selected is None:
            return
        idx = self.selected
        if self.givens[idx]:
            return
        if not self.grid[idx] and not self.notes[idx] and not self.notes2[idx]:
            return
        self.board.hint_cell = None
        self._push_undo()
        self.grid[idx] = 0
        self.notes[idx].clear()
        self.notes_edited.discard(idx)
        self.notes2[idx].clear()
        self.notes2_edited.discard(idx)
        self.wrong = set()
        self._refresh()

    def toggle_notes(self, which: int = 1) -> None:
        current = self.show_notes1 if which == 1 else self.show_notes2
        if current:
            self.show_notes1 = False
            self.show_notes2 = False
        else:
            self.show_notes1 = which == 1
            self.show_notes2 = which == 2
            self.note_set = which
        self.note_btn.setChecked(self.show_notes1)
        self.note2_btn.setChecked(self.show_notes2)
        if self._alt_down:
            self._set_alt_highlight(False)
            self._set_alt_highlight(True)
        if self.show_notes1:
            self.status.setText("Notes 1 shown: hold Alt and type a digit to toggle Notes 1.")
        elif self.show_notes2:
            self.status.setText("Notes 2 shown: hold Alt and type a digit to toggle Notes 2.")
        else:
            self.status.setText("Notes hidden: digits place values.")
        self._refresh()

    def undo(self) -> None:
        if self.paused or self.solved or not self.undo_stack:
            return
        self.redo_stack.append(self._snapshot())
        self._restore(self.undo_stack.pop())
        self.board.hint_cell = None
        self._refresh()

    def redo(self) -> None:
        if self.paused or self.solved or not self.redo_stack:
            return
        self.undo_stack.append(self._snapshot())
        self._restore(self.redo_stack.pop())
        self.board.hint_cell = None
        self._refresh()

    def show_hint(self) -> None:
        if self.paused or self.solved:
            return
        idx, value, reason = engine.hint(self.grid, self.solution)
        if idx < 0:
            return
        self.selected = idx
        self.board.hint_cell = idx
        self.status.setText(f"R{idx // 9 + 1}C{idx % 9 + 1} = {value}. {reason}")
        self._refresh()

    def check_board(self) -> None:
        if self.paused or self.solved:
            return
        self.wrong = {
            i for i in range(81)
            if self.grid[i] and not self.givens[i] and self.grid[i] != self.solution[i]
        }
        if self.wrong:
            count = len(self.wrong)
            self.status.setText(f"{count} wrong value{'s' if count != 1 else ''} marked in red.")
        else:
            self.status.setText("Everything you entered is correct so far.")
        self._refresh()

    def toggle_pause(self) -> None:
        if self.solved:
            return
        self.paused = not self.paused
        self.pause_btn.setText("Resume" if self.paused else "Pause")
        self._refresh()

    def toggle_theme(self) -> None:
        self.dark = not self.dark
        self._apply_theme()

    def _refresh(self) -> None:
        board = self.board
        board.grid = self.grid
        board.notes = self.notes
        board.notes_edited = self.notes_edited
        board.notes2 = self.notes2
        board.notes2_edited = self.notes2_edited
        board.show_notes1 = self.show_notes1
        board.show_notes2 = self.show_notes2
        board.candidates = engine.candidates(self.grid)
        board.show_candidates = self.show_candidates
        board.givens = self.givens
        board.selected = self.selected
        board.highlight_digit = self.highlight_digit
        board.conflicts = engine.conflicts(self.grid)
        board.wrong = self.wrong
        board.paused = self.paused
        board.solved = self.solved
        if self.selected is None and not self.paused:
            pass
        board.update()

        # Number pad counts.
        for n in range(1, 10):
            placed = self.grid.count(n)
            btn = self.num_buttons[n - 1]
            btn.setEnabled(placed < 9 and not self.paused and not self.solved)
            btn.setToolTip(f"{9 - placed} left")
        self.undo_btn.setEnabled(bool(self.undo_stack) and not self.paused and not self.solved)
        self.redo_btn.setEnabled(bool(self.redo_stack) and not self.paused and not self.solved)
        self.hint_btn.setEnabled(not self.paused and not self.solved)
        self.check_btn.setEnabled(not self.paused and not self.solved)
        self.erase_btn.setEnabled(not self.paused and not self.solved)
        self.note_btn.setEnabled(not self.paused and not self.solved)
        self.note2_btn.setEnabled(not self.paused and not self.solved)

    def _check_win(self) -> None:
        if 0 in self.grid:
            return
        if self.grid != self.solution:
            if not self.wrong:
                self.check_board()
            return
        self.solved = True
        self.board.hint_cell = None
        self.status.setText("Solved! Well done.")
        self._refresh()
        dialog = WinDialog(self.difficulty, self.colors, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.new_game()

    # ---------------------------------------------------------------- input
    def _alt_held(self) -> bool:
        try:
            mods = QApplication.keyboardModifiers()
        except Exception:
            return self._alt_down
        return bool(mods & Qt.KeyboardModifier.AltModifier)

    def _set_alt_highlight(self, on: bool) -> None:
        if on == self._alt_down:
            return
        self._alt_down = on
        mode = str(self.note_set) if on else "false"
        for btn in self.num_buttons:
            btn.setProperty("noteMode", mode)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.update()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ShortcutOverride:
            return True
        return super().event(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Alt:
            self._set_alt_highlight(False)
        else:
            self._set_alt_highlight(
                bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
            )
        super().keyReleaseEvent(event)

    def focusOutEvent(self, event: QEvent) -> None:
        self._set_alt_highlight(False)
        super().focusOutEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        mods = event.modifiers()
        ctrl = mods & Qt.KeyboardModifier.ControlModifier
        alt = bool(mods & Qt.KeyboardModifier.AltModifier)
        if key == Qt.Key.Key_Alt or alt:
            self._set_alt_highlight(True)
        if key == Qt.Key.Key_Alt:
            return

        if key == Qt.Key.Key_P and not ctrl:
            self.toggle_pause()
            return
        if key == Qt.Key.Key_Left:
            self._move_selection(0, -1)
            return
        if key == Qt.Key.Key_Right:
            self._move_selection(0, 1)
            return
        if key == Qt.Key.Key_Up:
            self._move_selection(-1, 0)
            return
        if key == Qt.Key.Key_Down:
            self._move_selection(1, 0)
            return
        if key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            self.erase()
            return
        if key == Qt.Key.Key_N and not ctrl:
            if mods & Qt.KeyboardModifier.ShiftModifier:
                self.toggle_notes(2)
            else:
                self.toggle_notes(1)
            return
        if key == Qt.Key.Key_H and not ctrl:
            self.show_hint()
            return
        if ctrl and key == Qt.Key.Key_Z:
            if mods & Qt.KeyboardModifier.ShiftModifier:
                self.redo()
            else:
                self.undo()
            return
        if ctrl and key == Qt.Key.Key_Y:
            self.redo()
            return
        if ctrl and Qt.Key.Key_1 <= key <= Qt.Key.Key_9:
            self.toggle_highlight(key - Qt.Key.Key_0)
            return
        if ctrl and Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
            return
        if alt and Qt.Key.Key_1 <= key <= Qt.Key.Key_9:
            self.enter_digit(key - Qt.Key.Key_0, as_note=True)
            return
        if alt and Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
            return
        if ctrl and key == Qt.Key.Key_N:
            self.new_game()
            return
        if Qt.Key.Key_1 <= key <= Qt.Key.Key_9:
            self.enter_digit(key - Qt.Key.Key_0)
            return
        if Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
            return
        super().keyPressEvent(event)

    def _move_selection(self, dr: int, dc: int) -> None:
        if self.paused or self.solved:
            return
        if self.selected is None:
            self.selected = 0
        else:
            r, c = divmod(self.selected, 9)
            r = max(0, min(8, r + dr))
            c = max(0, min(8, c + dc))
            self.selected = r * 9 + c
        self._refresh()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Hodoku")
    app.setApplicationDisplayName("Hodoku")
    app.setOrganizationName("Hodoku")
    dark = True
    try:
        dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        pass
    win = MainWindow()
    win.show()
    return app.exec()
