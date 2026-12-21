from __future__ import annotations

import json
from pathlib import Path

import pytest
from eslint_project import UNUSED_LOCAL_LINE, project, sensor_run
from node_tool_stub import install_script

ESLINT_8 = """const path = require("node:path");
const argv = process.argv.slice(2);
const flat = process.env.ESLINT_USE_FLAT_CONFIG === "true";
const fail = (text) => {
  process.stderr.write(text);
  process.exit(2);
};
const report = (messages) => {
  const file = path.resolve(argv[argv.length - 1]);
  process.stdout.write(JSON.stringify([{ filePath: file, messages }]));
};
if (!flat && argv.includes("--no-warn-ignored")) {
  fail("Invalid option '--warn-ignored' - perhaps you meant '--ignore'?\\n");
}
if (!flat) {
  report([]);
} else if (!argv.includes("--config")) {
  fail(
    "\\nOops! Something went wrong! :(\\n\\nESLint: 8.57.0\\n\\n" +
      "Error: Could not find config file.\\n" +
      "    at locateConfigFileToUse (" + __dirname + "/flat-eslint.js:336:21)\\n",
  );
} else {
  report([{
    ruleId: "@typescript-eslint/no-unused-vars",
    message: "'unusedTax' is assigned a value but never used.",
    severity: 2,
    line: %d,
    column: 9,
  }]);
  process.exitCode = 1;
}
"""


def test_a_project_with_only_a_legacy_eslint_config_still_gets_findings_from_eslint_8(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("ESLINT_USE_FLAT_CONFIG", raising=False)
    demo = project(tmp_path, link_node_modules=False)
    (demo / ".eslintrc.js").write_text("module.exports = {};\n", encoding="utf-8")
    install_script(demo, "eslint", ESLINT_8 % UNUSED_LOCAL_LINE)

    result = sensor_run(demo)

    assert result.returncode == 0, result.stderr
    assert [finding["smell"] for finding in json.loads(result.stdout)] == [
        "unused-variable"
    ]
