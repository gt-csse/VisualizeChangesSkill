#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#include "error.h"
#include "lexer.h"
#include "parser.h"
#include "typecheck.h"
#include "types.h"

namespace {

const char* kUsage =
    "Usage: tc FILE\n"
    "       tc -        (read from stdin)\n"
    "\n"
    "Typechecks a simply typed lambda calculus expression and prints its type.\n"
    "\n"
    "Types:       Bool, Nat, T -> T\n"
    "Expressions: True  False  123  x  (e)  Fn x e  f e\n"
    "             e + e  e - e  e = e  e < e  e > e\n"
    "             If c Then e Else e\n"
    "Comments:    ; to end of line\n";

}  // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cout << kUsage;
        return 0;
    }
    if (argc > 2) {
        std::cerr << "tc: error: too many arguments\n" << kUsage;
        return 1;
    }

    std::string arg = argv[1];
    std::ostringstream buf;
    if (arg == "-") {
        buf << std::cin.rdbuf();
    } else {
        std::ifstream in(arg, std::ios::binary);
        if (!in) {
            std::cerr << "tc: error: cannot open '" << arg << "'\n";
            return 1;
        }
        buf << in.rdbuf();
    }

    try {
        ExprPtr expr = parse(lex(buf.str()));
        TypePtr type = typecheck(*expr);
        std::cout << typeToString(type) << "\n";
    } catch (const TcError& err) {
        std::cerr << "tc: error: ";
        if (err.line > 0) std::cerr << err.line << ":" << err.col << ": ";
        std::cerr << err.what() << "\n";
        return 1;
    }
    return 0;
}
