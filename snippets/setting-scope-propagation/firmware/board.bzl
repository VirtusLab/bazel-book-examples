"""select() shared by every probe: which board do //boards config_settings match?"""

BOARD_SELECT = select({
    "//boards:is_alpha": "alpha",
    "//boards:is_beta": "beta",
    "//conditions:default": "none",
})
