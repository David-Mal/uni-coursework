"""python export_grammars.py

Transforms each scanner FA (input/fa_*.in) into the equivalent regular grammar
with fa_to_rg (Lab 4, unmodified) and writes out/rg_from_fa_<name>.out.
"""

import os

from fa_scanning import TOKEN_AUTOMATA, load_token_automata
from transformations import fa_to_rg

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.path.join(HERE, 'out')
    os.makedirs(out_dir, exist_ok=True)
    automata = load_token_automata(os.path.join(HERE, 'input'))
    for name in TOKEN_AUTOMATA:
        rg = fa_to_rg(automata[name])
        path = os.path.join(out_dir, f'rg_from_fa_{name}.out')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(str(rg))
        print(f"=== {name} ===\n{rg}-> {path}\n")


if __name__ == '__main__':
    main()
