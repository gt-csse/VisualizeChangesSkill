#pragma once

#include <string>
#include <vector>

enum class Tok {
    LParen, RParen,
    Plus, Minus,
    Eq, Lt, Gt,
    Int, Ident,
    True, False, Fn, If, Then, Else,
    Eof,
};

struct Token {
    Tok kind;
    std::string text;  // lexeme (identifier name, digits, ...)
    int line;
    int col;
};

// Describes a token kind for error messages, e.g. "'Then'" or "identifier".
std::string tokName(Tok kind);

// Splits the whole input into tokens, ending with a single Eof token.
// Throws TcError on an invalid character or unknown capitalized word.
std::vector<Token> lex(const std::string& src);
