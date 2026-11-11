"""BarcaScript scanner with integrated finite automata (Lab 5).

Usage:  python scanner.py <source file> [output prefix]
Writes <prefix>.pif, <prefix>.st, <prefix>.err (same format as Lab 3) and
prints a one-line summary. Exit code: 0 = no lexical errors, 2 = lexical
errors, 1 = usage / file error.

The scanner reproduces LAB3/LFTC_LAB3/lexer.l. flex semantics are emulated:
at the current position every rule proposes a match length, the LONGEST match
wins and, on equal length, the rule written FIRST in lexer.l wins.
Identifiers, integer constants and string constants are recognized ONLY by
the Lab 4 finite automata (longest accepted prefix, see fa_scanning.py).
"""

import os
import re
import sys

from fa_scanning import load_token_automata, longest_accepted_prefix
from pif import Pif
from symbol_table import IDENTIFIER, NUMBER, STRING, SymbolTable

HERE = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(HERE, 'input')

# lexer.l, line 34 / 36-37 (literal alternatives)
KEYWORDS = ('Squad', 'if', 'else', 'end', 'for', 'in', 'and', 'or', 'announce', 'scout')
OPERATORS = ('==', '!=', '>=', '<=', '>', '<', '->', '=', '?', '+', '-')
SEPARATORS = ('(', ')', '[', ']', '{', '}', ',', ':')

# lexer.l, lines 46-49: used ONLY to measure the length of an erroneous lexeme
ERR_LEADING_ZERO = re.compile(r'0[0-9]+')
ERR_DIGIT_IDENT = re.compile(r'[0-9]+[A-Za-z_][A-Za-z0-9_]*')
ERR_BAD_STRING = re.compile(r'"[^"\n]*"')
ERR_UNTERMINATED = re.compile(r'"[^"\n]*')

# rules in lexer.l order: (name, action); action is 'skip', 'newline', 'token',
# ('symbol', pif token, ST kind) or ('error', message)
RULES = (
    ('whitespace', 'skip'),
    ('newline', 'newline'),
    ('comment', 'skip'),
    ('keyword', 'token'),
    ('operator', 'token'),
    ('separator', 'token'),
    ('identifier', ('symbol', 'id', IDENTIFIER)),
    ('integer', ('symbol', 'const', NUMBER)),
    ('string', ('symbol', 'const', STRING)),
    ('leading_zero', ('error', 'number with leading zero')),
    ('digit_identifier', ('error', 'identifier cannot start with a digit')),
    ('bad_string', ('error', 'illegal character inside string')),
    ('unterminated', ('error', 'unterminated string (missing closing quote)')),
    ('any', ('error', 'invalid character')),
)


def _literal(text, i, alternatives):
    return max((len(a) for a in alternatives if text.startswith(a, i)), default=0)


def _regex(pattern, text, i):
    m = pattern.match(text, i)
    return m.end() - i if m else 0


class Scanner:
    def __init__(self, input_dir=INPUT_DIR):
        self.fa = load_token_automata(input_dir)

    def candidates(self, text, i):
        """Match length of every rule (same order as RULES) at position i."""
        c = text[i]
        ws = 0
        while i + ws < len(text) and text[i + ws] in ' \t\r':
            ws += 1
        comment = 0
        if c == '#':
            end = text.find('\n', i)
            comment = (len(text) if end < 0 else end) - i
        return (
            ws,
            1 if c == '\n' else 0,
            comment,
            _literal(text, i, KEYWORDS),
            _literal(text, i, OPERATORS),
            _literal(text, i, SEPARATORS),
            longest_accepted_prefix(self.fa['identifier'], text, i),
            longest_accepted_prefix(self.fa['integer'], text, i),
            longest_accepted_prefix(self.fa['string'], text, i),
            _regex(ERR_LEADING_ZERO, text, i),
            _regex(ERR_DIGIT_IDENT, text, i),
            _regex(ERR_BAD_STRING, text, i),
            _regex(ERR_UNTERMINATED, text, i),
            0 if c == '\n' else 1,
        )

    def scan(self, text):
        """Returns (pif, symbol table, errors); errors = [(line, message, lexeme)]."""
        pif, st, errors = Pif(), SymbolTable(), []
        i, line = 0, 1
        while i < len(text):
            lengths = self.candidates(text, i)
            best = max(range(len(RULES)), key=lambda r: (lengths[r], -r))
            length = lengths[best]
            lexeme = text[i:i + length]
            action = RULES[best][1]
            if action == 'newline':
                line += 1
            elif action == 'token':
                pif.add(lexeme)
            elif action != 'skip' and action[0] == 'symbol':
                pif.add(action[1], st.insert(lexeme, action[2]))
            elif action != 'skip':
                errors.append((line, action[1], lexeme))
            i += length
        return pif, st, errors


def default_prefix(source):
    """Source name without extension (same rule as Lab 3 main.c)."""
    dot = source.rfind('.')
    if dot >= 0 and '/' not in source[dot:] and '\\' not in source[dot:]:
        return source[:dot]
    return source


def _write(path, text):
    # latin-1 + LF: the bytes of the source are written back unchanged and the
    # files are identical to the Lab 3 outputs (produced on Linux)
    with open(path, 'w', encoding='latin-1', newline='\n') as f:
        f.write(text)


def run(source, prefix=None, scanner=None, stderr=sys.stderr):
    """Scans a file and writes the 3 outputs. Returns (pif, st, errors)."""
    prefix = prefix or default_prefix(source)
    with open(source, encoding='latin-1', newline='') as f:   # bytes as chars, \r kept
        text = f.read()
    pif, st, errors = (scanner or Scanner()).scan(text)
    for line, message, lexeme in errors:
        print(f"Lexical error, line {line}: {message}: {lexeme}", file=stderr)
    _write(prefix + '.pif', pif.to_text())
    _write(prefix + '.st', st.to_text())
    _write(prefix + '.err', ''.join(f"line {l}: {m}: {x}\n" for l, m, x in errors)
           if errors else "No lexical errors.\n")
    return pif, st, errors


def main(argv):
    if len(argv) < 2:
        print(f"Usage: python {os.path.basename(argv[0])} <source file> [output prefix]",
              file=sys.stderr)
        return 1
    source = argv[1]
    prefix = argv[2] if len(argv) >= 3 else default_prefix(source)
    try:
        pif, st, errors = run(source, prefix)
    except OSError as e:
        print(f"cannot open/create file: {e}", file=sys.stderr)
        return 1
    print(f"{source}: {len(pif)} tokens, {st.count} ST entries, {len(errors)} lexical errors"
          f" -> {prefix}.pif / {prefix}.st / {prefix}.err")
    return 0 if not errors else 2

# python scanner.py tests\program1.barca out\program1
if __name__ == '__main__':
    sys.exit(main(sys.argv))
