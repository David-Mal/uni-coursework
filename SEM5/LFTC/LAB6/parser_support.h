/* parser_support.h - shared state between the scanner, the parser and main.c */
#ifndef PARSER_SUPPORT_H
#define PARSER_SUPPORT_H

#include "symtab.h"
#include "pif.h"

extern SymTab symtab;
extern Pif pif;
extern int yylineno;
extern char last_token[128];            /* text of the last token given to the parser */

void lex_error(int line, const char *message, const char *text);
void syntax_error(const char *message);
void record_production(int number, const char *text);

#endif
