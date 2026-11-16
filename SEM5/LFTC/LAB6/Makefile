CC     = gcc
CFLAGS = -Wall -Wextra -g
EXE    = barca

$(EXE): barca.tab.c lex.yy.c symtab.c pif.c main.c symtab.h pif.h parser_support.h
	$(CC) $(CFLAGS) -Wno-unused-function -o $(EXE) barca.tab.c lex.yy.c symtab.c pif.c main.c

barca.tab.c barca.tab.h: barca.y
	bison -d -v -Wcounterexamples -o barca.tab.c barca.y

lex.yy.c: barca.l barca.tab.h
	flex barca.l

test: $(EXE)
	-./$(EXE) tests/program1.barca out/program1
	-./$(EXE) tests/program2.barca out/program2
	-./$(EXE) tests/lex_errors.barca out/lex_errors
	-./$(EXE) tests/syntax_error1.barca out/syntax_error1
	-./$(EXE) tests/syntax_error2.barca out/syntax_error2
	-./$(EXE) tests/syntax_error3.barca out/syntax_error3

clean:
	rm -f $(EXE) $(EXE).exe barca.tab.c barca.tab.h barca.output lex.yy.c
