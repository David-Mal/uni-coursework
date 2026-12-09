"""Unit tests for Lab 7.   Run:  python -m unittest tests -v"""

import io
import itertools
import os
import unittest

from grammar import Grammar, GrammarError
from ll1 import END, EPS, LL1Table, parse
from main import run
from parse_tree import EPS_NODE, build_tree, derivations
from sequence import read_sequence

HERE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(HERE, 'input')
OUT = os.path.join(HERE, 'out')


def grammar(name):
    return Grammar.from_file(os.path.join(INPUT, name))


def leaves(nodes):
    """Frontier of the tree, left to right, without the ε leaves."""
    by_index = {n.index: n for n in nodes}
    result = []

    def walk(node):
        if not node.children:
            if node.info != EPS_NODE:
                result.append(node.info)
        for child in node.children:
            walk(by_index[child.index])

    walk(nodes[0])
    return result


class SeminarGrammarTests(unittest.TestCase):
    """Requirement 1: S -> x S y | epsilon."""

    def setUp(self):
        self.g = grammar('g_seminar.in')
        self.t = LL1Table(self.g)

    def test_first_follow_table(self):
        self.assertEqual(self.t.first['S'], {'x', EPS})
        self.assertEqual(self.t.follow['S'], {'y', END})
        self.assertEqual(self.t.cells, {('S', 'x'): 1, ('S', 'y'): 2, ('S', END): 2})
        self.assertTrue(self.t.is_ll1)

    def test_string_of_productions(self):
        self.assertEqual(parse(self.t, 'x x x y y y'.split()).productions, [1, 1, 1, 2])
        self.assertEqual(parse(self.t, []).productions, [2])

    def test_language_is_x_n_y_n(self):
        # every word over {x, y} of length <= 10 is accepted iff it is x^n y^n
        for length in range(11):
            for word in itertools.product('xy', repeat=length):
                w = ''.join(word)
                n = length // 2
                expected = length % 2 == 0 and w == 'x' * n + 'y' * n
                self.assertEqual(parse(self.t, list(w)).accepted, expected, w)

    def test_derivations_and_tree(self):
        prods = parse(self.t, 'x x y y'.split()).productions
        forms = [' '.join(f) for f in derivations(self.g, prods)]
        self.assertEqual(forms, ['S', 'x S y', 'x x S y y', 'x x y y'])
        nodes = build_tree(self.g, prods)
        table = [(n.index, n.info, n.father, n.sibling) for n in nodes]
        self.assertEqual(table, [(1, 'S', 0, 0), (2, 'x', 1, 3), (3, 'S', 1, 4), (4, 'y', 1, 0),
                                 (5, 'x', 3, 6), (6, 'S', 3, 7), (7, 'y', 3, 0), (8, 'ε', 6, 0)])

    def test_errors(self):
        r = parse(self.t, 'x x y'.split())
        self.assertFalse(r.accepted)
        self.assertIn('found end of input, expected "y"', r.error)
        r = parse(self.t, 'x z'.split())
        self.assertIn('not a terminal', r.error)


class ExpressionGrammarTests(unittest.TestCase):
    """Textbook LL(1) example: values checked against the course."""

    def test_first_follow(self):
        t = LL1Table(grammar('g_expr.in'))
        self.assertEqual(t.first['E'], {'(', 'a'})
        self.assertEqual(t.first["E'"], {'+', EPS})
        self.assertEqual(t.first["T'"], {'*', EPS})
        self.assertEqual(t.follow['E'], {')', END})
        self.assertEqual(t.follow['T'], {'+', ')', END})
        self.assertEqual(t.follow['F'], {'+', '*', ')', END})
        self.assertTrue(t.is_ll1)
        r = parse(t, 'a + a * ( a + a )'.split())
        self.assertTrue(r.accepted)
        self.assertFalse(parse(t, 'a + * a'.split()).accepted)


