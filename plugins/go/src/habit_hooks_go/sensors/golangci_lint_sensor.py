from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from golangci_lint_runner import (
    config_in_force,
    golangci_lint_crashed,
    issues,
    run_golangci_lint,
)

SMELL_BY_LINTER = {
    "contextcheck": "missing-context-propagation",
    "cyclop": "high-complexity",
    "errcheck": "unchecked-error",
    "gocyclo": "high-complexity",
    "funlen": "oversized-function",
    "ineffassign": "unused-variable",
    "interfacebloat": "interface-pollution",
    "recvcheck": "mixed-receiver-types",
}

def split_argv(argv: list[str]) -> tuple[list[str], list[str]]:
    if "--" not in argv:
        return argv, []
    index = len(argv) - 1 - argv[::-1].index("--")
    return argv[:index], argv[index + 1 :]


def smell_of(linter: str, text: str) -> str | None:
    if linter in SMELL_BY_LINTER:
        return SMELL_BY_LINTER[linter]
    if linter == "unused":
        return "unused-variable" if text.startswith("var ") else linter
    if linter == "typecheck":
        return "unused-import" if "imported and not used" in text else "parse-error"
    if linter == "govet":
        if "copies lock value" in text or "passes lock by value" in text:
            return "copied-lock"
        return "govet"
    return linter


def issue(entry: dict, base: Path) -> dict:
    filename = os.path.normpath(str(base / entry["Pos"]["Filename"]))
    line, column = entry["Pos"]["Line"], entry["Pos"]["Column"]
    if entry["Pos"]["Line"] == 1 and entry["Pos"]["Column"] == 0:
        match = re.search(r"(\d+):(\d+): ", entry["Text"])
        if match:
            line, column = int(match.group(1)), int(match.group(2))
    source_lines = entry.get("SourceLines")
    source_line = source_lines[0].strip() if source_lines else ""
    content = f"{source_line}: {entry['Text']}" if source_line else entry["Text"]
    return {
        "key": filename,
        "details": {
            "file": filename,
            "line": line,
            "column": column,
            "message": entry["Text"],
            "source": "golangci-lint:" + entry["FromLinter"],
            "content": content,
        },
    }


def findings(entries: list[dict], base: Path) -> list[dict]:
    by_smell: dict[str, list[dict]] = {}
    for entry in entries:
        smell = smell_of(entry["FromLinter"], entry["Text"])
        if smell is None:
            continue
        by_smell.setdefault(smell, []).append(entry)
    return [
        {
            "smell": smell,
            "details": {},
            "issues": [issue(entry, base) for entry in by_smell[smell]],
        }
        for smell in sorted(by_smell)
    ]


def main() -> int:
    golangci_lint, argv = sys.argv[1], sys.argv[2:]
    project_args, files = split_argv(argv)
    if not files:
        print("[]")
        return 0
    config_args, base = config_in_force(project_args)
    result = run_golangci_lint(golangci_lint, files, [*project_args, *config_args])
    if golangci_lint_crashed(result):
        sys.stderr.write(result.stderr)
        return 2
    print(json.dumps(findings(issues(result), base)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
