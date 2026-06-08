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


_HEADER_RE = re.compile(r"^\[(x|~)?\] \(([0-9a-f]{8})\) (.+)$")
_GRAY = "\033[90m"
_PURPLE = "\033[95m"
_RESET = "\033[0m"
_STATUS_MAP = {None: "open", "~": "in-progress", "x": "completed"}
_STATUS_BADGE = {"open": "[ ]", "in-progress": "[~]", "completed": "[x]"}


def parse_todo_file(path: Path) -> list[dict]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    tasks = []
    i = 0
    while i < len(lines):
        m = _HEADER_RE.match(lines[i])
        if not m:
            i += 1
            continue
        task = {
            "status": _STATUS_MAP[m.group(1) or None],
            "hash": m.group(2),
            "name": m.group(3),
            "project": "",
            "priority": 0,
            "date_filed": "",
            "date_completed": "",
            "notes": "",
        }
        i += 1
        while i < len(lines) and lines[i].strip():
            key, _, val = lines[i].partition(": ")
            val = val.strip()
            if key == "Project":
                task["project"] = val
            elif key == "Priority":
                try:
                    task["priority"] = int(val)
                except ValueError:
                    pass
            elif key == "Date Filed":
                task["date_filed"] = val
            elif key == "Date Completed":
                task["date_completed"] = val
            i += 1
        if i < len(lines) and not lines[i].strip():
            i += 1
        notes_lines = []
        while i < len(lines) and not _HEADER_RE.match(lines[i]):
            notes_lines.append(lines[i])
            i += 1
        task["notes"] = "\n".join(notes_lines).strip()
        tasks.append(task)
    return tasks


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


def cmd_log(args: argparse.Namespace) -> None:
    tasks = parse_todo_file(get_todo_path())
    if not tasks:
        print("No tasks found.")
        return

    for f in args.filter or []:
        if "=" not in f:
            print(f"Error: invalid filter '{f}', expected key=value.", file=sys.stderr)
            sys.exit(1)
        key, _, value = f.partition("=")
        key, value = key.lower().strip(), value.strip()
        if key == "status":
            tasks = [t for t in tasks if t["status"] == value.lower()]
        elif key == "project":
            tasks = [t for t in tasks if value.lower() in t["project"].lower()]
        elif key == "text":
            tasks = [t for t in tasks if value.lower() in t["name"].lower()]
        else:
            print(f"Error: unknown filter key '{key}'. Use status, project, or text.", file=sys.stderr)
            sys.exit(1)

    if args.sort:
        if args.sort == "priority":
            tasks.sort(key=lambda t: t["priority"])
        elif args.sort == "project":
            tasks.sort(key=lambda t: t["project"].lower())
        elif args.sort == "date":
            def _parse_date(t: dict) -> datetime:
                try:
                    return datetime.strptime(t["date_filed"], "%d %B %Y")
                except ValueError:
                    return datetime.min
            tasks.sort(key=_parse_date)

    if args.reverse_sort:
        tasks.reverse()

    if args.n is not None:
        tasks = tasks[: args.n]

    if not tasks and args.n is None:
        print("No tasks found.")
        return

    for task in tasks:
        badge = _STATUS_BADGE[task["status"]]
        hash_str = f"{_GRAY}({task['hash']}){_RESET}"
        name_str = f"{_PURPLE}{task['name']}{_RESET}"
        if args.simple:
            print(f"{badge} {hash_str} {name_str}")
        else:
            print(f"{badge} {hash_str} {name_str}")
            print(f"  Project:   {task['project']}")
            print(f"  Priority:  {task['priority']}")
            print(f"  Filed:     {task['date_filed']}")
            print(f"  Completed: {task['date_completed']}")
            if task["notes"]:
                print(f"  Notes:     {task['notes'].splitlines()[0]}")
            print()


def cmd_sort(args: argparse.Namespace) -> None:
    path = Path(args.file) if args.file else get_todo_path()
    if not path.exists():
        print(f"{path.name} not found.", file=sys.stderr)
        sys.exit(1)

    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    starts = [i for i, ln in enumerate(lines) if _HEADER_RE.match(ln.rstrip("\n"))]
    if not starts:
        print("No tasks found.")
        return

    tasks = parse_todo_file(path)
    blocks: list[tuple[dict, str]] = []
    for j, start in enumerate(starts):
        end = starts[j + 1] if j + 1 < len(starts) else len(lines)
        blocks.append((tasks[j], "".join(lines[start:end])))

    key = args.key
    if key == "priority":
        blocks.sort(key=lambda b: b[0]["priority"])
    elif key == "project":
        blocks.sort(key=lambda b: b[0]["project"].lower())
    elif key == "date":
        def _parse_date(b: tuple[dict, str]) -> datetime:
            try:
                return datetime.strptime(b[0]["date_filed"], "%d %B %Y")
            except ValueError:
                return datetime.min
        blocks.sort(key=_parse_date)

    path.write_text("".join(raw for _, raw in blocks), encoding="utf-8")
    print(f"Sorted {len(blocks)} task{'s' if len(blocks) != 1 else ''} by {key}.")


