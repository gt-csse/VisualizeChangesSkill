#pragma once

#include <memory>
#include <string>

struct Type;
using TypePtr = std::shared_ptr<Type>;

enum class TypeKind { Bool, Nat, Arrow, Var };

struct Type {
    TypeKind kind;
    TypePtr from, to;   // Arrow
    int id = 0;         // Var: unique id
    TypePtr instance;   // Var: bound type after unification (null if unbound)
};

TypePtr boolType();
TypePtr natType();
TypePtr arrowType(TypePtr from, TypePtr to);
TypePtr freshVar();

// Follows Var bindings until reaching a non-Var or an unbound Var.
TypePtr prune(TypePtr t);

// Makes a and b equal, binding type variables as needed.
// Throws TcError (at line:col) if they cannot be unified.
void unify(TypePtr a, TypePtr b, int line, int col);

// True if t (after resolving bindings) contains an unbound type variable.
bool hasFreeVars(TypePtr t);

// Renders a type, e.g. "(Nat -> Nat) -> Bool". Unbound variables are
// named 'a, 'b, ... in order of first appearance.
std::string typeToString(TypePtr t);
