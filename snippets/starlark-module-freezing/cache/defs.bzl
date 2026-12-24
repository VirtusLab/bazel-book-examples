_ALIASES = {"darwin": "macos", "osx": "macos"}

_normalized = {}

def normalize_os(os):
    if os not in _normalized:
        _normalized[os] = _ALIASES.get(os, os)
    return _normalized[os]

# Runs while this file is still being evaluated, so the write succeeds.
DEFAULT_OS = normalize_os("linux")
