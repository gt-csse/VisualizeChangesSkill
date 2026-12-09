#pragma once

#include <string>

#include "ast.h"

// Lexes and parses a complete expression with the flex/bison-generated
// scanner and parser (src/lexer.l, src/parser.y).
// Throws TcError on a lexical or syntax error.
ExprPtr parse(const std::string& src);
