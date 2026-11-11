BarcaScript - Lab 5: Scanner with integrated FA / RG (Python)
=============================================================

Statement: for the DSL from Lab 1 (BarcaScript), integrate the FA/RG for
identifiers and constants into the scanner; perform scanning with the
integrated FA/RG.

1. WHAT THE PROGRAM DOES
Input : a BarcaScript source file, the three finite automata from Lab 4
        (input/fa_identifier.in, fa_integer.in, fa_string.in).
Output: - PIF (Program Internal Form): the tokens of the program in order;
        - ST  (Symbol Table): every distinct identifier and constant, once;
        - lexical errors, with the line number.
The outputs are written to <prefix>.pif, <prefix>.st and <prefix>.err in
exactly the Lab 3 format and a one-line summary is printed on the screen.
The scanner follows the Lab 3 specification LAB3/LFTC_LAB3/lexer.l rule by
rule, but identifiers, integer constants and string constants are recognized
by the finite automata instead of flex regular expressions.

Why Python and not flex: flex compiles its own regular expressions into C and
cannot use the automata written in Python in Lab 4. So the Lab 5 scanner is a
Python program that loads the Lab 4 automata from the .in files and runs them.

2. FILES
  Copied UNMODIFIED from LAB4 (byte-identical copies, so LAB5 is
  self-contained):
    charset.py, finite_automaton.py, regular_grammar.py, transformations.py
    input/fa_identifier.in, input/fa_integer.in, input/fa_string.in
  New in Lab 5:
    fa_scanning.py       longest_accepted_prefix(fa, text, start) and
                         load_token_automata(input_dir)
    symbol_table.py      Symbol Table - hash table implemented from scratch
    pif.py               PIF - list of (token, ST position)
    scanner.py           the scanner + command line program
    export_grammars.py   FA -> RG (fa_to_rg from Lab 4) for the 3 automata
    tests.py             unit tests (unittest)
    tests/               program1.barca, program2.barca, errors.barca
                         (copies of the Lab 3 test programs)
    out/                 scanner outputs and rg_from_fa_*.out

3. TOOLS AND HOW TO RUN (Windows)
Tools: Python 3 (tested with 3.13), standard library only. Open a terminal
(PowerShell or cmd) inside the LAB5 folder:
  python scanner.py tests\program1.barca out\program1
         (creates out\program1.pif, out\program1.st, out\program1.err;
          without the second argument the prefix is the source name
          without extension)
  python export_grammars.py        writes out\rg_from_fa_*.out
  python -m unittest tests -v      runs all tests (also regenerates
                                   out\program1.*, program2.*, errors.*)
Exit code: 0 = no lexical errors, 2 = lexical errors were found,
1 = wrong usage or a file cannot be opened.

4. HOW THE FA ARE INTEGRATED

4.1 Which automaton for which token
  Token class        Recognized by                          Goes to
  -----------------  -------------------------------------  -----------
  whitespace         [ \t\r]+  and  \n (counts the lines)   ignored
  comment            # ... until end of line                ignored
  keywords           list: Squad if else end for in and     PIF only
                           or announce scout
  operators          == != >= <= > < -> = ? + -             PIF only
  separators         ( ) [ ] { } , :                        PIF only
  identifier         FA input/fa_identifier.in              PIF + ST
  integer constant   FA input/fa_integer.in                 PIF + ST
  string constant    FA input/fa_string.in                  PIF + ST

The three automata (Lab 4, all deterministic):
  identifier: q0 -[a-zA-Z]-> q1, q1 -[a-zA-Z0-9_]-> q1, F = {q1}
  integer:    q0 -0-> q1, q0 -[\-]-> q2, q0 -[1-9]-> q3, q2 -[1-9]-> q3,
              q3 -[0-9]-> q3, F = {q1, q3}
  string:     q0 -"-> q1, q1 -[ !#-~]-> q1, q1 -"-> q2, F = {q2}
Their languages are IDENTICAL to the Lab 3 rules
  {LETTER}({LETTER}|{DIGIT}|_)*     0|-?{NONZERO}{DIGIT}*     \"[ !#-~]*\"
