"""Parser, rule check (R1 to R17) and reader for rota files (spec/rota/SPEZIFIKATION.md)."""

import calendar
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

KEYWORDS = set("""arrangement member duty rotation duties order every starting assign to absence from cover by on
day days week weeks month months monday tuesday wednesday thursday friday saturday sunday""".split())
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
UNITS = {"day": "day", "days": "day", "week": "week", "weeks": "week", "month": "month", "months": "month"}
MAX_TURNS = 100_000


class RotaError(Exception):
    pass


@dataclass
class Tok:
    kind: str  # kw, ident, string, int, date, punct, eof
    value: str
    line: int


def tokenize(text: str) -> list[Tok]:
    toks, i, line, n = [], 0, 1, len(text)
    if text.startswith("﻿"):
        i = 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            line, i = line + 1, i + 1
        elif ch in " \t\r":
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif ch in "{};,":
            toks.append(Tok("punct", ch, line))
            i += 1
        elif ch == '"':
            j, buf = i + 1, []
            while True:
                if j >= n or text[j] in "\r\n":
                    raise RotaError(f"line {line}: string without closing quote (strings cannot span lines)")
                if text[j] == '"':
                    break
                if text[j] == "\\":
                    if j + 1 < n and text[j + 1] in '"\\':
                        buf.append(text[j + 1])
                        j += 2
                        continue
                    raise RotaError(f"line {line}: unknown escape in string; only \\\" and \\\\ are allowed")
                buf.append(text[j])
                j += 1
            if not buf:
                raise RotaError(f'line {line}: empty string ""; a string has at least one character')
            toks.append(Tok("string", "".join(buf), line))
            i = j + 1
        elif "a" <= ch <= "z":
            m = re.compile(r"[a-z][a-z0-9_]*").match(text, i)
            word = m.group()
            toks.append(Tok("kw" if word in KEYWORDS else "ident", word, line))
            i = m.end()
        elif ch.isdigit() and ch.isascii():
            m = re.compile(r"\d{4}-\d{2}-\d{2}").match(text, i)
            if m:
                toks.append(Tok("date", m.group(), line))
                i = m.end()
                continue
            m = re.compile(r"\d+").match(text, i)
            if text[m.end():m.end() + 1] == "-":
                raise RotaError(f"line {line}: malformed date; write dates as YYYY-MM-DD")
            if m.group().startswith("0"):
                raise RotaError(f"line {line}: {m.group()!r} is not a positive whole number")
            toks.append(Tok("int", m.group(), line))
            i = m.end()
        elif not ch.isascii():
            raise RotaError(f"line {line}: character {ch!r} outside a string or comment; only ASCII is allowed there")
        else:
            hint = " (identifiers are lower case)" if "A" <= ch <= "Z" else ""
            raise RotaError(f"line {line}: unexpected character {ch!r}{hint}")
    toks.append(Tok("eof", "", line))
    return toks


@dataclass
class Model:
    name: str = ""
    label: str = ""
    members: dict = field(default_factory=dict)    # name -> (label, line)
    duties: dict = field(default_factory=dict)     # name -> (label, [weekdays], line)
    rotations: dict = field(default_factory=dict)  # name -> dict
    assigns: list = field(default_factory=list)    # (duty, member, line)
    absences: list = field(default_factory=list)   # dict(member, from, to, covers=[(target, by, line)], line)
    declared: list = field(default_factory=list)   # (name, kind, line) in file order


