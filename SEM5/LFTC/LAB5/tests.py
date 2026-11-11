"""python -m unittest tests -v      (run inside the LAB5 folder)"""

import difflib
import io
import itertools
import os
import re
import unittest

from fa_scanning import load_token_automata, longest_accepted_prefix
from symbol_table import IDENTIFIER, NUMBER, STRING, SymbolTable, st_hash
from scanner import Scanner, default_prefix, run
from transformations import fa_to_rg

HERE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(HERE, 'input')
TESTS = os.path.join(HERE, 'tests')
OUT = os.path.join(HERE, 'out')
REFERENCE = os.path.join(HERE, '..', 'LAB3', 'LFTC_LAB3', 'out')

# the rules of LAB3/LFTC_LAB3/lexer.l (lines 39, 41, 43)
LEXER_L = {
    'identifier': re.compile(r'[A-Za-z][A-Za-z0-9_]*'),
    'integer': re.compile(r'0|-?[1-9][0-9]*'),
    'string': re.compile(r'"[ !#-~]*"'),
}
PROBE = ['a', 'Z', '_', '0', '1', '9', '-', '"', ' ', '!', '#', '~', '\t', '\xe9']
PRINTABLE = {chr(c) for c in range(32, 127)}
LETTERS = {chr(c) for c in range(ord('a'), ord('z') + 1)} | \
          {chr(c) for c in range(ord('A'), ord('Z') + 1)}
DIGITS = set('0123456789')

FA = load_token_automata(INPUT)
SCANNER = Scanner(INPUT)


def words(max_length):
    for n in range(max_length + 1):
        for w in itertools.product(PROBE, repeat=n):
            yield ''.join(w)


def edges(fa):
    """{(p, q): set of symbols}"""
    result = {}
    for (p, a), targets in fa.transitions.items():
        for q in targets:
            result.setdefault((p, q), set()).add(a)
    return result


def tokens(text):
    """PIF of text as a list: 'if', ('id', 'x'), ('const', '-5'), ..."""
    pif, st, errors = SCANNER.scan(text)
    by_pos = {(b, i): lexeme for b, i, _, lexeme in st.entries()}
    return [tok if pos is None else (tok, by_pos[pos]) for tok, pos in pif.items], errors


# --------------------------------------------------------------------------- FA
class TestAutomata(unittest.TestCase):
    def test_loaded_and_deterministic(self):
        for fa in FA.values():
            self.assertTrue(fa.is_deterministic())

    def test_same_language_as_lexer_l(self):
        """Exhaustive: every word of length <= 4 over PROBE (14^0..14^4 = 41371 words)."""
        for name, fa in FA.items():
            for w in words(4):
                self.assertEqual(fa.accepts(w), LEXER_L[name].fullmatch(w) is not None,
                                 f"{name}: {w!r}")

    def test_identifier_transitions(self):
        fa = FA['identifier']
        self.assertEqual(edges(fa), {('q0', 'q1'): LETTERS, ('q1', 'q1'): LETTERS | DIGITS | {'_'}})
        self.assertEqual((fa.initial, fa.finals), ('q0', {'q1'}))

    def test_integer_transitions(self):
        fa = FA['integer']
        self.assertEqual(edges(fa), {('q0', 'q1'): {'0'}, ('q0', 'q2'): {'-'},
                                     ('q0', 'q3'): DIGITS - {'0'}, ('q2', 'q3'): DIGITS - {'0'},
                                     ('q3', 'q3'): DIGITS})
        self.assertEqual((fa.initial, fa.finals), ('q0', {'q1', 'q3'}))

    def test_string_transitions(self):
        fa = FA['string']
        self.assertEqual(edges(fa), {('q0', 'q1'): {'"'}, ('q1', 'q1'): PRINTABLE - {'"'},
                                     ('q1', 'q2'): {'"'}})
        self.assertEqual((fa.initial, fa.finals), ('q0', {'q2'}))

    def test_grammar_generates_same_language(self):
        for name, fa in FA.items():
            rg = fa_to_rg(fa)
            for w in words(3):
                self.assertEqual(rg.generates(w), fa.accepts(w), f"{name}: {w!r}")


