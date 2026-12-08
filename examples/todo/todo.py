#!/usr/bin/env python3
"""todo — the sample project for the "two windows" template. A task list in JSON, standard library only.

  python3 todo.py add "buy bread"
  python3 todo.py list
  python3 todo.py done 1
  python3 todo.py --health        # for /deploy-check: "ok [version]"

The data — the file from the TODO_DATA variable, otherwise data/todo.json next to the script.
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def data_path():
    return os.environ.get("TODO_DATA") or os.path.join(HERE, "data", "todo.json")


def load():
    try:
        with open(data_path(), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save(items):
    path = data_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def add(text):
    items = load()
    item = {"id": max((i["id"] for i in items), default=0) + 1, "text": text, "done": False,
            "created": datetime.date.today().isoformat()}
    items.append(item)
    save(items)
    return item


def done(item_id):
    items = load()
    for i in items:
        if i["id"] == item_id:
            i["done"] = True
            save(items)
            return i
    raise KeyError(item_id)


def format_item(i):
    return f"[{'x' if i['done'] else ' '}] {i['id']}. {i['text']}"


def version():
    try:
        with open(os.path.join(HERE, "VERSION"), encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return "dev"


def main(argv=None):
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--health", action="store_true", help='health check: prints "ok [version]"')
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("list")
    a = sub.add_parser("add")
    a.add_argument("text")
    d = sub.add_parser("done")
    d.add_argument("id", type=int)
    args = p.parse_args(argv)

    if args.health:
        load()
        print(f"ok {version()}")
    elif args.cmd == "add":
        print(format_item(add(args.text)))
    elif args.cmd == "done":
        try:
            print(format_item(done(args.id)))
        except KeyError:
            print(f"no task {args.id}", file=sys.stderr)
            return 1
    elif args.cmd == "list":
        for i in load():
            print(format_item(i))
    else:
        p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
