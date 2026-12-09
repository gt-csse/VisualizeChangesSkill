// Hand-written recursive-descent parser.  Precedence, tightest first:
//
//   prim   := True | False | INT | IDENT | '(' expr ')'
//           | Fn IDENT expr                    ; body extends maximally right
//           | If expr Then expr Else expr      ; Else binds to the nearest If
//   app    := prim { prim }                    ; left-assoc application
//   addsub := app { ('+'|'-') app }            ; left-assoc
//   cmp    := addsub [ ('='|'<'|'>') addsub ]  ; non-associative
//   expr   := cmp
//
// Because Fn and If end in a greedy `expr`, they effectively have the lowest
// precedence even though they may appear in operand position.

#include "parser.h"

#include "error.h"

namespace {

class Parser {
public:
    explicit Parser(const std::vector<Token>& toks) : toks_(toks) {}

    ExprPtr parseTop() {
        ExprPtr e = parseExpr();
        if (peek().kind != Tok::Eof) fail("unexpected " + describe(peek()));
        return e;
    }

private:
    const std::vector<Token>& toks_;
    size_t pos_ = 0;

    const Token& peek() const { return toks_[pos_]; }
    const Token& next() { return toks_[pos_ == toks_.size() - 1 ? pos_ : pos_++]; }

    static std::string describe(const Token& t) {
        if (t.kind == Tok::Ident || t.kind == Tok::Int)
            return tokName(t.kind) + " '" + t.text + "'";
        return tokName(t.kind);
    }

    [[noreturn]] void fail(const std::string& msg) const {
        throw TcError(msg, peek().line, peek().col);
    }

    const Token& expect(Tok kind) {
        if (peek().kind != kind)
            fail("expected " + tokName(kind) + " but found " + describe(peek()));
        return next();
    }

    static ExprPtr node(ExprKind k, const Token& at) {
        auto e = std::make_unique<Expr>();
        e->kind = k;
        e->line = at.line;
        e->col = at.col;
        return e;
    }

    static bool startsPrim(Tok k) {
        switch (k) {
            case Tok::True: case Tok::False: case Tok::Int: case Tok::Ident:
            case Tok::LParen: case Tok::Fn: case Tok::If:
                return true;
            default:
                return false;
        }
    }

    ExprPtr parseExpr() { return parseCmp(); }

    ExprPtr parseCmp() {
        ExprPtr lhs = parseAddSub();
        BinOp op;
        switch (peek().kind) {
            case Tok::Eq: op = BinOp::Eq; break;
            case Tok::Lt: op = BinOp::Lt; break;
            case Tok::Gt: op = BinOp::Gt; break;
            default: return lhs;
        }
        const Token& opTok = next();
        ExprPtr rhs = parseAddSub();
        Tok k = peek().kind;
        if (k == Tok::Eq || k == Tok::Lt || k == Tok::Gt)
            fail("comparison operators are non-associative; use parentheses");
        auto e = node(ExprKind::BinOp, opTok);
        e->op = op;
        e->a = std::move(lhs);
        e->b = std::move(rhs);
        return e;
    }

    ExprPtr parseAddSub() {
        ExprPtr lhs = parseApp();
        while (peek().kind == Tok::Plus || peek().kind == Tok::Minus) {
            const Token& opTok = next();
            auto e = node(ExprKind::BinOp, opTok);
            e->op = opTok.kind == Tok::Plus ? BinOp::Add : BinOp::Sub;
            e->a = std::move(lhs);
            e->b = parseApp();
            lhs = std::move(e);
        }
        return lhs;
    }

    ExprPtr parseApp() {
        ExprPtr fn = parsePrim();
        while (startsPrim(peek().kind)) {
            const Token& at = peek();
            auto e = node(ExprKind::App, at);
            e->a = std::move(fn);
            e->b = parsePrim();
            fn = std::move(e);
        }
        return fn;
    }

    ExprPtr parsePrim() {
        const Token& t = peek();
        switch (t.kind) {
            case Tok::True:
            case Tok::False: {
                next();
                auto e = node(ExprKind::BoolLit, t);
                e->boolValue = t.kind == Tok::True;
                return e;
            }
            case Tok::Int: {
                next();
                auto e = node(ExprKind::NatLit, t);
                e->text = t.text;
                return e;
            }
            case Tok::Ident: {
                next();
                auto e = node(ExprKind::Var, t);
                e->text = t.text;
                return e;
            }
            case Tok::LParen: {
                next();
                ExprPtr e = parseExpr();
                expect(Tok::RParen);
                return e;
            }
            case Tok::Fn: {
                next();
                auto e = node(ExprKind::Fn, t);
                e->text = expect(Tok::Ident).text;
                e->a = parseExpr();
                return e;
            }
            case Tok::If: {
                next();
                auto e = node(ExprKind::If, t);
                e->a = parseExpr();
                expect(Tok::Then);
                e->b = parseExpr();
                expect(Tok::Else);
                e->c = parseExpr();
                return e;
            }
            default:
                fail("expected an expression but found " + describe(t));
        }
    }
};

}  // namespace

ExprPtr parse(const std::vector<Token>& tokens) {
    return Parser(tokens).parseTop();
}
