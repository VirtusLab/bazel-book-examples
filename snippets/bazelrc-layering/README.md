# Bazelrc Layering

This snippet keeps rc-file precedence and named-config expansion small enough
to inspect by hand. It exists because {{3.2.1:BazelrcHierarchy}} and
{{3.6.3:CIFlags}} both quote behavior that comes out of a real `.bazelrc`
plus a real `bazel build --announce_rc` invocation; the `maintainer-workspace`
project has the same pattern in a fuller setting, but the noise of multiple
named configs and platform overlays is exactly what this snippet strips out.

## Layout

- `.bazelrc` — one `common` line, a `build:ci` / `test:ci` named config,
  and a final `try-import %workspace%/user.bazelrc`.
- `user.bazelrc.example` — what a developer can copy locally to override
  workspace defaults; `user.bazelrc` itself is git-ignored.
- `app/BUILD.bazel` — a single empty `filegroup(name = "app")` so the
  commands resolve a real label without dragging in toolchains.
- `tools/assert_announce_rc.sh` — captures `--announce_rc` output and
  asserts that the workspace `.bazelrc` path appears in it.

## Which line wins

The line for the more specific command wins. If both lines are for the same
command, the later one wins, even when the lines are in different files.

The file order is the system rc, the workspace `.bazelrc` next to the
repository root marker, the home rc, paths from the `BAZELRC` env var, and
files passed with repeated `--bazelrc=` startup flags. Explicit command-line
flags override rc lines.

Each line starts with a command such as `common`, `build`, or `test`, or with a
named config like `build:ci`. `common` applies to every command that
understands the flag, and any `build` line beats it, even one from an earlier
file. `test` inherits from `build`, and a `test` line beats a `build` line. A flag
that only `bazel test` understands belongs under `test:ci`, not `build:ci`.

The `.bazelrc` here intentionally uses both layers:

- `common --color=yes` is a global default that applies to every command
  that understands `--color`.
- `build:ci --keep_going`, `build:ci --noshow_progress`,
  `build:ci --color=no`, `build:ci --curses=no` define the CI build
  posture. None of these apply until `--config=ci` is in effect — for
  example, `bazel build --config=ci //app:app` switches `--color` from
  `yes` to `no`. The options of a named config rank like the `--config` flag
  that turns them on. Here that flag is on the command line, so they beat the
  `common` line and every other rc line.
- `test:ci --test_output=errors` is the test-only flag the CI named
  config adds.

## `try-import` and `user.bazelrc`

The last line of `.bazelrc` is:

```text
try-import %workspace%/user.bazelrc
```

`try-import` is the same as `import`, except a missing file is silently
ignored. That is exactly what makes it the right primitive for a personal
overrides file: the workspace `.bazelrc` works for a fresh checkout where
no `user.bazelrc` exists, and a developer who copies
`user.bazelrc.example` to `user.bazelrc` adds their lines without
committing the result. Imported files take effect at the import point, so a
`build` line in `user.bazelrc` overrides earlier `build` lines in the workspace
`.bazelrc`. A `common` line there does not.

## What `--announce_rc` prints

`bazel build --announce_rc --config=ci //app:app` is the diagnostic
command for "where did this flag come from?". The output has this shape:

```text
INFO: Reading rc options for 'build' from /path/to/snippet/.bazelrc:
  Inherited 'common' options: --color=yes
INFO: Found applicable config definition build:ci in file /path/to/snippet/.bazelrc: --keep_going --noshow_progress --color=no --curses=no
```

The exact wording shifts between Bazel versions, but the contract is
stable: every rc file Bazel loaded is named, and the flags each one
contributed (including those gated behind `--config=ci`) are reported.
`tools/assert_announce_rc.sh` pins this behavior by asserting that the
workspace `.bazelrc` path appears in the captured output.

## Clean-room: `--ignore_all_rc_files`

`bazel --ignore_all_rc_files build //app:app` skips every rc file: the
system rc, the workspace `.bazelrc`, the home rc, anything from
`BAZELRC`, and any `--bazelrc=` flags. Notice the position:
`--ignore_all_rc_files` is a startup option, so it sits *before* the
command, not after; placing it after the command yields
`Unrecognized option: --ignore_all_rc_files`.

Nothing from this snippet's `.bazelrc` applies under that flag, which is
why `--config=ci` cannot be used in the same invocation: the named
config is not defined when no rc file is loaded. This is the right
primitive when a CI failure looks like a defaulted-flag problem — strip
rc files, add only what the bug needs, and reintroduce layers one at a
time.

## Comparison with `projects/maintainer-workspace`

The maintainer-workspace project uses the same `try-import` pattern and a
larger named-config block (CI defaults, release knobs, platform overlays).
This snippet is deliberately smaller: one named config, one trivial
target, one assertion script, and a README focused on RC-precedence and
`--announce_rc`. Use the project example to see the pattern at workspace
scale; use this snippet to verify exactly what `--announce_rc` and
`--ignore_all_rc_files` print and skip.
