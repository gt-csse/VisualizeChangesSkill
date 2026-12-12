#include "types.h"

#include <map>

#include "error.h"
#include "i18n.h"

TypePtr boolType() {
    static TypePtr t = std::make_shared<Type>(Type{TypeKind::Bool, nullptr, nullptr, 0, nullptr});
    return t;
}

TypePtr natType() {
    static TypePtr t = std::make_shared<Type>(Type{TypeKind::Nat, nullptr, nullptr, 0, nullptr});
    return t;
}

TypePtr arrowType(TypePtr from, TypePtr to) {
    return std::make_shared<Type>(Type{TypeKind::Arrow, std::move(from), std::move(to), 0, nullptr});
}

TypePtr freshVar() {
    static int counter = 0;
    return std::make_shared<Type>(Type{TypeKind::Var, nullptr, nullptr, ++counter, nullptr});
}

TypePtr prune(TypePtr t) {
    while (t->kind == TypeKind::Var && t->instance) t = t->instance;
    return t;
}

static bool occurs(const TypePtr& var, TypePtr t) {
    t = prune(t);
    if (t == var) return true;
    if (t->kind == TypeKind::Arrow) return occurs(var, t->from) || occurs(var, t->to);
    return false;
}

void unify(TypePtr a, TypePtr b, int line, int col) {
    a = prune(a);
    b = prune(b);
    if (a == b) return;
    if (a->kind == TypeKind::Var) {
        if (occurs(a, b))
            throw TcError(fmt(_("infinite type: cannot unify %s with %s"),
                              typeToString(a).c_str(), typeToString(b).c_str()),
                          line, col);
        a->instance = b;
        return;
    }
    if (b->kind == TypeKind::Var) {
        unify(b, a, line, col);
        return;
    }
    if (a->kind == TypeKind::Arrow && b->kind == TypeKind::Arrow) {
        unify(a->from, b->from, line, col);
        unify(a->to, b->to, line, col);
        return;
    }
    if (a->kind == b->kind) return;  // Bool/Bool or Nat/Nat
    throw TcError(fmt(_("type mismatch: expected %s but got %s"),
                      typeToString(b).c_str(), typeToString(a).c_str()),
                  line, col);
}

bool hasFreeVars(TypePtr t) {
    t = prune(t);
    if (t->kind == TypeKind::Var) return true;
    if (t->kind == TypeKind::Arrow) return hasFreeVars(t->from) || hasFreeVars(t->to);
    return false;
}

static std::string render(TypePtr t, std::map<int, std::string>& names) {
    t = prune(t);
    switch (t->kind) {
        case TypeKind::Bool: return "Bool";
        case TypeKind::Nat:  return "Nat";
        case TypeKind::Var: {
            auto it = names.find(t->id);
            if (it != names.end()) return it->second;
            size_t n = names.size();
            std::string name = "'";
            name += static_cast<char>('a' + n % 26);
            if (n >= 26) name += std::to_string(n / 26);
            names[t->id] = name;
            return name;
        }
        case TypeKind::Arrow: {
            std::string lhs = render(t->from, names);
            if (prune(t->from)->kind == TypeKind::Arrow) lhs = "(" + lhs + ")";
            return lhs + " -> " + render(t->to, names);
        }
    }
    return "?";
}

std::string typeToString(TypePtr t) {
    std::map<int, std::string> names;
    return render(std::move(t), names);
}