def cmd_clean(args: argparse.Namespace) -> None:
    in_path = Path(args.inFile) if args.inFile else get_todo_path()
    if not in_path.exists():
        print(f"{in_path.name} not found.", file=sys.stderr)
        sys.exit(1)

    lines = in_path.read_text(encoding="utf-8").splitlines(keepends=True)
    starts = [i for i, ln in enumerate(lines) if _HEADER_RE.match(ln.rstrip("\n"))]
    if not starts:
        print("No tasks found.")
        return

    tasks = parse_todo_file(in_path)
    blocks: list[tuple[dict, str]] = []
    for j, start in enumerate(starts):
        end = starts[j + 1] if j + 1 < len(starts) else len(lines)
        blocks.append((tasks[j], "".join(lines[start:end])))

    to_clean = [(t, raw) for t, raw in blocks if t["status"] == "completed"]
    to_keep = [(t, raw) for t, raw in blocks if t["status"] != "completed"]

    if not to_clean:
        print("No completed tasks to clean.")
        return

    n = len(to_clean)
    label = f"{n} task{'s' if n != 1 else ''}"

    in_path.write_text("".join(raw for _, raw in to_keep), encoding="utf-8")

    if args.delete:
        print(f"Deleted {label}.")
    else:
        out_path = Path(args.outFile) if args.outFile else in_path.parent / "todo_archive.txt"
        existing = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
        out_path.write_text(existing + "".join(raw for _, raw in to_clean), encoding="utf-8")
        print(f"Archived {label} to {out_path.name}.")


def cmd_validate(args: argparse.Namespace) -> None:
    path = get_todo_path()
    if not path.exists():
        print("todo.txt not found.", file=sys.stderr)
        sys.exit(1)

    lines = path.read_text(encoding="utf-8").splitlines()
    violations: list[str] = []
    hash_lines: dict[str, int] = {}
    in_meta = False

    for lineno, line in enumerate(lines, 1):
        if line.startswith("["):
            m = _HEADER_RE.match(line)
            if not m:
                violations.append(f"Line {lineno}: malformed header")
                in_meta = False
            else:
                h = m.group(2)
                if h in hash_lines:
                    violations.append(
                        f"Line {lineno}: duplicate hash ({h}) — also at line {hash_lines[h]}"
                    )
                else:
                    hash_lines[h] = lineno
                in_meta = True
        elif in_meta and not line.strip():
            in_meta = False
        elif in_meta and line.startswith("Priority: "):
            val = line[len("Priority: "):]
            try:
                int(val)
            except ValueError:
                violations.append(f'Line {lineno}: Priority "{val}" is not an integer')

    for task in parse_todo_file(path):
        tag = f"Task ({task['hash']})"
        if not task["date_filed"]:
            violations.append(f"{tag}: Date Filed is empty")
        for date_key, label in (("date_filed", "Date Filed"), ("date_completed", "Date Completed")):
            val = task[date_key]
            if val:
                try:
                    datetime.strptime(val, "%d %B %Y")
                except ValueError:
                    violations.append(f'{tag}: {label} "{val}" is not in format "D Month YYYY"')

    if violations:
        for v in violations:
            print(v)
        sys.exit(1)
    print("todo.txt is valid.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="todo")
    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Add a new task")
    add_p.add_argument("text", help='Task text, e.g. "Fix bug !1 @auth"')
    add_p.set_defaults(func=cmd_add)

    log_p = sub.add_parser("log", help="List tasks")
    log_p.add_argument("-n", type=int, default=None, metavar="N", help="Limit output to N tasks")
    log_p.add_argument("--sort", choices=["date", "project", "priority"], default=None)
    log_p.add_argument("--reverse_sort", action="store_true")
    log_p.add_argument("--simple", action="store_true")
    log_p.add_argument("-filter", dest="filter", action="append", metavar="key=value")
    log_p.set_defaults(func=cmd_log)

    sort_p = sub.add_parser("sort", help="Rewrite todo.txt sorted by a key")
    sort_p.add_argument("key", choices=["date", "project", "priority"])
    sort_p.add_argument("-file", dest="file", metavar="PATH", default=None, help="Override target file")
    sort_p.set_defaults(func=cmd_sort)

    clean_p = sub.add_parser("clean", help="Move completed tasks to todo_archive.txt")
    clean_p.add_argument("--delete", action="store_true", help="Discard instead of archiving")
    clean_p.add_argument("-inFile", dest="inFile", metavar="PATH", default=None)
    clean_p.add_argument("-outFile", dest="outFile", metavar="PATH", default=None)
    clean_p.set_defaults(func=cmd_clean)

    validate_p = sub.add_parser("validate", help="Check todo.txt for format violations")
    validate_p.set_defaults(func=cmd_validate)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
