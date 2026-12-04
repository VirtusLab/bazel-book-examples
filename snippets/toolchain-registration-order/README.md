# Toolchain and execution platform registration order

When several modules register a toolchain for the same type, which one does
Bazel pick? And which execution platform? Both answers come from two ordered
lists that Bazel assembles before resolution. This snippet makes both lists
visible with `--toolchain_resolution_debug`.

## The setup

Every module except `greet_rules` registers one `greeter` toolchain and one
`exec` platform. Neither declares constraints, so every toolchain can run on
every platform and only order decides.

```text
toolchain_registration_order (root)        //:greeter, //platforms:root_exec
├── greet_rules                            defines the toolchain type; registers nothing
├── first_direct_dep                       @first_direct_dep//:greeter, :exec
│   └── nested_dep                         @nested_dep//:greeter, :exec
└── second_direct_dep                      @second_direct_dep//:greeter, :exec
```

Each provider has an `offer` flag. Setting it to `false` withdraws that
module's toolchain (through `toolchain(target_settings = ...)`) and its
execution platform (through `platform(required_settings = ...)`), so you can
watch the next candidate take over. `//platforms:cli_first` and
`//platforms:cli_second` are registered nowhere. They exist to be passed with
`--extra_execution_platforms`.

## Run it

```sh
bazel build //:show --toolchain_resolution_debug=greeter_type
cat bazel-bin/show.txt
```

The root's toolchain and `//platforms:root_exec` win. The
`Compatible execution platform` lines list the execution platforms in the order
Bazel considers them:

```text
//platforms:root_exec
@@first_direct_dep+//:exec
@@second_direct_dep+//:exec
@@nested_dep+//:exec
@@platforms//host:host
```

That is the root first, then a breadth-first walk of the module graph, with
the host platform appended last. `nested_dep` comes after `second_direct_dep`
because it is one level deeper, even though `first_direct_dep`, which
pulls it in, comes first.

Now withdraw the root and `first_direct_dep`:

```sh
bazel build //:show --toolchain_resolution_debug=greeter_type \
  --//:offer=false --@first_direct_dep//:offer=false
```

`second_direct_dep` wins both lists. A depth-first walk would have reached
`nested_dep` first.

Command-line flags come before every module registration, but the two flags
order their entries in opposite directions:

```sh
# The last --extra_toolchains entry wins: second_direct_dep.
bazel build //:show --toolchain_resolution_debug=greeter_type \
  --extra_toolchains=@first_direct_dep//:greeter \
  --extra_toolchains=@second_direct_dep//:greeter

# The first --extra_execution_platforms entry wins: cli_second.
bazel build //:show --toolchain_resolution_debug=greeter_type \
  --extra_execution_platforms=//platforms:cli_second,//platforms:cli_first

# A repeated --extra_execution_platforms replaces the earlier one:
# cli_first is not in the list at all.
bazel build //:show --toolchain_resolution_debug=greeter_type \
  --extra_execution_platforms=//platforms:cli_first \
  --extra_execution_platforms=//platforms:cli_second
```

`expected/` holds the debug lines each command prints on Bazel 9.3.3.
`meta.yaml` filters the output with `grep 'ToolchainResolution:'` and drops
the `Rejected execution platform` lines, which Bazel can print more than once.

## Things to try

- Swap the two direct `bazel_dep` lines in `MODULE.bazel`. The order of
  `first_direct_dep` and `second_direct_dep` swaps too: siblings are visited
  in `bazel_dep` order.
- Run `bazel mod graph`. It prints children sorted by name, not in the
  breadth-first order that registration uses, so do not read priority off it.
- Run the same command twice. The second run prints no resolution lines,
  because Bazel reuses the cached analysis. Change a flag, or run
  `bazel shutdown`, to see them again.
