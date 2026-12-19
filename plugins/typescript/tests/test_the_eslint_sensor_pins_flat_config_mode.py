from __future__ import annotations

import json
from pathlib import Path

from eslint_project import project, sensor_run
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
) -> None:
    demo = project(tmp_path, link_node_modules=False)
    install_script(demo, "eslint", ESLINT_PRINTING_ITS_MODE)

    result = sensor_run(demo, env={"ESLINT_USE_FLAT_CONFIG": "false"})

    findings = json.loads(result.stdout)
    assert findings[0]["issues"][0]["details"]["message"] == "true"
