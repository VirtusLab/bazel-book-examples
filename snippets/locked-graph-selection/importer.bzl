"""A fixed local teaching lock translator, not a package-manager framework."""

def _spoke_impl(ctx):
    # ctx: repository_ctx. These attrs come from _spoke's schema.
    source = ctx.path(ctx.attr.payload)
    ctx.watch(source)
    result = ctx.download(
        url = "file://" + str(source),
        output = "payload.txt",
        sha256 = ctx.attr.sha256,
        canonical_id = ctx.attr.identity,
    )
    ctx.file("identity.json", json.encode({
        "identity": ctx.attr.identity,
        "sha256": result.sha256,
    }) + "\n")
    srcs = '["payload.txt"]'
    if ctx.attr.blue_deps:
        srcs += " + select({%r: %r, \"//conditions:default\": []})" % (
            str(ctx.attr.blue_condition),
            ["@%s//:package" % dep for dep in ctx.attr.blue_deps],
        )
    ctx.file("BUILD.bazel", """package(default_visibility = ["//visibility:public"])
exports_files(["identity.json"])
filegroup(name = "package", srcs = %s)
""" % srcs)
    # Literal return is None. Effects are downloaded bytes and repository files.

_spoke = repository_rule(
    implementation = _spoke_impl,
    attrs = {
        "payload": attr.label(mandatory = True, allow_single_file = True),
        "sha256": attr.string(mandatory = True),
        "identity": attr.string(mandatory = True),
        "blue_condition": attr.label(mandatory = True),
        "blue_deps": attr.string_list(),
    },
)

def _hub_impl(ctx):
    ctx.file("graph.json", ctx.attr.graph + "\n")
    ctx.file("BUILD.bazel", """package(default_visibility = ["//visibility:public"])
exports_files(["graph.json"])
alias(name = "legacy", actual = "@%s//:package")
alias(
    name = "current",
    actual = select(
        {%r: "@%s//:package", %r: "@%s//:package"},
        no_match_error = "teaching lock supports only red or blue target platforms",
    ),
)
""" % (
        ctx.attr.legacy,
        str(ctx.attr.red_condition), ctx.attr.red,
        str(ctx.attr.blue_condition), ctx.attr.blue,
    ))

_hub = repository_rule(
    implementation = _hub_impl,
    attrs = {
        "graph": attr.string(mandatory = True),
        "legacy": attr.string(mandatory = True),
        "red": attr.string(mandatory = True),
        "blue": attr.string(mandatory = True),
        "red_condition": attr.label(mandatory = True),
        "blue_condition": attr.label(mandatory = True),
    },
)

def _locked_impl(ctx):
    # ctx: module_ctx. Reading the lock is Translation, not version Resolution.
    graph = json.decode(ctx.read(Label("//:teaching.lock.json")))
    for node in graph["nodes"]:
        _spoke(
            name = node["repo"],
            payload = Label("//payloads:" + node["file"]),
            identity = node["identity"],
            sha256 = node["sha256"],
            blue_deps = node["blue_deps"],
            blue_condition = Label("//:blue"),
        )
    _hub(
        name = "locked",
        graph = json.encode(graph),
        legacy = graph["contexts"]["legacy"],
        red = graph["contexts"]["current"]["red"],
        blue = graph["contexts"]["current"]["blue"],
        red_condition = Label("//:red"),
        blue_condition = Label("//:blue"),
    )
    # Literal return is None. Repository declarations are effects.

locked = module_extension(implementation = _locked_impl)
