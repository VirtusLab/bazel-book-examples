# Copyright 2026 Bazel Materials authors.

"""Show how output directory names follow configuration, and what path mapping shares.

1. Output directories: `--platforms` alone keeps the `<cpu>-<mode>` name, even
   for a platform with another CPU constraint; a Starlark transition adds an
   `-ST-<hash>` suffix per flag value; exec tools get their own `-opt-exec` tree.
2. Because `--platforms` kept the path, rebuilding `//:plain` for another
   platform executes nothing: the local action cache still matches.
3. Path mapping: `//:mapped` opts in with `supports-path-mapping`. With
   `--experimental_output_paths=strip`, its action digest is identical in both
   transitioned configurations, so the second build is a disk cache hit.
   `//:plain` (no opt-in) and the flag-off run are the controls. The upstream
   genrule is not mapped, so it executes in both configurations.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = 2  # the probe builds each action in two configurations
TRANSITIONED = re.compile(r"^bazel-out/(?P<cpu>[^/]+)-fastbuild-ST-[0-9a-f]{12}/bin/mapped\.txt$")


def bazel_executable() -> str:
    """Resolve Bazel through PATH (the validator puts an output-base wrapper first)."""
    command = shutil.which("bazel")
    if command is None:
        msg = "bazel executable not found on PATH"
        raise FileNotFoundError(msg)
    return command


def bazel(*args: str) -> str:
    completed = subprocess.run(
        [bazel_executable(), *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        msg = f"bazel {' '.join(args)} failed:\n{completed.stderr}"
        raise SystemExit(msg)
    return completed.stdout


def output_files(expression: str, *flags: str) -> list[str]:
    return bazel("cquery", "--output=files", expression, *flags).split()


def one(paths: list[str], suffix: str) -> str:
    matches = [path for path in paths if path.endswith(suffix)]
    if len(matches) != 1:
        msg = f"expected one {suffix} in {paths}"
        raise SystemExit(msg)
    return matches[0]


def spawns(log: Path) -> list[dict]:
    """Parse the JSON execution log, a stream of concatenated SpawnExec objects."""
    text, decoder, index, entries = log.read_text(encoding="utf-8"), json.JSONDecoder(), 0, []
    while True:
        while index < len(text) and text[index].isspace():
            index += 1
        if index == len(text):
            return entries
        entry, index = decoder.raw_decode(text, index)
        entries.append(entry)


def check(condition: bool, message: str) -> None:  # noqa: FBT001
    if not condition:
        msg = f"FAILED: {message}"
        raise SystemExit(msg)


def output_directories() -> None:
    print("== Output directory per configuration (cquery --output=files)")
    default = one(output_files("//:mapped"), "/mapped.txt")
    alpha = one(output_files("//:mapped", "--platforms=//:alpha_board"), "/mapped.txt")
    beta = one(output_files("//:mapped", "--platforms=//:beta_board"), "/mapped.txt")
    arm64 = one(output_files("//:mapped", "--platforms=//:arm64_linux"), "/mapped.txt")
    on_alpha = one(output_files("deps(//:on_alpha)"), "/mapped.txt")
    on_beta = one(output_files("deps(//:on_beta)"), "/mapped.txt")
    tool = one(output_files("deps(//:uses_tool)"), "/tool.sh")
    for name, path in [
        ("//:mapped", default),
        ("//:mapped --platforms=//:alpha_board", alpha),
        ("//:mapped --platforms=//:beta_board", beta),
        ("//:mapped --platforms=//:arm64_linux", arm64),
        ("//:mapped under //:on_alpha", on_alpha),
        ("//:mapped under //:on_beta", on_beta),
        ("//:tool as an exec tool", tool),
    ]:
        print(f"  {name:38} {path}")

    check(default == alpha == beta == arm64, "--platforms alone should not rename the output directory")
    cpu = default.split("/")[1].removesuffix("-fastbuild")
    for path in (on_alpha, on_beta):
        match = TRANSITIONED.match(path)
        check(match is not None and match["cpu"] == cpu, f"{path} should be {cpu}-fastbuild-ST-<hash>")
    check(on_alpha != on_beta, "each //:board value should get its own ST hash")
    check(tool == f"bazel-out/{cpu}-opt-exec/bin/tool.sh", f"{tool} should be in {cpu}-opt-exec")


def platforms_reuse_outputs() -> None:
    print("\n== Switching --platforms on the command line")
    bazel("clean")
    with tempfile.TemporaryDirectory() as tmp:
        first, second = Path(tmp, "first.json"), Path(tmp, "second.json")
        bazel("build", "//:plain", f"--execution_log_json_file={first}")
        bazel("build", "//:plain", "--platforms=//:alpha_board", f"--execution_log_json_file={second}")
        ran_first = sorted(s["mnemonic"] for s in spawns(first))
        ran_second = sorted(s["mnemonic"] for s in spawns(second))
    print(f"  bazel build //:plain                              executed {ran_first}")
    print(f"  bazel build //:plain --platforms=//:alpha_board   executed {ran_second}")
    check(ran_first == ["Genrule", "PlainCopy"], "the first build should execute both actions")
    check(ran_second == [], "same output paths: the local action cache should cover the rebuild")


def path_mapping(mode: str) -> dict[str, list[dict]]:
    """Build //:on_alpha then //:on_beta against one fresh disk cache."""
    bazel("clean")
    by_mnemonic: dict[str, list[dict]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for target in ("on_alpha", "on_beta"):
            log = Path(tmp, f"{target}.json")
            bazel(
                "build",
                f"//:{target}",
                f"--disk_cache={Path(tmp, 'disk-cache')}",
                f"--experimental_output_paths={mode}",
                f"--execution_log_json_file={log}",
            )
            for spawn in spawns(log):
                by_mnemonic.setdefault(spawn["mnemonic"], []).append(spawn)
    print(f"\n== --experimental_output_paths={mode}: //:on_alpha, then //:on_beta, one disk cache")
    for mnemonic in ("MappedCopy", "PlainCopy"):
        for target, spawn in zip(("on_alpha", "on_beta"), by_mnemonic[mnemonic], strict=True):
            digest = spawn["digest"]["hash"][:16]
            hit = "disk cache hit" if spawn.get("cacheHit") else "executed"
            paths = " ".join(spawn["commandArgs"][-2:])
            print(f"  {mnemonic:10} {target:8} digest {digest}  {hit:14}  {paths}")
    genrule = ", ".join("disk cache hit" if s.get("cacheHit") else "executed" for s in by_mnemonic["Genrule"])
    print(f"  Genrule (//:gen, not mapped) on_alpha, on_beta: {genrule}")
    return by_mnemonic


def digests(spawn_list: list[dict]) -> set[str]:
    return {spawn["digest"]["hash"] for spawn in spawn_list}


def main() -> None:
    output_directories()
    platforms_reuse_outputs()

    off = path_mapping("off")
    check(len(digests(off["MappedCopy"])) == CONFIGS, "without strip the opted-in action keys differ")
    check(not any(s.get("cacheHit") for s in off["MappedCopy"]), "without strip nothing is shared")

    strip = path_mapping("strip")
    alpha, beta = strip["MappedCopy"]
    check(alpha["digest"] == beta["digest"], "with strip the opted-in action digests match")
    check(not alpha.get("cacheHit") and beta.get("cacheHit"), "the second configuration hits the disk cache")
    check(len(digests(strip["PlainCopy"])) == CONFIGS, "an action without supports-path-mapping keeps distinct keys")
    check(not any(s.get("cacheHit") for s in strip["PlainCopy"]), "the unmapped action is not shared")
    check(
        len(strip["Genrule"]) == CONFIGS and not any(s.get("cacheHit") for s in strip["Genrule"]),
        "the upstream genrule is not mapped and executes in both configurations",
    )
    print("\nOK: output directory names and path-mapping cache reuse match the article.")


if __name__ == "__main__":
    main()
