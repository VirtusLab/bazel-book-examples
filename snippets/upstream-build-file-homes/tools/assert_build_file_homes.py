"""Show where each libusb repository gets its BUILD file and upstream version."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys


def show_repo(bazel: str, apparent_name: str) -> str:
    result = subprocess.run(
        [bazel, "mod", "show_repo", apparent_name],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        msg = f"bazel mod show_repo {apparent_name} failed"
        raise RuntimeError(msg)
    return result.stdout


def field(definition: str, name: str) -> str:
    match = re.search(rf"^\s*{name} = (.+?),?$", definition, re.MULTILINE)
    if match is None:
        msg = f"field {name!r} not found in:\n{definition}"
        raise RuntimeError(msg)
    return match.group(1)


def main() -> int:
    bazel = shutil.which("bazel") or shutil.which("bazelisk")
    if bazel is None:
        print("Neither bazel nor bazelisk was found on PATH", file=sys.stderr)
        return 1

    registry = show_repo(bazel, "@libusb")
    wrapper = show_repo(bazel, "@wrapped_libusb")

    checks = {
        "BCR module fetches libusb 1.0.30": "libusb-1.0.30.tar.bz2" in field(registry, "urls"),
        "BCR module's BUILD file is a registry overlay file": (
            "https://bcr.bazel.build/modules/libusb/1.0.30/overlay/BUILD.bazel" in field(registry, "remote_file_urls")
        ),
        "wrapper selected libusb 1.0.27 from its source_release tags": (
            "libusb-1.0.27.tar.bz2" in field(wrapper, "urls")
        ),
        "wrapper's BUILD file is a template inside rules_libusb": (
            "//:libusb.BUILD" in field(wrapper, "build_file") and "rules_libusb" in field(wrapper, "build_file")
        ),
        "the two homes are different repositories": (field(registry, "name") != field(wrapper, "name")),
    }
    for description, ok in checks.items():
        print(f"{'ok  ' if ok else 'FAIL'} {description}")
    if not all(checks.values()):
        print(registry)
        print(wrapper)
        return 1
    print(f"@libusb         -> {field(registry, 'name')}")
    print(f"@wrapped_libusb -> {field(wrapper, 'name')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
