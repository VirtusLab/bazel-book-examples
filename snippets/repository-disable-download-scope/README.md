# What `--repository_disable_download` blocks

`--repository_disable_download` is often suggested as a quick check that a
remote cache or mirror serves every external dependency. This snippet shows
what a passing build with the flag does and does not prove.

Run it from this directory:

```bash
python3 tools/probe_disable_download.py
```

The script starts a loopback fixture server that records each request and a
minimal loopback HTTP remote cache. It runs every build in a fresh output base.
Two repository rules in [`probe_repos.bzl`](probe_repos.bzl) fetch the same file:
`@via_download` uses `ctx.download` with a checksum and declares itself
reproducible, and `@via_execute` runs `python3` through `ctx.execute` to fetch it.
The [`.bazelrc`](.bazelrc) selects a constraint-free platform so that the
`@platforms` module is not fetched and the fixture repositories are the only
repository-rule downloads.

| Step | Setup | Result |
| --- | --- | --- |
| 1 | Empty repository cache, flag set, `//:downloaded` | Fails with `download is disabled`. No fixture request, but module resolution filled the empty cache with registry files from the BCR |
| 2 | Empty repository cache, flag set, `//:executed` | Succeeds. The fixture server received the request |
| 3 | Warm repository cache, fresh output base, flag set | Succeeds without a remote cache. A clean build with a warm local cache proves nothing about a remote one |
| 4 | Empty repository cache, remote repo contents cache, flag set | `//:downloaded` succeeds from the remote cache with no fixture request. `//:executed` also succeeds, but by fetching from the network again |

Requirements: Bazelisk (the snippet pins Bazel 9.3.3; the startup option
`--experimental_remote_repo_contents_cache` did not use an HTTP cache in 9.1.0),
`python3` on `PATH`, and access to the Bazel Central Registry for module
resolution. Building `//:downloaded` or `//:executed` by hand needs
`--repo_env=PROBE_SERVER=<url>` pointing at a server that serves `payload.txt`.
