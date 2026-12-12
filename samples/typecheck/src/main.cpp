#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#include "error.h"
#include "i18n.h"
#include "parser.h"
#include "typecheck.h"
#include "types.h"

namespace {

// Kept as one message so translators see the whole help text at once.
const char* usage() {
    return _("Usage: tc FILE\n"
             "       tc -        (read from stdin)\n"
             "\n"
             "Typechecks a simply typed lambda calculus expression and prints its type.\n"
             "\n"
             "Types:       Bool, Nat, T -> T\n"
             "Expressions: True  False  123  x  (e)  Fn x e  f e\n"
             "             e + e  e - e  e = e  e < e  e > e\n"
             "             If c Then e Else e\n"
             "Comments:    ; to end of line\n");
}

void reportError(const std::string& message, int line = 0, int col = 0) {
    std::cerr << "tc: " << _("error") << ": ";
    if (line > 0) std::cerr << line << ":" << col << ": ";
    std::cerr << message << "\n";
}

}  // namespace

int main(int argc, char** argv) {
    initI18n(argv[0]);

    if (argc < 2) {
        std::cout << usage();
        return 0;
    }
    if (argc > 2) {
        reportError(_("too many arguments"));
        std::cerr << usage();
        return 1;
    }

    std::string arg = argv[1];
    std::ostringstream buf;
    if (arg == "-") {
        buf << std::cin.rdbuf();
    } else {
        std::ifstream in(arg, std::ios::binary);
        if (!in) {
            reportError(fmt(_("cannot open '%s'"), arg.c_str()));
            return 1;
        }
        buf << in.rdbuf();
    }

    try {
        ExprPtr expr = parse(buf.str());
        TypePtr type = typecheck(*expr);
        std::cout << typeToString(type) << "\n";
    } catch (const TcError& err) {
        reportError(err.what(), err.line, err.col);
        return 1;
    }
    return 0;
}
