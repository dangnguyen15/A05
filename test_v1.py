"""
Chạy test_v1.py để kiểm thử cho solution_v1.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import solution_v1 as sol

SOLUTION = BASE / "solution_v1.py"
SAMPLE = BASE / "sample_v1.json"
KEYS = {"id", "automatic_discount", "voucher_discount", "shipping", "total"}


def order(subtotal=100_000, shipping=30_000, id_="T1", **extra):
    data = {"id": id_, "subtotal": subtotal, "shipping": shipping}
    data.update(extra)
    return data


def run_cli(args=None, stdin_text=None):
    return subprocess.run(
        [sys.executable, "-I", str(SOLUTION), *(args or [])],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class DiscountAndShippingBoundaries(unittest.TestCase):
    def test_boundaries_with_shipping_30000(self):
        cases = [
            # subtotal, disc, shipping_out, total
            (500_000, 0, 30_000, 530_000),        # không > 500000 nên không giảm
            (500_001, 40_000, 30_000, 490_001),   # 500001*8//100 = 40000
            (1_049_999, 83_999, 30_000, 996_000), # chưa đủ ngưỡng miễn ship
            (1_050_000, 84_000, 0, 966_000),      # miễn ship
            (1_125_000, 90_000, 0, 1_035_000),    # chạm trần 90000
            (1_125_001, 90_000, 0, 1_035_001),    # đã chạm trần
        ]
        for subtotal, disc, ship, total in cases:
            with self.subTest(subtotal=subtotal):
                got = sol.calculate(order(subtotal=subtotal, shipping=30_000))
                self.assertEqual(
                    got,
                    {"id": "T1", "automatic_discount": disc, "voucher_discount": 0,
                     "shipping": ship, "total": total},
                )

    def test_cap_reached_exactly_at_1125000(self):
        # 1124999 chưa chạm trần: 1124999*8//100 = 89999
        got = sol.calculate(order(subtotal=1_124_999, shipping=0))
        self.assertEqual(got["automatic_discount"], 89_999)
        self.assertEqual(got["total"], 1_035_000)

    def test_free_shipping_discount_still_applies_to_subtotal_only(self):
        got = sol.calculate(order(subtotal=1_050_000, shipping=30_000))
        self.assertEqual(got["shipping"], 0)          # shipping không bị giảm thêm
        self.assertEqual(got["automatic_discount"], 84_000)

    def test_zero_subtotal_keeps_shipping(self):
        got = sol.calculate(order(subtotal=0, shipping=30_000))
        self.assertEqual(got["automatic_discount"], 0)
        self.assertEqual(got["shipping"], 30_000)
        self.assertEqual(got["total"], 30_000)

    def test_zero_zero_total_is_zero(self):
        got = sol.calculate(order(subtotal=0, shipping=0))
        self.assertEqual(got["total"], 0)

    def test_max_values(self):
        got = sol.calculate(order(subtotal=1_000_000_000, shipping=1_000_000_000))
        self.assertEqual(got["automatic_discount"], 90_000)
        self.assertEqual(got["shipping"], 0)
        self.assertEqual(got["total"], 999_910_000)

    def test_zero_subtotal_max_shipping(self):
        got = sol.calculate(order(subtotal=0, shipping=1_000_000_000))
        self.assertEqual(got["shipping"], 1_000_000_000)
        self.assertEqual(got["total"], 1_000_000_000)

    def test_output_has_exactly_five_keys(self):
        self.assertEqual(set(sol.calculate(order())), KEYS)


class InvalidInput(unittest.TestCase):
    def assert_invalid(self, item, expected_id):
        self.assertEqual(sol.calculate(item), {"id": expected_id, "error": "INVALID_INPUT"})

    def test_bad_subtotal_values(self):
        bad = [True, False, 10.5, 10.0, "500000", None, -1, 1_000_000_001]
        for value in bad:
            with self.subTest(subtotal=value):
                self.assert_invalid(order(subtotal=value), "T1")

    def test_bad_shipping_values(self):
        bad = [True, False, 30.0, "30000", None, -5, 1_000_000_001]
        for value in bad:
            with self.subTest(shipping=value):
                self.assert_invalid(order(shipping=value), "T1")

    def test_bad_id_values(self):
        for value in ["", None, 5, ["T1"]]:
            with self.subTest(id=value):
                self.assert_invalid(order(id_=value), value)

    def test_missing_keys(self):
        self.assert_invalid({"id": "X", "shipping": 1}, "X")
        self.assert_invalid({"id": "X", "subtotal": 1}, "X")
        self.assert_invalid({"subtotal": 1, "shipping": 1}, None)

    def test_non_object_item(self):
        self.assertEqual(sol.calculate(12345), {"id": None, "error": "INVALID_INPUT"})
        self.assertEqual(sol.calculate(None), {"id": None, "error": "INVALID_INPUT"})

    def test_invalid_item_does_not_stop_batch(self):
        items = [order(id_="A"), order(id_="B", subtotal="x"), order(id_="C")]
        out = sol.process(items)
        self.assertEqual([r["id"] for r in out], ["A", "B", "C"])
        self.assertIn("error", out[1])
        self.assertNotIn("error", out[0])
        self.assertNotIn("error", out[2])

    def test_top_level_must_be_list(self):
        with self.assertRaises(ValueError):
            sol.process({"id": "A", "subtotal": 1, "shipping": 1})


class ExtraFields(unittest.TestCase):
    def test_extra_fields_are_ignored(self):
        got = sol.calculate(order(subtotal=100_000, shipping=30_000, note="x", eligible=5))
        self.assertEqual(set(got), KEYS)
        self.assertEqual(got["total"], 130_000)


class SampleFile(unittest.TestCase):
    EXPECTED = [
        {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 30_000},
        {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 30_001},
        {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 529_999},
    ]

    def test_sample_via_function(self):
        data = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(sol.process(data), self.EXPECTED)

    def test_sample_via_file_argument(self):
        proc = run_cli([str(SAMPLE)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), self.EXPECTED)

    def test_sample_via_stdin(self):
        proc = run_cli(stdin_text=SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), self.EXPECTED)

    def test_invalid_json_returns_error_exit(self):
        proc = run_cli(stdin_text="not json")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
