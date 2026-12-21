#!/usr/bin/env python3
"""Show which host-state changes refetch a repository rule and which leave it stale."""

import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
BAZEL = os.environ.get("BAZEL", "bazel")
MARKERS = ROOT / "markers"


def bazel(*args, env):
    proc = subprocess.run(
        [BAZEL, *args], cwd=ROOT, env=env, text=True, capture_output=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"{args}: exit {proc.returncode}\n{proc.stdout}\n{proc.stderr}")
    return proc


def build(env):
    bazel("build", "//:report", env=env)
    text = (ROOT / "bazel-bin" / "report.txt").read_text()
    return dict(line.split("=", 1) for line in text.splitlines())


def step(name, env, expected):
    values = build(env)
    assert values == expected, f"{name}: {values} != {expected}"
    shown = " ".join(f"{key}={values[key]}" for key in expected)
    print(f"{name:<26} {shown}")


def main():
    shutil.rmtree(MARKERS, ignore_errors=True)
    MARKERS.mkdir()
    env = dict(os.environ, TRACKED_MODE="one", UNTRACKED_MODE="one")
    # Start from a fresh fetch that sees the initial values.
    bazel("fetch", "--force", "--repo=@probe", env=env)
    try:
        state = {
            "tracked_env": "one",
            "untracked_env": "one",
            "watched_flag": "absent",
            "unwatched_flag": "absent",
        }
        step("first fetch", env, state)

        env["UNTRACKED_MODE"] = "two"
        step("change UNTRACKED_MODE", env, state)  # stale: os.environ is untracked

        env["TRACKED_MODE"] = "two"
        state = dict(state, tracked_env="two", untracked_env="two")
        step("change TRACKED_MODE", env, state)  # refetch picks up both values

        (MARKERS / "unwatched.flag").write_text("")
        step("create unwatched.flag", env, state)  # stale: exists is not a watch

        (MARKERS / "watched.flag").write_text("")
        state = dict(state, watched_flag="present", unwatched_flag="present")
        step("create watched.flag", env, state)  # refetch sees both files
        print("PASS: only getenv() and watch() changes refetched the repository")
    finally:
        shutil.rmtree(MARKERS, ignore_errors=True)


if __name__ == "__main__":
    main()
