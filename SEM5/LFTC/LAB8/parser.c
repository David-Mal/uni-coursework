/* parser.c - LL(1) parser, C translation of the Python parser from Lab 7.
 *
 * Final version: the bugs found by validate.py in parser_v1.c are fixed.
 *
 * Usage:  parser <grammar file> <PIF or sequence file>
 * Prints: ACCEPTED or REJECTED, the string of productions and the error (if any).
 * Exit code: 0 = accepted, 3 = syntax error, 4 = grammar not LL(1), 1 = other error. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_SYM   128        /* terminals + nonterminals */
#define MAX_PROD  256
#define MAX_RHS   16         /* symbols on the right side of a production */
#define END       0          /* symbol 0 is always "$" */

/* ---------- grammar (grammar.py) ---------- */
typedef struct { int lhs, rhs[MAX_RHS], len; } Production;

static char *name[MAX_SYM];              /* symbol number -> text */
static int is_term[MAX_SYM];             /* 1 = terminal, 0 = nonterminal */
static int n_sym = 0;
static Production prod[MAX_PROD + 1];    /* productions are numbered from 1 */
static int n_prod = 0, start_sym = -1;

/* ---------- LL(1) data (ll1.py) ---------- */
static int first[MAX_SYM][MAX_SYM];      /* first[A][a] = 1  <=>  a in FIRST(A)  */
static int nullable[MAX_SYM];            /* 1  <=>  epsilon in FIRST(A)          */
static int follow[MAX_SYM][MAX_SYM];     /* follow[A][a] = 1 <=>  a in FOLLOW(A) */
static int M[MAX_SYM][MAX_SYM];          /* LL(1) table: production number, 0 = error */

static void fail(const char *msg, const char *detail) {
    fprintf(stderr, "error: %s %s\n", msg, detail);
    exit(1);
}

static void *grow(void *p, size_t bytes) {
    p = realloc(p, bytes);
    if (!p) fail("out of memory", "");
    return p;
}

/* Reads a whole line of any length; returns NULL at the end of the file. */
static char *read_line(FILE *f) {
    static char *buf = NULL;
    static size_t cap = 0;
    size_t len = 0;
    for (;;) {
        if (cap - len < 2) buf = grow(buf, cap = cap ? cap * 2 : 1024);
        if (!fgets(buf + len, (int)(cap - len), f)) return len ? buf : NULL;
        len += strlen(buf + len);
        if (len && buf[len - 1] == '\n') return buf;
    }
}

static int find_symbol(const char *text) {
    for (int i = 0; i < n_sym; i++)
        if (strcmp(name[i], text) == 0) return i;
    return -1;
}

static int add_symbol(const char *text, int terminal) {
    if (find_symbol(text) != -1) fail("symbol declared twice:", text);
    if (n_sym == MAX_SYM) fail("too many symbols", "");
    name[n_sym] = strcpy(grow(NULL, strlen(text) + 1), text);
    is_term[n_sym] = terminal;
    return n_sym++;
}

static void new_production(int lhs) {
    if (n_prod == MAX_PROD) fail("too many productions", "");
    n_prod++;
    prod[n_prod].lhs = lhs;
    prod[n_prod].len = 0;
}

/* An empty right side must be written "epsilon", and epsilon must stand alone. */
static void check_production(int epsilons) {
    if ((prod[n_prod].len > 0) + epsilons != 1) fail("wrong alternative for", name[prod[n_prod].lhs]);
}

