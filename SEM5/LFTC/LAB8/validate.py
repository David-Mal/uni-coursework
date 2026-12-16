"""Requirement 2: the C parser must behave exactly like the Python original (Lab 7).

Every test gives the same grammar and the same input to both programs and
compares verdict + error message + string of productions.
Run:  python validate.py        (parser.exe must be compiled first)
"""
import itertools
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB7 = os.path.join(HERE, '..', 'LAB7')
IN7 = os.path.join(LAB7, 'input')
OUT = os.path.join(HERE, 'out')
sys.path.insert(0, LAB7)
from grammar import Grammar, GrammarError          # noqa: E402  (the original, Lab 7)
from ll1 import LL1Table, parse                    # noqa: E402
from sequence import read_sequence                 # noqa: E402


def run_python(grammar_file, input_file):
    try:
        table = LL1Table(Grammar.from_file(grammar_file))
    except GrammarError:
        return 'BAD GRAMMAR'
    if not table.is_ll1:
        return f'NOT LL(1): {len(table.conflicts)} conflict(s)'
    r = parse(table, read_sequence(input_file)[0])
    lines = ['ACCEPTED'] if r.accepted else ['REJECTED', r.error]
    return '\n'.join(lines + [' '.join(['productions:'] + [str(p) for p in r.productions])])


def run_c(grammar_file, input_file):
    p = subprocess.run([os.path.join(HERE, 'parser.exe'), grammar_file, input_file],
                       capture_output=True, text=True)
    if p.returncode not in (0, 3, 4):
        return 'BAD GRAMMAR' if p.returncode == 1 else f'CRASH {p.returncode}'
    return p.stdout.rstrip('\n')


def write(name, text):
    path = os.path.join(OUT, name)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return path


def mutate(tokens, alphabet, rnd):
    """Delete, insert, replace or swap one or two random tokens."""
    t = list(tokens)
    for _ in range(rnd.randint(1, 2)):
        i = rnd.randrange(len(t) - 1)
        kind = rnd.randrange(4)
        if kind == 0:
            del t[i]
        elif kind == 1:
            t.insert(i, rnd.choice(alphabet))
        elif kind == 2:
            t[i] = rnd.choice(alphabet)
        else:
            t[i], t[i + 1] = t[i + 1], t[i]
    return t


BAD_GRAMMARS = {
    'undeclared symbol': 'nonterminals = S\nterminals = a\nstart = S\nproductions\nS -> b\n',
    'terminal on the left side': 'nonterminals = S\nterminals = a\nstart = S\nproductions\na -> S\n',
    'nonterminal without productions': 'nonterminals = S A\nterminals = a\nstart = S\nproductions\nS -> a A\n',
    'empty alternative': 'nonterminals = S\nterminals = a b\nstart = S\nproductions\nS -> a | | b\n',
    'epsilon mixed with symbols': 'nonterminals = S\nterminals = a\nstart = S\nproductions\nS -> a epsilon\n',
    'missing arrow': 'nonterminals = S\nterminals = a\nstart = S\nproductions\nS a\n',
    'start is a terminal': 'nonterminals = S\nterminals = a\nstart = a\nproductions\nS -> a\n',
}


def cases():
    """(group, description, grammar file, input file)"""
    def g(n):
        return os.path.join(IN7, n)
    for gr, seq in (('g_seminar.in', 'seq_seminar_ok.in'), ('g_seminar.in', 'seq_seminar_bad.in'),
                    ('g_seminar.in', 'seq_seminar_empty.in'), ('g_expr.in', 'seq_expr.in'),
                    ('g_not_ll1.in', 'seq_seminar_ok.in'), ('g_barca.in', 'program1.pif'),
                    ('g_barca.in', 'program2.pif'), ('g_barca.in', 'syntax_error1.pif'),
                    ('g_barca.in', 'syntax_error2.pif'), ('g_barca.in', 'syntax_error3.pif')):
        yield '1. Lab 7 inputs', seq, g(gr), g(seq)
    for n in range(7):
        for w in itertools.product('xy', repeat=n):
            yield '2. all words over {x,y}, length <= 6', ' '.join(w), g('g_seminar.in'), write('w.in', ' '.join(w))
    rnd = random.Random(8)
    barca = Grammar.from_file(g('g_barca.in'))
    programs = [read_sequence(g(p))[0] for p in ('program1.pif', 'program2.pif')]
    for k in range(300):
        t = mutate(rnd.choice(programs), barca.terminals, rnd)
        yield '3. BarcaScript programs with random changes', f'#{k}', g('g_barca.in'), write('m.in', '\n'.join(t))
    for title, text in BAD_GRAMMARS.items():
        yield '4. wrong grammar files', title, write('bad.in', text), g('seq_seminar_ok.in')
    yield '5. limits', 'unknown token', g('g_seminar.in'), write('l.in', 'x z y')
    yield '5. limits', 'one line, 1000 tokens', g('g_barca.in'), write('l.in', ' '.join(['announce const'] * 500))
    yield '5. limits', 'x^3000 y^3000', g('g_seminar.in'), write('l.in', '\n'.join(['x'] * 3000 + ['y'] * 3000))
    yield '5. limits', 'x^20000 y^20000', g('g_seminar.in'), write('l.in', '\n'.join(['x'] * 20000 + ['y'] * 20000))


def main():
    os.makedirs(OUT, exist_ok=True)
    totals, failures = {}, []
    for group, title, gr, inp in cases():
        expected, got = run_python(gr, inp), run_c(gr, inp)
        ok, n = totals.get(group, (0, 0))
        totals[group] = (ok + (expected == got), n + 1)
        if expected != got:
            failures.append(f'{group} / {title}\n    Python: {expected[:150]!r}\n    C:      {got[:150]!r}')
    print('VALIDATION: C translation vs Python original')
    for group, (ok, n) in totals.items():
        print(f'  {group:<46} {ok}/{n} identical')
    for f in failures:
        print('DIFFERENT:', f)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
