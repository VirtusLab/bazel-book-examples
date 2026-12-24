"""Two producers of Make variables for the `toolchains` attribute."""

def _release_vars_impl(ctx):
    # A direct Make-variable target: it returns only TemplateVariableInfo.
    return [platform_common.TemplateVariableInfo({
        "RELEASE_CHANNEL": ctx.attr.channel,
    })]

release_vars = rule(
    implementation = _release_vars_impl,
    attrs = {"channel": attr.string(mandatory = True)},
)

def _board_toolchain_impl(ctx):
    # A toolchain implementation: ToolchainInfo for Starlark rules that
    # request the type, plus TemplateVariableInfo for BUILD-file strings.
    return [
        platform_common.ToolchainInfo(flash_offset = ctx.attr.flash_offset),
        platform_common.TemplateVariableInfo({
            "FLASH_OFFSET": ctx.attr.flash_offset,
        }),
    ]

board_toolchain = rule(
    implementation = _board_toolchain_impl,
    attrs = {"flash_offset": attr.string(mandatory = True)},
)
