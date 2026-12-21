"""A provider contract and a consumer that requires it on deps."""

LibraryInfo = provider(
    doc = "Compilation data needed by downstream library consumers.",
    fields = {
        "headers": "depset of header Files from this target and deps.",
        "archives": "depset of compiled archive Files for linking.",
    },
)

def _library_impl(ctx):
    archive = ctx.actions.declare_file(ctx.label.name + ".a")

    # Stand-in for the compiler action that would produce the archive.
    ctx.actions.write(output = archive, content = "")
    return [
        DefaultInfo(files = depset([archive])),
        LibraryInfo(
            headers = depset(ctx.files.hdrs),
            archives = depset([archive]),
        ),
    ]

library = rule(
    implementation = _library_impl,
    attrs = {"hdrs": attr.label_list(allow_files = [".h"])},
)

def _consumer_impl(ctx):
    archives = depset(transitive = [
        dep[LibraryInfo].archives
        for dep in ctx.attr.deps
    ])
    return [DefaultInfo(files = archives)]

consumer_rule = rule(
    implementation = _consumer_impl,
    attrs = {
        "deps": attr.label_list(
            providers = [LibraryInfo],
            doc = "Libraries that provide compilation data.",
        ),
    },
)
