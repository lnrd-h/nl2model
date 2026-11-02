import re

KEYWORDS = set("""arrangement member duty rotation duties order every starting assign to absence from cover by on
day days week weeks month months monday tuesday wednesday thursday friday saturday sunday""".split())


def identifiers(ir) -> dict:
    """IR id -> rota identifier ([a-z][a-z0-9_]*, no keyword), unique across the file."""
    names, used = {}, set()
    for m in ir.get("models", []):
        for item in [m, *m.get("objects", [])]:
            base = re.sub(r"[^a-z0-9_]+", "_", str(item["id"]).lower()).strip("_") or "x"
            if not base[0].isalpha():
                base = "x_" + base
            if base in KEYWORDS:
                base += "_"
            name, n = base, 2
            while name in used:
                name, n = f"{base}_{n}", n + 1
            used.add(name)
            names[item["id"]] = name
    return names


def rota_str(value) -> str:
    text = str(value or "").replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ").strip()
    return f'"{text or "-"}"'


def weekdays(value) -> list:
    return [w for w in re.split(r"[\s,;]+", str(value or "").lower()) if w]


def unit(count, name) -> str:
    return name if int(count) == 1 else name + "s"


def lookup(key, mapping):
    return mapping[key]


def register(env):
    env.filters["lookup"] = lookup
    env.globals["identifiers"] = identifiers
    env.filters["rota_str"] = rota_str
    env.filters["weekdays"] = weekdays
    env.globals["unit"] = unit
