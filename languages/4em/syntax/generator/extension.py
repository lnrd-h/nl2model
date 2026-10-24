def adl_str(value) -> str:
    return '"' + str(value or "").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def instance_names(model) -> dict:
    """id -> instance name; ADOxx needs names unique within a model and without angle brackets."""
    names, used = {}, set()
    for o in model.get("objects", []):
        base = str(o.get("attributes", {}).get("name") or o["id"]).replace("<", "(").replace(">", ")").strip()
        name, n = base, 2
        while name in used:
            name, n = f"{base} ({n})", n + 1
        used.add(name)
        names[o["id"]] = name
    return names


def register(env):
    env.filters["adl_str"] = adl_str
    env.globals["instance_names"] = instance_names
