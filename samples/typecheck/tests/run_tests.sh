#!/bin/sh
# Usage: run_tests.sh PATH/TO/tc
#   tests/cases/NAME.stlc   must print exactly tests/cases/NAME.expected
#   tests/errors/NAME.stlc  must exit non-zero with a "tc: error:" message
#   tests/LANG/NAME.stlc    run under LANG's locale (ja, ko, zh_CN); stdout+stderr
#                           must match tests/LANG/NAME.expected exactly
set -u

# Messages are localized; pin English for the cases/ and errors/ checks.
unset LANGUAGE LC_MESSAGES LANG
export LC_ALL=C

TC=${1:?usage: run_tests.sh PATH/TO/tc}
DIR=$(cd "$(dirname "$0")" && pwd)
pass=0
fail=0

for src in "$DIR"/cases/*.stlc; do
    name=$(basename "$src" .stlc)
    expected=$(cat "$DIR/cases/$name.expected")
    actual=$("$TC" "$src" 2>&1)
    status=$?
    if [ $status -eq 0 ] && [ "$actual" = "$expected" ]; then
        pass=$((pass + 1))
    else
        fail=$((fail + 1))
        echo "FAIL cases/$name: expected '$expected', got '$actual' (exit $status)"
    fi
done

for src in "$DIR"/errors/*.stlc; do
    name=$(basename "$src" .stlc)
    actual=$("$TC" - < "$src" 2>&1)
    status=$?
    case "$actual" in
        "tc: error:"*) is_err=1 ;;
        *) is_err=0 ;;
    esac
    if [ $status -ne 0 ] && [ $is_err -eq 1 ]; then
        pass=$((pass + 1))
    else
        fail=$((fail + 1))
        echo "FAIL errors/$name: expected an error, got '$actual' (exit $status)"
    fi
done

# Each entry is TESTDIR:LOCALE.
for pair in ja:ja_JP.UTF-8 ko:ko_KR.UTF-8 zh_CN:zh_CN.UTF-8; do
    lang=${pair%%:*}
    locale=${pair#*:}
    for src in "$DIR/$lang"/*.stlc; do
        name=$(basename "$src" .stlc)
        expected=$(cat "$DIR/$lang/$name.expected")
        actual=$(LC_ALL=$locale "$TC" "$src" 2>&1)
        if [ "$actual" = "$expected" ]; then
            pass=$((pass + 1))
        else
            fail=$((fail + 1))
            echo "FAIL $lang/$name: expected '$expected', got '$actual'"
        fi
    done
done

echo "$pass passed, $fail failed"
[ $fail -eq 0 ]