class Parser:
    def __init__(self, toks):
        self.toks, self.i = toks, 0

    @property
    def cur(self):
        return self.toks[self.i]

    def fail(self, expected):
        t = self.cur
        got = "end of file" if t.kind == "eof" else f"{t.value!r}"
        if t.kind == "kw" and "name" in expected:
            got += " (a keyword cannot be used as a name)"
        raise RotaError(f"line {t.line}: expected {expected}, found {got}")

    def kw(self, word):
        if self.cur.kind == "kw" and self.cur.value == word:
            self.i += 1
            return
        self.fail(f"'{word}'")

    def punct(self, p):
        if self.cur.kind == "punct" and self.cur.value == p:
            self.i += 1
            return
        self.fail(f"'{p}'")

    def take(self, kind, expected):
        if self.cur.kind != kind:
            self.fail(expected)
        t = self.cur
        self.i += 1
        return t

    def ident(self):
        return self.take("ident", "a name").value

    def idents(self):
        out = [self.ident()]
        while self.cur.value == "," and self.cur.kind == "punct":
            self.i += 1
            out.append(self.ident())
        return out

    def model(self) -> Model:
        m = Model()
        self.kw("arrangement")
        line = self.cur.line
        m.name = self.ident()
        m.declared.append((m.name, "arrangement", line))
        m.label = self.take("string", "a quoted title").value
        self.punct("{")
        while not (self.cur.kind == "punct" and self.cur.value == "}"):
            if self.cur.kind != "kw" or self.cur.value not in ("member", "duty", "rotation", "assign", "absence"):
                self.fail("'member', 'duty', 'rotation', 'assign', 'absence' or '}'")
            getattr(self, self.cur.value)(m)
        self.punct("}")
        if self.cur.kind != "eof":
            raise RotaError(f"line {self.cur.line}: unexpected {self.cur.value!r} after the end of the arrangement; a file holds one arrangement")
        return m

    def member(self, m):
        line = self.cur.line
        self.kw("member")
        name = self.ident()
        label = self.take("string", "a quoted label").value
        self.punct(";")
        m.declared.append((name, "member", line))
        m.members.setdefault(name, (label, line))

    def duty(self, m):
        line = self.cur.line
        self.kw("duty")
        name = self.ident()
        label = self.take("string", "a quoted label").value
        days = []
        if self.cur.kind == "kw" and self.cur.value == "on":
            self.i += 1
            days.append(self.weekday())
            while self.cur.kind == "punct" and self.cur.value == ",":
                self.i += 1
                days.append(self.weekday())
        self.punct(";")
        m.declared.append((name, "duty", line))
        m.duties.setdefault(name, (label, days, line))

    def weekday(self):
        if self.cur.kind == "kw" and self.cur.value in WEEKDAYS:
            self.i += 1
            return self.toks[self.i - 1].value
        self.fail("a weekday (monday to sunday)")

    def rotation(self, m):
        line = self.cur.line
        self.kw("rotation")
        name = self.ident()
        label = self.take("string", "a quoted label or '{'").value if self.cur.kind == "string" else None
        self.punct("{")
        self.kw("duties")
        duties = self.idents()
        self.punct(";")
        self.kw("order")
        order_line = self.cur.line
        order = self.idents()
        self.punct(";")
        self.kw("every")
        count = int(self.take("int", "a positive whole number").value)
        if self.cur.kind == "kw" and self.cur.value in UNITS:
            unit = UNITS[self.cur.value]
            self.i += 1
        else:
            self.fail("'day', 'week' or 'month'")
        self.kw("starting")
        start = self.take("date", "a date YYYY-MM-DD")
        self.punct(";")
        self.punct("}")
        m.declared.append((name, "rotation", line))
        m.rotations.setdefault(name, dict(label=label, duties=duties, order=order, every=count, unit=unit,
                                          start=start.value, start_line=start.line, line=line, order_line=order_line))

    def assign(self, m):
        line = self.cur.line
        self.kw("assign")
        duty = self.ident()
        self.kw("to")
        member = self.ident()
        self.punct(";")
        m.assigns.append((duty, member, line))

    def absence(self, m):
        line = self.cur.line
        self.kw("absence")
        member = self.ident()
        self.kw("from")
        f = self.take("date", "a date YYYY-MM-DD").value
        self.kw("to")
        t = self.take("date", "a date YYYY-MM-DD").value
        covers = []
        if self.cur.kind == "punct" and self.cur.value == "{":
            self.i += 1
            while not (self.cur.kind == "punct" and self.cur.value == "}"):
                cline = self.cur.line
                self.kw("cover")
                target = self.ident()
                self.kw("by")
                by = self.ident()
                self.punct(";")
                covers.append((target, by, cline))
            self.i += 1
        else:
            self.punct(";")
        m.absences.append(dict(member=member, frm=f, to=t, covers=covers, line=line))


def parse(text: str) -> Model:
    return Parser(tokenize(text)).model()


def to_date(s):
    try:
        y, mo, d = map(int, s.split("-"))
        return date(y, mo, d)
    except ValueError:
        return None


def turn_start(start: date, unit: str, every: int, k: int) -> date:
    if unit == "day":
        return start + timedelta(days=k * every)
    if unit == "week":
        return start + timedelta(days=7 * k * every)
    months = start.month - 1 + k * every
    y, mo = start.year + months // 12, months % 12 + 1
    return date(y, mo, min(start.day, calendar.monthrange(y, mo)[1]))


