"""Ordinary Execution: concatenate only the files selected during Analysis."""

def _bundle_impl(ctx):
    # ctx: ctx. ctx.files.srcs is list[File] from the label_list schema below.
    out = ctx.actions.declare_file(ctx.label.name + ".txt")
    ctx.actions.run_shell(
        inputs = ctx.files.srcs,
        outputs = [out],
        arguments = [out.path] + [f.path for f in ctx.files.srcs],
        command = 'out="$1"; shift; /bin/cat "$@" > "$out"',
        mnemonic = "LockedBundle",
    )
    return [DefaultInfo(files = depset([out]))]

bundle = rule(
    implementation = _bundle_impl,
    attrs = {"srcs": attr.label_list(allow_files = True)},
)
