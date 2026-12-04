"""A toolchain type with one string payload, plus a rule that reports the winner."""

def _offer_flag_impl(ctx):
    return []

# A Boolean command-line setting. Each provider module declares one named
# `offer` so a reader can withdraw that module's registrations.
offer_flag = rule(
    implementation = _offer_flag_impl,
    build_setting = config.bool(flag = True),
)

def _greeter_toolchain_impl(ctx):
    return [platform_common.ToolchainInfo(provider = ctx.attr.provider)]

greeter_toolchain = rule(
    implementation = _greeter_toolchain_impl,
    attrs = {"provider": attr.string(mandatory = True)},
)

def _show_greeter_impl(ctx):
    toolchain = ctx.toolchains["//:greeter_type"]
    out = ctx.actions.declare_file(ctx.label.name + ".txt")
    ctx.actions.write(out, "greeter toolchain from: %s\n" % toolchain.provider)
    return [DefaultInfo(files = depset([out]))]

show_greeter = rule(
    implementation = _show_greeter_impl,
    toolchains = ["//:greeter_type"],
)
