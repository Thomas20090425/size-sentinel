import tempfile
import unittest
from pathlib import Path

from sizesentinel.core import run_check, snapshot


class CoreTests(unittest.TestCase):
    def test_snapshot_file_and_dir(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            f = tmp_path / "a.txt"
            f.write_text("hello", encoding="utf-8")
            d = tmp_path / "dir"
            d.mkdir()
            (d / "b.bin").write_bytes(b"123456")

            data = snapshot([Path("a.txt"), Path("dir")], tmp_path)
            self.assertEqual(data["a.txt"], 5)
            self.assertEqual(data["dir"], 6)

    def test_run_check_thresholds(self):
        baseline = {"x": 100, "y": 200}
        current = {"x": 160, "y": 220}
        results = run_check(
            baseline,
            current,
            default_max_growth_pct=30,
            default_max_growth_bytes=40,
            per_path_limits={"y": {"max_growth_pct": 20, "max_growth_bytes": 30}},
        )
        by = {r.path: r for r in results}
        self.assertTrue(by["x"].exceeded)  # +60 bytes > +40
        self.assertFalse(by["y"].exceeded)  # +20 within both limits


if __name__ == "__main__":
    unittest.main()
