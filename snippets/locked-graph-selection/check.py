#!/usr/bin/env python3
"""Assert translation, configured edges, action placement, bytes, and failure."""

import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
BAZEL = os.environ.get("BAZEL", "bazel")


def run(*args, expect=0):
    proc = subprocess.run([BAZEL, *args], cwd=ROOT, text=True, capture_output=True)
    if proc.returncode != expect:
        raise AssertionError(f"{args}: exit {proc.returncode}\n{proc.stdout}\n{proc.stderr}")
    return proc


def label(repo):
    return run(
        "cquery", f"@{repo}//:package", "--platforms=//:blue_target",
        "--output=starlark", "--starlark:expr=str(target.label)",
    ).stdout.strip()


def repository_dir(repo):
    location = run("query", f"@{repo}//:package", "--output=location").stdout.strip()
    return Path(location.split(":", 1)[0]).parent


def main():
    version = run("version", "--gnu_format").stdout.splitlines()
    assert "bazel 9.0.0" in version, version
    graph = json.loads((ROOT / "teaching.lock.json").read_text())
    # Force all spokes, including alternatives not selected in one configuration.
    run("query", "@locked//:all + @palette_v1//:all + @palette_v2//:all + @blue_addon//:all")
    hub_location = run("query", "@locked//:graph.json", "--output=location").stdout.strip()
    hub = Path(hub_location.split(":", 1)[0]).parent
    assert json.loads((hub / "graph.json").read_text()) == graph
    hub_build = (hub / "BUILD.bazel").read_text()
    assert 'name = "legacy"' in hub_build and 'name = "current"' in hub_build
    for repo in ("palette_v1", "palette_v2"):
        assert f"@{repo}//:package" in hub_build
    for node in graph["nodes"]:
        repo = repository_dir(node["repo"])
        identity = json.loads((repo / "identity.json").read_text())
        assert identity == {"identity": node["identity"], "sha256": node["sha256"]}
        for path in (repo / "payload.txt", ROOT / "payloads" / node["file"]):
            assert hashlib.sha256(path.read_bytes()).hexdigest() == node["sha256"]
        build = (repo / "BUILD.bazel").read_text()
        for dep in node["blue_deps"]:
            assert f"@{dep}//:package" in build
            assert "select(" in build and "//:blue" in build
        if not node["blue_deps"]:
            assert "select(" not in build
        print(f"spoke: @{node['repo']}//:package identity={identity['identity']} sha256={identity['sha256']}")
    print("translation: 3 identities, hashes, hub labels and conditional edge verified")

    labels = {node["repo"]: label(node["repo"]) for node in graph["nodes"]}
    execution_root = Path(run("info", "execution_root").stdout.strip())
    expected = {
        "red": {"palette_v1"},
        "blue": {"palette_v1", "palette_v2", "blue_addon"},
    }
    for color, repos in expected.items():
        platform = f"--platforms=//:{color}_target"
        run("build", "//:selected", platform)
        selected = run(
            "cquery", 'kind("filegroup", deps(//:selected))', platform,
            "--output=starlark", "--starlark:expr=str(target.label)",
        ).stdout.splitlines()
        assert set(selected) == {labels[r] for r in repos}, selected
        # Probe v2 directly as well: otherwise the hub could hide a lost condition.
        v2_edges = run(
            "cquery", 'kind("filegroup", deps(@palette_v2//:package))', platform,
            "--output=starlark", "--starlark:expr=str(target.label)",
        ).stdout.splitlines()
        v2_repos = {"palette_v2", "blue_addon"} if color == "blue" else {"palette_v2"}
        assert set(v2_edges) == {labels[r] for r in v2_repos}, v2_edges
        # This inspects the actual action, not merely the rc's declared platform.
        actions = json.loads(run(
            "aquery", 'mnemonic("LockedBundle", //:selected)', platform,
            "--output=jsonproto",
        ).stdout)["actions"]
        assert len(actions) == 1
        assert actions[0]["executionPlatform"].endswith("//:fixed_exec"), actions
        output = run("cquery", "//:selected", platform, "--output=files").stdout.strip()
        actual = (execution_root / output).read_text().splitlines()
        wanted = sorted(
            (ROOT / "payloads" / node["file"]).read_text().strip()
            for node in graph["nodes"] if node["repo"] in repos
        )
        assert sorted(actual) == wanted, actual
        print(f"{color}: exec=//:fixed_exec spokes={','.join(sorted(repos))}")
        for line in sorted(actual):
            print(f"  {line}")
    negative = run("build", "//:selected", "--platforms=//:unsupported_target", expect=1)
    diagnostic = "teaching lock supports only red or blue target platforms"
    assert diagnostic in negative.stderr, negative.stderr
    print(f"unsupported: exit=1, {diagnostic}")
    print("PASS: locked graph translation and configured selection")


if __name__ == "__main__":
    main()
