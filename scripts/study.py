#!/usr/bin/env python3
"""Local course ledger and offline knowledge-tree renderer (Python 3.9+, POSIX)."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from datetime import datetime
from urllib.parse import urlsplit

DEFAULT_LIBRARY = Path.home() / "Documents" / "Codex" / "Socratic Studies"
TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "tree.html"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def require(test, message):
    if not test:
        raise ValueError(message)


def string(value, label):
    require(isinstance(value, str) and value.strip(), f"Provide nonempty text for {label}.")
    return value


def slug(value, label):
    require(SLUG.fullmatch(string(value, label)), f"Use a lowercase slug for {label}.")
    return value


def fields(obj, names):
    require(isinstance(obj, dict), "Expected a JSON object.")
    for key in names.split():
        string(obj.get(key), key)


def strings(values, label, nonempty=True):
    require(isinstance(values, list) and (values or not nonempty), f"Provide a list for {label}.")
    for value in values:
        string(value, label)
    require(len(values) == len(set(values)), f"Repeated value in {label}.")


def web_link(url):
    parsed = urlsplit(string(url, "URL"))
    require(parsed.scheme in ("http", "https") and parsed.hostname, "Use a complete HTTP(S) URL.")


def validate_plan(units):
    require(isinstance(units, list) and units, "Provide at least one unit.")
    seen = set()
    for unit in units:
        fields(unit, "id title question outcome workload assignment format")
        uid = slug(unit["id"], "unit ID")
        require(uid not in seen, "Unit IDs must be unique.")
        strings(unit.get("requires"), "requires", False)
        require(set(unit["requires"]) <= seen, "List prerequisites before their dependents.")
        strings(unit.get("criteria"), "criteria")
        strings(unit.get("concepts"), "concepts")
        sources = unit.get("readings")
        require(isinstance(sources, list) and sources, "Each unit needs a reading.")
        reading_ids = set()
        for source in sources:
            fields(source, "id author title scope purpose")
            rid = slug(source["id"], "reading ID")
            require(rid not in reading_ids, "Reading IDs must be unique within a unit.")
            reading_ids.add(rid)
            if source.get("url"):
                web_link(source["url"])
        seen.add(uid)


def events_for(course, uid):
    return [e for e in course["events"] if e.get("unit") == uid]


def statuses(course):
    result = {}
    for unit in course["units"]:
        uid = unit["id"]
        state = "Available" if all(result[p] == "Completed" for p in unit["requires"]) else "Locked"
        for event in events_for(course, uid):
            if event["kind"] == "submission":
                state = "In review"
            elif event["kind"] == "review":
                state = "Completed" if event["passed"] else "Revise"
        result[uid] = state
    return result


def atomic_write(path, body):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as fh:
        temp = Path(fh.name)
        try:
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def archive_file(library, course, eid, source):
    path = Path(string(source, "file")).expanduser()
    require(path.is_absolute() and path.is_file(), "Provide the absolute path to a readable submission.")
    folder = library / "works" / course["id"] / eid
    folder.mkdir(parents=True, exist_ok=True)
    # Preserve the exact reviewed version, even if the learner edits the original.
    dest = folder / path.name
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as fh:
        temp = Path(fh.name)
    try:
        shutil.copyfile(path, temp)
        os.replace(temp, dest)
    finally:
        temp.unlink(missing_ok=True)
    return dest.relative_to(library).as_posix()


def record(course, data, library):
    fields(data, "id kind")
    eid = slug(data["id"], "event ID")
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    previous = next((e for e in course["events"] if e["id"] == eid), None)
    if previous:
        require(previous["request_hash"] == digest, "This event ID already refers to different data.")
        return
    kind = data["kind"]
    event = {"id": eid, "kind": kind, "at": datetime.now().astimezone().isoformat(timespec="seconds"),
             "request_hash": digest}
    uid = data.get("unit")
    unit = next((u for u in course["units"] if u["id"] == uid), None)
    if uid is not None:
        require(unit, "Unknown unit.")
        event["unit"] = uid
    if kind in ("reading", "submission", "review"):
        require(unit, "This event needs a unit ID.")
    if kind in ("diagnostic", "note", "checkpoint"):
        fields(data, "text")
        event["text"] = data["text"]
    elif kind == "reading":
        fields(data, "reading text")
        require(any(r["id"] == data["reading"] for r in unit["readings"]), "Unknown reading.")
        event.update(reading=data["reading"], text=data["text"])
    elif kind in ("submission", "review"):
        state = statuses(course)[uid]
        require(state not in ("Locked", "Completed"), f"This unit is {state.lower()}.")
        if kind == "submission":
            fields(data, "title")
            choices = [key for key in ("text", "file", "url") if key in data]
            require(len(choices) == 1, "Submit exactly one of text, file, or url.")
            key = choices[0]
            string(data[key], key)
            if key == "url":
                web_link(data[key])
            event["title"] = data["title"]
            event[key] = archive_file(library, course, eid, data[key]) if key == "file" else data[key]
        else:
            fields(data, "submission feedback")
            subs = [e for e in events_for(course, uid) if e["kind"] == "submission"]
            require(subs and subs[-1]["id"] == data["submission"], "Review the latest submission for this unit.")
            marks = data.get("marks")
            require(isinstance(marks, list) and len(marks) == len(unit["criteria"]),
                    "Give one mark in syllabus order for every criterion.")
            for mark in marks:
                fields(mark, "evidence")
                require(isinstance(mark.get("met"), bool), "Each mark needs a boolean met value.")
            defense = data.get("defense")
            if defense is not None:
                fields(defense, "question answer evidence")
                require(isinstance(defense.get("met"), bool), "The defense needs a boolean met value.")
            if all(m["met"] for m in marks):
                require(defense is not None, "Wait for the learner's defense before finalizing this review.")
            event.update(submission=subs[-1]["id"], marks=marks, defense=defense, feedback=data["feedback"],
                         passed=all(m["met"] for m in marks) and bool(defense and defense["met"]))
    else:
        raise ValueError(f"Unknown event kind: {kind}.")
    course["events"].append(event)


def tree_html(db, example=False):
    courses = [dict(c, states=statuses(c)) for c in db["courses"]]
    payload = json.dumps({"courses": courses, "example": example}, ensure_ascii=False)
    # An inline JSON script element must not contain a literal HTML closing tag.
    return TEMPLATE.read_text(encoding="utf-8").replace("__LIBRARY_JSON__", payload.replace("<", r"\u003c"))


def read_input(name):
    if name == "-":
        return json.load(sys.stdin)
    return json.loads(Path(name).read_text(encoding="utf-8"))


def run(args):
    root = args.library.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    ledger = root / "library.json"
    with (root / ".ledger.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        db = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else {"version": 1, "courses": []}
        require(db.get("version") == 1 and isinstance(db.get("courses"), list), "Unsupported library format.")
        by_id = {c["id"]: c for c in db["courses"]}
        course = by_id.get(getattr(args, "course", None))
        if getattr(args, "course", None):
            require(course is not None, "Unknown course. Use status to see course IDs.")
        if args.command == "status":
            if course:
                print(json.dumps(dict(course, states=statuses(course)), ensure_ascii=False, indent=2))
            else:
                print(json.dumps([{"id": c["id"], "title": c["title"], "states": statuses(c)}
                                  for c in db["courses"]], ensure_ascii=False, indent=2))
            return
        if args.command == "begin":
            data = read_input(args.input)
            fields(data, "id title goal budget")
            cid = slug(data["id"], "course ID")
            info = {k: data[k] for k in ("id", "title", "goal", "budget")}
            if cid in by_id:
                require(all(by_id[cid][k] == v for k, v in info.items()), "This course ID is already in use.")
            else:
                db["courses"].append(dict(info, units=[], events=[]))
        elif args.command == "plan":
            units = read_input(args.input)
            validate_plan(units)
            protected = {e["unit"] for e in course["events"] if "unit" in e}
            new = {u["id"]: u for u in units}
            for u in course["units"]:
                require(u["id"] not in protected or new.get(u["id"]) == u,
                        "Preserve units with recorded activity when revising the syllabus.")
            course["units"] = units
        elif args.command == "log":
            record(course, read_input(args.input), root)
        html = tree_html(db)
        if args.command != "tree":
            atomic_write(ledger, json.dumps(db, ensure_ascii=False, indent=2) + "\n")
        tree = root / "Knowledge tree.html"
        atomic_write(tree, html)
        print(tree)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=DEFAULT_LIBRARY)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status").add_argument("course", nargs="?")
    sub.add_parser("tree")
    sub.add_parser("begin").add_argument("input")
    for cmd in ("plan", "log"):
        op = sub.add_parser(cmd)
        op.add_argument("course")
        op.add_argument("input")
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Study ledger: {exc}\n")


if __name__ == "__main__":
    main()
