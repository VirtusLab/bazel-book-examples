# Upstream BUILD File Homes

libusb's own repository has no Bazel files, so its BUILD files live
elsewhere. This snippet loads the two shared homes that exist for it into one
module graph:

- `bazel_dep(name = "libusb", version = "1.0.30")` uses the Bazel Central
  Registry module. Its BUILD file is an overlay file stored in the registry
  entry `modules/libusb/1.0.30/overlay/`.
- `bazel_dep(name = "rules_libusb", ...)` plus the `libusb` module extension
  uses Pigweed's wrapper module. The extension picks a libusb release from
  `source_release` tags and applies the wrapper's `libusb.BUILD` template.

Both homes want the apparent name `@libusb`, so the wrapper's repository is
imported as `@wrapped_libusb`.

```bash
bazel mod graph --depth=1
bazel mod show_repo @libusb @wrapped_libusb
python3 tools/assert_build_file_homes.py
```

`show_repo` answers "where does this BUILD file come from?": look for
`remote_file_urls` (registry overlay files), `remote_patches` (registry
patches), or `build_file` (a label in some other repository). The commands
only resolve modules and evaluate the extension. They do not download or
compile libusb.

The two repositories hold two different libusb releases (1.0.30 and 1.0.27).
Module resolution cannot reconcile them: one is a module named `libusb`, the
other is a repository generated inside `rules_libusb`'s extension. A real
project should pick one home per library.
