# Captured execution evidence

Executed on Linux with Bazel 9.0.0 (Bazelisk v1.29.0). All commands below run
from this snippet unless an outer-repository path is shown. These are real
results, not illustrative output. Red/blue are teaching configurations.

## Positive and asserted negative checks

Command: `python3 check.py` — exit **0**.

Captured stdout, unedited:

```text
spoke: @palette_v1//:package identity=teaching-palette@1 sha256=b578ef4782b8a79a26558b2b843cd2ae08dc56c3e3158fc04037568afcff65bd
spoke: @palette_v2//:package identity=teaching-palette@2 sha256=2e254c5696becceee841973ed4e9eeb13a61192162736fe382520348bc801722
spoke: @blue_addon//:package identity=teaching-blue-addon@1 sha256=d81168028fa73f9ec4bfabeef1c348cb705a3c00a9bbc2c8d064ea67664fa40a
translation: 3 identities, hashes, hub labels and conditional edge verified
red: exec=//:fixed_exec spokes=palette_v1
  teaching-palette@1 red-compatible
blue: exec=//:fixed_exec spokes=blue_addon,palette_v1,palette_v2
  teaching-blue-addon@1 conditional-edge
  teaching-palette@1 red-compatible
  teaching-palette@2 blue-compatible
unsupported: exit=1, teaching lock supports only red or blue target platforms
PASS: locked graph translation and configured selection
```

The script checks generated `graph.json`, each `identity.json`, source and
materialized SHA-256 hashes, hub/spoke BUILD declarations, configured filegroup
closures, actual action execution platforms, and output bytes. It separately
queries v2 in red/blue to test the conditional dependency independently of hub
routing. Its unsupported build must exit 1 with the expected diagnostic.

## Direct unsupported request

Command: `bazel build //:selected --platforms=//:unsupported_target` — exit **1**.

Captured stderr excerpt below. Progress, timing, and the help URL were omitted.
The absolute cache path, generated canonical label, and configuration identifier
are retained as observed values, **not portable names for consumers to copy**.

```text
ERROR: /root/.cache/bazel/_bazel_root/d80750bbf08e950c00ef023a3be86b37/external/+locked+locked/BUILD.bazel:4:6: configurable attribute "actual" in @@+locked+locked//:current doesn't match this configuration: teaching lock supports only red or blue target platforms

This instance of @@+locked+locked//:current has configuration identifier 42137fa. To inspect its configuration, run: bazel config 42137fa.

ERROR: Analysis of target '//:selected' failed; build aborted: Analysis failed
ERROR: Build did NOT complete successfully
```

No compatible branch exists in the hub's `actual` attribute. This is an Analysis
failure, not a download or concatenation failure. Selecting `//:red_target` or
`//:blue_target` is the supported repair.

## Dedicated outer-repository validation

From the outer repository root:

```sh
PYTHONPATH=tools/validate uv run --no-project --with pyyaml==6.0.3 python3 tools/validate/examples/validate_examples.py knowledge/examples --example snippets/locked-graph-selection
```

Exit **0**, captured output:

```text
[snippets/locked-graph-selection] commands[1] running from /data/worktrees/bazel-materials/bazel-104/knowledge/examples/snippets/locked-graph-selection: python3 check.py
[snippets/locked-graph-selection] commands[1] exited 0 after 13.2s
Validation passed. Found 1 examples and ran 1 commands.
```

`python3 tools/validate/examples/gen_example_workspace_manifest.py --check` also
exited **0** with no output. The parent owns the global Bazel validation suite.

## Repairs during verification

- The initial checker compared query's apparent labels with cquery's canonical
  labels. It failed, then was corrected to compare values from the same
  `cquery --output=starlark` API without assuming canonical-name formatting.
- Direct Python validation initially lacked `yaml`. Isolated `pyyaml==6.0.3`
  (the outer repository pin) plus `PYTHONPATH=tools/validate` supplied the runner
  environment without changing system Python or repository dependencies.
- The validator adds a Bazel startup `--output_base`. `bazel --version` cannot
  follow that option, so the checker now uses `bazel version --gnu_format` and
  permits Bazelisk's separate banner line while requiring `bazel 9.0.0`.

The final script passed both directly and through the dedicated validator.
No global suite or native build was run.
