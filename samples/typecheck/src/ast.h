#pragma once

#include <memory>
#include <string>

struct Expr;
using ExprPtr = std::unique_ptr<Expr>;

enum class ExprKind { BoolLit, NatLit, Var, Fn, App, BinOp, If };

enum class BinOp { Add, Sub, Eq, Lt, Gt };

// A single node type keeps the tree small and easy to walk.
// Fields not used by a given kind are left empty.
struct Expr {
    ExprKind kind;
    int line = 0;
    int col = 0;

    bool boolValue = false;   // BoolLit
    std::string text;         // NatLit digits, Var name, Fn parameter
    BinOp op = BinOp::Add;    // BinOp
    bool parenthesized = false;  // written as ( expr ); used to reject a < b < c
    ExprPtr a, b, c;          // Fn: a=body; App: a=fn b=arg;
                              // BinOp: a=lhs b=rhs; If: a=cond b=then c=else
};
