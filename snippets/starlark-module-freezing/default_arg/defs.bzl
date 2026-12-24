def os_group(name, tags = []):
    tags.append("os-specific")
    native.filegroup(name = name, tags = tags)
