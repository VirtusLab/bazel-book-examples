"""Repository rules that fetch the same file in two different ways."""

# sha256 of fixture/payload.txt. A checksum lets Bazel serve the download from
# the repository cache and marks the repository as reproducible.
_PAYLOAD_SHA256 = "89fb8d6199b5738de016630f963af3a2a264419a2265201a4834dd398381c635"

def _server(rctx):
    server = rctx.getenv("PROBE_SERVER")
    if not server:
        fail("Run tools/probe_disable_download.py, which sets --repo_env=PROBE_SERVER")
    return server

def _probe_download_impl(rctx):
    # Bazel's downloader: subject to --repository_disable_download.
    rctx.download(
        url = _server(rctx) + "/download/payload.txt",
        output = "payload.txt",
        sha256 = _PAYLOAD_SHA256,
    )
    rctx.file("BUILD.bazel", 'exports_files(["payload.txt"])\n')
    return rctx.repo_metadata(reproducible = True)

probe_download = repository_rule(implementation = _probe_download_impl)

def _probe_execute_impl(rctx):
    # An arbitrary program run by the repository rule: not covered by the flag.
    python = rctx.which("python3")
    if not python:
        fail("python3 not found on PATH")
    result = rctx.execute([
        python,
        "-c",
        "import sys, urllib.request; sys.stdout.write(urllib.request.urlopen(sys.argv[1]).read().decode())",
        _server(rctx) + "/execute/payload.txt",
    ])
    if result.return_code != 0:
        fail("fetch through ctx.execute failed: " + result.stderr)
    rctx.file("payload.txt", result.stdout)
    rctx.file("BUILD.bazel", 'exports_files(["payload.txt"])\n')

probe_execute = repository_rule(implementation = _probe_execute_impl)
