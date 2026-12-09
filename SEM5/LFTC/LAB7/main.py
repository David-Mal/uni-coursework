"""LL(1) parser - command line program (Lab 7).

Usage:
  python main.py <grammar file> <sequence or PIF file> [output prefix] [--trace]

Writes:
  <prefix>.table   grammar, FIRST, FOLLOW, LL(1) table
  <prefix>.prod    2.a string of productions
  <prefix>.deriv   2.b string of derivations
  <prefix>.tree    2.c father / sibling table (+ an indented drawing)
  <prefix>.trace   configurations of the algorithm (only with --trace)
  <prefix>.err     the syntax error, or "No errors."
Exit code: 0 = accepted, 3 = syntax error, 4 = grammar not LL(1),
           1 = wrong usage / file or grammar format error.
"""

import os
import sys

from grammar import Grammar, GrammarError
from ll1 import LL1Table, parse
from parse_tree import build_tree, derivations_string, productions_string, table_string, tree_drawing
from sequence import read_sequence


def _write(path, text):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.rstrip('\n') + '\n')


def trace_string(trace):
    w_in = max([len('input stack')] + [len(t[0]) for t in trace]) + 2
    w_st = max([len('working stack')] + [len(t[1]) for t in trace]) + 2
    lines = [f'{"input stack":<{w_in}}{"working stack":<{w_st}}{"action":<10}output']
    for inp, stack, out, action in trace:
        lines.append(f'{inp:<{w_in}}{stack:<{w_st}}{action:<10}{out}')
    return '\n'.join(lines)


def run(grammar_path, sequence_path, prefix, keep_trace=False, stdout=sys.stdout):
    grammar = Grammar.from_file(grammar_path)
    table = LL1Table(grammar)
    _write(prefix + '.table', grammar.describe() + '\n\n' + table.describe())
    if not table.is_ll1:
        print(f'{grammar_path}: the grammar is NOT LL(1) ({len(table.conflicts)} conflicts) '
              f'-> {prefix}.table', file=stdout)
        return 4, table, None

    tokens, kind = read_sequence(sequence_path)
    result = parse(table, tokens, keep_trace=keep_trace)
    if keep_trace:
        _write(prefix + '.trace', trace_string(result.trace))

    header = f'input: {os.path.basename(sequence_path)} ({kind}, {len(tokens)} tokens)\n'
    if result.accepted:
        nodes = build_tree(grammar, result.productions)
        _write(prefix + '.prod', f'{header}STRING OF PRODUCTIONS ({len(result.productions)} productions, '
                                 f'leftmost derivation)\n\n' + productions_string(grammar, result.productions))
        _write(prefix + '.deriv', f'{header}STRING OF DERIVATIONS ({len(result.productions)} steps, '
                                  f'leftmost derivation)\n\n' + derivations_string(grammar, result.productions))
        _write(prefix + '.tree', f'{header}PARSING TREE ({len(nodes)} nodes; father / sibling = 0 means none)\n\n'
                                 + table_string(nodes) + '\n\nDrawing:\n' + tree_drawing(nodes))
        _write(prefix + '.err', 'No errors.')
        print(f'{sequence_path}: ACCEPTED ({len(tokens)} tokens, {len(result.productions)} productions, '
              f'{len(nodes)} tree nodes) -> {prefix}.prod / .deriv / .tree / .table', file=stdout)
        return 0, table, result

    for ext in ('.prod', '.deriv', '.tree'):            # no stale outputs from an earlier run
        if os.path.exists(prefix + ext):
            os.remove(prefix + ext)
    pos = result.error_position
    context = ' '.join(tokens[max(0, pos - 6):pos]) + ' >>> ' + ' '.join(tokens[pos:pos + 3] or ['$'])
    _write(prefix + '.err', result.error + '\ncontext (>>> marks the error): ' + context
           + '\nproductions applied before the error: ' + (' '.join(map(str, result.productions)) or '-'))
    print(f'{sequence_path}: REJECTED - {result.error} -> {prefix}.err', file=stdout)
    return 3, table, result


def main(argv):
    args = [a for a in argv[1:] if a != '--trace']
    keep_trace = '--trace' in argv[1:]
    if len(args) < 2:
        print(f'Usage: python {os.path.basename(argv[0])} <grammar file> <sequence or PIF file> '
              f'[output prefix] [--trace]', file=sys.stderr)
        return 1
    grammar_path, sequence_path = args[0], args[1]
    prefix = args[2] if len(args) >= 3 else os.path.join(
        'out', os.path.splitext(os.path.basename(sequence_path))[0])
    os.makedirs(os.path.dirname(prefix) or '.', exist_ok=True)
    try:
        code, _, _ = run(grammar_path, sequence_path, prefix, keep_trace)
    except (OSError, GrammarError, ValueError) as e:
        print(f'error: {e}', file=sys.stderr)
        return 1
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv))
