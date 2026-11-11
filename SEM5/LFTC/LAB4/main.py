"""BarcaScript - Lab 4: finite automata for identifiers and constants,
and the transformation FA -> RG.

    python main.py          interactive menu
    python main.py demo     transforms every FA in input/ to a RG and writes the results to out/
"""

import os
import sys

from charset import SpecError
from finite_automaton import FiniteAutomaton
from transformations import fa_to_rg

HERE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(HERE, 'input')
OUT = os.path.join(HERE, 'out')
TOKEN_CLASSES = ['identifier', 'integer', 'string']


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def demo():
    os.makedirs(OUT, exist_ok=True)
    for name in TOKEN_CLASSES:
        fa = FiniteAutomaton.from_file(os.path.join(INPUT, f'fa_{name}.in'))
        rg = fa_to_rg(fa)
        write(os.path.join(OUT, f'rg_from_fa_{name}.out'), str(rg))
        print(f"===== {name}: FA (input/fa_{name}.in) =====\n{fa}")
        print(f"----- FA -> RG (out/rg_from_fa_{name}.out) -----\n{rg}")


def ask_path(prompt, default_dir):
    path = input(prompt).strip()
    if path and not os.path.isabs(path) and not os.path.exists(path):
        path = os.path.join(default_dir, path)
    return path


MENU = """
 1. Load a finite automaton from file
 2. Show the current FA
 3. Check if a sequence is accepted by the FA
 4. Transform the current FA -> RG
 5. Save the resulting RG to file
 0. Exit
"""


def menu():
    fa = rg = None
    while True:
        print(MENU)
        choice = input('> ').strip()
        try:
            if choice == '0':
                return
            elif choice == '1':
                fa = FiniteAutomaton.from_file(ask_path('FA file (e.g. fa_identifier.in): ', INPUT))
                rg = None
                print(fa)
            elif choice == '2':
                print(fa if fa else 'No FA loaded.')
            elif choice == '3':
                if not fa:
                    print('No FA loaded.')
                else:
                    sequence = input('Sequence: ')
                    print('ACCEPTED' if fa.accepts(sequence) else 'REJECTED')
            elif choice == '4':
                if not fa:
                    print('No FA loaded.')
                else:
                    rg = fa_to_rg(fa)
                    print(rg)
            elif choice == '5':
                if not rg:
                    print('Transform an FA first (option 4).')
                else:
                    path = ask_path('Output file (relative paths go to out/): ', OUT)
                    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
                    write(path, str(rg))
                    print(f'Saved to {path}')
            else:
                print('Unknown option.')
        except (SpecError, OSError) as e:
            print(f'Error: {e}')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'demo':
        demo()
    else:
        menu()
