"""Context-free grammar G = (N, Sigma, P, S), read from a text file.

File format (one item per line, '#' at the start of a line = comment):

    nonterminals = S
    terminals    = x y
    start        = S
    productions
      S -> x S y | epsilon

A header list may continue on the next lines (lines without "key =").
Symbols are separated by blanks, so a terminal may contain any characters
(the BarcaScript grammar has terminals such as '->', '==' or '{'). In a
production line the FIRST '->' separates the left-hand side from the
right-hand side; every later '->' is an ordinary symbol. '|' separates
alternatives, 'epsilon' is the empty word. A line that starts with '|'
continues the alternatives of the previous left-hand side.

Every alternative becomes one numbered production (1, 2, 3, ... in file
order); these numbers are the ones printed in the string of productions.
"""

EPSILON = 'epsilon'


class GrammarError(Exception):
    pass


class Grammar:
    def __init__(self, nonterminals, terminals, start, productions):
        self.nonterminals = list(nonterminals)
        self.terminals = list(terminals)
        self.start = start
        # productions[i] = (lhs, rhs tuple); production number = i + 1.
        # An epsilon production has rhs == ().
        self.productions = [(lhs, tuple(rhs)) for lhs, rhs in productions]
        self._check()

    # ------------------------------------------------------------------ input
    @classmethod
    def from_file(cls, path):
        with open(path, encoding='utf-8') as f:
            return cls.from_text(f.read())

    @classmethod
    def from_text(cls, text):
        header = {}
        productions = []
        in_productions = False
        last_lhs = None
        for line_no, raw in enumerate(text.splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            if not in_productions:
                if line == 'productions':
                    in_productions = True
                    continue
                key, sep, value = line.partition('=')
                if sep and key.strip() in ('nonterminals', 'terminals', 'start'):
                    last_key = key.strip()
                    header[last_key] = value.split()
                elif header:                         # continuation of the previous list
                    header[last_key].extend(line.split())
                else:
                    raise GrammarError(f'line {line_no}: expected "key = value", got "{line}"')
                continue
            tokens = line.split()
            if tokens[0] == '|':                     # continuation line
                if last_lhs is None:
                    raise GrammarError(f'line {line_no}: "|" without a left-hand side')
                lhs, rhs_tokens = last_lhs, tokens[1:]
            else:
                if len(tokens) < 2 or tokens[1] != '->':
                    raise GrammarError(f'line {line_no}: expected "A -> ...", got "{line}"')
                lhs, rhs_tokens = tokens[0], tokens[2:]
            last_lhs = lhs
            for alternative in _split_alternatives(rhs_tokens, line_no):
                productions.append((lhs, alternative))
        for key in ('nonterminals', 'terminals', 'start'):
            if key not in header:
                raise GrammarError(f'missing "{key} = ..." line')
        if len(header['start']) != 1:
            raise GrammarError('start must be exactly one symbol')
        return cls(header['nonterminals'], header['terminals'], header['start'][0], productions)

    # ------------------------------------------------------------- checks
    def _check(self):
        overlap = set(self.nonterminals) & set(self.terminals)
        if overlap:
            raise GrammarError(f'symbols declared both as terminal and nonterminal: {sorted(overlap)}')
        if EPSILON in self.nonterminals or EPSILON in self.terminals:
            raise GrammarError(f'"{EPSILON}" is reserved for the empty word')
        if self.start not in self.nonterminals:
            raise GrammarError(f'start symbol {self.start} is not a nonterminal')
        if not self.productions:
            raise GrammarError('the grammar has no productions')
        for lhs, rhs in self.productions:
            # context free: the left-hand side is exactly one nonterminal
            if lhs not in self.nonterminals:
                raise GrammarError(f'left-hand side {lhs} is not a nonterminal')
            for symbol in rhs:
                if symbol not in self.nonterminals and symbol not in self.terminals:
                    raise GrammarError(f'undeclared symbol "{symbol}" in {format_production(lhs, rhs)}')
        missing = [a for a in self.nonterminals if not self.productions_of(a)]
        if missing:
            raise GrammarError(f'nonterminals without productions: {missing}')

    # ------------------------------------------------------------ queries
    def is_terminal(self, symbol):
        return symbol in self.terminals

    def is_nonterminal(self, symbol):
        return symbol in self.nonterminals

    def productions_of(self, nonterminal):
        """[(number, rhs)] for every production of the nonterminal."""
        return [(i + 1, rhs) for i, (lhs, rhs) in enumerate(self.productions) if lhs == nonterminal]

    def production(self, number):
        return self.productions[number - 1]

    def describe(self):
        lines = [f'N = {{ {", ".join(self.nonterminals)} }}',
                 f'Sigma = {{ {" ".join(self.terminals)} }}',
                 f'S = {self.start}',
                 'P:']
        for i, (lhs, rhs) in enumerate(self.productions, 1):
            lines.append(f'  {i:>3}. {format_production(lhs, rhs)}')
        return '\n'.join(lines)


def _split_alternatives(tokens, line_no):
    alternatives, current = [], []
    for tok in tokens + ['|']:
        if tok == '|':
            if not current:
                raise GrammarError(f'line {line_no}: empty alternative (write "{EPSILON}")')
            if current == [EPSILON]:
                alternatives.append(())
            elif EPSILON in current:
                raise GrammarError(f'line {line_no}: "{EPSILON}" must be alone in its alternative')
            else:
                alternatives.append(tuple(current))
            current = []
        else:
            current.append(tok)
    return alternatives


def format_rhs(rhs):
    return ' '.join(rhs) if rhs else EPSILON


def format_production(lhs, rhs):
    return f'{lhs} -> {format_rhs(rhs)}'
