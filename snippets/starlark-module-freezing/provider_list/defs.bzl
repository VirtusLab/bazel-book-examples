OsInfo = provider(fields = {"oses": "Operating systems the target supports."})

def _os_list_impl(ctx):
    # A new list, mutable only while this implementation function runs.
    return [OsInfo(oses = list(ctx.attr.oses))]

os_list = rule(
    implementation = _os_list_impl,
    attrs = {"oses": attr.string_list()},
)

def _os_bundle_impl(ctx):
    oses = ctx.attr.base[OsInfo].oses
    oses.append(ctx.attr.extra_os)
    return [OsInfo(oses = oses)]

os_bundle = rule(
    implementation = _os_bundle_impl,
    attrs = {
        "base": attr.label(providers = [OsInfo]),
        "extra_os": attr.string(),
    },
)