This is checked by the tests: exhaustively on all 41371 words of length <= 4
over a probe alphabet (a Z _ 0 1 9 - " space ! # ~ tab e-acute), and by
comparing the transition sets symbol by symbol. The equivalent regular
grammars (fa_to_rg, Lab 4) are in out/rg_from_fa_*.out:
  identifier:  q0 -> [A-Za-z] q1 | [A-Za-z]
               q1 -> [0-9A-Z_a-z] q1 | [0-9A-Z_a-z]
  integer:     q0 -> [0] q1 | [\-] q2 | [1-9] q3 | [0-9]
               q2 -> [1-9] q3 | [1-9]
               q3 -> [0-9] q3 | [0-9]
  string:      q0 -> ["] q1
               q1 -> [ !#-~] q1 | ["] q2 | ["]

4.2 Longest accepted prefix (fa_scanning.py)
The Lab 4 method accepts(w) only decides if a WHOLE word is accepted. A
scanner needs the longest prefix of the remaining text that the FA accepts.
The Lab 4 class stores delta as a dictionary (state, symbol) -> set of states,
so longest_accepted_prefix(fa, text, i):
  current = {q0}; last = 0
  for each character c from position i:
      if c is not in Sigma or delta(current, c) is empty: stop
      current = delta(current, c)
      if current contains a final state: last = number of characters read
  return last          (0 = the FA accepts no prefix here)
Examples: on "top_3 = 5" the identifier FA returns 5; on "007" the integer FA
returns 1 (only "0"); on "-0" it returns 0 (q2 is not final and has no
transition on 0); on "\"FW\" x" the string FA returns 4.
This is a new module; the Lab 4 code was not changed.

4.3 Choosing the token: longest match, then rule order
The scanner works exactly like flex. At the current position every rule of
lexer.l proposes the length of its match, in the lexer.l order:
  1 whitespace  2 \n  3 comment  4 keyword  5 operator  6 separator
  7 identifier (FA)  8 integer (FA)  9 string (FA)
  10 leading zero  11 digit+letter  12 illegal char in string
  13 unterminated string  14 any other character
(1) the LONGEST match wins; (2) on equal length the rule written FIRST wins.
Consequences (all covered by unit tests):
  if      keyword (keyword and identifier FA both match 2 chars, keyword
          is written first)
  iff     identifier (identifier FA matches 3 > keyword 2)
  Squad / squad    keyword / identifier (case sensitive)
  -5      one integer constant (FA: 2 chars > operator "-": 1)
  - assists        operator "-" then identifier
  ->      operator (2 chars; the integer FA accepts nothing)
  -0      operator "-" then constant 0
  -007    operator "-" then error "number with leading zero: 007"
  a-5     identifier a, constant -5
  5-3     constant 5, constant -3
  -5abc   constant -5, identifier abc

4.4 Lexical errors
An FA only says how long the VALID prefix is; on "007" it would accept "0"
and the scanner would then produce 0, 0, 7. To report the same errors as
Lab 3, the error rules of lexer.l are kept as extra rules that only measure
the length of an erroneous lexeme (small anchored patterns from the re
module, used ONLY for errors; valid tokens always come from the FAs):
  Input           Rule                           Message
  --------------  -----------------------------  ---------------------------
  007             0[0-9]+                        number with leading zero
  2player, 12_    [0-9]+(letter|_)(letter|digit|_)*
                                                 identifier cannot start
                                                 with a digit
  "café"          "[^"\n]*"  (FA rejects it)     illegal character inside
                                                 string
  "abc  (no ")    "[^"\n]*                       unterminated string
                                                 (missing closing quote)
  @  ;  !  _      any other character            invalid character
They come after the FA rules, so they win only when they are strictly longer
than every valid match: for "007" the integer FA gives 1 and the error rule
gives 3, so the whole "007" is one error; for a valid "\"FW\"" the string FA
and rule 12 have the same length and the FA wins. After an error the scanner
continues after the erroneous lexeme, so one run reports all errors. The
message format and the line numbers are the same as in Lab 3.
The source is read byte by byte (latin-1 decoding, line endings kept), like
flex: \r is whitespace, and a UTF-8 character such as é outside a string
gives one "invalid character" error per byte, exactly as in Lab 3.

5. DATA STRUCTURES (same as Lab 3)
5.1 Symbol Table = hash table with separate chaining (symbol_table.py)
- A Python list of 97 buckets; each bucket is a linked list of Node objects
  {lexeme, kind, next}. No dict or set is used as the table. One single table
  holds identifiers, numbers and strings (strings WITH their quotes).
- Hash: djb2, h = 5381, h = h*33 + c for every byte, then h mod 97. Lab 3
  computes h in a C "unsigned long", which is 64 bits on Linux where the
  reference outputs were made, so the Python version reduces h modulo 2^64 at
  every step (with 32 bits, 35 of the 58 entries of program1 would land in a
  different bucket).
- Position = (bucket, index in chain); new entries are appended at the END
  of the chain; insert looks the lexeme up first, so there are no duplicates.
5.2 PIF = list of (token, position): "id" / "const" with the ST position,
  every other token is the symbol itself with position "-".

6. TEST RESULTS
python -m unittest tests -v  ->  26 tests, all OK. They check:
  - the three FAs: loaded, deterministic, same language as lexer.l
    (exhaustive), exact transition sets;
  - fa_to_rg: the grammar generates the same words as the FA;
  - longest_accepted_prefix on identifiers, integers, strings;
  - the Symbol Table: djb2 values, append at end of chain, no duplicates;
  - the scanner: keyword/identifier ties, all the minus cases of 4.3, all
    error kinds, comments, \r\n line endings, line numbers;
  - the outputs on the three test programs compared automatically (line
    endings normalized, unified diff on failure) with LAB3/LFTC_LAB3/out.
Results:
  tests/program1.barca  319 tokens, 58 ST entries, 0 errors
  tests/program2.barca  171 tokens, 34 ST entries, 0 errors
  tests/errors.barca     40 tokens, 14 ST entries, 6 errors (lines 3-8)
All nine files (.pif, .st, .err of the three programs) are IDENTICAL to the
Lab 3 outputs, byte for byte (even without normalizing line endings, since
the outputs are written with \n).

7. NOTES / LIMITATIONS
- Same language limitations as Lab 3: integers only, no escape for " inside
  strings; the scanner does not check token order (job of the parser).
- LAB3/lexer.l (outside LFTC_LAB3) is an older draft (211 buckets, insertion
  at the head of the chain, no error rules); Lab 5 follows
  LAB3/LFTC_LAB3/lexer.l, the version that produced the reference outputs.
- The default output prefix also treats "\" as a folder separator (Windows
  paths); otherwise it is the Lab 3 rule.
