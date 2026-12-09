#pragma once

#include <stdexcept>
#include <string>

// Every lex, parse and type error is reported via this exception.
// line/col are 1-based; 0 means "no source position".
class TcError : public std::runtime_error {
public:
    TcError(const std::string& msg, int line = 0, int col = 0)
        : std::runtime_error(msg), line(line), col(col) {}
    int line;
    int col;
};
