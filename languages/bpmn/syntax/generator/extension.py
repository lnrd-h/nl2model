import re


def ncname(value) -> str:
    """Turn an arbitrary id into a valid XML NCName, deterministically."""
    s = re.sub(r"[^A-Za-z0-9_.-]", "_", str(value))
    if not re.match(r"[A-Za-z_]", s):
        s = "_" + s
    return s


def register(env):
    env.filters["ncname"] = ncname
