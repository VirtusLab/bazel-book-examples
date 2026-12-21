def _emit_impl(ctx):
    out = ctx.actions.declare_file(ctx.label.name + ".original")
    ctx.actions.run(
        executable = ctx.executable._tool,
        inputs = [ctx.file.src],
        outputs = [out],
        arguments = ["emit", ctx.file.src.path, out.path],
        env = {"ORIGINAL_ENV": "from-original"},
        mnemonic = "ProbeEmit",
    )
    return [DefaultInfo(files = depset([out]))]

# An ordinary rule: no _skylark_testable, no ctx.created_actions().
emit_rule = rule(
    implementation = _emit_impl,
    attrs = {
        "src": attr.label(allow_single_file = True, mandatory = True),
        "_tool": attr.label(
            default = Label("//:copy_tool"),
            executable = True,
            cfg = "exec",
        ),
    },
)

def _sidecar_aspect_impl(target, ctx):
    # target.actions lists the actions the visited rule registered.
    shadowed = None
    for action in target.actions:
        if action.mnemonic == "ProbeEmit":
            shadowed = action
            break
    if shadowed == None:
        return []

    sidecar = ctx.actions.declare_file(target.label.name + ".aspect_sidecar")
    ctx.actions.run(
        executable = ctx.executable._tool,
        outputs = [sidecar],
        arguments = ["sidecar", ctx.rule.file.src.path, sidecar.path],
        env = {"SIDECAR": "from-sidecar"},
        mnemonic = "ProbeSidecar",
        shadowed_action = shadowed,
    )
    return [OutputGroupInfo(sidecar = depset([sidecar]))]

sidecar_aspect = aspect(
    implementation = _sidecar_aspect_impl,
    attrs = {
        "_tool": attr.label(
            default = Label("//:copy_tool"),
            executable = True,
            cfg = "exec",
        ),
    },
)
