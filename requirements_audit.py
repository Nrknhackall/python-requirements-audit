"""Classify package pins in a requirements file without installing packages."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME = re.compile(r"\A(?P<name>[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)(?:\[(?P<extras>[A-Za-z0-9_,.-]+)\])?\s*(?P<rest>.*)\Z")
SPECIFIER = re.compile(r"^(?:===|==|!=|~=|>=|<=|>|<)\s*[^,\s]+(?:\s*,\s*(?:===|==|!=|~=|>=|<=|>|<)\s*[^,\s]+)*$")
EXACT = re.compile(r"^==\s*[^,\s]+$")


def inspect(text: str) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        comment = re.search(r"\s+#", line)
        if comment:
            line = line[:comment.start()].rstrip()
        marker = None
        if ";" in line:
            line, marker = (part.strip() for part in line.split(";", 1))
        if line.startswith(("-", "--")) or " @ " in line or line.endswith("\\"):
            results.append({"line": number, "requirement": line, "name": None, "classification": "unsupported", "marker": marker, "error": "options, direct URLs, and continuations are outside this simple requirements-file audit"})
            continue
        match = NAME.fullmatch(line)
        if not match:
            results.append({"line": number, "requirement": line, "name": None, "classification": "invalid", "marker": marker, "error": "expected package name optionally followed by a version specifier"})
            continue
        extras = match.group("extras")
        if extras is not None and any(not extra for extra in extras.split(",")):
            results.append({"line": number, "requirement": line, "name": match.group("name"), "classification": "invalid", "marker": marker, "error": "extras must be non-empty names separated by commas"})
            continue
        rest = match.group("rest").strip()
        if not rest:
            classification = "unpinned"
            error = None
        elif SPECIFIER.fullmatch(rest):
            classification = "exact-pin" if EXACT.fullmatch(rest) else "version-range"
            error = None
        else:
            classification = "invalid"
            error = "invalid or unsupported version specifier"
        results.append({"line": number, "requirement": line, "name": match.group("name"), "classification": classification, "marker": marker, "error": error})
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify version pins in requirements.txt without installing dependencies.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="return failure for anything other than an exact == pin")
    args = parser.parse_args(argv)
    try:
        entries = inspect(args.file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read requirements file: {exc}", file=sys.stderr)
        return 2
    errors = [e for e in entries if e["error"]]
    unpinned = [e for e in entries if e["classification"] != "exact-pin"]
    if args.json:
        print(json.dumps({"file": str(args.file), "entries": entries, "exactPins": sum(e["classification"] == "exact-pin" for e in entries), "findings": len(errors)}, ensure_ascii=False, indent=2))
    else:
        for entry in entries:
            suffix = f" — {entry['error']}" if entry["error"] else ""
            marker = f" [marker: {entry['marker']}]" if entry["marker"] else ""
            print(f"{entry['line']}: {entry['name'] or '?'}: {entry['classification']}{marker}{suffix}")
    return 1 if errors or (args.strict and unpinned) else 0


if __name__ == "__main__":
    raise SystemExit(main())
