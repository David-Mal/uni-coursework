"""Requirement 3: compare the C LL(1) parser with the yacc (bison) parser of Lab 6.

Run:  python compare.py     (compiles both parsers, results go to results.txt)
"""
import os
import random
import re
import shutil
import subprocess
import sys
import time
from collections import Counter

from validate import IN7, OUT, mutate
from grammar import Grammar
from sequence import read_sequence

HERE = os.path.dirname(os.path.abspath(__file__))
LAB6 = os.path.join(HERE, '..', 'LAB6')
YACC = os.path.join(OUT, 'yacc')                 # working copy of Lab 6, so LAB6 is not modified
GRAMMAR = os.path.join(IN7, 'g_barca.in')
MSYS = r'C:\msys64'
os.environ['PATH'] = os.pathsep.join([MSYS + r'\ucrt64\bin', MSYS + r'\usr\bin', os.environ['PATH']])
LL1_EXE = os.path.join(HERE, 'parser.exe')
YACC_EXE = os.path.join(YACC, 'barca.exe')
YACC_CORE = os.path.join(YACC, 'core.exe')
# Lab 6 writes 4 files (the .prod file is huge). This small main only scans and parses,
# so that the time of the analysis itself can be measured too.
CORE_MAIN = r'''
#include <stdio.h>
#include "parser_support.h"
extern FILE *yyin; extern int yyparse(void);
SymTab symtab; Pif pif; char last_token[128]; static int n;
void record_production(int number, const char *text) { (void)number; (void)text; n++; }
void lex_error(int l, const char *m, const char *t) { printf("%d %s %s", l, m, t); }
void syntax_error(const char *m) { printf("%s", m); }
int main(int argc, char **argv) {
    if (argc < 2 || !(yyin = fopen(argv[1], "r"))) return 1;
    st_init(&symtab); pif_init(&pif);
    int rc = yyparse();
    printf("%d productions\n", n);
    return rc;
}
'''
report = []


def say(text=''):
    print(text)
    report.append(text)


def best_time(commands, cwd, repeat=3):
    """Best wall-clock time (seconds) for running the commands one after the other."""
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        for c in commands:
            subprocess.run(c, cwd=cwd, check=True, capture_output=True)
        times.append(time.perf_counter() - t)
    return min(times)


# ------------------------------------------------------------- run one parser
def run_ll1(pif):
    """(accepted, position of the wrong token, list of production numbers)"""
    out = subprocess.run([LL1_EXE, GRAMMAR, pif], capture_output=True, text=True).stdout
    error = re.search(r'token #(\d+)', out)
    prods = [int(x) for x in out.rsplit('productions:', 1)[1].split()]
    return out.startswith('ACCEPTED'), int(error.group(1)) if error else None, prods


def run_yacc(source, prefix):
    p = subprocess.run([YACC_EXE, source, prefix], capture_output=True, text=True)
    if p.returncode == 2 or 'Lexical' in p.stderr:
        sys.exit('unexpected lexical error: ' + p.stderr)
    with open(prefix + '.pif') as f:             # the parser stops right after the wrong token
        n = int(re.search(r'\d+', f.readline()).group())
    with open(prefix + '.prod') as f:
        lhs = [line.split()[2] for line in f if re.match(r'\d+ +\d+ +\w+ ->', line)]
    if p.returncode == 0:
        return True, None, lhs
    return False, n + 1 if 'unexpected end of file' in p.stderr else n, lhs


def save(name, text):
    path = os.path.join(OUT, name)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return path


# --------------------------------------------------------------- the 4 parts
def compile_both():
    os.makedirs(YACC, exist_ok=True)
    for f in ('barca.y', 'barca.l', 'main.c', 'symtab.c', 'symtab.h', 'pif.c', 'pif.h', 'parser_support.h'):
        shutil.copy(os.path.join(LAB6, f), YACC)
    t_ll1 = best_time([['gcc', '-O2', '-o', 'parser.exe', 'parser.c']], HERE)
    t_yacc = best_time([['bison', '-d', '-o', 'barca.tab.c', 'barca.y'], ['flex', 'barca.l'],
                        ['gcc', '-O2', '-o', 'barca.exe', 'barca.tab.c', 'lex.yy.c', 'symtab.c', 'pif.c', 'main.c']],
                       YACC)
    with open(os.path.join(YACC, 'core.c'), 'w') as f:
        f.write(CORE_MAIN)
    subprocess.run(['gcc', '-O2', '-o', 'core.exe', 'barca.tab.c', 'lex.yy.c', 'symtab.c', 'pif.c', 'core.c'],
                   cwd=YACC, check=True)
    say('1. COMPILATION TIME (best of 3, gcc -O2)')
    say(f'   C LL(1): gcc                 {t_ll1:6.2f} s')
    say(f'   yacc:    bison + flex + gcc  {t_yacc:6.2f} s')


