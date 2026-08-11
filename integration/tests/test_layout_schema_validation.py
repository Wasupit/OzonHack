from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path


class LayoutSchemaValidationTests(unittest.TestCase):
    def test_canonical_layout_schema_passes_executable_validation(self) -> None:
        root = Path(__file__).resolve().parents[2]
        completed = subprocess.run(
            [sys.executable, str(root / "scripts" / "validate_layout_schema.py")],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        report = json.loads(completed.stdout)
        self.assertEqual(report["status"], "passed")
        self.assertTrue(report["json_yaml_equivalent"])
        self.assertEqual(report["counts"]["gates"], 24)
        self.assertEqual(report["destination_total"], 400)


if __name__ == "__main__":
    unittest.main()
