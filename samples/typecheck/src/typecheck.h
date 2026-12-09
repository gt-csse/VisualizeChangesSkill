#pragma once

#include "ast.h"
#include "types.h"

// Infers the type of a closed expression. Throws TcError on a type error,
// an unbound variable, or when the result type is not fully determined.
TypePtr typecheck(const Expr& e);