# ------------------------------------------------------------ longest prefix
class TestLongestPrefix(unittest.TestCase):
    def check(self, name, text, start, expected):
        self.assertEqual(longest_accepted_prefix(FA[name], text, start), expected,
                         f"{name} on {text!r} at {start}")

    def test_identifier(self):
        self.check('identifier', 'top_3 = 5', 0, 5)
        self.check('identifier', 'x=1', 0, 1)
        self.check('identifier', 'a-5', 0, 1)
        self.check('identifier', '2player', 0, 0)
        self.check('identifier', '2player', 1, 6)
        self.check('identifier', '_x', 0, 0)
        self.check('identifier', 'ab\xe9', 0, 2)

    def test_integer(self):
        self.check('integer', '007', 0, 1)       # only "0" is accepted
        self.check('integer', '-0', 0, 0)        # "-" is not final, "-0" rejected
        self.check('integer', '-007', 0, 0)
        self.check('integer', '-5abc', 0, 2)
        self.check('integer', '5-3', 0, 1)
        self.check('integer', '5-3', 1, 2)
        self.check('integer', '-', 0, 0)
        self.check('integer', '->', 0, 0)
        self.check('integer', '120)', 0, 3)

    def test_string(self):
        self.check('string', '"FW" x', 0, 4)
        self.check('string', '""', 0, 2)
        self.check('string', '"a""b"', 0, 3)     # stops at the first closing quote
        self.check('string', '"abc', 0, 0)
        self.check('string', '"caf\xc3\xa9"', 0, 0)
        self.check('string', '"tab\t"', 0, 0)
        self.check('string', 'x "a"', 2, 3)

    def test_empty_and_end(self):
        self.check('identifier', '', 0, 0)
        self.check('identifier', 'abc', 3, 0)


# --------------------------------------------------------------------- ST
class TestSymbolTable(unittest.TestCase):
    def test_hash_is_64bit_djb2(self):
        self.assertEqual(st_hash('goals'), 0)
        self.assertEqual(st_hash('squad'), 47)
        self.assertEqual(st_hash('"caf"'), 2)
        self.assertEqual(st_hash('"High goal threshold chosen."'), 83)

    def test_insert_lookup_chain(self):
        st = SymbolTable()
        a = st.insert('x', IDENTIFIER)
        self.assertEqual(a, (st_hash('x'), 0))
        self.assertEqual(st.insert('x', IDENTIFIER), a)       # no duplicate
        self.assertEqual(st.count, 1)
        # find two other lexemes in the same bucket: appended at the END
        same = [s for s in (f'v{n}' for n in range(2000)) if st_hash(s) == a[0]][:2]
        self.assertEqual(st.insert(same[0], IDENTIFIER), (a[0], 1))
        self.assertEqual(st.insert(same[1], NUMBER), (a[0], 2))
        self.assertEqual(st.lookup(same[0]), (a[0], 1))
        self.assertIsNone(st.lookup('nothere'))

    def test_string_and_number_are_different(self):
        st = SymbolTable()
        self.assertNotEqual(st.insert('10', NUMBER), st.insert('"10"', STRING))
        self.assertEqual(st.count, 2)

    def test_no_dict_or_set_structure(self):
        st = SymbolTable()
        self.assertIsInstance(st.buckets, list)
        self.assertEqual(len(st.buckets), 97)


