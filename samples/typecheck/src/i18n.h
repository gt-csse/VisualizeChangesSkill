#pragma once

#include <libintl.h>

#include <string>

// Message lookup in the "tc" gettext domain.
#define _(msgid) gettext(msgid)
// Marks a string for extraction without translating it at that point.
#define N_(msgid) msgid

// Binds the "tc" text domain and applies the user's locale.
// The catalog directory is $TC_LOCALEDIR if set, otherwise a "locale"
// directory next to the tc executable (e.g. build/locale/ja/LC_MESSAGES/tc.mo).
void initI18n(const char* argv0);

// printf-style formatting into a std::string. Translations may reorder
// arguments with positional specifiers such as %2$s.
std::string fmt(const char* format, ...)
#if defined(__GNUC__)
    __attribute__((format(printf, 1, 2)))
#endif
    ;
