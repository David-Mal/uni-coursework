from charset import fresh_name
from regular_grammar import RegularGrammar


def fa_to_rg(fa):

    nonterminals = list(fa.states)
    productions = []
    for (p, a), targets in fa.transitions.items():
        for q in targets:
            productions.append((p, a, q))
            if q in fa.finals:
                productions.append((p, a, None))

    start = fa.initial
    if fa.initial in fa.finals:
        if any(fa.initial in targets for targets in fa.transitions.values()):
            start = fresh_name(fa.initial + "'", nonterminals)
            nonterminals.insert(0, start)
            productions += [(start, a, B) for lhs, a, B in productions if lhs == fa.initial]
        productions.append((start, None, None))

    return RegularGrammar(nonterminals, fa.alphabet, start, productions)
