"""PIF (Program Internal Form): list of (token, ST position), as in Lab 3 (pif.c).

For keywords, operators and separators the token is the symbol itself and the
position is None (printed "-"); identifiers use "id", constants "const".
"""


class Pif:
    def __init__(self):
        self.items = []

    def add(self, token, pos=None):
        self.items.append((token, pos))

    def __len__(self):
        return len(self.items)

    def to_text(self):
        lines = [f"PROGRAM INTERNAL FORM ({len(self.items)} tokens)",
                 f"{'token':<10} ST position (bucket, index)"]
        for token, pos in self.items:
            lines.append(f"{token:<10} -" if pos is None else f"{token:<10} ({pos[0]}, {pos[1]})")
        return '\n'.join(lines) + '\n'
