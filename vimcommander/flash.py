"""`s`: jump to a visible item by typing part of its name, then its label, as
flash.nvim / leap do in vim (Qt-free).

Each typed character narrows the visible items to those whose name contains
the text (smartcase); each match gets a one-letter label, nearest the cursor
first. Letters that would continue a match are never labels, so typing on
never jumps by mistake.
"""

LABELS = "asdfghjklqwertyuiopzxcvbnm"


def find(names: dict[int, str], typed: str) -> list[int]:
    """The rows (of `names`, row -> shown name) containing `typed`; smartcase."""
    if not typed:
        return []
    if typed != typed.lower():
        return [row for row, name in names.items() if typed in name]
    return [row for row, name in names.items() if typed in name.lower()]


def labels(names: dict[int, str], typed: str, rows: list[int], cursor: int) -> dict[str, int]:
    """Label -> row for the matching `rows`, nearest `cursor` first. Letters that
    follow the typed text in any match are left out: they mean "type more"."""
    sensitive = typed != typed.lower()
    taken = set()
    for row in rows:
        name = names[row] if sensitive else names[row].lower()
        start = name.find(typed)
        while start >= 0:
            after = name[start + len(typed):start + len(typed) + 1]
            if after:
                taken.add(after.lower())
            start = name.find(typed, start + 1)
    free = [c for c in LABELS if c not in taken]
    ordered = sorted(rows, key=lambda r: (abs(r - cursor), r))
    return dict(zip(free, ordered))


class Jump:
    """The state of one `s` jump: what's typed and the current labels."""

    def __init__(self, names: dict[int, str], cursor: int):
        self.names, self.cursor = names, cursor
        self.typed = ""
        self.rows: list[int] = []
        self.labels: dict[str, int] = {}

    def key(self, char: str) -> int | None | bool:
        """A typed character: the row to jump to (a label), True if it narrowed the
        matches, False if nothing would match (the character is dropped)."""
        if self.typed and char in self.labels:
            return self.labels[char]
        rows = find(self.names, self.typed + char)
        if not rows:
            return False
        self.typed += char
        self.rows = rows
        self.labels = labels(self.names, self.typed, rows, self.cursor)
        return True

    def back(self) -> None:
        """Backspace: one typed character less."""
        self.typed = self.typed[:-1]
        self.rows = find(self.names, self.typed)
        self.labels = labels(self.names, self.typed, self.rows, self.cursor)

    def nearest(self) -> int | None:
        return min(self.rows, key=lambda r: (abs(r - self.cursor), r)) if self.rows else None
