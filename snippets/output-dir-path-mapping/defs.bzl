"""A string flag, a transition that sets it, and a copy rule that may opt into path mapping."""

BoardInfo = provider(fields = ["value"])

def _board_flag_impl(ctx):
    return BoardInfo(value = ctx.build_setting_value)

board_flag = rule(
    implementation = _board_flag_impl,
    build_setting = config.string(flag = True),
)

def _board_transition_impl(_settings, attr):
    return {"//:board": attr.board}

_board_transition = transition(
    implementation = _board_transition_impl,
    inputs = [],
    outputs = ["//:board"],
)

def _for_board_impl(ctx):
    return [DefaultInfo(files = depset(transitive = [d[DefaultInfo].files for d in ctx.attr.deps]))]

for_board = rule(
    implementation = _for_board_impl,
    doc = "Builds `deps` with //:board set to `board`.",
    attrs = {
        "board": attr.string(mandatory = True),
        "deps": attr.label_list(cfg = _board_transition),
    },
)

def _copy_impl(ctx):
    out = ctx.actions.declare_file(ctx.label.name + ".txt")
    args = ctx.actions.args()
    args.add(ctx.file.src)
    args.add(out)
    ctx.actions.run_shell(
        outputs = [out],
        inputs = [ctx.file.src],
        command = 'cp "$1" "$2"',
        arguments = [args],
        mnemonic = "MappedCopy" if ctx.attr.path_mapping else "PlainCopy",
        execution_requirements = {"supports-path-mapping": "1"} if ctx.attr.path_mapping else {},
    )
    return [DefaultInfo(files = depset([out]))]

copy = rule(
    implementation = _copy_impl,
    doc = "Copies `src`; `path_mapping = True` lets Bazel strip the configuration segment from its paths.",
    attrs = {
        "src": attr.label(allow_single_file = True, mandatory = True),
        "path_mapping": attr.bool(default = False),
    },
)
