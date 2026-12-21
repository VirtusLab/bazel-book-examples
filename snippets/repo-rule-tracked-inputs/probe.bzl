"""A repository rule that reads host state through tracked and untracked APIs."""

def _host_probe_impl(rctx):
    markers = rctx.workspace_root.get_child("markers")
    watched_marker = markers.get_child("watched.flag")
    unwatched_marker = markers.get_child("unwatched.flag")

    # Tracked: getenv() and watch() record inputs, so changes refetch the repo.
    tracked_env = rctx.getenv("TRACKED_MODE", "unset")
    rctx.watch(watched_marker)

    # Untracked: os.environ and path.exists read the same kind of host state
    # without recording an input.
    untracked_env = rctx.os.environ.get("UNTRACKED_MODE", "unset")

    lines = [
        "tracked_env=" + tracked_env,
        "untracked_env=" + untracked_env,
        "watched_flag=" + ("present" if watched_marker.exists else "absent"),
        "unwatched_flag=" + ("present" if unwatched_marker.exists else "absent"),
    ]
    rctx.file("values.txt", "\n".join(lines) + "\n")
    rctx.file("BUILD.bazel", 'exports_files(["values.txt"])\n')

host_probe = repository_rule(implementation = _host_probe_impl)