def turns(rot, until: date):
    """(k, first day, last day) of every turn starting on or before until."""
    k = 0
    while k < MAX_TURNS:
        t0 = turn_start(rot["start_d"], rot["unit"], rot["every"], k)
        if t0 > until:
            return
        yield k, t0, turn_start(rot["start_d"], rot["unit"], rot["every"], k + 1) - timedelta(days=1)
        k += 1


def check_model(m: Model) -> list[str]:
    p = []
    seen = {}
    for name, kind, line in m.declared:
        if name in seen:
            p.append(f"line {line}: name {name!r} is already declared as {seen[name][0]} in line {seen[name][1]}; names must be unique")
        else:
            seen[name] = (kind, line)

    def ref(name, kinds, line, role):
        kind = seen.get(name, (None,))[0]
        if kind not in kinds:
            what = "is not declared" if kind is None else f"is a {kind}"
            p.append(f"line {line}: {role} {name!r} {what}; it must name a {' or '.join(kinds)}")
            return False
        return True

    for r in m.rotations.values():
        for d in r["duties"]:
            ref(d, ["duty"], r["line"], "duty in rotation")
        for mem in r["order"]:
            ref(mem, ["member"], r["order_line"], "member in order")
    for d, mem, line in m.assigns:
        ref(d, ["duty"], line, "assigned duty")
        ref(mem, ["member"], line, "assigned member")
    for a in m.absences:
        ref(a["member"], ["member"], a["line"], "absent member")
        for target, by, line in a["covers"]:
            ref(target, ["rotation", "duty"], line, "cover target")
            ref(by, ["member"], line, "cover")
    if p:
        return p

    dates_ok = True
    for r in m.rotations.values():
        r["start_d"] = to_date(r["start"])
        if r["start_d"] is None:
            dates_ok = False
            p.append(f"line {r['start_line']}: {r['start']} is not a calendar date")
    for a in m.absences:
        a["f"], a["t"] = to_date(a["frm"]), to_date(a["to"])
        for key, raw in (("f", a["frm"]), ("t", a["to"])):
            if a[key] is None:
                dates_ok = False
                p.append(f"line {a['line']}: {raw} is not a calendar date")
        if a["f"] and a["t"] and a["t"] < a["f"]:
            dates_ok = False
            p.append(f"line {a['line']}: the absence of {a['member']} ends ({a['to']}) before it starts ({a['frm']})")

    for name, r in m.rotations.items():
        n = len(r["order"])
        if not 2 <= n <= 12:
            p.append(f"line {r['order_line']}: rotation {name} has {n} member(s) in its order; it needs 2 to 12")
        dup = sorted({x for x in r["order"] if r["order"].count(x) > 1})
        if dup:
            p.append(f"line {r['order_line']}: rotation {name} lists {', '.join(dup)} more than once; members in an order are distinct")
    for name, (_, days, line) in m.duties.items():
        dup = sorted({d for d in days if days.count(d) > 1})
        if dup:
            p.append(f"line {line}: duty {name} names {', '.join(dup)} more than once")

    count = {d: 0 for d in m.duties}
    for r in m.rotations.values():
        for d in r["duties"]:
            count[d] += 1
    for d, _, _ in m.assigns:
        count[d] += 1
    for d, c in count.items():
        line = m.duties[d][2]
        if c == 0:
            p.append(f"line {line}: duty {d} has nobody responsible; put it into one rotation or assign it to one member")
        elif c > 1:
            p.append(f"line {line}: duty {d} has {c} responsibilities; a duty is in exactly one rotation or assigned to exactly one member")

    in_rotation = {name: set(r["order"]) for name, r in m.rotations.items()}
    fixed = {(d, mem) for d, mem, _ in m.assigns}
    for a in m.absences:
        targets = set()
        for target, by, line in a["covers"]:
            if target in m.rotations and a["member"] not in in_rotation[target]:
                p.append(f"line {line}: {a['member']} is not in rotation {target}, so nobody can cover for them there")
            if target in m.duties and (target, a["member"]) not in fixed:
                p.append(f"line {line}: duty {target} is not assigned to {a['member']}; a duty in a rotation is covered by naming the rotation")
            if by == a["member"]:
                p.append(f"line {line}: {by} cannot cover for themselves")
            if target in targets:
                p.append(f"line {line}: {target} is covered more than once in this absence")
            targets.add(target)
    if p or not dates_ok:
        return p

    absences = {}
    for a in m.absences:
        absences.setdefault(a["member"], []).append(a)

    def absent(mem, first, last):
        return any(a["f"] <= last and a["t"] >= first for a in absences.get(mem, []))

    for mem, own in absences.items():
        for i, a in enumerate(own):
            for b in own[i + 1:]:
                if a["f"] <= b["t"] and b["f"] <= a["t"]:
                    p.append(f"line {b['line']}: absences of {mem} overlap with the one in line {a['line']}; write them as one")

    for a in m.absences:
        for target, by, line in a["covers"]:
            if target in m.rotations:
                for k, first, last in turns(m.rotations[target], a["t"]):
                    if last >= a["f"] and absent(by, first, last):
                        p.append(f"line {line}: {by} covers rotation {target} but is absent in its turn {first} to {last}")
                        break
            elif any(b["f"] <= a["t"] and b["t"] >= a["f"] for b in absences.get(by, [])):
                p.append(f"line {line}: {by} covers duty {target} but is absent themselves between {a['frm']} and {a['to']}")

    for name, r in m.rotations.items():
        ends = [a["t"] for mem in r["order"] for a in absences.get(mem, [])]
        if not ends:
            continue
        for k, first, last in turns(r, max(ends)):
            if all(absent(mem, first, last) for mem in r["order"]):
                p.append(f"line {r['line']}: in rotation {name} every member is absent in the turn {first} to {last}")
                break
    return p


