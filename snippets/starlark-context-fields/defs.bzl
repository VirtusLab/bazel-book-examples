def _collect_impl(ctx):
    for dep in ctx.attr.srcs:
        if not dep[DefaultInfo].files:
            fail("{} provides no files".format(dep.label))
    file_list = ctx.files.srcs
    return [DefaultInfo(files = depset(file_list))]

collected_files = rule(
    implementation = _collect_impl,
    attrs = {
        "srcs": attr.label_list(allow_files = True),
    },
)