# ----------------------------------------------------------------- scanner
class TestScanner(unittest.TestCase):
    def check(self, text, expected, expected_errors=()):
        toks, errors = tokens(text)
        self.assertEqual(toks, expected, text)
        self.assertEqual(errors, list(expected_errors), text)

    def test_keywords_vs_identifiers(self):
        self.check('if iff Squad squad or orx in int end_', [
            'if', ('id', 'iff'), 'Squad', ('id', 'squad'), 'or', ('id', 'orx'),
            'in', ('id', 'int'), ('id', 'end_')])

    def test_minus(self):
        self.check('-5', [('const', '-5')])
        self.check('x - assists', [('id', 'x'), '-', ('id', 'assists')])
        self.check('t -> (a)', [('id', 't'), '->', '(', ('id', 'a'), ')'])
        self.check('-0', ['-', ('const', '0')])
        self.check('a-5', [('id', 'a'), ('const', '-5')])
        self.check('5-3', [('const', '5'), ('const', '-3')])
        self.check('-5abc', [('const', '-5'), ('id', 'abc')])
        self.check('--5', ['-', ('const', '-5')])

    def test_leading_zero(self):
        self.check('007', [], [(1, 'number with leading zero', '007')])
        self.check('-007', ['-'], [(1, 'number with leading zero', '007')])
        self.check('0', [('const', '0')])
        self.check('0 0', [('const', '0'), ('const', '0')])

    def test_digit_identifier(self):
        self.check('2player = 5', ['=', ('const', '5')],
                   [(1, 'identifier cannot start with a digit', '2player')])
        self.check('007abc', [], [(1, 'identifier cannot start with a digit', '007abc')])
        self.check('12_', [], [(1, 'identifier cannot start with a digit', '12_')])

    def test_strings(self):
        self.check('"a:=b" "" "x#y"', [('const', '"a:=b"'), ('const', '""'), ('const', '"x#y"')])
        self.check('"tab\there"', [], [(1, 'illegal character inside string', '"tab\there"')])
        self.check('x = "abc\ny', [('id', 'x'), '=', ('id', 'y')],
                   [(1, 'unterminated string (missing closing quote)', '"abc')])

    def test_invalid_characters(self):
        self.check('a @ b ; ! _x', [('id', 'a'), ('id', 'b'), ('id', 'x')], [
            (1, 'invalid character', '@'), (1, 'invalid character', ';'),
            (1, 'invalid character', '!'), (1, 'invalid character', '_')])
        # outside a string a UTF-8 'é' is 2 bytes -> 2 errors, like flex
        self.check('\xc3\xa9', [], [(1, 'invalid character', '\xc3'),
                                    (1, 'invalid character', '\xa9')])

    def test_operators_and_separators(self):
        self.check('== != >= <= > < -> = ? + - ( ) [ ] { } , :',
                   '== != >= <= > < -> = ? + - ( ) [ ] { } , :'.split())
        self.check('a>=b', [('id', 'a'), '>=', ('id', 'b')])
        self.check('a=>b', [('id', 'a'), '=', '>', ('id', 'b')])

    def test_comments_whitespace_lines(self):
        text = '# comment @ ;\r\nx = 1 # tail\r\n\n\t y @\n'
        self.check(text, [('id', 'x'), '=', ('const', '1'), ('id', 'y')],
                   [(4, 'invalid character', '@')])

    def test_same_symbol_same_position(self):
        pif, st, _ = SCANNER.scan('x = 1\nx = 1')
        self.assertEqual(pif.items[0], pif.items[3])
        self.assertEqual(st.count, 2)

    def test_default_prefix(self):
        self.assertEqual(default_prefix('tests/program1.barca'), 'tests/program1')
        self.assertEqual(default_prefix('a.b/prog'), 'a.b/prog')


# --------------------------------------------- comparison with the Lab 3 outputs
EXPECTED = {   # tokens, ST entries, error lines
    'program1': (319, 58, []),
    'program2': (171, 34, []),
    'errors': (40, 14, [3, 4, 5, 6, 7, 8]),
}


def read_normalized(path):
    with open(path, 'rb') as f:
        return f.read().replace(b'\r\n', b'\n').decode('latin-1')


class TestAgainstLab3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(OUT, exist_ok=True)
        cls.results = {name: run(os.path.join(TESTS, name + '.barca'), os.path.join(OUT, name),
                                 SCANNER, stderr=io.StringIO())
                       for name in EXPECTED}

    def test_counts(self):
        for name, (n_tokens, n_st, error_lines) in EXPECTED.items():
            pif, st, errors = self.results[name]
            self.assertEqual((len(pif), st.count, [e[0] for e in errors]),
                             (n_tokens, n_st, error_lines), name)

    def test_identical_outputs(self):
        for name in EXPECTED:
            for ext in ('pif', 'st', 'err'):
                with self.subTest(file=f'{name}.{ext}'):
                    ours = read_normalized(os.path.join(OUT, f'{name}.{ext}'))
                    ref = read_normalized(os.path.join(REFERENCE, f'{name}.{ext}'))
                    diff = ''.join(difflib.unified_diff(
                        ref.splitlines(True), ours.splitlines(True),
                        f'LAB3/out/{name}.{ext}', f'LAB5/out/{name}.{ext}'))
                    self.assertEqual(ours, ref, '\n' + diff)


if __name__ == '__main__':
    unittest.main()
