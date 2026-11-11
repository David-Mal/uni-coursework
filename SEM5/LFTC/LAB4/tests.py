"""python -m unittest tests -v"""

import itertools
import os
import unittest

from charset import SpecError, format_charset, parse_charset
from finite_automaton import FiniteAutomaton
from regular_grammar import RegularGrammar
from transformations import fa_to_rg

INPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'input')

CASES = {
    'identifier': (['a', 'Z', 'minGoals', 'top_3', 'x1_y2', 'Squad'],
                   ['', '_x', '2player', '1', 'a-b', 'a b', 'é']),
    'integer':    (['0', '7', '20', '-5', '-120', '1000'],
                   ['', '-', '-0', '007', '00', '5-', '1a', '+5']),
    'string':     (['""', '"FW"', '"De Jong"', '"a:=b"', '" !#~"'],
                   ['', '"', '"abc', 'abc"', '"a"b"', 'abc', '"tab\t"']),
}
# small alphabet that contains every "interesting" character of the three languages
PROBE = ['a', 'Z', '_', '0', '5', '-', '"', ' ']


def fa(name):
    return FiniteAutomaton.from_file(os.path.join(INPUT, f'fa_{name}.in'))


def all_words(max_length):
    for length in range(max_length + 1):
        for word in itertools.product(PROBE, repeat=length):
            yield ''.join(word)


class CharsetTests(unittest.TestCase):
    def test_parse_and_format(self):
        self.assertEqual(parse_charset('[a-c_]'), {'a', 'b', 'c', '_'})
        self.assertEqual(parse_charset('[\\-]'), {'-'})
        self.assertEqual(parse_charset('[a-]'), {'a', '-'})
        for text in ['[a-zA-Z0-9_]', '[ !#-~]', '[\\-0-9]', '["]', '[\\]\\[\\\\]']:
            chars = parse_charset(text)
            self.assertEqual(parse_charset(format_charset(chars)), chars)

    def test_invalid(self):
        for text in ['[]', 'abc', '[z-a]']:
            with self.assertRaises(SpecError):
                parse_charset(text)


class AutomatonTests(unittest.TestCase):
    def test_given_automata_are_deterministic(self):
        for name in CASES:
            self.assertTrue(fa(name).is_deterministic(), name)

    def test_accept_and_reject(self):
        for name, (accepted, rejected) in CASES.items():
            automaton = fa(name)
            for word in accepted:
                self.assertTrue(automaton.accepts(word), f'{name}: {word!r}')
            for word in rejected:
                self.assertFalse(automaton.accepts(word), f'{name}: {word!r}')


class TransformationTests(unittest.TestCase):
    def test_grammar_generates_the_language_of_the_fa(self):
        """L(G) = L(M), checked on every word of length <= 5 over the probe alphabet."""
        for name in CASES:
            automaton = fa(name)
            grammar = fa_to_rg(automaton)
            for word in all_words(5):
                self.assertEqual(grammar.generates(word), automaton.accepts(word), f'{name}: {word!r}')

    def test_fa_to_rg_productions(self):
        grammar = fa_to_rg(fa('identifier'))
        self.assertEqual(grammar.start, 'q0')
        self.assertEqual(grammar.alternatives('q0'), ['[A-Za-z] q1', '[A-Za-z]'])
        self.assertEqual(grammar.alternatives('q1'), ['[0-9A-Z_a-z] q1', '[0-9A-Z_a-z]'])

    def test_final_initial_state_gives_epsilon(self):
        # (ab)* - the initial state is final and has an incoming transition
        automaton = FiniteAutomaton(['p', 'q'], 'ab', 'p', ['p'], [('p', 'a', 'q'), ('q', 'b', 'p')])
        grammar = fa_to_rg(automaton)
        self.assertEqual(grammar.start, "p'")
        self.assertEqual(grammar.alternatives("p'"), ['[a] q', 'eps'])
        for word in ['', 'ab', 'abab']:
            self.assertTrue(grammar.generates(word))
        for word in ['a', 'ba', 'aba']:
            self.assertFalse(grammar.generates(word))

    def test_epsilon_rules(self):
        with self.assertRaises(SpecError):   # eps on a non-start symbol
            RegularGrammar(['S', 'A'], 'a', 'S', [('S', 'a', 'A'), ('A', None, None)])
        with self.assertRaises(SpecError):   # S -> eps while S is on a right side
            RegularGrammar(['S'], 'a', 'S', [('S', 'a', 'S'), ('S', None, None)])


if __name__ == '__main__':
    unittest.main()
