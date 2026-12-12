/* Bison grammar for the simply typed lambda calculus.
 *
 * Written for plain yacc-style bison (2.3, as shipped with macOS, and newer).
 * Ambiguity is resolved with operator-precedence declarations below.
 * Tightest binding first:
 *
 *   literals, variables, ( expr )
 *   application  f e               left-assoc
 *   e + e, e - e                   left-assoc
 *   e = e, e < e, e > e            non-associative (checked in the action)
 *   Fn x e, If c Then e Else e     body / else-branch extend as far right as possible
 */

%{
#include <string>

#include "ast.h"
#include "error.h"
#include "i18n.h"

int yylex(void);
void yyerror(const char* msg);

/* Set by the top-level rule; ownership is taken by parse() in lexer.l. */
Expr* tc_parse_result = nullptr;

/* Text of the most recently scanned token, kept by the lexer for messages. */
extern std::string tc_last_token;

/* Bison 2.3 emits this prologue before YYLTYPE is defined, so helpers take a
 * plain line/column pair; AT(@n) spells one out from a location. */
#define AT(loc) (loc).first_line, (loc).first_column

namespace {

Expr* mk(ExprKind kind, int line, int col) {
    Expr* e = new Expr();
    e->kind = kind;
    e->line = line;
    e->col = col;
    return e;
}

Expr* mkBin(BinOp op, Expr* lhs, Expr* rhs, int line, int col) {
    Expr* e = mk(ExprKind::BinOp, line, col);
    e->op = op;
    e->a.reset(lhs);
    e->b.reset(rhs);
    return e;
}

bool isComparison(const Expr* e) {
    return e->kind == ExprKind::BinOp && !e->parenthesized &&
           (e->op == BinOp::Eq || e->op == BinOp::Lt || e->op == BinOp::Gt);
}

/* Comparisons are declared %left so that  a < b < c  parses; this rejects it
 * with a clearer message than a generic syntax error. */
Expr* mkCmp(BinOp op, Expr* lhs, Expr* rhs, int line, int col) {
    if (isComparison(lhs))
        throw TcError(_("comparison operators are non-associative; use parentheses"),
                      line, col);
    return mkBin(op, lhs, rhs, line, col);
}

}  // namespace
%}

%locations

%union {
    Expr* expr;
    std::string* str;
}

%token <str> IDENT INT
%token KW_TRUE KW_FALSE KW_FN KW_IF KW_THEN KW_ELSE

%type <expr> expr app atom

/* Lowest precedence first. */
%nonassoc LOWEST          /* Fn body, If else-branch, and app -> expr */
%left '=' '<' '>'
%left '+' '-'
/* Tokens that can start an atom: on these, extend an application. */
%nonassoc IDENT INT KW_TRUE KW_FALSE KW_FN KW_IF '('

%start top

%%

top
    : expr                  { tc_parse_result = $1; }
    ;

expr
    : expr '+' expr         { $$ = mkBin(BinOp::Add, $1, $3, AT(@2)); }
    | expr '-' expr         { $$ = mkBin(BinOp::Sub, $1, $3, AT(@2)); }
    | expr '=' expr         { $$ = mkCmp(BinOp::Eq, $1, $3, AT(@2)); }
    | expr '<' expr         { $$ = mkCmp(BinOp::Lt, $1, $3, AT(@2)); }
    | expr '>' expr         { $$ = mkCmp(BinOp::Gt, $1, $3, AT(@2)); }
    | app %prec LOWEST      { $$ = $1; }
    ;

app
    : atom                  { $$ = $1; }
    | app atom              {
                              Expr* e = mk(ExprKind::App, AT(@2));
                              e->a.reset($1);
                              e->b.reset($2);
                              $$ = e;
                            }
    ;

atom
    : KW_TRUE               { $$ = mk(ExprKind::BoolLit, AT(@1)); $$->boolValue = true; }
    | KW_FALSE              { $$ = mk(ExprKind::BoolLit, AT(@1)); $$->boolValue = false; }
    | INT                   { $$ = mk(ExprKind::NatLit, AT(@1)); $$->text = *$1; delete $1; }
    | IDENT                 { $$ = mk(ExprKind::Var, AT(@1)); $$->text = *$1; delete $1; }
    | '(' expr ')'          { $$ = $2; $$->parenthesized = true; }
    | KW_FN IDENT expr %prec LOWEST
                            {
                              $$ = mk(ExprKind::Fn, AT(@1));
                              $$->text = *$2;
                              delete $2;
                              $$->a.reset($3);
                            }
    | KW_IF expr KW_THEN expr KW_ELSE expr %prec LOWEST
                            {
                              $$ = mk(ExprKind::If, AT(@1));
                              $$->a.reset($2);
                              $$->b.reset($4);
                              $$->c.reset($6);
                            }
    ;

%%

void yyerror(const char* /* bison's English message is replaced */) {
    std::string near = yychar == 0
        ? std::string(_("end of input"))
        : "'" + tc_last_token + "'";
    throw TcError(fmt(_("syntax error near %s"), near.c_str()),
                  yylloc.first_line, yylloc.first_column);
}
