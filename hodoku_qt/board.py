"""Custom painted sudoku board widget."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

N = 9
CELLS = 81


class BoardWidget(QWidget):
    cellClicked = Signal(int)

    def __init__(self, colors: dict[str, str], parent: QWidget | None = None):
        super().__init__(parent)
        self.c = colors
        self.grid = [0] * CELLS
        self.notes: list[set[int]] = [set() for _ in range(CELLS)]
        self.notes_edited: set[int] = set()
        self.notes2: list[set[int]] = [set() for _ in range(CELLS)]
        self.notes2_edited: set[int] = set()
        self.show_notes1 = False
        self.show_notes2 = False
        self.candidates: list[set[int]] = [set() for _ in range(CELLS)]
        self.show_candidates = True
        self.givens = [False] * CELLS
        self.selected: int | None = None
        self.highlight_digit = 0
        self.conflicts: set[int] = set()
        self.wrong: set[int] = set()
        self.hint_cell: int | None = None
        self.paused = False
        self.solved = False
        self.setMinimumSize(420, 420)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_colors(self, colors: dict[str, str]) -> None:
        self.c = colors
        self.update()

    def _geometry(self) -> tuple[float, float, float]:
        size = min(self.width(), self.height()) - 24
        size = max(size, 100)
        x = (self.width() - size) / 2
        y = (self.height() - size) / 2
        return x, y, size

    def cell_at(self, pos: QPointF) -> int | None:
        x, y, size = self._geometry()
        if not (x <= pos.x() < x + size and y <= pos.y() < y + size):
            return None
        col = int((pos.x() - x) / (size / 9))
        row = int((pos.y() - y) / (size / 9))
        if not (0 <= row < 9 and 0 <= col < 9):
            return None
        return row * 9 + col

    def mousePressEvent(self, event) -> None:
        if self.paused or event.button() != Qt.MouseButton.LeftButton:
            return
        idx = self.cell_at(event.position())
        if idx is not None:
            self.cellClicked.emit(idx)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        c = self.c
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        x, y, size = self._geometry()
        cell = size / 9
        board = QRectF(x, y, size, size)

        # Soft shadow behind the board.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c["shadow"]))
        p.setOpacity(0.35 if c["name"] == "light" else 0.6)
        p.drawRoundedRect(board.adjusted(-4, 2, 4, 10), 18, 18)
        p.setOpacity(1.0)

        # Board background.
        p.setBrush(QColor(c["board_bg"]))
        p.setPen(QPen(QColor(c["border"]), 1))
        p.drawRoundedRect(board.adjusted(-1, -1, 1, 1), 16, 16)

        p.save()
        clip = board.adjusted(1, 1, -1, -1)
        path_pen = QPen(QColor(c["border"]), 1)
        p.setClipRect(clip)

        selected = self.selected
        sel_val = self.grid[selected] if (selected is not None and not self.paused) else 0
        sel_row = selected // 9 if selected is not None and not self.paused else -1
        sel_col = selected % 9 if selected is not None and not self.paused else -1
        sel_box = ((sel_row // 3) * 3 + (sel_col // 3)) if sel_row >= 0 else -1

        for idx in range(CELLS):
            r, col = divmod(idx, 9)
            rect = QRectF(x + col * cell, y + r * cell, cell, cell)
            fill: QColor | None = None

            if self.selected is not None and not self.paused:
                same_box = (r // 3) * 3 + (col // 3) == sel_box
                if idx == selected:
                    fill = QColor(c["selected"])
                elif sel_val and self.grid[idx] == sel_val:
                    fill = QColor(c["cell_same"])
                elif r == sel_row or col == sel_col or same_box:
                    fill = QColor(c["cell_hi"])

            if (self.highlight_digit and not self.paused
                    and self.grid[idx] == self.highlight_digit
                    and idx != self.selected):
                fill = QColor(c["cell_same"])

            if idx == self.hint_cell:
                fill = QColor(c["hint"])
                fill.setAlpha(70)

            if fill is not None:
                p.fillRect(rect, fill)

        # Solved tint.
        if self.solved:
            tint = QColor(c["good"])
            tint.setAlpha(28)
            p.fillRect(board, tint)

        # Grid lines.
        for i in range(10):
            thick = i % 3 == 0
            pen = QPen(QColor(c["line_thick"] if thick else c["line"]))
            pen.setWidthF(max(1.0, size / 300) * (2.2 if thick else 1.0))
            p.setPen(pen)
            pos = x + i * cell
            p.drawLine(QPointF(pos, y), QPointF(pos, y + size))
            pos = y + i * cell
            p.drawLine(QPointF(x, pos), QPointF(x + size, pos))

        # Digits and notes.
        digit_font = QFont("Noto Sans")
        digit_font.setPixelSize(int(cell * 0.52))
        digit_font.setWeight(QFont.Weight.DemiBold)
        note_font = QFont("Noto Sans")
        note_font.setPixelSize(max(8, int(cell * 0.24)))
        note_font.setWeight(QFont.Weight.Medium)

        for idx in range(CELLS):
            r, col = divmod(idx, 9)
            rect = QRectF(x + col * cell, y + r * cell, cell, cell)
            v = self.grid[idx]
            if self.paused:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(c["board_bg"]))
                p.drawRect(rect)
                continue
            if v:
                color = QColor(c["given"] if self.givens[idx] else c["user"])
                if self.solved:
                    color = QColor(c["good"])
                elif idx in self.conflicts or idx in self.wrong:
                    color = QColor(c["conflict"])
                p.setFont(digit_font)
                p.setPen(color)
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(v))
            else:
                has_notes = (
                    self.notes[idx] or idx in self.notes_edited
                    or self.notes2[idx] or idx in self.notes2_edited
                )
                if has_notes:
                    sets = ()
                    if self.show_notes1:
                        sets += ((self.notes[idx], c["note"]),)
                    if self.show_notes2:
                        sets += ((self.notes2[idx], c["note2"]),)
                elif self.show_candidates:
                    sets = ((self.candidates[idx], c["note"]),)
                else:
                    sets = ()
                if not any(marks for marks, _ in sets):
                    continue
                p.setFont(note_font)
                for marks, color in sets:
                    p.setPen(QColor(color))
                    for n in marks:
                        nr, nc = divmod(n - 1, 3)
                        nrect = QRectF(rect.x() + nc * cell / 3, rect.y() + nr * cell / 3,
                                       cell / 3, cell / 3)
                        p.drawText(nrect, Qt.AlignmentFlag.AlignCenter, str(n))

        p.restore()

        if self.paused:
            veil = QColor(c["bg"])
            veil.setAlpha(225)
            p.fillRect(board, veil)
            p.setPen(QColor(c["text"]))
            title_font = QFont("Noto Sans")
            title_font.setPixelSize(int(cell * 0.42))
            title_font.setWeight(QFont.Weight.Bold)
            p.setFont(title_font)
            p.drawText(board, Qt.AlignmentFlag.AlignCenter, "Paused")
            small = QFont("Noto Sans")
            small.setPixelSize(max(10, int(cell * 0.2)))
            p.setFont(small)
            p.setPen(QColor(c["muted"]))
            p.drawText(board.adjusted(0, cell * 1.1, 0, 0),
                       Qt.AlignmentFlag.AlignCenter, "Press P or click Resume")
        p.end()
