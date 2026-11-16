/* barca.y - BarcaScript parser (yacc/bison), Lab 6.
 * The scanner (barca.l) feeds tokens to yyparse(); every reduction records the
 * number of the production used, so main.c can print the "string of productions".
 * The production numbers below are the numbers used in the grammar document;
 * they are the same as bison's rule numbers (see out/barca.output). */
%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "parser_support.h"

int yylex(void);
void yyerror(const char *msg);
#define R(n, text) record_production((n), (text))
%}

%define parse.error verbose

%token SQUAD "Squad" IF "if" ELSE "else" END "end" FOR "for" IN "in"
%token AND "and" OR "or" ANNOUNCE "announce" SCOUT "scout"
%token EQ "==" NE "!=" GE ">=" LE "<=" GT ">" LT "<" ARROW "->"
%token ID "identifier" NUMBER "number" STRING "string"

%start program

%%

program
    : statements                                  { R(1, "program -> statements"); }
    ;

statements
    : statement                                   { R(2, "statements -> statement"); }
    | statements statement                        { R(3, "statements -> statements statement"); }
    ;

statement
    : assignment                                  { R(4, "statement -> assignment"); }
    | input_statement                             { R(5, "statement -> input_statement"); }
    | print_statement                             { R(6, "statement -> print_statement"); }
    | if_statement                                { R(7, "statement -> if_statement"); }
    | for_statement                               { R(8, "statement -> for_statement"); }
    ;

assignment
    : ID '=' expression                           { R(9, "assignment -> ID = expression"); }
    ;

input_statement
    : SCOUT ID                                    { R(10, "input_statement -> scout ID"); }
    ;

print_statement
    : ANNOUNCE expression                         { R(11, "print_statement -> announce expression"); }
    ;

expression
    : literal                                     { R(12, "expression -> literal"); }
    | list_expression                             { R(13, "expression -> list_expression"); }
    ;

literal
    : NUMBER                                      { R(14, "literal -> NUMBER"); }
    | STRING                                      { R(15, "literal -> STRING"); }
    ;

value
    : literal                                     { R(16, "value -> literal"); }
    | ID                                          { R(17, "value -> ID"); }
    ;

list_expression
    : list_source operations                      { R(18, "list_expression -> list_source operations"); }
    ;

list_source
    : list_creation                               { R(19, "list_source -> list_creation"); }
    | ID                                          { R(20, "list_source -> ID"); }
    ;

list_creation
    : SQUAD '(' record_list ')'                   { R(21, "list_creation -> Squad ( record_list )"); }
    ;

operations
    : /* empty */                                 { R(22, "operations -> epsilon"); }
    | operations operation                        { R(23, "operations -> operations operation"); }
    ;

operation
    : filter_op                                   { R(24, "operation -> filter_op"); }
    | add_op                                      { R(25, "operation -> add_op"); }
    | remove_op                                   { R(26, "operation -> remove_op"); }
    | select_op                                   { R(27, "operation -> select_op"); }
    ;

filter_op
    : '?' condition                               { R(28, "filter_op -> ? condition"); }
    ;

add_op
    : '+' ID '=' value                            { R(29, "add_op -> + ID = value"); }
    ;

remove_op
    : '-' ID                                      { R(30, "remove_op -> - ID"); }
    ;

select_op
    : ARROW '(' identifier_list ')'               { R(31, "select_op -> -> ( identifier_list )"); }
    ;

identifier_list
    : ID                                          { R(32, "identifier_list -> ID"); }
    | identifier_list ',' ID                      { R(33, "identifier_list -> identifier_list , ID"); }
    ;

record_list
    : '[' ']'                                     { R(34, "record_list -> [ ]"); }
    | '[' records ']'                             { R(35, "record_list -> [ records ]"); }
    ;

records
    : record                                      { R(36, "records -> record"); }
    | records ',' record                          { R(37, "records -> records , record"); }
    ;

record
    : '{' pairs '}'                               { R(38, "record -> { pairs }"); }
    ;

pairs
    : pair                                        { R(39, "pairs -> pair"); }
    | pairs ',' pair                              { R(40, "pairs -> pairs , pair"); }
    ;

pair
    : ID ':' literal                              { R(41, "pair -> ID : literal"); }
    ;

condition
    : and_condition                               { R(42, "condition -> and_condition"); }
    | condition OR and_condition                  { R(43, "condition -> condition or and_condition"); }
    ;

and_condition
    : primary_condition                           { R(44, "and_condition -> primary_condition"); }
    | and_condition AND primary_condition         { R(45, "and_condition -> and_condition and primary_condition"); }
    ;

primary_condition
    : simple_condition                            { R(46, "primary_condition -> simple_condition"); }
    | '(' condition ')'                           { R(47, "primary_condition -> ( condition )"); }
    ;

simple_condition
    : ID operator value                           { R(48, "simple_condition -> ID operator value"); }
    ;

operator
    : EQ                                          { R(49, "operator -> =="); }
    | NE                                          { R(50, "operator -> !="); }
    | GT                                          { R(51, "operator -> >"); }
    | LT                                          { R(52, "operator -> <"); }
    | GE                                          { R(53, "operator -> >="); }
    | LE                                          { R(54, "operator -> <="); }
    ;

if_statement
    : IF if_test statement_block optional_else END
                                                  { R(55, "if_statement -> if if_test statement_block optional_else end"); }
    ;

optional_else
    : /* empty */                                 { R(56, "optional_else -> epsilon"); }
    | ELSE statement_block                        { R(57, "optional_else -> else statement_block"); }
    ;

for_statement
    : FOR ID IN list_expression statement_block END
                                                  { R(58, "for_statement -> for ID in list_expression statement_block end"); }
    ;

statement_block
    : statements                                  { R(59, "statement_block -> statements"); }
    ;

if_test
    : literal operator value                      { R(60, "if_test -> literal operator value"); }
    | list_creation operations                    { R(61, "if_test -> list_creation operations"); }
    | ID if_test_rest                             { R(62, "if_test -> ID if_test_rest"); }
    ;

if_test_rest
    : operator value                              { R(63, "if_test_rest -> operator value"); }
    | operations                                  { R(64, "if_test_rest -> operations"); }
    ;

%%

void yyerror(const char *msg) {
    syntax_error(msg);
}
