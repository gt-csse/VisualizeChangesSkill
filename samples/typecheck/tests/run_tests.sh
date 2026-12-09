#!/bin/sh
# Usage: run_tests.sh PATH/TO/tc
#   tests/cases/NAME.stlc   must print exactly tests/cases/NAME.expected
#   tests/errors/NAME.stlc  must exit non-zero with a "tc: error:" message
set -u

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

echo "$pass passed, $fail failed"
[ $fail -eq 0 ]
