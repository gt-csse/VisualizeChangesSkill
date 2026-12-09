#include "lexer.h"

#include <cctype>
#include <map>

#include "error.h"

std::string tokName(Tok kind) {
    switch (kind) {
        case Tok::LParen: return "'('";
        case Tok::RParen: return "')'";
        case Tok::Plus:   return "'+'";
        case Tok::Minus:  return "'-'";
        case Tok::Eq:     return "'='";
        case Tok::Lt:     return "'<'";
        case Tok::Gt:     return "'>'";
        case Tok::Int:    return "integer";
        case Tok::Ident:  return "identifier";
        case Tok::True:   return "'True'";
        case Tok::False:  return "'False'";
        case Tok::Fn:     return "'Fn'";
        case Tok::If:     return "'If'";
        case Tok::Then:   return "'Then'";
        case Tok::Else:   return "'Else'";
        case Tok::Eof:    return "end of input";
    }
    return "?";
}

std::vector<Token> lex(const std::string& src) {
    static const std::map<std::string, Tok> keywords = {
        {"True", Tok::True}, {"False", Tok::False}, {"Fn", Tok::Fn},
        {"If", Tok::If},     {"Then", Tok::Then},   {"Else", Tok::Else},
    };

    std::vector<Token> out;
    size_t i = 0;
    int line = 1, col = 1;

    auto advance = [&]() {
        if (src[i] == '\n') { ++line; col = 1; } else { ++col; }
        ++i;
    };
    auto isLower = [](char c) { return c >= 'a' && c <= 'z'; };
    auto isDigit = [](char c) { return c >= '0' && c <= '9'; };
    auto isAlpha = [](char c) { return std::isalpha(static_cast<unsigned char>(c)) != 0; };

    while (i < src.size()) {
        char c = src[i];
        if (std::isspace(static_cast<unsigned char>(c))) { advance(); continue; }
        if (c == ';') {  // comment to end of line
            while (i < src.size() && src[i] != '\n') advance();
            continue;
        }

        int tl = line, tc = col;
        size_t start = i;

        if (isDigit(c)) {
            while (i < src.size() && isDigit(src[i])) advance();
            out.push_back({Tok::Int, src.substr(start, i - start), tl, tc});
            continue;
        }
        if (isAlpha(c) || c == '_') {
            while (i < src.size() &&
                   (isAlpha(src[i]) || isDigit(src[i]) || src[i] == '_'))
                advance();
            std::string word = src.substr(start, i - start);
            auto kw = keywords.find(word);
            if (kw != keywords.end()) {
                out.push_back({kw->second, word, tl, tc});
                continue;
            }
            // Identifiers are all lowercase (digits/underscores allowed after
            // the first letter).
            bool ok = isLower(word[0]);
            for (char w : word) ok = ok && (isLower(w) || isDigit(w) || w == '_');
            if (!ok) throw TcError("invalid identifier '" + word +
                                   "' (identifiers must be lowercase)", tl, tc);
            out.push_back({Tok::Ident, word, tl, tc});
            continue;
        }

        Tok k;
        switch (c) {
            case '(': k = Tok::LParen; break;
            case ')': k = Tok::RParen; break;
            case '+': k = Tok::Plus; break;
            case '-': k = Tok::Minus; break;
            case '=': k = Tok::Eq; break;
            case '<': k = Tok::Lt; break;
            case '>': k = Tok::Gt; break;
            default:
                throw TcError(std::string("unexpected character '") + c + "'", tl, tc);
        }
        advance();
        out.push_back({k, std::string(1, c), tl, tc});
    }
    out.push_back({Tok::Eof, "", line, col});
    return out;
}
