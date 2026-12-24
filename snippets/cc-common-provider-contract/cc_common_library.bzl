"""A minimal library rule built from cc_common operations."""

load("@rules_cc//cc:find_cc_toolchain.bzl", "find_cc_toolchain", "use_cc_toolchain")
load("@rules_cc//cc/common:cc_common.bzl", "cc_common")
load("@rules_cc//cc/common:cc_info.bzl", "CcInfo")

def _register_cc_actions(ctx, cc_toolchain, feature_configuration):
    compilation_context, compilation_outputs = cc_common.compile(
        actions = ctx.actions,
        feature_configuration = feature_configuration,
        cc_toolchain = cc_toolchain,
        srcs = [ctx.file.src],
        name = ctx.label.name,
    )
    linking_context, linking_outputs = cc_common.create_linking_context_from_compilation_outputs(
        actions = ctx.actions,
        feature_configuration = feature_configuration,
        cc_toolchain = cc_toolchain,
        compilation_outputs = compilation_outputs,
        name = ctx.label.name,
        disallow_dynamic_library = True,
    )
    return compilation_context, linking_context, linking_outputs

def _cc_common_library_impl(ctx):
    cc_toolchain = find_cc_toolchain(ctx)
    feature_configuration = cc_common.configure_features(
        ctx = ctx,
        cc_toolchain = cc_toolchain,
        requested_features = ctx.features,
        unsupported_features = ctx.disabled_features,
    )

    compilation_context, linking_context, linking_outputs = _register_cc_actions(
        ctx,
        cc_toolchain,
        feature_configuration,
    )

    static_library = linking_outputs.library_to_link.static_library
    return [
        DefaultInfo(files = depset([static_library])),
        CcInfo(
            compilation_context = compilation_context,
            linking_context = linking_context,
        ),
    ]

cc_common_library = rule(
    implementation = _cc_common_library_impl,
    attrs = {
        "src": attr.label(
            allow_single_file = [".cc"],
            mandatory = True,
        ),
    },
    fragments = ["cpp"],
    provides = [CcInfo],
    toolchains = use_cc_toolchain(),
)