static void read_grammar(const char *path) {
    char *line;
    int section = 0;                     /* 'n', 't', 's' = header lists, 'p' = productions */
    FILE *f = fopen(path, "r");
    if (!f) fail("cannot open", path);
    add_symbol("$", 1);
    while ((line = read_line(f))) {
        char *w = strtok(line, " \t\r\n");
        if (!w || w[0] == '#') continue;                       /* empty line or comment */
        if (section != 'p') {
            if (strcmp(w, "productions") == 0) { section = 'p'; continue; }
            if (strcmp(w, "nonterminals") == 0 || strcmp(w, "terminals") == 0 || strcmp(w, "start") == 0) {
                section = w[0];
                strtok(NULL, " \t\r\n");                       /* skip "=" */
                w = strtok(NULL, " \t\r\n");
            }
            for (; w; w = strtok(NULL, " \t\r\n")) {
                if (section == 's') start_sym = find_symbol(w);
                else add_symbol(w, section == 't');
            }
        } else {                                               /* A -> alpha | beta */
            int lhs = find_symbol(w);
            if (lhs < 0 || is_term[lhs]) fail("not a nonterminal:", w);
            char *arrow = strtok(NULL, " \t\r\n");             /* the first "->" */
            if (!arrow || strcmp(arrow, "->") != 0) fail("missing -> after", name[lhs]);
            int epsilons = 0;
            new_production(lhs);
            while ((w = strtok(NULL, " \t\r\n"))) {
                if (strcmp(w, "|") == 0) {
                    check_production(epsilons);
                    epsilons = 0;
                    new_production(lhs);
                    continue;
                }
                if (strcmp(w, "epsilon") == 0) { epsilons++; continue; }
                int s = find_symbol(w);
                if (s < 0) fail("undeclared symbol:", w);
                if (prod[n_prod].len == MAX_RHS) fail("production too long:", name[lhs]);
                prod[n_prod].rhs[prod[n_prod].len++] = s;
            }
            check_production(epsilons);
        }
    }
    fclose(f);
    if (start_sym < 0 || n_prod == 0) fail("incomplete grammar", path);
    if (is_term[start_sym]) fail("the start symbol is a terminal:", name[start_sym]);
    for (int A = 0; A < n_sym; A++) {    /* every nonterminal needs a production */
        int k = 1;
        while (k <= n_prod && prod[k].lhs != A) k++;
        if (!is_term[A] && k > n_prod) fail("nonterminal without productions:", name[A]);
    }
}

/* Adds to set[] the FIRST of the symbols from position i of production p.
 * Returns 1 if all of them can vanish (epsilon). */
static int first_of_rest(const Production *p, int i, int *set) {
    for (; i < p->len; i++) {
        int s = p->rhs[i];
        if (is_term[s]) { set[s] = 1; return 0; }
        for (int a = 0; a < n_sym; a++) set[a] |= first[s][a];
        if (!nullable[s]) return 0;
    }
    return 1;
}

/* dst = dst U src; returns 1 if dst changed */
static int add_set(int *dst, const int *src) {
    int changed = 0;
    for (int a = 0; a < n_sym; a++)
        if (src[a] && !dst[a]) dst[a] = changed = 1;
    return changed;
}

static void compute_first(void) {
    for (int changed = 1; changed; ) {
        changed = 0;
        for (int k = 1; k <= n_prod; k++) {
            int set[MAX_SYM] = {0}, A = prod[k].lhs;
            if (first_of_rest(&prod[k], 0, set) && !nullable[A]) nullable[A] = changed = 1;
            changed |= add_set(first[A], set);
        }
    }
}

static void compute_follow(void) {
    follow[start_sym][END] = 1;
    for (int changed = 1; changed; ) {
        changed = 0;
        for (int k = 1; k <= n_prod; k++)
            for (int i = 0; i < prod[k].len; i++) {
                int set[MAX_SYM] = {0}, B = prod[k].rhs[i];
                if (is_term[B]) continue;
                if (first_of_rest(&prod[k], i + 1, set)) add_set(set, follow[prod[k].lhs]);
                changed |= add_set(follow[B], set);
            }
    }
}

/* Returns the number of conflicts (0 = the grammar is LL(1)). */
static int build_table(void) {
    int conflicts = 0;
    for (int k = 1; k <= n_prod; k++) {
        int set[MAX_SYM] = {0}, A = prod[k].lhs;
        if (first_of_rest(&prod[k], 0, set)) add_set(set, follow[A]);
        for (int a = 0; a < n_sym; a++) {
            if (!set[a]) continue;
            if (M[A][a]) conflicts++;
            else M[A][a] = k;
        }
    }
    return conflicts;
}

/* ---------- input (sequence.py) ---------- */
static char **tokens = NULL;
static int n_tok = 0;

