#!/usr/bin/env python3
import argparse
import os
import re
import secrets
import sys
from datetime import datetime
from pathlib import Path


def get_todo_path() -> Path:
    directory = os.environ.get("TODO_DIRECTORY")
    if directory:
        return Path(directory) / "todo.txt"
    return Path.home() / "todo.txt"


def generate_hash() -> str:
    return secrets.token_hex(4)


def parse_add_input(text: str) -> tuple[str, int, str]:
    priority = 0
    project = "None"

    priority_match = re.search(r"(?<!\S)!(\d+)(?!\S)", text)
    if priority_match:
        priority = int(priority_match.group(1))
        text = text[: priority_match.start()] + text[priority_match.end() :]

    project_match = re.search(r"(?<!\S)@(\S+)", text)
    if project_match:
        project = project_match.group(1)
        text = text[: project_match.start()] + text[project_match.end() :]

    name = " ".join(text.split())
    return name, priority, project


def format_date(dt: datetime) -> str:
    # Platform-specific format to avoid leading zero on day
    if sys.platform == "win32":
        return dt.strftime("%#d %B %Y")
    return dt.strftime("%-d %B %Y")


def format_entry(name: str, hash_id: str, priority: int, project: str) -> str:
    date_str = format_date(datetime.now())
    return (
        f"[] ({hash_id}) {name}\n"
        f"Project: {project}\n"
        f"Priority: {priority}\n"
        f"Date Filed: {date_str}\n"
        f"Date Completed:\n"
        f"\n"
    )


def cmd_add(args: argparse.Namespace) -> None:
    name, priority, project = parse_add_input(args.text)
    if not name:
        print("Error: task name cannot be empty after parsing tokens.", file=sys.stderr)
        sys.exit(1)

    hash_id = generate_hash()
    entry = format_entry(name, hash_id, priority, project)

    path = get_todo_path()
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    path.write_text(entry + existing, encoding="utf-8")
    print(f"Added: ({hash_id}) {name}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="todo")
    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Add a new task")
    add_p.add_argument("text", help='Task text, e.g. "Fix bug !1 @auth"')
    add_p.set_defaults(func=cmd_add)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
