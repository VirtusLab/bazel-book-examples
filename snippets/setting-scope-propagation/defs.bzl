"""A board-image transition and a probe rule that reports what each target sees."""

load("@bazel_skylib//rules:common_settings.bzl", "BuildSettingInfo")

ReportInfo = provider(
    doc = "Report rows for this target and everything below it.",
    fields = ["rows"],
)

# Column name -> setting label. Each probe reads every setting through a label
# attribute, the same way a rule reads BuildSettingInfo.
SETTINGS = {
    "project": "//boards:board",
    "unlisted": "//unlisted:board",
    "target": "//boards:board_target",
    "universal": "//boards:board_universal",
    "unscoped": "//boards:board_unscoped",
}

_COLUMNS = ["label", "config", "project", "select"] + [c for c in SETTINGS if c != "project"]
_WIDTHS = [26, 7, 8, 7, 9, 7, 10, 8]

def _row(cells):
    return "".join([c + " " * (w - len(c)) for c, w in zip(cells, _WIDTHS)]).rstrip()

def _probe_impl(ctx):
    # Exec configurations put "-exec" in their output directory name.
    config = "exec" if "-exec" in ctx.bin_dir.path else "target"
    cells = ["//%s:%s" % (ctx.label.package, ctx.label.name), config]
    cells.append(getattr(ctx.attr, "_project")[BuildSettingInfo].value)
    cells.append(ctx.attr.board_select)
    cells.extend([getattr(ctx.attr, "_" + c)[BuildSettingInfo].value for c in _COLUMNS[4:]])
    rows = depset(
        [_row(cells)],
        transitive = [d[ReportInfo].rows for d in ctx.attr.deps + ctx.attr.tools],
        order = "preorder",
    )
    out = ctx.actions.declare_file(ctx.label.name + ".report")
    ctx.actions.write(out, "\n".join([_row(_COLUMNS)] + rows.to_list()) + "\n")
    return [DefaultInfo(files = depset([out])), ReportInfo(rows = rows)]

_ATTRS = {
    "deps": attr.label_list(providers = [ReportInfo]),
    "tools": attr.label_list(cfg = "exec", providers = [ReportInfo]),
    # Set with select() over //boards:is_alpha and //boards:is_beta.
    "board_select": attr.string(default = "none"),
} | {"_" + c: attr.label(default = label) for c, label in SETTINGS.items()}

probe = rule(
    implementation = _probe_impl,
    attrs = _ATTRS,
    doc = "Writes <name>.report: one row per target below it, with the setting values it saw.",
)

def _alpha_board_impl(settings, attr):
    return {label: "alpha" for label in SETTINGS.values()}

_alpha_board = transition(
    implementation = _alpha_board_impl,
    inputs = [],
    outputs = SETTINGS.values(),
)

board_image = rule(
    implementation = _probe_impl,
    attrs = _ATTRS,
    cfg = _alpha_board,
    doc = "A probe whose rule transition sets every board setting to alpha.",
)
