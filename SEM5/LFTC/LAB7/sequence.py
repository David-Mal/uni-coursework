"""Reading the input sequence of the parser.

Two formats are accepted:
  * a plain sequence: terminals separated by blanks / new lines
    (Requirement 1, e.g. "x x y y");
  * a PIF produced by the Lab 5 scanner (Requirement 2). Its first line is
    "PROGRAM INTERNAL FORM (n tokens)", the second one is the column header,
    and every other line is "<token> <ST position>". Only the token column
    is used: id, const, keywords, operators and separators are exactly the
    terminals of the BarcaScript grammar.
"""

PIF_HEADER = 'PROGRAM INTERNAL FORM'


def read_sequence(path):
    """Return (tokens, kind) where kind is 'pif' or 'sequence'."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    if text.startswith(PIF_HEADER):
        return read_pif_text(text), 'pif'
    tokens = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            tokens.extend(line.split())
    return tokens, 'sequence'


def read_pif_text(text):
    lines = text.splitlines()
    tokens = []
    for line in lines[2:]:                  # skip the title and the column header
        if line.strip():
            tokens.append(line.split()[0])
    declared = lines[0][len(PIF_HEADER):].strip(' ()').split()
    if declared and declared[0].isdigit() and int(declared[0]) != len(tokens):
        raise ValueError(f'PIF says {declared[0]} tokens but contains {len(tokens)}')
    return tokens