def check(text: str) -> list[str]:
    try:
        return check_model(parse(text))
    except RotaError as exc:
        return [str(exc)]


def read(text: str) -> dict:
    m = parse(text)
    objects, relations = [], []
    for name, (label, _) in m.members.items():
        objects.append({"id": name, "class": "Member", "attributes": {"label": label}})
    for name, (label, days, _) in m.duties.items():
        attrs = {"label": label} | ({"weekdays": ", ".join(days)} if days else {})
        objects.append({"id": name, "class": "Duty", "attributes": attrs})
    for name, r in m.rotations.items():
        attrs = {"every": r["every"], "unit": r["unit"], "starting": r["start"]} | ({"label": r["label"]} if r["label"] else {})
        objects.append({"id": name, "class": "Rotation", "attributes": attrs})
        for d in r["duties"]:
            relations.append({"id": f"resp-{d}", "type": "ResponsibleIs", "from": d, "to": name, "attributes": {}})
        for pos, mem in enumerate(r["order"], 1):
            relations.append({"id": f"turn-{name}-{pos}", "type": "Turn", "from": name, "to": mem, "attributes": {"position": pos}})
    for d, mem, _ in m.assigns:
        relations.append({"id": f"resp-{d}", "type": "ResponsibleIs", "from": d, "to": mem, "attributes": {}})
    for i, a in enumerate(m.absences, 1):
        aid = f"absence-{i}"
        objects.append({"id": aid, "class": "Absence", "attributes": {"from": a["frm"], "to": a["to"]}})
        relations.append({"id": f"{aid}-of", "type": "AbsenceOf", "from": aid, "to": a["member"], "attributes": {}})
        for j, (target, by, _) in enumerate(a["covers"], 1):
            cid = f"cover-{i}-{j}"
            objects.append({"id": cid, "class": "Cover", "attributes": {}})
            relations += [
                {"id": f"{cid}-during", "type": "During", "from": cid, "to": aid, "attributes": {}},
                {"id": f"{cid}-for", "type": "CoverFor", "from": cid, "to": target, "attributes": {}},
                {"id": f"{cid}-by", "type": "CoveredBy", "from": cid, "to": by, "attributes": {}},
            ]
    return {"models": [{"id": m.name, "type": "Arrangement", "name": m.label, "objects": objects, "relations": relations}]}


if __name__ == "__main__":
    cmd, src = sys.argv[1], Path(sys.argv[2]).read_bytes()
    try:
        text = src.decode("utf-8")
    except UnicodeDecodeError as exc:
        print(f"not valid UTF-8 at byte {exc.start}")
        sys.exit(1)
    problems = check(text)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    if cmd == "read":
        print(json.dumps(read(text), ensure_ascii=False))
