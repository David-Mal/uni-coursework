%{
/* barca.l - BarcaScript scanner, Lab 6.
 * Same lexical rules as Lab 3 (LAB3/LFTC_LAB3/lexer.l), but every rule now also
 * returns its token to the parser (barca.y). PIF and Symbol Table are kept. */
#include <stdio.h>
#include <string.h>
#include "symtab.h"
#include "pif.h"
#include "parser_support.h"
#include "barca.tab.h"

static const StPos NO_POS = { -1, -1 };

/* keyword / operator / separator: PIF entry without ST position */
static int tok(int t) { pif_add(&pif, yytext, NO_POS); snprintf(last_token, sizeof(last_token), "%s", yytext); return t; }

/* identifier / constant: ST entry + PIF entry (id | const, position) */
static int sym(const char *pif_token, StKind kind, int t) {
    StPos pos = st_insert(&symtab, yytext, kind);
    pif_add(&pif, pif_token, pos);
    snprintf(last_token, sizeof(last_token), "%s", yytext);
    return t;
}
%}

%option noyywrap nounput noinput yylineno

LETTER      [A-Za-z]
DIGIT       [0-9]
NONZERO     [1-9]

%%

[ \t\r]+                                   { /* whitespace: ignored */ }
\n                                         { /* line counted by yylineno */ }
#[^\n]*                                    { /* comment: ignored */ }

Squad                                      { return tok(SQUAD); }
if                                         { return tok(IF); }
else                                       { return tok(ELSE); }
end                                        { return tok(END); }
for                                        { return tok(FOR); }
in                                         { return tok(IN); }
and                                        { return tok(AND); }
or                                         { return tok(OR); }
announce                                   { return tok(ANNOUNCE); }
scout                                      { return tok(SCOUT); }

"=="                                       { return tok(EQ); }
"!="                                       { return tok(NE); }
">="                                       { return tok(GE); }
"<="                                       { return tok(LE); }
">"                                        { return tok(GT); }
"<"                                        { return tok(LT); }
"->"                                       { return tok(ARROW); }
"="|"?"|"+"|"-"                            { return tok(yytext[0]); }
"("|")"|"["|"]"|"{"|"}"|","|":"            { return tok(yytext[0]); }

{LETTER}({LETTER}|{DIGIT}|_)*              { return sym("id", ST_IDENTIFIER, ID); }

0|-?{NONZERO}{DIGIT}*                      { return sym("const", ST_CONST_NUMBER, NUMBER); }

\"[ !#-~]*\"                               { return sym("const", ST_CONST_STRING, STRING); }

 /* ---------------- lexical errors (reported, scanning continues) ---------------- */
0{DIGIT}+                                  { lex_error(yylineno, "number with leading zero", yytext); }
{DIGIT}+({LETTER}|_)({LETTER}|{DIGIT}|_)*  { lex_error(yylineno, "identifier cannot start with a digit", yytext); }
\"[^\"\n]*\"                               { lex_error(yylineno, "illegal character inside string", yytext); }
\"[^\"\n]*                                 { lex_error(yylineno, "unterminated string (missing closing quote)", yytext); }
.                                          { lex_error(yylineno, "invalid character", yytext); }

%%
