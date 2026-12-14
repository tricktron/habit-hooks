from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

PROJECT_CONFIG_NAMES = (
    ".golangci.yml",
    ".golangci.yaml",
    ".golangci.toml",
    ".golangci.json",
)

BUNDLED_CONFIG = Path(__file__).resolve().parent.parent / ".golangci.yml"

TOOL_EXIT_CODES = (0, 1)


def _cache_dir() -> str:
    digest = hashlib.sha256(str(Path.cwd().resolve()).encode()).hexdigest()[:16]
    cache = Path.home() / ".cache" / "golangci-lint" / digest
    cache.mkdir(parents=True, exist_ok=True)
    return str(cache)


def _named_config(project_args: list[str]) -> Path | None:
    for i, token in enumerate(project_args):
        if token == "--config":
            if i + 1 < len(project_args):
                return Path(project_args[i + 1])
        elif token.startswith("--config="):
            return Path(token.partition("=")[2])
    return None


def config_in_force(project_args: list[str]) -> tuple[list[str], Path]:
    named = _named_config(project_args)
    if named is not None:
        return [], named.resolve().parent
    if any((Path.cwd() / name).exists() for name in PROJECT_CONFIG_NAMES):
        return [], Path.cwd()
    return ["--config", str(BUNDLED_CONFIG)], BUNDLED_CONFIG.parent


def run_golangci_lint(
    golangci_lint: str, files: list[str], arguments: list[str]
) -> subprocess.CompletedProcess[str]:
    dirs = sorted({str(Path(f).parent) for f in files})
    command = [
        golangci_lint,
        "run",
        "--output.json.path",
        "stdout",
        "--output.text.path",
        "stderr",
        "--show-stats=false",
        *arguments,
        *dirs,
    ]
    return subprocess.run(
        command,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "GOLANGCI_LINT_CACHE": _cache_dir()},
    )


def golangci_lint_crashed(result: subprocess.CompletedProcess[str]) -> bool:
    return result.returncode not in TOOL_EXIT_CODES


def issues(result: subprocess.CompletedProcess[str]) -> list[dict]:
    text = result.stdout.strip()
    return json.loads(text).get("Issues", []) if text else []
