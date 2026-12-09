"""The three representations of the parsing tree required by Lab 7:

  2.a  string of productions  - the production numbers (leftmost derivation)
  2.b  string of derivations  - S => w1 => w2 => ... => the input
  2.c  table                  - every tree node with its father and its
                                right sibling (father / sibling relation)

All three are built from the list of production numbers returned by the
LL(1) parser: since that list is a leftmost derivation, replaying it always
expands the leftmost nonterminal that is still unexpanded.
"""

from grammar import format_production

EPS_NODE = 'ε'


class Node:
    __slots__ = ('index', 'info', 'father', 'sibling', 'children')

    def __init__(self, index, info, father):
        self.index = index          # 1, 2, 3, ... in creation order
        self.info = info            # grammar symbol (or ε)
        self.father = father        # index of the father, 0 for the root
        self.sibling = 0            # index of the right sibling, 0 = none
        self.children = []


def build_tree(grammar, productions):
    """Return the list of nodes (nodes[0] is the root)."""
    nodes = [Node(1, grammar.start, 0)]
    pending = [nodes[0]]            # nonterminal leaves still to expand; leftmost on top
    for number in productions:
        lhs, rhs = grammar.production(number)
        node = pending.pop()
        if node.info != lhs:
            raise ValueError(f'production {number} ({format_production(lhs, rhs)}) '
                             f'cannot expand the leftmost nonterminal {node.info}')
        children = []
        for symbol in (rhs or (EPS_NODE,)):
            child = Node(len(nodes) + 1, symbol, node.index)
            nodes.append(child)
            children.append(child)
        for left, right in zip(children, children[1:]):
            left.sibling = right.index
        node.children = children
        # push the nonterminal children right-to-left so the leftmost is on top
        for child in reversed(children):
            if grammar.is_nonterminal(child.info):
                pending.append(child)
    return nodes


# ------------------------------------------------------------------ 2.a
def productions_string(grammar, productions):
    lines = [' '.join(map(str, productions)), '', 'step  no.  production']
    for step, number in enumerate(productions, 1):
        lines.append(f'{step:<5} {number:<4} {format_production(*grammar.production(number))}')
    return '\n'.join(lines)


# ------------------------------------------------------------------ 2.b
def derivations(grammar, productions):
    """List of sentential forms, from the start symbol to the word."""
    form = [grammar.start]
    forms = [list(form)]
    for number in productions:
        lhs, rhs = grammar.production(number)
        i = next(k for k, s in enumerate(form) if grammar.is_nonterminal(s))   # leftmost nonterminal
        if form[i] != lhs:
            raise ValueError(f'production {number} cannot expand {form[i]}')
        form[i:i + 1] = list(rhs)
        forms.append(list(form))
    return forms


def derivations_string(grammar, productions):
    forms = derivations(grammar, productions)
    lines = []
    for k, form in enumerate(forms):
        text = ' '.join(form) if form else EPS_NODE
        if k == 0:
            lines.append(f'    {text}')
        else:
            lines.append(f'=>({productions[k - 1]}) {text}')
    return '\n'.join(lines)


# ------------------------------------------------------------------ 2.c
def table_string(nodes):
    width = max(10, max(len(n.info) for n in nodes) + 2)
    lines = [f'{"index":<7}{"info":<{width}}{"father":<8}{"sibling":<8}',
             f'{"-" * 6:<7}{"-" * (width - 2):<{width}}{"-" * 6:<8}{"-" * 7:<8}']
    for n in nodes:
        lines.append(f'{n.index:<7}{n.info:<{width}}{n.father:<8}{n.sibling}')
    return '\n'.join(line.rstrip() for line in lines)


def tree_drawing(nodes):
    """Indented drawing of the tree (easier to read for small inputs)."""
    by_index = {n.index: n for n in nodes}
    lines = []

    def walk(node, prefix, last, is_root):
        if is_root:
            lines.append(f'{node.info} ({node.index})')
            child_prefix = ''
        else:
            lines.append(f'{prefix}{"└── " if last else "├── "}{node.info} ({node.index})')
            child_prefix = prefix + ('    ' if last else '│   ')
        for k, child in enumerate(node.children):
            walk(by_index[child.index], child_prefix, k == len(node.children) - 1, False)

    walk(nodes[0], '', True, True)
    return '\n'.join(lines)
