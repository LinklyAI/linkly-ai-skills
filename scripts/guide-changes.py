#!/usr/bin/env python3
"""Compare two builds of the guide and list the sections that changed.

Usage: guide-changes.py OLD_DIR NEW_DIR

Both directories hold guide-{cli,desktop,gateway}.json built with the same
--version, so a version change alone never counts. Prints one line per changed
section and exits 1 when anything differs, 0 when the builds are identical.
"""

import json
import sys
from pathlib import Path

AUDIENCES = ("cli", "desktop", "gateway")


def load(directory: Path, audience: str) -> dict | None:
    path = directory / f"guide-{audience}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def main() -> int:
    old_dir, new_dir = Path(sys.argv[1]), Path(sys.argv[2])
    changes: dict[str, set[str]] = {}

    def note(what: str, audience: str) -> None:
        changes.setdefault(what, set()).add(audience)

    for audience in AUDIENCES:
        old, new = load(old_dir, audience), load(new_dir, audience)
        if old is None or new is None:
            note("missing file", audience)
            continue
        for key in ("overview", "toc", "strings"):
            if old.get(key) != new.get(key):
                note(key, audience)
        before = {s["id"]: s for s in old["sections"]}
        after = {s["id"]: s for s in new["sections"]}
        for sid in after.keys() - before.keys():
            note(f"added {sid}", audience)
        for sid in before.keys() - after.keys():
            note(f"removed {sid}", audience)
        for sid in before.keys() & after.keys():
            if before[sid] != after[sid]:
                note(f"changed {sid}", audience)
        if before.keys() == after.keys() and list(before) != list(after):
            note("section order", audience)

    for what in sorted(changes):
        print(f"{what} ({', '.join(a for a in AUDIENCES if a in changes[what])})")
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
