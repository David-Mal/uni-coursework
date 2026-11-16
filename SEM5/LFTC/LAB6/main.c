/* main.c - driver for the BarcaScript scanner + parser (Lab 6).
 * Usage: barca <source file> [output prefix]
 * Writes <prefix>.pif, <prefix>.st, <prefix>.prod, <prefix>.err */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "parser_support.h"

extern FILE *yyin;
extern int yyparse(void);

SymTab symtab;
Pif pif;
char last_token[128] = "";

static FILE *err_file = NULL;
static int lex_errors = 0;
static int syntax_errors = 0;

/* reductions in the order in which the parser performs them */
typedef struct { int number; const char *text; } Prod;
static Prod *prods = NULL;
static int prod_count = 0, prod_cap = 0;

void record_production(int number, const char *text) {
    if (prod_count == prod_cap) {
        prod_cap = prod_cap ? prod_cap * 2 : 256;
        prods = realloc(prods, prod_cap * sizeof(Prod));
        if (!prods) { fprintf(stderr, "out of memory\n"); exit(1); }
    }
    prods[prod_count].number = number;
    prods[prod_count].text = text;
    prod_count++;
}

void lex_error(int line, const char *message, const char *text) {
    lex_errors++;
    fprintf(stderr, "Lexical error, line %d: %s: %s\n", line, message, text);
    if (err_file) fprintf(err_file, "lexical error, line %d: %s: %s\n", line, message, text);
}

void syntax_error(const char *message) {
    syntax_errors++;
    fprintf(stderr, "Syntax error, line %d (near '%s'): %s\n", yylineno, last_token, message);
    if (err_file)
        fprintf(err_file, "syntax error, line %d (near '%s'): %s\n", yylineno, last_token, message);
}

static FILE *open_out(const char *prefix, const char *ext) {
    char path[1024];
    snprintf(path, sizeof(path), "%s.%s", prefix, ext);
    FILE *f = fopen(path, "w");
    if (!f) { fprintf(stderr, "cannot create %s\n", path); exit(1); }
    return f;
}

/* The parser is LALR(1): it builds a rightmost derivation in reverse, so the
 * reductions are recorded bottom-up. The derivation itself is their reverse. */
static void print_productions(FILE *f, int complete) {
    fprintf(f, "STRING OF PRODUCTIONS (%d productions, rightmost derivation order)\n", prod_count);
    if (!complete)
        fprintf(f, "-- the parse FAILED: this is only the list of reductions done before the error --\n");
    fprintf(f, "\n");
    for (int i = prod_count - 1; i >= 0; i--)
        fprintf(f, "%d%s", prods[i].number, i ? " " : "\n");
    if (prod_count == 0) fprintf(f, "\n");
    fprintf(f, "\nstep  no  production\n");
    for (int i = prod_count - 1, step = 1; i >= 0; i--, step++)
        fprintf(f, "%-5d %-3d %s\n", step, prods[i].number, prods[i].text);
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <source file> [output prefix]\n", argv[0]);
        return 1;
    }
    yyin = fopen(argv[1], "r");
    if (!yyin) { fprintf(stderr, "cannot open %s\n", argv[1]); return 1; }

    char prefix[1024];
    if (argc >= 3) {
        snprintf(prefix, sizeof(prefix), "%s", argv[2]);
    } else {                                   /* default: source name without extension */
        snprintf(prefix, sizeof(prefix), "%s", argv[1]);
        char *dot = strrchr(prefix, '.');
        if (dot && strchr(dot, '/') == NULL && strchr(dot, '\\') == NULL) *dot = '\0';
    }

    err_file = open_out(prefix, "err");
    st_init(&symtab);
    pif_init(&pif);

    int rc = yyparse();                        /* 0 = accepted, 1 = syntax error, 2 = out of memory */
    int ok = (rc == 0 && lex_errors == 0);

    FILE *f_pif = open_out(prefix, "pif");
    FILE *f_st = open_out(prefix, "st");
    FILE *f_prod = open_out(prefix, "prod");
    pif_print(&pif, f_pif);
    st_print(&symtab, f_st);
    print_productions(f_prod, rc == 0);
    if (ok) fprintf(err_file, "No errors.\n");
    fclose(f_pif); fclose(f_st); fclose(f_prod); fclose(err_file);

    printf("%s: %s (%d tokens, %d productions, %d lexical errors, %d syntax errors) -> %s.prod / .pif / .st / .err\n",
           argv[1], rc == 0 ? "syntactically CORRECT" : "syntax ERROR",
           pif.size, prod_count, lex_errors, syntax_errors, prefix);

    pif_free(&pif);
    st_free(&symtab);
    fclose(yyin);
    free(prods);
    return rc != 0 ? 3 : (lex_errors ? 2 : 0);
}
