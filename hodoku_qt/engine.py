"""Sudoku engine: validation, candidates, solver and puzzle generator."""

from __future__ import annotations

import random

N = 9
CELLS = 81

ROWS = [[r * N + c for c in range(N)] for r in range(N)]
COLS = [[r * N + c for r in range(N)] for c in range(N)]
BOXES = [
    [(br * 3 + r) * N + (bc * 3 + c) for r in range(3) for c in range(3)]
    for br in range(3)
    for bc in range(3)
]
UNITS = ROWS + COLS + BOXES

PEERS: list[set[int]] = []
for _i in range(CELLS):
    _r, _c = divmod(_i, N)
    _b = (_r // 3) * 3 + (_c // 3)
    _p = set(ROWS[_r]) | set(COLS[_c]) | set(BOXES[_b])
    _p.discard(_i)
    PEERS.append(_p)


def parse(text: str) -> list[int]:
    """Parse an 81 character puzzle string into a grid (0 = empty)."""
    text = text.strip()
    if len(text) != CELLS:
        raise ValueError("A puzzle needs exactly 81 characters.")
    grid = []
    for ch in text:
        if ch in "0.":
            grid.append(0)
        elif ch.isdigit():
            grid.append(int(ch))
        else:
            raise ValueError(f"Bad character in puzzle: {ch!r}")
    return grid


def candidates(grid: list[int]) -> list[set[int]]:
    """Return the set of legal values for every empty cell."""
    cands = [set() for _ in range(CELLS)]
    for i in range(CELLS):
        if grid[i]:
            continue
        used = {grid[p] for p in PEERS[i] if grid[p]}
        cands[i] = {v for v in range(1, 10) if v not in used}
    return cands


def conflicts(grid: list[int]) -> set[int]:
    """Return the cells that repeat a value in a row, column or box."""
    bad: set[int] = set()
    for unit in UNITS:
        seen: dict[int, int] = {}
        for i in unit:
            v = grid[i]
            if not v:
                continue
            if v in seen:
                bad.add(i)
                bad.add(seen[v])
            else:
                seen[v] = i
    return bad


def _search(grid: list[int], solutions: list[list[int]], limit: int,
            rng: random.Random | None) -> None:
    if len(solutions) >= limit:
        return
    best_i = -1
    best_vals: list[int] = []
    for i in range(CELLS):
        if grid[i]:
            continue
        used = {grid[p] for p in PEERS[i] if grid[p]}
        vals = [v for v in range(1, 10) if v not in used]
        if not vals:
            return
        if best_i == -1 or len(vals) < len(best_vals):
            best_i, best_vals = i, vals
            if len(vals) == 1:
                break
    if best_i == -1:
        solutions.append(grid[:])
        return
    if rng is not None:
        rng.shuffle(best_vals)
    for v in best_vals:
        grid[best_i] = v
        _search(grid, solutions, limit, rng)
        grid[best_i] = 0
        if len(solutions) >= limit:
            return


def solve(grid: list[int], limit: int = 1,
          rng: random.Random | None = None) -> list[list[int]]:
    """Return up to `limit` solutions for a grid."""
    work = grid[:]
    solutions: list[list[int]] = []
    _search(work, solutions, limit, rng)
    return solutions


def count_solutions(grid: list[int], limit: int = 2) -> int:
    return len(solve(grid, limit=limit))


def _naked_single(grid: list[int]) -> tuple[int, int] | None:
    cands = candidates(grid)
    for i in range(CELLS):
        if not grid[i] and len(cands[i]) == 1:
            return i, next(iter(cands[i]))
    return None


def _hidden_single(grid: list[int]) -> tuple[int, int] | None:
    cands = candidates(grid)
    for unit in UNITS:
        for v in range(1, 10):
            spots = [i for i in unit if not grid[i] and v in cands[i]]
            if len(spots) == 1:
                return spots[0], v
    return None


def grade(grid: list[int]) -> str:
    """Rate a puzzle by the techniques needed to finish it."""
    work = grid[:]
    while 0 in work:
        step = _naked_single(work) or _hidden_single(work)
        if step is None:
            return "expert"
        i, v = step
        work[i] = v
    return "singles"


DIFFICULTY_CLUES = {
    "easy": 42,
    "medium": 34,
    "hard": 28,
    "expert": 23,
}


def generate(difficulty: str = "medium", seed: int | None = None) -> tuple[list[int], list[int]]:
    """Generate a puzzle and its solution for the given difficulty."""
    rng = random.Random(seed)
    targets = DIFFICULTY_CLUES
    target = targets.get(difficulty, targets["medium"])

    # Build a random complete grid.
    full = solve([0] * CELLS, limit=1, rng=rng)[0]

    # Carve cells while the puzzle keeps a single solution.
    puzzle = full[:]
    order = list(range(CELLS))
    rng.shuffle(order)
    clues = CELLS
    for i in order:
        if clues <= target:
            break
        keep = puzzle[i]
        puzzle[i] = 0
        if count_solutions(puzzle, limit=2) == 1:
            clues -= 1
        else:
            puzzle[i] = keep

    # Expert puzzles should need more than singles. Try a few carvings.
    if difficulty == "expert":
        attempts = 0
        while grade(puzzle) != "expert" and attempts < 12:
            attempts += 1
            extra = [i for i in order if puzzle[i] and clues > 20]
            if not extra:
                break
            rng.shuffle(extra)
            for i in extra[:8]:
                keep = puzzle[i]
                puzzle[i] = 0
                if count_solutions(puzzle, limit=2) == 1:
                    clues -= 1
                    if grade(puzzle) == "expert":
                        break
                else:
                    puzzle[i] = keep
            if grade(puzzle) == "expert":
                break
            puzzle = full[:]
            clues = CELLS
            rng.shuffle(order)
            for i in order:
                if clues <= max(target - 2, 21) or grade(puzzle) == "expert":
                    break
                keep = puzzle[i]
                puzzle[i] = 0
                if count_solutions(puzzle, limit=2) == 1:
                    clues -= 1
                else:
                    puzzle[i] = keep

    return puzzle, full


def hint(grid: list[int], solution: list[int]) -> tuple[int, int, str]:
    """Return (cell, value, explanation) using a simple logical step."""
    if 0 not in grid:
        return -1, 0, "The grid is full."
    cands = candidates(grid)
    for i in range(CELLS):
        if not grid[i] and len(cands[i]) == 1:
            v = next(iter(cands[i]))
            return i, v, "Naked single: only one value fits this cell."
    for unit in UNITS:
        for v in range(1, 10):
            spots = [i for i in unit if not grid[i] and v in cands[i]]
            if len(spots) == 1:
                return spots[0], v, "Hidden single: this value fits only one cell in its unit."
    # Fallback: reveal a cell from the solution.
    for i in range(CELLS):
        if not grid[i]:
            return i, solution[i], "No simple step found. This is the solution value."
    return -1, 0, "No hint available."
