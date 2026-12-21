"""Two rules that check `mode` at loading time in different ways."""

def _impl(ctx):
    out = ctx.actions.declare_file(ctx.label.name + ".txt")
    ctx.actions.write(out, "mode=%s count=%d\n" % (ctx.attr.mode, ctx.attr.count))
    return [DefaultInfo(files = depset([out]))]

def _checked_init(name, mode = "safe", **kwargs):
    if mode not in ["safe", "fast"]:
        fail("mode must be 'safe' or 'fast'; got %s %r" % (type(mode), mode))
    return {"mode": mode}

def _always_fails_init(name, **kwargs):
    fail("initializer ran for %s" % name)

# Validates `mode` in an initializer, as in the adincebic post.
checked_mode = rule(
    implementation = _impl,
    initializer = _checked_init,
    attrs = {
        "mode": attr.string(),
        "count": attr.int(default = 1),
    },
)

# Its initializer always fails, so an error from anywhere else proves that
# Bazel stopped before calling it.
init_probe = rule(
    implementation = _impl,
    initializer = _always_fails_init,
    attrs = {
        "mode": attr.string(),
        "count": attr.int(default = 1),
    },
)

# Validates `mode` declaratively with `values`.
valued_mode = rule(
    implementation = _impl,
    attrs = {
        "mode": attr.string(default = "safe", values = ["safe", "fast"]),
        "count": attr.int(default = 1),
    },
)
