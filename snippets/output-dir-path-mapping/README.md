# Output directory names and path mapping

Every configured target writes under `bazel-out/<mnemonic>/`. This snippet
shows which configuration changes rename that directory and what the rename
does to action cache keys.

| Target | What it is |
| --- | --- |
| `//:mapped` | Copies a generated file. Its action sets `supports-path-mapping`. |
| `//:plain` | The same copy without the opt-in (the control). |
| `//:on_alpha`, `//:on_beta` | Build both copies through a transition that sets `//:board`. |
| `//:uses_tool` | A genrule whose `tools` attribute builds `//:tool` in the exec configuration. |
| `//:alpha_board`, `//:beta_board` | Two platforms that differ only in a custom constraint. |
| `//:arm64_linux` | A platform with an `aarch64` CPU constraint, to show that a different CPU does not rename the directory either. |

Run everything, with assertions:

```bash
python3 tools/verify_output_paths.py
```

Or look at the pieces by hand:

```bash
# Same directory with and without --platforms (Bazel 9.1.0)
bazel cquery --output=files //:mapped
bazel cquery --output=files //:mapped --platforms=//:alpha_board
bazel cquery --output=files //:mapped --platforms=//:arm64_linux

# A transition adds -ST-<hash>; an exec tool lands in <cpu>-opt-exec
bazel cquery --output=files 'deps(//:on_alpha)'
bazel cquery --output=files 'deps(//:uses_tool)'

# Path mapping: the second build gets "1 disk cache hit" (MappedCopy)
bazel build //:on_alpha --experimental_output_paths=strip --disk_cache=/tmp/odpm-cache
bazel build //:on_beta  --experimental_output_paths=strip --disk_cache=/tmp/odpm-cache

# The mapped command line, as aquery shows it
bazel aquery 'mnemonic(MappedCopy, deps(//:on_alpha))' --experimental_output_paths=strip
```

The script expects the Bazel 9.1.0 naming. With `USE_BAZEL_VERSION=10.0.0rc4`,
`--platforms=//:alpha_board` writes to `bazel-out/alpha_board-fastbuild/`
instead, so the first assertion fails by design and switching `--platforms`
reruns every action unless path mapping applies.
