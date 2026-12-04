#!/usr/bin/env python3
"""Show what --repository_disable_download blocks and what it lets through.

The script starts two loopback HTTP servers: a fixture server that records
every request for payload.txt, and a minimal HTTP remote cache. Every Bazel
invocation gets a fresh output base, so no step reuses another step's fetched
repositories. The steps check four claims:

1. ctx.download is refused when no local cache holds the file, yet module
   resolution still downloads registry files.
2. A program started with ctx.execute still reaches the network.
3. A warm local repository cache satisfies the flag, so a clean build with
   the flag passes without any remote cache.
4. With empty local caches, the flag passes because the remote repo contents
   cache serves the reproducible repository, while the ctx.execute repository
   is fetched from the network again and passes too.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar

WORKSPACE = Path.cwd()
PAYLOAD = (WORKSPACE / "fixture" / "payload.txt").read_bytes()


class FixtureHandler(BaseHTTPRequestHandler):
    """Serve fixture/payload.txt under any path and record the path."""

    requests: ClassVar[list[str]] = []

    def do_GET(self) -> None:
        FixtureHandler.requests.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", str(len(PAYLOAD)))
        self.end_headers()
        self.wfile.write(PAYLOAD)

    def log_message(self, *args: object) -> None:
        pass


class CacheHandler(BaseHTTPRequestHandler):
    """A minimal Bazel HTTP remote cache: GET, HEAD, and PUT on /ac/ and /cas/."""

    protocol_version = "HTTP/1.1"  # Bazel's HTTP cache client requires it.
    blobs: ClassVar[dict[str, bytes]] = {}
    requests: ClassVar[list[str]] = []

    def _reply(self, status: int, body: bytes = b"") -> None:
        kind = self.path.strip("/").split("/")[0]
        CacheHandler.requests.append(f"{self.command} {kind} {status}")
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body)

    def do_GET(self) -> None:
        body = CacheHandler.blobs.get(self.path)
        if body is None:
            self._reply(404)
        else:
            self._reply(200, body)

    def do_HEAD(self) -> None:
        self._reply(200 if self.path in CacheHandler.blobs else 404)

    def do_PUT(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        CacheHandler.blobs[self.path] = self.rfile.read(length)
        self._reply(200)

    def log_message(self, *args: object) -> None:
        pass


def start(handler: type[BaseHTTPRequestHandler]) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def fixture_requests(prefix: str) -> int:
    return sum(1 for path in FixtureHandler.requests if path.startswith(prefix))


def remote_cache_hits() -> int:
    return CacheHandler.requests.count("GET ac 200")


def cached_file_count(repository_cache: Path) -> int:
    root = repository_cache / "content_addressable"
    return sum(1 for _ in root.rglob("file")) if root.is_dir() else 0


class Bazel:
    """Run each build in a fresh output base with explicit cache settings."""

    def __init__(self, scratch: Path, fixture_url: str, cache_url: str) -> None:
        binary = shutil.which("bazel") or shutil.which("bazelisk")
        if binary is None:
            msg = "Neither bazel nor bazelisk was found on PATH"
            raise RuntimeError(msg)
        self.binary = binary
        self.scratch = scratch
        self.fixture_url = fixture_url
        self.cache_url = cache_url
        self.counter = 0

    def fresh_dir(self, name: str) -> Path:
        self.counter += 1
        path = self.scratch / f"{self.counter:02d}-{name}"
        path.mkdir()
        return path

    def build(
        self,
        target: str,
        *,
        repository_cache: Path,
        disable_download: bool,
        remote_cache: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        output_base = self.fresh_dir("output_base")
        startup = [f"--output_base={output_base}", "--max_idle_secs=60"]
        flags = [
            f"--repository_cache={repository_cache}",
            f"--repo_env=PROBE_SERVER={self.fixture_url}",
            "--lockfile_mode=off",
            "--experimental_convenience_symlinks=ignore",
        ]
        shown = ["bazel"]
        if remote_cache:
            startup.append("--experimental_remote_repo_contents_cache")
            flags.append(f"--remote_cache={self.cache_url}")
            shown.append("--experimental_remote_repo_contents_cache")
        shown.append("build")
        if remote_cache:
            shown.append("--remote_cache=<loopback>")
        if disable_download:
            flags.append("--repository_disable_download")
            shown.append("--repository_disable_download")
        print(f"  $ {' '.join([*shown, target])}")
        try:
            return subprocess.run(
                [self.binary, *startup, "build", *flags, target],
                cwd=WORKSPACE,
                check=False,
                capture_output=True,
                text=True,
            )
        finally:
            subprocess.run(
                [self.binary, f"--output_base={output_base}", "shutdown"],
                cwd=WORKSPACE,
                check=False,
                capture_output=True,
            )


def expect(message: str, *, ok: bool, result: subprocess.CompletedProcess[str] | None = None) -> None:
    if ok:
        print(f"    ok: {message}")
        return
    if result is not None:
        sys.stderr.write(result.stderr[-4000:])
    msg = f"expectation failed: {message}"
    raise RuntimeError(msg)


def disabled_download_error(result: subprocess.CompletedProcess[str]) -> str:
    for line in result.stderr.splitlines():
        if line.startswith("ERROR: no such package") and "download is disabled" in line:
            return line
    return ""


def run_steps(bazel: Bazel) -> None:
    print("1. ctx.download with empty local caches")
    cache = bazel.fresh_dir("repository_cache")
    result = bazel.build("//:downloaded", repository_cache=cache, disable_download=True)
    expect("the build fails", ok=result.returncode != 0, result=result)
    error = disabled_download_error(result)
    expect("Bazel refused the download", ok=bool(error), result=result)
    print(f"    {error}")
    expect("the fixture server received no request", ok=fixture_requests("/download/") == 0)
    registry_files = cached_file_count(cache)
    expect(f"module resolution still downloaded {registry_files} registry files", ok=registry_files > 0)

    print("2. ctx.execute running a program that fetches over HTTP")
    result = bazel.build(
        "//:executed",
        repository_cache=bazel.fresh_dir("repository_cache"),
        disable_download=True,
    )
    expect("the build succeeds", ok=result.returncode == 0, result=result)
    expect("the fixture server received the request", ok=fixture_requests("/execute/") == 1)

    print("3. A clean build with a warm local repository cache")
    warm = bazel.fresh_dir("repository_cache")
    result = bazel.build("//:downloaded", repository_cache=warm, disable_download=False)
    expect("a normal build downloads and fills the local cache", ok=result.returncode == 0, result=result)
    downloads = fixture_requests("/download/")
    result = bazel.build("//:downloaded", repository_cache=warm, disable_download=True)
    expect("a fresh output base with the flag succeeds", ok=result.returncode == 0, result=result)
    expect("the local cache served it; no remote cache was configured", ok=fixture_requests("/download/") == downloads)

    print("4. Empty local caches with the remote repo contents cache")
    result = bazel.build(
        "//:all",
        repository_cache=bazel.fresh_dir("repository_cache"),
        disable_download=False,
        remote_cache=True,
    )
    expect("a normal build of both repositories succeeds", ok=result.returncode == 0, result=result)
    expect("the reproducible repository was uploaded", ok="PUT ac 200" in CacheHandler.requests)

    empty = bazel.fresh_dir("repository_cache")
    downloads, executes, hits = fixture_requests("/download/"), fixture_requests("/execute/"), remote_cache_hits()
    result = bazel.build("//:downloaded", repository_cache=empty, disable_download=True, remote_cache=True)
    expect("the flagged build of //:downloaded succeeds", ok=result.returncode == 0, result=result)
    expect("the fixture server received no request", ok=fixture_requests("/download/") == downloads)
    expect("the remote cache served the repository", ok=remote_cache_hits() > hits)
    result = bazel.build("//:executed", repository_cache=empty, disable_download=True, remote_cache=True)
    expect("the flagged build of //:executed also succeeds", ok=result.returncode == 0, result=result)
    expect(
        "but it fetched from the network, not from the remote cache", ok=fixture_requests("/execute/") == executes + 1
    )


def main() -> int:
    fixture_server, fixture_url = start(FixtureHandler)
    cache_server, cache_url = start(CacheHandler)
    try:
        with tempfile.TemporaryDirectory(prefix="repo-disable-download-") as scratch:
            run_steps(Bazel(Path(scratch), fixture_url, cache_url))
    finally:
        fixture_server.shutdown()
        cache_server.shutdown()
    print("\nAll four claims held.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
