from charset import SpecError, format_charset

EPS = 'eps'


class RegularGrammar:
    def __init__(self, nonterminals, terminals, start, productions):
        self.nonterminals = list(dict.fromkeys(nonterminals))
        self.terminals = set(terminals)
        self.start = start
        self.productions = {A: set() for A in self.nonterminals}
        for lhs, terminal, nonterminal in productions:
            if lhs not in self.productions:
                raise SpecError(f"left side {lhs} is not a nonterminal")
            self.productions[lhs].add((terminal, nonterminal))
        self._validate()

    def _validate(self):
        if self.start not in self.nonterminals:
            raise SpecError(f"start symbol {self.start} is not in N")
        start_on_right = False
        for lhs, rhs in self.productions.items():
            for terminal, nonterminal in rhs:
                if terminal is None:
                    if lhs != self.start:
                        raise SpecError(f"{lhs} -> {EPS}: only the start symbol may derive {EPS}")
                    continue
                if terminal not in self.terminals:
                    raise SpecError(f"{lhs}: terminal {terminal!r} is not in Sigma")
                if nonterminal is not None and nonterminal not in self.productions:
                    raise SpecError(f"{lhs}: {nonterminal} is not a nonterminal")
                start_on_right |= nonterminal == self.start
        if (None, None) in self.productions[self.start] and start_on_right:
            raise SpecError(f"{self.start} -> {EPS} is not allowed because "
                            f"{self.start} appears on a right-hand side")

    def generates(self, word):

        if not word:
            return (None, None) in self.productions[self.start]
        current = {self.start}
        for i, symbol in enumerate(word):
            last = i == len(word) - 1
            if last:
                return any((symbol, None) in self.productions[A] for A in current)
            current = {B for A in current for a, B in self.productions[A]
                       if a == symbol and B is not None}
            if not current:
                return False

    def alternatives(self, lhs):

        by_nonterminal = {}
        for terminal, nonterminal in self.productions[lhs]:
            if terminal is not None:
                by_nonterminal.setdefault(nonterminal, set()).add(terminal)
        order = {A: i for i, A in enumerate(self.nonterminals)}
        result = [f"{format_charset(by_nonterminal[B])} {B}"
                  for B in sorted((B for B in by_nonterminal if B is not None), key=order.get)]
        if None in by_nonterminal:
            result.append(format_charset(by_nonterminal[None]))
        if (None, None) in self.productions[lhs]:
            result.append(EPS)
        return result

    def production_count(self):

        return sum(len(rhs) for rhs in self.productions.values())

    def to_text(self):

        lines = [
            f"nonterminals = {' '.join(self.nonterminals)}",
            f"terminals    = {format_charset(self.terminals)}",
            f"start        = {self.start}",
            "productions",
        ]
        width = max(len(A) for A in self.nonterminals)
        lines += [f"  {A:<{width}} -> {' | '.join(self.alternatives(A))}"
                  for A in self.nonterminals if self.productions[A]]
        return '\n'.join(lines) + '\n'

    def __str__(self):
        return (f"# regular (right-linear) grammar, {self.production_count()} productions "
                f"when character sets are expanded\n" + self.to_text())
