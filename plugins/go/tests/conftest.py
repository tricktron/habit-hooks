from __future__ import annotations

import sys
from pathlib import Path

SENSORS = (
    Path(__file__).resolve().parents[1] / "src" / "habit_hooks_go" / "sensors"
)

sys.path.insert(0, str(SENSORS))
