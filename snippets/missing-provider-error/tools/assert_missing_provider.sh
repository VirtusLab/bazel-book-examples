#!/usr/bin/env bash
# Builds the consumer with a valid and a file-only dependency and asserts the
# analysis error Bazel reports for the missing provider.
set -euo pipefail

cd "$(dirname "$0")/.."

output=""

fail() {
  echo "assert_missing_provider: $*" >&2
  echo "----- captured output -----" >&2
  echo "$output" >&2
  exit 1
}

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

run ok build //pkg:good_consumer

run error build //pkg:broken_consumer
has "in deps attribute of consumer_rule rule //pkg:broken_consumer: '//pkg:plain_files' does not have mandatory providers: 'LibraryInfo'"
has "Analysis of target '//pkg:broken_consumer'"

echo "assert_missing_provider: all scenarios passed"
