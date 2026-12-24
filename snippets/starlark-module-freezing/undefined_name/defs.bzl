_WINDOWS_SUFFIX = ".exe"

def binary_name(name, os):
    if os == "windows":
        return name + _WINDOWS_SUFIX
    return name
