"""LL(1) parsing: FIRST, FOLLOW, the LL(1) table and the parsing algorithm.

FIRST(alpha)  = terminals that can begin a word derived from alpha
                (plus EPS when alpha can derive the empty word).
FOLLOW(A)     = terminals that can appear right after A in a sentential form
                ('$' marks the end of the input).
LL(1) table   M[A, a] = production number i of A -> alpha such that
                a in FIRST(alpha), or EPS in FIRST(alpha) and a in FOLLOW(A).
                The grammar is LL(1) iff no cell receives two productions.
Parsing       configuration (input stack, working stack, output):
                top = nonterminal A, current token a -> expand with M[A, a]
                top = terminal equal to a              -> pop (advance)
                top = '$' and a = '$'                  -> accept
                anything else                          -> syntax error
The output is the sequence of production numbers in the order they are
applied, which is exactly the LEFTMOST derivation of the input.
"""

from grammar import format_production, format_rhs

EPS = 'ε'
END = '$'


# ---------------------------------------------------------------- FIRST
def first_sets(grammar):
    """Fixed-point computation of FIRST(A) for every nonterminal A."""
    first = {a: set() for a in grammar.nonterminals}
    changed = True
    while changed:
        changed = False
        for lhs, rhs in grammar.productions:
            add = first_of_sequence(rhs, first, grammar)
            if not add <= first[lhs]:
                first[lhs] |= add
                changed = True
    return first


def first_of_sequence(symbols, first, grammar):
    """FIRST of a sequence X1 X2 ... Xn (concatenation of length 1)."""
    result = set()
    for symbol in symbols:
        if grammar.is_terminal(symbol):
            result.add(symbol)
            return result
        result |= first[symbol] - {EPS}
        if EPS not in first[symbol]:
            return result
    result.add(EPS)          # every symbol can vanish (or the sequence is empty)
    return result


# --------------------------------------------------------------- FOLLOW
def follow_sets(grammar, first):
    follow = {a: set() for a in grammar.nonterminals}
    follow[grammar.start].add(END)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in grammar.productions:
            for i, symbol in enumerate(rhs):
                if not grammar.is_nonterminal(symbol):
                    continue
                # A -> alpha B beta : FIRST(beta) - {eps} in FOLLOW(B);
                # if beta =>* eps then FOLLOW(A) in FOLLOW(B)
                rest = first_of_sequence(rhs[i + 1:], first, grammar)
                add = rest - {EPS}
                if EPS in rest:
                    add |= follow[lhs]
                if not add <= follow[symbol]:
                    follow[symbol] |= add
                    changed = True
    return follow


# ------------------------------------------------------------ LL(1) table
class LL1Table:
    def __init__(self, grammar):
        self.grammar = grammar
        self.first = first_sets(grammar)
        self.follow = follow_sets(grammar, self.first)
        self.cells = {}           # (A, a) -> production number
        self.conflicts = []       # (A, a, existing number, new number)
        for number, (lhs, rhs) in enumerate(grammar.productions, 1):
            first_rhs = first_of_sequence(rhs, self.first, grammar)
            lookaheads = first_rhs - {EPS}
            if EPS in first_rhs:
                lookaheads |= self.follow[lhs]
            for a in sorted(lookaheads):
                key = (lhs, a)
                if key in self.cells and self.cells[key] != number:
                    self.conflicts.append((lhs, a, self.cells[key], number))
                else:
                    self.cells[key] = number

    @property
    def is_ll1(self):
        return not self.conflicts

    def get(self, nonterminal, terminal):
        return self.cells.get((nonterminal, terminal))

    def expected(self, nonterminal):
        return sorted(a for (n, a) in self.cells if n == nonterminal)

    def describe(self):
        g = self.grammar
        out = ['FIRST sets:']
        for a in g.nonterminals:
            out.append(f'  FIRST({a}) = {{ {", ".join(_sorted(self.first[a]))} }}')
        out.append('')
        out.append('FOLLOW sets:')
        for a in g.nonterminals:
            out.append(f'  FOLLOW({a}) = {{ {", ".join(_sorted(self.follow[a]))} }}')
        out.append('')
        out.append('LL(1) table  M[A, a] = (right-hand side, production number)')
        out.append('  (rows for terminals: M[a, a] = pop; M[$, $] = acc; every other cell = error)')
        for a in g.nonterminals:
            for t in g.terminals + [END]:
                number = self.cells.get((a, t))
                if number is not None:
                    out.append(f'  M[{a}, {t}] = ({format_rhs(g.production(number)[1])}, {number})')
        out.append('')
        if self.conflicts:
            out.append(f'The grammar is NOT LL(1): {len(self.conflicts)} conflict(s)')
            for a, t, old, new in self.conflicts:
                out.append(f'  M[{a}, {t}]: production {old} ({format_production(*g.production(old))})'
                           f' and production {new} ({format_production(*g.production(new))})')
        else:
            out.append('No conflicts: the grammar is LL(1).')
        return '\n'.join(out)


def _sorted(symbols):
    # EPS and END last, the rest alphabetically
    return sorted(symbols, key=lambda s: (s in (EPS, END), s))


# ------------------------------------------------------------ the parser
class ParseResult:
    def __init__(self, accepted, productions, error=None, trace=None, error_position=0):
        self.accepted = accepted
        self.productions = productions      # numbers, leftmost-derivation order
        self.error = error                  # message, or None
        self.error_position = error_position  # index of the offending token
        self.trace = trace or []            # list of (input, stack, output, action)


def parse(table, tokens, keep_trace=False):
    """Run the LL(1) algorithm on a list of terminals."""
    if not table.is_ll1:
        raise ValueError('the grammar is not LL(1); see LL1Table.conflicts')
    g = table.grammar
    tokens = list(tokens)
    for i, tok in enumerate(tokens):
        if not g.is_terminal(tok):
            return ParseResult(False, [], f'token #{i + 1} "{tok}" is not a terminal of the grammar',
                               error_position=i)

    stack = [END, g.start]            # working stack, top at the end
    pos = 0                           # current position in the input
    output = []
    trace = []

    def snapshot(action):
        if keep_trace:
            trace.append((' '.join(tokens[pos:] + [END]),
                          ' '.join(reversed(stack)),
                          ' '.join(map(str, output)) or EPS,
                          action))

    while True:
        top = stack[-1]
        current = tokens[pos] if pos < len(tokens) else END
        if top == END and current == END:
            snapshot('acc')
            return ParseResult(True, output, None, trace)
        if top == END or g.is_terminal(top):
            if top == current:
                snapshot('pop')
                stack.pop()
                pos += 1
                continue
            snapshot('err')
            expected = 'end of input' if top == END else f'"{top}"'
            return ParseResult(False, output, _error(pos, current, expected), trace, pos)
        number = table.get(top, current)
        if number is None:
            snapshot('err')
            expected = ', '.join(f'"{a}"' for a in table.expected(top))
            return ParseResult(False, output, _error(pos, current, f'one of {expected} (while parsing {top})'),
                               trace, pos)
        rhs = g.production(number)[1]
        snapshot(f'expand {number}')
        stack.pop()
        stack.extend(reversed(rhs))
        output.append(number)


def _error(pos, current, expected):
    found = 'end of input' if current == END else f'"{current}"'
    return f'syntax error at token #{pos + 1}: found {found}, expected {expected}'
