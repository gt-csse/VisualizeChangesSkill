#include "typecheck.h"

#include <string>
#include <utility>
#include <vector>

#include "error.h"
#include "i18n.h"

namespace {

// Scoped environment: a stack of (name, type); lookups search from the top so
// inner bindings shadow outer ones.
using Env = std::vector<std::pair<std::string, TypePtr>>;

TypePtr infer(const Expr& e, Env& env) {
    switch (e.kind) {
        case ExprKind::BoolLit:
            return boolType();
        case ExprKind::NatLit:
            return natType();
        case ExprKind::Var:
            for (auto it = env.rbegin(); it != env.rend(); ++it)
                if (it->first == e.text) return it->second;
            throw TcError(fmt(_("unbound variable '%s'"), e.text.c_str()), e.line, e.col);
        case ExprKind::Fn: {
            TypePtr param = freshVar();
            env.emplace_back(e.text, param);
            TypePtr body = infer(*e.a, env);
            env.pop_back();
            return arrowType(param, body);
        }
        case ExprKind::App: {
            TypePtr fn = infer(*e.a, env);
            TypePtr arg = infer(*e.b, env);
            TypePtr result = freshVar();
            TypePtr fnPruned = prune(fn);
            if (fnPruned->kind != TypeKind::Var && fnPruned->kind != TypeKind::Arrow)
                throw TcError(fmt(_("cannot apply a value of type %s as a function"),
                                  typeToString(fn).c_str()),
                              e.a->line, e.a->col);
            // Actual (argument) on the left, expected (function) on the right,
            // so mismatch messages read "expected <param> but got <arg>".
            unify(arrowType(arg, result), fn, e.b->line, e.b->col);
            return result;
        }
        case ExprKind::BinOp: {
            TypePtr l = infer(*e.a, env);
            unify(l, natType(), e.a->line, e.a->col);
            TypePtr r = infer(*e.b, env);
            unify(r, natType(), e.b->line, e.b->col);
            return (e.op == BinOp::Add || e.op == BinOp::Sub) ? natType() : boolType();
        }
        case ExprKind::If: {
            TypePtr c = infer(*e.a, env);
            unify(c, boolType(), e.a->line, e.a->col);
            TypePtr t = infer(*e.b, env);
            TypePtr f = infer(*e.c, env);
            unify(f, t, e.c->line, e.c->col);
            return t;
        }
    }
    throw TcError(_("internal error: unknown expression kind"));
}

}  // namespace

TypePtr typecheck(const Expr& e) {
    Env env;
    TypePtr t = infer(e, env);
    if (hasFreeVars(t))
        throw TcError(fmt(_("cannot determine type: %s (add context that fixes the parameter types)"),
                          typeToString(t).c_str()));
    return prune(t);
}
