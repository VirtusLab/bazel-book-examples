#!/usr/bin/env bash
# Runs each loading-time check and asserts what Bazel reports.
set -euo pipefail

cd "$(dirname "$0")/.."

output=""

fail() {
  echo "assert_loading_checks: $*" >&2
  echo "----- captured output -----" >&2
  echo "$output" >&2
  exit 1
}

# run ok|error <bazel args...>: runs Bazel, stores stdout+stderr in $output.
run() {
  local expect="$1"
  shift
  local status=0
  output="$(bazel "$@" 2>&1)" || status=$?
  if [[ $expect == ok && $status -ne 0 ]]; then
    fail "expected success (exit $status): bazel $*"
  fi
  if [[ $expect == error && $status -eq 0 ]]; then
    fail "expected failure: bazel $*"
  fi
}

has() {
  grep -F -- "$1" <<<"$output" >/dev/null || fail "missing expected text: $1"
}

lacks() {
  if grep -F -- "$1" <<<"$output" >/dev/null; then
    fail "unexpected text: $1"
  fi
}

# 1. Bazel checks attribute types before it calls the initializer.
run error query //types:all
has "expected value of type 'int' for attribute 'count'"
lacks "initializer ran"

# 2. The initializer receives a select() unresolved, so a membership check
#    rejects it even though every branch is valid. The failure breaks the whole
#    package: querying the valid neighbor //select_mode:before fails too.
run error query //select_mode:before
has "mode must be 'safe' or 'fast'; got select select("

# 3. With --keep_going, query returns only the targets declared before the
#    failing call, because evaluation of the BUILD file stops there.
run error query --keep_going //select_mode:all
has "//select_mode:before"
lacks "//select_mode:after"

# 4. attr.string(values = ...) rejects a bad literal during loading, so even
#    query on a valid neighbor fails.
run error query //values_literal:good
has "invalid value in 'mode' attribute: has to be one of 'safe' or 'fast' instead of 'turbo'"

# 5. values checks every select() branch, including one the current
#    configuration would never choose.
run error query //values_select:good
has "//values_select:bad_branch: invalid value in 'mode' attribute"

echo "assert_loading_checks: all scenarios passed"
