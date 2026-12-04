"""Sync reference rosters by stable monster ID; never change game data."""
from pathlib import Path
import argparse
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "Reference"
MASTER = REF / "MONSTAHS.txt"
ROW = re.compile(r"^(.+?) - (.+) \(([^()]*)\) - ([A-Z][A-Z0-9_]*)$")
WAVE = re.compile(r"^(.+?) - (Z[0-9]+)$")

def load_master():
    records = {}
    for number, line in enumerate(MASTER.read_text(encoding="utf-8").splitlines(), 1):
        match = ROW.fullmatch(line)
        if not match:
            if " - " in line and not line.startswith("#"):
                raise ValueError(f"Invalid master row at line {number}: {line}")
            continue
        key = match[4]
        if key in records:
            raise ValueError(f"Duplicate monster ID {key} on line {number}")
        records[key] = (line, match[1])
    if not records:
        raise ValueError("No monsters found in MONSTAHS.txt")
    return records

def sync(check=False):
    records = load_master()
    paths = sorted((REF / "islands").glob("*.txt"))
    paths += sorted(p for p in (REF / "Jehyre").rglob("*") if p.is_file())
    changes = []
    for path in paths:
        original = path.read_text(encoding="utf-8")
        output = []
        for number, line in enumerate(original.splitlines(keepends=True), 1):
            body = line.rstrip("\r\n")
            ending = line[len(body):]
            match = ROW.fullmatch(body)
            wave = WAVE.fullmatch(body) if path.name == "Waves" else None
            if match or wave:
                key = match[4] if match else wave[2]
                if key not in records:
                    raise ValueError(f"{path.relative_to(ROOT)}:{number}: unknown ID {key}")
                body = records[key][0] if match else f"{records[key][1]} - {key}"
            output.append(body + ending)
        updated = "".join(output)
        if updated != original:
            changes.append((path, updated))
    for path, updated in changes:
        print(path.relative_to(ROOT))
        if not check:
            path.write_text(updated, encoding="utf-8", newline="\n")
    print(f"{len(changes)} reference file(s) {'need synchronization' if check else 'updated'}")
    return 1 if check and changes else 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        sys.exit(sync(args.check))
    except ValueError as error:
        sys.exit(str(error))
