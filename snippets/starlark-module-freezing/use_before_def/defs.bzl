# The name resolves (the def exists below), but the call runs before the def does.
DEFAULT_OS = _default_os()

def _default_os():
    return "linux"
