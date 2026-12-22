"""An executable rule and a test rule that expand runfile paths in `env`."""

def _launch_impl(ctx):
    executable = ctx.actions.declare_file(ctx.label.name)
    ctx.actions.symlink(
        output = executable,
        target_file = ctx.file.src,
        is_executable = True,
    )

    # Bazel expands `args` itself. `env` belongs to this rule, so the rule
    # expands it. `targets` lists the labels that `env` values may name.
    env = {
        name: ctx.expand_location(value, targets = ctx.attr.data)
        for name, value in ctx.attr.env.items()
    }

    # Expansion only produces a path. The files still have to be in runfiles.
    runfiles = ctx.runfiles(files = ctx.files.data).merge_all([
        target[DefaultInfo].default_runfiles
        for target in ctx.attr.data + [ctx.attr._runfiles_library]
    ])

    return [
        DefaultInfo(executable = executable, runfiles = runfiles),
        RunEnvironmentInfo(environment = env),
    ]

_ATTRS = {
    "src": attr.label(allow_single_file = [".sh"], mandatory = True),
    "data": attr.label_list(allow_files = True),
    "env": attr.string_dict(),
    "_runfiles_library": attr.label(default = "@bazel_tools//tools/bash/runfiles"),
}

launch_binary = rule(
    implementation = _launch_impl,
    attrs = _ATTRS,
    executable = True,
)

launch_test = rule(
    implementation = _launch_impl,
    attrs = _ATTRS,
    test = True,
)
