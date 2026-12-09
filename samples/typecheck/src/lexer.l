/* Flex scanner for the simply typed lambda calculus. */

%option noyywrap nounput noinput never-interactive

%{
#include <memory>
#include <string>

#include "ast.h"
#include "error.h"
#include "i18n.h"
#include "parser.h"
#include "parser.tab.hpp"

int yyparse(void);
extern Expr* tc_parse_result;

/* Text of the last token, for syntax error messages (see yyerror). */
std::string tc_last_token;

static int tc_line = 1;
static int tc_col = 1;

/* Records the current token's start position in yylloc and advances the
 * line/column counters over its text. */
static void tc_step(const char* text, int len) {
    yylloc.first_line = tc_line;
    yylloc.first_column = tc_col;
    for (int i = 0; i < len; ++i) {
        if (text[i] == '\n') { ++tc_line; tc_col = 1; } else { ++tc_col; }
    }
    yylloc.last_line = tc_line;
    yylloc.last_column = tc_col;
    tc_last_token.assign(text, static_cast<size_t>(len));
}

#define YY_USER_ACTION tc_step(yytext, static_cast<int>(yyleng));
%}

%%

[ \t\r\n]+                  { /* whitespace */ }
";"[^\n]*                   { /* comment to end of line */ }

"True"                      { return KW_TRUE; }
"False"                     { return KW_FALSE; }
"Fn"                        { return KW_FN; }
"If"                        { return KW_IF; }
"Then"                      { return KW_THEN; }
"Else"                      { return KW_ELSE; }

[0-9]+                      { yylval.str = new std::string(yytext); return INT; }
[a-z][a-z0-9_]*             { yylval.str = new std::string(yytext); return IDENT; }
[A-Za-z_][A-Za-z0-9_]*      {
                              throw TcError(fmt(_("invalid identifier '%s' (identifiers must be lowercase)"), yytext),
                                            yylloc.first_line, yylloc.first_column);
                            }

[-+=<>()]                   { return yytext[0]; }

.                           {
                              throw TcError(fmt(_("unexpected character '%s'"), yytext),
                                            yylloc.first_line, yylloc.first_column);
                            }

<<EOF>>                     {
                              yylloc.first_line = yylloc.last_line = tc_line;
                              yylloc.first_column = yylloc.last_column = tc_col;
                              tc_last_token.clear();
                              yyterminate();
                            }

%%

ExprPtr parse(const std::string& src) {
    tc_line = 1;
    tc_col = 1;
    tc_parse_result = nullptr;

    YY_BUFFER_STATE buf = yy_scan_bytes(src.data(), static_cast<int>(src.size()));
    // Lex/parse errors throw TcError; tc exits right after, so the buffer and
    // any partially built nodes are not reclaimed on that path.
    int rc = yyparse();
    yy_delete_buffer(buf);

    if (rc != 0 || !tc_parse_result) throw TcError(_("syntax error"));
    return ExprPtr(tc_parse_result);
}