class GrammarFormatTests(unittest.TestCase):
    def test_not_ll1(self):
        t = LL1Table(grammar('g_not_ll1.in'))
        self.assertFalse(t.is_ll1)
        self.assertEqual(t.conflicts, [('S', 'x', 1, 2)])
        with self.assertRaises(ValueError):
            parse(t, ['x', 'y'])

    def test_bad_grammars(self):
        bad = [
            'terminals = a\nstart = S\nproductions\n S -> a',                       # no nonterminals
            'nonterminals = S\nterminals = a\nstart = S\nproductions\n S -> b',     # undeclared symbol
            'nonterminals = S\nterminals = a\nstart = S\nproductions\n a -> S',     # lhs not a nonterminal
            'nonterminals = S A\nterminals = a\nstart = S\nproductions\n S -> a',   # A has no production
            'nonterminals = S\nterminals = a\nstart = S\nproductions\n S -> a | | a',
        ]
        for text in bad:
            with self.assertRaises(GrammarError, msg=text):
                Grammar.from_text(text)

    def test_arrow_as_terminal(self):
        g = Grammar.from_text('nonterminals = S\nterminals = -> (\nstart = S\nproductions\n S -> -> ( | epsilon')
        self.assertEqual(g.productions, [('S', ('->', '(')), ('S', ())])


class BarcaScriptTests(unittest.TestCase):
    """Requirement 2: BarcaScript grammar + PIF from the Lab 5 scanner."""

    @classmethod
    def setUpClass(cls):
        cls.g = grammar('g_barca.in')
        cls.t = LL1Table(cls.g)

    def test_grammar_is_ll1(self):
        self.assertEqual(self.t.conflicts, [])
        self.assertEqual(len(self.g.productions), 67)

    def test_programs_accepted(self):
        for name, n_tokens in (('program1', 319), ('program2', 171)):
            tokens, kind = read_sequence(os.path.join(INPUT, name + '.pif'))
            self.assertEqual((kind, len(tokens)), ('pif', n_tokens))
            r = parse(self.t, tokens)
            self.assertTrue(r.accepted, r.error)
            # the derivation ends with the input and the tree frontier is the input
            self.assertEqual(derivations(self.g, r.productions)[-1], tokens)
            nodes = build_tree(self.g, r.productions)
            self.assertEqual(leaves(nodes), tokens)
            # father / sibling consistency
            for n in nodes[1:]:
                self.assertIn(n.index, [c.index for c in nodes[n.father - 1].children])
                if n.sibling:
                    self.assertEqual(nodes[n.sibling - 1].father, n.father)

    def test_syntax_errors(self):
        expected = {
            'syntax_error1': 'found end of input, expected one of "else", "end"',
            'syntax_error2': 'found "announce", expected one of "const", "id"',
            'syntax_error3': 'found "const", expected ":"',
        }
        for name, message in expected.items():
            tokens, _ = read_sequence(os.path.join(INPUT, name + '.pif'))
            r = parse(self.t, tokens)
            self.assertFalse(r.accepted, name)
            self.assertIn(message, r.error)


class CommandLineTests(unittest.TestCase):
    """Also regenerates the files in out/."""

    def run_case(self, g, seq, prefix, trace=False):
        return run(os.path.join(INPUT, g), os.path.join(INPUT, seq), os.path.join(OUT, prefix),
                   keep_trace=trace, stdout=io.StringIO())[0]

    def test_all_outputs(self):
        os.makedirs(OUT, exist_ok=True)
        cases = [('g_seminar.in', 'seq_seminar_ok.in', 'seminar_ok', True, 0),
                 ('g_seminar.in', 'seq_seminar_empty.in', 'seminar_empty', True, 0),
                 ('g_seminar.in', 'seq_seminar_bad.in', 'seminar_bad', True, 3),
                 ('g_expr.in', 'seq_expr.in', 'expr', True, 0),
                 ('g_not_ll1.in', 'seq_seminar_ok.in', 'not_ll1', False, 4),
                 ('g_barca.in', 'program1.pif', 'program1', False, 0),
                 ('g_barca.in', 'program2.pif', 'program2', False, 0),
                 ('g_barca.in', 'syntax_error1.pif', 'syntax_error1', False, 3),
                 ('g_barca.in', 'syntax_error2.pif', 'syntax_error2', False, 3),
                 ('g_barca.in', 'syntax_error3.pif', 'syntax_error3', False, 3)]
        for g, seq, prefix, trace, code in cases:
            self.assertEqual(self.run_case(g, seq, prefix, trace), code, prefix)
            if code == 0:
                for ext in ('.prod', '.deriv', '.tree', '.table', '.err'):
                    self.assertTrue(os.path.exists(os.path.join(OUT, prefix + ext)), prefix + ext)


if __name__ == '__main__':
    unittest.main()
