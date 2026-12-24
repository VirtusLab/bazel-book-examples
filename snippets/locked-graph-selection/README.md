# Locked graph → configured payloads

A deliberately fake, local locked graph for `4.10.8:PackageManagerIntegration`.
`teaching-palette@1`, `teaching-palette@2`, and `teaching-blue-addon@1` are
**teaching identities, not fictional third-party releases**. The tiny text files
are the package artifacts. Red/blue are abstract target compatibility classes,
not claims about real operating-system or wheel compatibility.

## Run

On Linux with Bazelisk and Python 3:

```sh
python3 check.py
```

`.bazelversion` pins Bazel **9.0.0**. No language rules, compilers, registry, or
package index are needed. Normal Bazel installation/built-in module setup may
still require a first-time download. The only build action uses `/bin/cat` on
the local Linux execution machine. This is a local teaching fixture, **not a
hermetic toolchain or an RBE compatibility claim**.

To explore the public consumer surface directly:

```sh
bazel build //:selected --platforms=//:red_target
bazel build //:selected --platforms=//:blue_target
bazel cquery 'deps(//:selected)' --platforms=//:blue_target
bazel aquery 'mnemonic("LockedBundle", //:selected)' --platforms=//:blue_target
# Intentionally fails during Analysis (exit 1):
bazel build //:selected --platforms=//:unsupported_target
```

The action produces `selected.txt`. `check.py` obtains its configured path with
`cquery --output=files` rather than assuming an output-directory spelling.
Captured successful and negative results are in [evidence.md](evidence.md).

## Follow the four responsibilities

1. **Resolution is already done.** `teaching.lock.json` is committed input. There
   is no solver. Its finite schema records artifact filenames, full SHA-256
   hashes, version identities, context routes, and one blue-only edge.
2. **Translation:** `importer.bzl` reads that lock and declares three spoke
   repositories and the `locked` hub. Each spoke uses `repository_ctx.download`
   with a local `file://` URL, the locked checksum, and the identity as
   `canonical_id`. The source file is explicitly watched. The returned download
   struct supplies the verified hash for `identity.json`. `graph.json` preserves
   the source lock for inspection. The implementation is deliberately fixed to
   this schema, not a reusable package-manager API.
3. **Selection during Analysis:** `@locked//:legacy` always routes to v1.
   `@locked//:current` routes to v1 on red or v2 on blue. The v2 spoke also has a
   blue-only dependency on the addon, expressed by a generated `select()`.
   Thus the blue consumer includes **both versions**, with no global winner.
   The hub has no default route: another target configuration fails explicitly.
4. **Execution:** `bundle.bzl` registers an ordinary `LockedBundle` action whose
   declared inputs are only the selected files. It concatenates those files.
   `.bazelrc` fixes the execution platform at `//:fixed_exec` for both target
   configurations. `aquery` assertions check the action's actual
   `executionPlatform`, not just the flag spelling.

These are design responsibilities, not four new Bazel phases. Extension/repo
setup is Loading work. The extension callback takes `module_ctx`. Both repo
callbacks take `repository_ctx`. They implicitly return `None` and declare
repositories or write repository files as effects. The bundle callback takes
`ctx`, registers an action, and returns a list containing `DefaultInfo`.
Its `ctx.files.srcs` is available because the rule declares the `srcs` label-list
attribute with files allowed.

Generated BUILD files refer to sibling repositories by extension-scoped apparent
names. Configuration labels are passed as resolved `Label` values from the
extension's repository. The test compares labels obtained from Bazel and does
not construct or parse a canonical repository-name format.

## What the check asserts

- Generated hub graph equals the committed lock, and hub labels expose both
  routes. Each distinct identity survives in its own repository.
- Source payloads and downloaded payloads hash to the locked SHA-256 values.
  Generated `identity.json` agrees with the lock and downloader result.
- Generated conditional edge text survives. Configured filegroup closures match
  the expected spoke sets. A direct v2 probe under **both** platforms proves
  the addon condition independently of the hub's artifact choice.
- Red and blue have the same execution platform but different selected output
  bytes. Blue retains v1 through `legacy` while selecting v2 and its addon
  through `current`.
- Unsupported selection exits exactly 1 and contains the intended diagnostic,
  so unrelated failures cannot satisfy the negative assertion.

This does **not** prove solver correctness, native compilation, wheel ABI
compatibility, runtime coexistence of real language packages, feature expansion,
cycle reduction, source builds, mirrors/authentication, or production packaging.
The next step for a real importer is to retain these boundary tests while adding
its actual ecosystem identity/compatibility rules, not to copy the tiny schema.

## Pinned API evidence

The fixture was executed with Bazel 9.0.0. Source references inspected at that tag:

- [StarlarkBaseExternalContext.java](https://github.com/bazelbuild/bazel/blob/9.0.0/src/main/java/com/google/devtools/build/lib/bazel/repository/starlark/StarlarkBaseExternalContext.java):
  `read`, `watch`, `download`, `sha256`, `canonical_id`, and the download result
  struct's `sha256`/`integrity` fields.
- [StarlarkActionFactory.java](https://github.com/bazelbuild/bazel/blob/9.0.0/src/main/java/com/google/devtools/build/lib/analysis/starlark/StarlarkActionFactory.java):
  `run_shell` with declared inputs, outputs, arguments, and mnemonic.

## Dedicated repository validation

From the outer repository root, with its Python validation dependencies available:

```sh
PYTHONPATH=tools/validate python3 tools/validate/examples/validate_examples.py knowledge/examples --example snippets/locked-graph-selection
python3 tools/validate/examples/gen_example_workspace_manifest.py --check
```

This host lacked PyYAML, so validation used an isolated cached dependency with
the repository's `pyyaml==6.0.3` pin instead of installing into the system Python:

```sh
PYTHONPATH=tools/validate uv run --no-project --with pyyaml==6.0.3 python3 tools/validate/examples/validate_examples.py knowledge/examples --example snippets/locked-graph-selection
```
