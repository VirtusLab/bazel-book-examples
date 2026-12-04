# Setting Scope Propagation

A transition sets a board value at the top of a firmware image. Which
dependencies still see that value? This snippet answers it for each
`scope` a Starlark build setting can declare, on Bazel 9.3.3. It backs
{{4.7.4:TransitionGotchas}} and {{3.2.7:ProjectSpecifications}}.

```bash
bazel build //firmware:image
cat bazel-bin/firmware/image.report
```

```text
label                     config project select unlisted target universal unscoped
//firmware:image          target alpha   alpha  none     alpha  alpha     alpha
//firmware:app            target alpha   alpha  none     alpha  alpha     alpha
//firmware_extras:extra   target alpha   alpha  none     alpha  alpha     alpha
//libs:logging            target none    none   none     alpha  alpha     alpha
//firmware:codegen        exec   alpha   alpha  none     none   alpha     alpha
//tools:gen               exec   none    none   none     none   alpha     alpha
```

`//firmware:image` has a rule transition that sets five settings to `alpha`.
Every row is one configured target below it, and every column after `config`
is the value that target saw. `none` is each setting's default.

## The graph and the settings

| Target | Where it sits | Edge from its parent |
| --- | --- | --- |
| `//firmware:image` | In the project | The rule transition sets `alpha` |
| `//firmware:app` | In the project | Ordinary `deps` edge |
| `//firmware_extras:extra` | Outside, but its name starts with `//firmware` | Ordinary `deps` edge |
| `//libs:logging` | Outside the project | Ordinary `deps` edge |
| `//firmware:codegen` | In the project | `cfg = "exec"` (`tools`) |
| `//tools:gen` | Outside the project | `cfg = "exec"` (`tools`) |

| Column | Setting | Declaration |
| --- | --- | --- |
| `project` | `//boards:board` | `scope = "project"`. [`boards/PROJECT.scl`](boards/PROJECT.scl) lists `//boards` and `//firmware` |
| `select` | `//boards:board` | Same setting, read through `select()` over the `config_setting`s in [`boards/BUILD.bazel`](boards/BUILD.bazel) |
| `unlisted` | `//unlisted:board` | `scope = "project"`, but [`unlisted/PROJECT.scl`](unlisted/PROJECT.scl) lists only `//firmware` |
| `target` | `//boards:board_target` | `scope = "target"` |
| `universal` | `//boards:board_universal` | `scope = "universal"` |
| `unscoped` | `//boards:board_unscoped` | No `scope` argument |

The probe rule in [`defs.bzl`](defs.bzl) reads every setting through a label
attribute and `BuildSettingInfo`, the usual way a rule reads a setting.

## What the table shows

- **Project scope resets at the project boundary.** `//libs:logging` and
  `//tools:gen` are outside the listed directories, so the board falls back to
  the baseline there. `//firmware:codegen` is inside, so it keeps `alpha` even
  in an exec configuration.
- **The setting's own package must be in the project.** A rule reads a
  setting through a dependency on the setting target, and `select()` matches
  through `config_setting` targets. Those targets are checked against the
  project like any other target. `//unlisted:board` lives in a package its
  `PROJECT.scl` does not list, so every reader sees `none`, even
  `//firmware:image`, which the transition set to `alpha`.
- **Directories match as string prefixes.** `//firmware_extras:extra` keeps
  `alpha` because `//firmware` is a prefix of `//firmware_extras`. Bazel
  compares the target label's string form against each `project_directories`
  entry with a plain prefix check.
- **Target scope travels through ordinary dependencies.** `//libs:logging`
  still sees `alpha`. Only the exec configurations reset it.
- **Universal scope keeps the value everywhere**, including exec
  configurations.
- **No `scope` behaves like universal on Bazel 9.x.**

## Command-line values are the baseline

A reset restores the baseline, the value from the command line, not
necessarily the setting's default:

```bash
bazel build //firmware:image --//boards:board=beta --//boards:board_target=beta
cat bazel-bin/firmware/image.report
```

```text
label                     config project select unlisted target universal unscoped
//firmware:image          target alpha   alpha  none     alpha  alpha     alpha
//firmware:app            target alpha   alpha  none     alpha  alpha     alpha
//firmware_extras:extra   target alpha   alpha  none     alpha  alpha     alpha
//libs:logging            target beta    beta   none     alpha  alpha     alpha
//firmware:codegen        exec   alpha   alpha  none     none   alpha     alpha
//tools:gen               exec   beta    beta   none     none   alpha     alpha
```

Outside the project, the project-scoped board returns to `beta`. The
target-scoped setting resets to its default `none` in exec configurations,
not to the command-line `beta`.

## Previewing the Bazel 10 exec rule on 9.3.3

`--incompatible_exclude_starlark_flags_from_exec_config` stops settings
without a `scope` from entering exec configurations. Its default is `false`
on 9.x, and the Bazel 10 release candidates flip it to `true`:

```bash
bazel build //firmware:image --incompatible_exclude_starlark_flags_from_exec_config
```

The `unscoped` column turns to `none` in both exec rows. Every other column is
unchanged. Adding `--experimental_propagate_custom_flag=//boards:board_unscoped`
brings `alpha` back.

## Other Bazel versions

These results were checked by hand with `USE_BAZEL_VERSION`. They are not part
of the automated commands:

- **Bazel 9.1.0** resets the project-scoped board in every exec
  configuration: `//firmware:codegen` shows `none` in the `project` and
  `select` columns. Bazel 9.3.3 keeps it for in-project exec dependencies,
  and the `FunctionTransitionUtil.java` source shows the same rule from
  9.2.0 on (9.2.x was not run).
- **Bazel 10.0.0rc4** (release candidate) shows the
  `--incompatible_exclude_starlark_flags_from_exec_config` table by default.
  It also reads the default of the rule's `scope` attribute. `bazel_skylib`
  1.9.1 and later declare that default as `"target"`, so on 10.0.0rc4
  `--experimental_propagate_custom_flag=//boards:board_unscoped` no longer
  brings the value back. With `bazel_skylib` 1.9.0, whose default is
  `"universal"`, the unscoped setting keeps `alpha` in exec configurations.
  Bazel 9.x ignores the attribute default and only honors an explicit
  `scope`.

## Files

| Path | Purpose |
| --- | --- |
| `defs.bzl` | `probe` rule, `board_image` rule, and the transition that sets `alpha` |
| `boards/` | The project-scoped board, the comparison settings, and their `config_setting`s |
| `unlisted/` | The pitfall: a project-scoped setting whose package is not in its project |
| `firmware/board.bzl` | The shared `select()` behind the `select` column |
| `expected/*.report` | The reports the meta.yaml commands compare against |
| `project_proto.scl` | Project-file constructors, copied unchanged from Bazel (see the [flagsets snippet](../project-scl-flagsets/README.md)) |
