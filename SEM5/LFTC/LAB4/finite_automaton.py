"""Finite automaton M = (Q, Sigma, delta, q0, F).

delta is stored as a dictionary (state, symbol) -> set of states, so the same
class represents both deterministic and non-deterministic automata.
"""

from charset import SpecError, format_charset, parse_charset, read_spec, require


class FiniteAutomaton:
    def __init__(self, states, alphabet, initial, finals, transitions):
        self.states = list(dict.fromkeys(states))   # keeps the order for display
        self.alphabet = set(alphabet)
        self.initial = initial
        self.finals = set(finals)
        self.transitions = {}
        for source, symbol, target in transitions:
            self.add_transition(source, symbol, target)
        self._validate()

    def add_transition(self, source, symbol, target):
        self.transitions.setdefault((source, symbol), set()).add(target)

    def _validate(self):
        if self.initial not in self.states:
            raise SpecError(f"initial state {self.initial} is not in Q")
        for state in self.finals:
            if state not in self.states:
                raise SpecError(f"final state {state} is not in Q")
        for (source, symbol), targets in self.transitions.items():
            for state in (source, *targets):
                if state not in self.states:
                    raise SpecError(f"transition uses unknown state {state}")
            if symbol not in self.alphabet:
                raise SpecError(f"transition uses symbol {symbol!r} which is not in Sigma")

    @classmethod
    def from_file(cls, path):
        header, body = read_spec(path, 'transitions')
        alphabet = set()
        for token in require(header, 'alphabet', path):
            alphabet |= parse_charset(token)
        initial = require(header, 'initial', path)
        if len(initial) != 1:
            raise SpecError(f"{path}: exactly one initial state is required")
        transitions = []
        for number, tokens in body:
            if len(tokens) != 3:
                raise SpecError(f"{path}, line {number}: expected 'state [symbols] state'")
            source, symbols, target = tokens
            transitions += [(source, a, target) for a in parse_charset(symbols)]
        try:
            return cls(require(header, 'states', path), alphabet, initial[0],
                       header.get('final', []), transitions)
        except SpecError as e:
            raise SpecError(f"{path}: {e}") from None

    def is_deterministic(self):
        return all(len(targets) == 1 for targets in self.transitions.values())

    def accepts(self, sequence):
        current = {self.initial}
        for symbol in sequence:
            if symbol not in self.alphabet:
                return False
            current = set().union(*(self.transitions.get((s, symbol), set()) for s in current))
            if not current:
                return False
        return bool(current & self.finals)

    def grouped_transitions(self):
        """[(source, {symbols}, target)] - one entry per pair of states."""
        groups = {}
        for (source, symbol), targets in self.transitions.items():
            for target in targets:
                groups.setdefault((source, target), set()).add(symbol)
        order = {state: i for i, state in enumerate(self.states)}
        return [(p, symbols, q) for (p, q), symbols in
                sorted(groups.items(), key=lambda item: (order[item[0][0]], order[item[0][1]]))]

    def to_text(self):
        """The FA in the same format as the input files."""
        lines = [
            f"states   = {' '.join(self.states)}",
            f"alphabet = {format_charset(self.alphabet)}",
            f"initial  = {self.initial}",
            f"final    = {' '.join(s for s in self.states if s in self.finals)}",
            "transitions",
        ]
        rows = [(p, format_charset(symbols), q) for p, symbols, q in self.grouped_transitions()]
        width = max(len(s) for s in self.states)
        set_width = max((len(symbols) for _, symbols, _ in rows), default=0)
        lines += [f"  {p:<{width}}  {symbols:<{set_width}}  {q}" for p, symbols, q in rows]
        return '\n'.join(lines) + '\n'

    def __str__(self):
        kind = 'deterministic (DFA)' if self.is_deterministic() else 'non-deterministic (NFA)'
        return f"# finite automaton, {kind}\n" + self.to_text()
