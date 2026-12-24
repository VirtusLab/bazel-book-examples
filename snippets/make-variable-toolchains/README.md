# Make-variable toolchains

`//:flash_config` is a `genrule` whose `toolchains` attribute mixes the two
kinds of entries Bazel accepts there:

- `:release_channel` is an ordinary target that returns
  `TemplateVariableInfo`. Bazel reads `$(RELEASE_CHANNEL)` from it directly.
  No toolchain resolution and no platform matching are involved.
- `//board:toolchain_type` is a `toolchain_type`. Bazel resolves it for the
  target platform and reads `$(FLASH_OFFSET)` from the selected
  implementation's `TemplateVariableInfo`.

```bash
bazel build //:flash_config --platforms=//board:devkit && cat bazel-bin/flash.cfg
# channel=stable offset=0x08000000
bazel build //:flash_config --platforms=//board:v2 && cat bazel-bin/flash.cfg
# channel=stable offset=0x08010000
bazel query --output=label_kind 'labels(toolchains, //:flash_config)'
# release_vars rule //:release_channel
# toolchain_type rule //board:toolchain_type
bazel build //:flash_config
# ERROR: ... $(FLASH_OFFSET) not defined
```

The last command fails on purpose. The host platform matches neither board
toolchain. A type listed in the `toolchains` attribute does not fail resolution
when nothing matches. It just contributes no variables, so the error appears
when `cmd` is expanded. Add
`--toolchain_resolution_debug=//board:toolchain_type` to see the rejected
candidates.
