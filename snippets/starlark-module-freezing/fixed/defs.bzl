_ALIASES = {"darwin": "macos", "osx": "macos"}

def normalize_os(os):
    # No global cache: a dict lookup is already cheap.
    return _ALIASES.get(os, os)

def os_group(name, tags = None):
    # Build a new list in the caller's context instead of mutating a shared default.
    native.filegroup(name = name, tags = (tags or []) + ["os-specific"])

_BASE_OSES = ["linux"]

# One binding per global name: derive a new value instead of reassigning.
SUPPORTED_OSES = _BASE_OSES + ["macos"]

OsInfo = provider(fields = {"oses": "Operating systems the target supports."})

def _os_list_impl(ctx):
    return [OsInfo(oses = list(ctx.attr.oses))]

os_list = rule(
    implementation = _os_list_impl,
    attrs = {"oses": attr.string_list()},
)

def _os_bundle_impl(ctx):
    # `+` creates a new list owned by this implementation function.
    oses = ctx.attr.base[OsInfo].oses + [ctx.attr.extra_os]
    return [OsInfo(oses = oses)]

os_bundle = rule(
    implementation = _os_bundle_impl,
    attrs = {
        "base": attr.label(providers = [OsInfo]),
        "extra_os": attr.string(),
    },
)
