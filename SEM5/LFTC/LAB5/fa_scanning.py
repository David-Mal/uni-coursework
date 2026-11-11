"""FA operations needed by the scanner (new in Lab 5).

The FiniteAutomaton class copied from Lab 4 only answers "is the WHOLE word
accepted?" (accepts). A scanner needs "how long is the longest prefix of the
text, starting at position i, that the FA accepts?". This module adds that
operation WITHOUT changing the Lab 4 code.

delta is stored by the Lab 4 class as a dictionary
    fa.transitions[(state, symbol)] = set of target states
so the simulation below keeps a SET of current states (it works for an NFA
too; for our deterministic automata the set always has at most one state).
"""

import os

from finite_automaton import FiniteAutomaton

TOKEN_AUTOMATA = ('identifier', 'integer', 'string')


def longest_accepted_prefix(fa, text, start=0):
    """Length of the longest prefix of text[start:] accepted by fa (0 = none).

    The FA is simulated one symbol at a time; every time the current set of
    states contains a final state, the position is remembered. The simulation
    stops when a symbol is not in Sigma or there is no transition (implicit
    error state). The empty word counts only if the initial state is final,
    and it gives length 0 anyway, so 0 always means "no token".
    """
    current = {fa.initial}
    last_final = 0
    i = start
    while i < len(text):
        symbol = text[i]
        if symbol not in fa.alphabet:
            break
        nxt = set()
        for state in current:
            nxt |= fa.transitions.get((state, symbol), set())
        if not nxt:
            break
        current = nxt
        i += 1
        if current & fa.finals:
            last_final = i - start
    return last_final


def load_token_automata(input_dir):
    """{'identifier': FA, 'integer': FA, 'string': FA} from input/fa_<name>.in."""
    automata = {}
    for name in TOKEN_AUTOMATA:
        fa = FiniteAutomaton.from_file(os.path.join(input_dir, f'fa_{name}.in'))
        if not fa.is_deterministic():
            raise ValueError(f'fa_{name}.in must be deterministic')
        automata[name] = fa
    return automata