static void read_tokens(const char *path) {
    char *line;
    int cap = 0, pif = 0;
    FILE *f = fopen(path, "r");
    if (!f) fail("cannot open", path);
    for (int nr = 1; (line = read_line(f)); nr++) {
        if (nr == 1 && strncmp(line, "PROGRAM INTERNAL FORM", 21) == 0) pif = 1;
        if (pif && nr <= 2) continue;                          /* title + column header */
        char *w = strtok(line, " \t\r\n");
        if (!pif && w && w[0] == '#') continue;                /* comment */
        for (; w; w = pif ? NULL : strtok(NULL, " \t\r\n")) {  /* PIF: only the first column */
            if (n_tok == cap) {
                cap = cap ? cap * 2 : 1024;
                tokens = grow(tokens, cap * sizeof *tokens);
            }
            tokens[n_tok++] = strcpy(grow(NULL, strlen(w) + 1), w);
        }
    }
    fclose(f);
}

/* ---------- the LL(1) algorithm (parse() in ll1.py) ---------- */
static int *output = NULL;               /* production numbers */
static int n_out = 0;

static int by_name(const void *a, const void *b) {
    return strcmp(name[*(const int *)a], name[*(const int *)b]);
}

static void print_error(int pos, int top) {
    if (pos < n_tok) printf("syntax error at token #%d: found \"%s\", expected ", pos + 1, tokens[pos]);
    else             printf("syntax error at token #%d: found end of input, expected ", pos + 1);
    if (top == END)        printf("end of input\n");
    else if (is_term[top]) printf("\"%s\"\n", name[top]);
    else {                               /* all the terminals with a cell on the row of top */
        int list[MAX_SYM], n = 0;
        for (int a = 0; a < n_sym; a++) if (M[top][a]) list[n++] = a;
        qsort(list, n, sizeof list[0], by_name);
        printf("one of ");
        for (int i = 0; i < n; i++) printf("%s\"%s\"", i ? ", " : "", name[list[i]]);
        printf(" (while parsing %s)\n", name[top]);
    }
}

static int parse(void) {
    int sp = 0, pos = 0, cap = 0, stack_cap = 1024;
    int *stack = grow(NULL, stack_cap * sizeof *stack);
    int *in = grow(NULL, (n_tok + 1) * sizeof *in);

    for (int i = 0; i < n_tok; i++) {    /* token text -> symbol number */
        in[i] = find_symbol(tokens[i]);
        if (in[i] <= END || !is_term[in[i]]) {
            printf("REJECTED\ntoken #%d \"%s\" is not a terminal of the grammar\n", i + 1, tokens[i]);
            return 0;
        }
    }
    in[n_tok] = END;

    stack[sp++] = END;
    stack[sp++] = start_sym;
    for (;;) {
        int top = stack[sp - 1], a = in[pos];
        if (top == END && a == END) { printf("ACCEPTED\n"); return 1; }
        if (top == a) { sp--; pos++; continue; }               /* pop */
        int k = is_term[top] ? 0 : M[top][a];
        if (k == 0) { printf("REJECTED\n"); print_error(pos, top); return 0; }
        sp--;                                                  /* expand with production k */
        if (sp + prod[k].len > stack_cap) stack = grow(stack, (stack_cap *= 2) * sizeof *stack);
        for (int i = prod[k].len - 1; i >= 0; i--) stack[sp++] = prod[k].rhs[i];
        if (n_out == cap) {
            cap = cap ? cap * 2 : 1024;
            output = grow(output, cap * sizeof *output);
        }
        output[n_out++] = k;
    }
}

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "Usage: %s <grammar file> <PIF or sequence file>\n", argv[0]);
        return 1;
    }
    read_grammar(argv[1]);
    compute_first();
    compute_follow();
    int conflicts = build_table();
    if (conflicts) { printf("NOT LL(1): %d conflict(s)\n", conflicts); return 4; }
    read_tokens(argv[2]);
    int ok = parse();
    printf("productions:");
    for (int i = 0; i < n_out; i++) printf(" %d", output[i]);
    printf("\n");
    return ok ? 0 : 3;
}
