#pragma once

#include <vector>

#include "ast.h"
#include "lexer.h"

// Parses a complete expression from the token stream (which must end in Eof).
// Throws TcError on a syntax error or trailing input.
ExprPtr parse(const std::vector<Token>& tokens);
