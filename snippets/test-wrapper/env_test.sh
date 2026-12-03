#!/usr/bin/env bash
set -euo pipefail

# Each line reports something the test wrapper set up before this script ran.
echo "cwd ends with: ${PWD#"${TEST_SRCDIR}"/}"
echo "data file: $(cat greeting.txt)"
case "$TEST_TMPDIR" in /*) echo "TEST_TMPDIR is absolute" ;; esac
[[ "$HOME" == "$TEST_TMPDIR" ]] && echo "HOME is TEST_TMPDIR"
case "$XML_OUTPUT_FILE" in /*) echo "XML_OUTPUT_FILE is absolute" ;; esac
echo "BAZEL_TEST=${BAZEL_TEST}"
