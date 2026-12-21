from __future__ import annotations

from pathlib import Path

import pytest
from eslint_project import project, sensor_findings
from node_tool_stub import install_script

ESLINT_PRINTING_ITS_MODE = """process.stdout.write(
  JSON.stringify([{ filePath: "/p/src/a.ts", messages: [{
    ruleId: "no-var",
    message: process.env.ESLINT_USE_FLAT_CONFIG || "unset",
    severity: 2,
    line: 1,
    column: 1,
  }] }]),
);
"""


def test_eslint_is_spawned_in_flat_config_mode_even_when_the_caller_opts_out(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ESLINT_USE_FLAT_CONFIG", "false")
    demo = project(tmp_path, link_node_modules=False)
    install_script(demo, "eslint", ESLINT_PRINTING_ITS_MODE)

    findings = sensor_findings(demo)

    assert findings[0]["issues"][0]["details"]["message"] == "true"