def random_program(grammar, rnd, max_tokens=400):
    """A random CORRECT program: expand the productions of the grammar at random."""
    tokens, stack = [], [grammar.start]
    while stack:
        symbol = stack.pop()
        if grammar.is_terminal(symbol):
            tokens.append(symbol)
            continue
        options = [rhs for _, rhs in grammar.productions_of(symbol)]
        if len(tokens) + len(stack) > max_tokens // 4:         # long enough: prefer the short way out
            options = [min(options, key=len)] if symbol != 'statement' else [('print_statement',)]
        stack.extend(reversed(rnd.choice(options)))
    return tokens


def behaviour(programs, grammar):
    rnd = random.Random(2026)
    same = accepted = 0
    total = 600
    for k in range(total):
        # half correct programs, half real programs with random changes
        tokens = random_program(grammar, rnd) if k % 2 else mutate(rnd.choice(programs), grammar.terminals, rnd)
        # the same program for both: tokens for LL(1), source text for yacc
        source = ' '.join({'id': 'x', 'const': '5'}.get(t, t) for t in tokens)
        ll1 = run_ll1(save('c.in', '\n'.join(tokens)))[:2]
        yacc = run_yacc(save('c.barca', source + '\n'), os.path.join(OUT, 'c'))[:2]
        accepted += ll1[0]
        same += ll1 == yacc
        if ll1 != yacc:
            say(f'   DIFFERENT: LL(1) {ll1}, yacc {yacc}: {source[:100]}')
    say('\n2. BEHAVIOUR')
    say(f'   random programs with the same verdict and the same wrong token: {same}/{total}'
        f' ({accepted} accepted, {total - accepted} rejected)')
    for name in ('syntax_error1', 'syntax_error2', 'syntax_error3'):
        a = run_ll1(os.path.join(IN7, name + '.pif'))[:2]
        b = run_yacc(os.path.join(IN7, name + '.barca'), os.path.join(OUT, name))[:2]
        say(f'   {name}: LL(1) wrong token #{a[1]}, yacc wrong token #{b[1]}')


def structure(grammar):
    say('\n3. SYNTACTIC COMPARISON (how many times each construct was recognized)')
    for name in ('program1', 'program2'):
        _, _, prods = run_ll1(os.path.join(IN7, name + '.pif'))
        _, _, lhs = run_yacc(os.path.join(IN7, name + '.barca'), os.path.join(OUT, name))
        a = Counter(grammar.production(p)[0].replace('for_loop', 'for_statement') for p in prods)
        b = Counter(lhs)
        say(f'   {name}: LL(1) {len(prods)} productions, yacc {len(lhs)} productions')
        for c in ('statement', 'assignment', 'print_statement', 'if_statement', 'for_statement', 'record', 'pair',
                  'operation', 'simple_condition'):
            say(f'      {c:<18} LL(1) {a[c]:>3}   yacc {b[c]:>3}   {"same" if a[c] == b[c] else "DIFFERENT"}')


def execution_time():
    say('\n4. EXECUTION TIME (best of 3; program = program1 repeated)')
    say('      copies     tokens   C LL(1)      yacc   yacc without writing files')
    with open(os.path.join(IN7, 'program1.barca'), encoding='utf-8') as f:
        text = f.read()
    for copies in (100, 1000, 5000, 10000):
        source = save('big.barca', text * copies)
        prefix = os.path.join(OUT, 'big')
        t_yacc = best_time([[YACC_EXE, source, prefix]], HERE)
        t_core = best_time([[YACC_CORE, source]], HERE)
        t_ll1 = best_time([[LL1_EXE, GRAMMAR, prefix + '.pif']], HERE)      # the PIF written by yacc/flex
        say(f'      {copies:>6} {319 * copies:>10} {t_ll1:>7.2f} s {t_yacc:>7.2f} s {t_core:>7.2f} s')
    for ext in ('.barca', '.pif', '.prod', '.st', '.err'):          # hundreds of MB, not needed any more
        os.remove(prefix + ext)


def loc(path):
    """Non-empty lines."""
    with open(path, encoding='utf-8') as f:
        return sum(1 for line in f if line.strip())


def code_size():
    ll1 = loc(os.path.join(HERE, 'parser.c'))
    g = loc(GRAMMAR)
    by_hand = {f: loc(os.path.join(YACC, f)) for f in sorted(os.listdir(YACC))
               if f in ('barca.y', 'barca.l', 'main.c', 'symtab.c', 'symtab.h', 'pif.c', 'pif.h', 'parser_support.h')}
    generated = loc(os.path.join(YACC, 'barca.tab.c')) + loc(os.path.join(YACC, 'lex.yy.c'))
    say('\n5. CODE SIZE (non-empty lines)')
    say(f'   C LL(1): parser.c {ll1} + grammar file {g} = {ll1 + g}')
    say(f'   yacc:    written by hand {sum(by_hand.values())} '
        f'({", ".join(f"{k} {v}" for k, v in by_hand.items())})')
    say(f'            generated by bison and flex {generated}')


if __name__ == '__main__':
    grammar = Grammar.from_file(GRAMMAR)
    programs = [read_sequence(os.path.join(IN7, p))[0] for p in ('program1.pif', 'program2.pif')]
    compile_both()
    behaviour(programs, grammar)
    structure(grammar)
    execution_time()
    code_size()
    with open(os.path.join(HERE, 'results.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(report) + '\n')
