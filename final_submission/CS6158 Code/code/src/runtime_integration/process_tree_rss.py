#!/usr/bin/env python3
"""Print summed resident memory, in bytes, for a Linux process tree.

Java/Maven may create a child from a non-leader thread.  Reading only
``/proc/PID/task/PID/children`` therefore misses Surefire JVMs on Linux.  This
implementation builds the tree from every process's ``PPid`` field instead.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path


def process_status(pid: int) -> tuple[int, int] | None:
    """Return (parent pid, RSS bytes), or None if the process disappeared."""
    try:
        lines = Path(f"/proc/{pid}/status").read_text().splitlines()
    except (FileNotFoundError, PermissionError, ProcessLookupError):
        return None
    parent = 0
    rss = 0
    for line in lines:
        if line.startswith("PPid:"):
            parent = int(line.split()[1])
        elif line.startswith("VmRSS:"):
            rss = int(line.split()[1]) * 1024
    return parent, rss


def main() -> None:
    root = int(sys.argv[1])
    children: dict[int, list[int]] = defaultdict(list)
    resident: dict[int, int] = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        status = process_status(pid)
        if status is None:
            continue
        parent, rss = status
        children[parent].append(pid)
        resident[pid] = rss

    pending = [root]
    seen: set[int] = set()
    total = 0
    while pending:
        pid = pending.pop()
        if pid in seen:
            continue
        seen.add(pid)
        total += resident.get(pid, 0)
        pending.extend(children.get(pid, []))
    print(total)


if __name__ == "__main__":
    main()
