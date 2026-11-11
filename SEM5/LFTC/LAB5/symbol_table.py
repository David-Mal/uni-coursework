"""Symbol Table: hash table with separate chaining, implemented from scratch.

Same structure and output as Lab 3 (symtab.c):
  - 97 buckets, each bucket is a singly linked list of Node objects
    (no Python dict / set is used as the table);
  - djb2 hash: h = 5381, h = h*33 + c for every byte, then h mod 97.
    C uses 'unsigned long', which is 64 bits on Linux (where the reference
    outputs were produced), so h is reduced modulo 2^64 at every step;
  - position = (bucket, index in the chain); new entries are appended at the
    END of the chain and the table never resizes, so positions never change;
  - one table for identifiers and constants; strings keep their quotes.
"""

ST_SIZE = 97
_MASK64 = (1 << 64) - 1

IDENTIFIER = 'identifier'
NUMBER = 'number'
STRING = 'string'


class Node:
    __slots__ = ('lexeme', 'kind', 'next')

    def __init__(self, lexeme, kind):
        self.lexeme = lexeme
        self.kind = kind
        self.next = None


def st_hash(lexeme):
    """djb2 on the bytes of the lexeme (latin-1: one char = one byte)."""
    h = 5381
    for byte in lexeme.encode('latin-1'):
        h = (h * 33 + byte) & _MASK64
    return h % ST_SIZE


class SymbolTable:
    def __init__(self):
        self.buckets = [None] * ST_SIZE
        self.count = 0

    def lookup(self, lexeme):
        """(bucket, index) or None if the lexeme is not in the table."""
        b = st_hash(lexeme)
        node, i = self.buckets[b], 0
        while node is not None:
            if node.lexeme == lexeme:
                return b, i
            node, i = node.next, i + 1
        return None

    def insert(self, lexeme, kind):
        """Position of the lexeme; it is appended at the end of its chain if new."""
        pos = self.lookup(lexeme)
        if pos is not None:
            return pos
        b = st_hash(lexeme)
        new = Node(lexeme, kind)
        if self.buckets[b] is None:
            self.buckets[b] = new
            i = 0
        else:
            last, i = self.buckets[b], 1
            while last.next is not None:
                last, i = last.next, i + 1
            last.next = new
        self.count += 1
        return b, i

    def entries(self):
        """[(bucket, index, kind, lexeme)] in bucket order."""
        result = []
        for b in range(ST_SIZE):
            node, i = self.buckets[b], 0
            while node is not None:
                result.append((b, i, node.kind, node.lexeme))
                node, i = node.next, i + 1
        return result

    def to_text(self):
        lines = [f"SYMBOL TABLE (hash table, {ST_SIZE} buckets, {self.count} entries)",
                 f"{'bucket':<8} {'index':<6} {'kind':<12} lexeme"]
        lines += [f"{b:<8} {i:<6} {kind:<12} {lexeme}" for b, i, kind, lexeme in self.entries()]
        return '\n'.join(lines) + '\n'
