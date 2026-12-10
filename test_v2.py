"""
Kiểm thử tự động cho solution_v2.py, gồm hồi quy so với solution_v1.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent
# Chạy với -I nên script không tự thêm thư mục của nó vào sys.path.
sys.path.insert(0, str(BASE))
import solution_v1 as v1
import solution_v2 as v2  

SOLUTION = BASE / "solution_v2.py"
SAMPLE = BASE / "sample_v2.json"
KEYS = {"id", "automatic_discount", "voucher_discount", "shipping", "total"}


_DEFAULT = object()  # phân biệt "không truyền" với eligible=None


def order(subtotal=100_000, shipping=30_000, eligible=_DEFAULT, id_="T1", **extra):
    if eligible is _DEFAULT:
        eligible = subtotal
    data = {"id": id_, "subtotal": subtotal, "shipping": shipping, "eligible": eligible}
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


class EligibleDiscount(unittest.TestCase):
    def test_discount_uses_eligible_not_subtotal(self):
        # subtotal lớn nhưng eligible nhỏ -> không giảm
        got = v2.calculate(order(subtotal=800_000, eligible=400_000, shipping=30_000))
        self.assertEqual(got["automatic_discount"], 0)
        self.assertEqual(got["total"], 830_000)

    def test_eligible_threshold_boundaries(self):
        cases = [
            # eligible, expected discount (shipping 30000, subtotal = eligible)
            (500_000, 0),
            (500_001, 40_000), 
            (1_124_999, 89_999),
            (1_125_000, 90_000),
            (1_125_001, 90_000),
        ]
        for eligible, disc in cases:
            with self.subTest(eligible=eligible):
                got = v2.calculate(order(subtotal=eligible, eligible=eligible, shipping=30_000))
                self.assertEqual(got["automatic_discount"], disc)

    def test_cap_reached_with_eligible_below_subtotal(self):
        # eligible 1,200,000 nhưng subtotal 1,500,000: trần 90,000 vẫn áp dụng, ship miễn phí
        got = v2.calculate(order(subtotal=1_500_000, eligible=1_200_000, shipping=30_000))
        self.assertEqual(got["automatic_discount"], 90_000)
        self.assertEqual(got["shipping"], 0)
        self.assertEqual(got["total"], 1_500_000 - 90_000)

    def test_free_shipping_with_zero_eligible(self):
        # subtotal >= 1,050,000 nhưng eligible = 0: freeship, không giảm tự động
        got = v2.calculate(order(subtotal=1_100_000, eligible=0, shipping=30_000))
        self.assertEqual(got["shipping"], 0)
        self.assertEqual(got["automatic_discount"], 0)
        self.assertEqual(got["total"], 1_100_000)

    def test_shipping_kept_when_subtotal_below_free_threshold(self):
        # eligible vượt ngưỡng nhưng subtotal < 1,050,000: vẫn tính phí ship
        got = v2.calculate(order(subtotal=1_000_000, eligible=600_000, shipping=30_000))
        self.assertEqual(got["automatic_discount"], 48_000)  # 600000*8//100
        self.assertEqual(got["shipping"], 30_000)
        self.assertEqual(got["total"], 1_000_000 - 48_000 + 30_000)

    def test_output_has_exactly_five_keys(self):
        self.assertEqual(set(v2.calculate(order())), KEYS)


class EligibleValidation(unittest.TestCase):
    def assert_invalid(self, item, expected_id="T1"):
        self.assertEqual(v2.calculate(item), {"id": expected_id, "error": "INVALID_INPUT"})

    def test_eligible_greater_than_subtotal_is_error(self):
        self.assert_invalid(order(subtotal=100_000, eligible=100_001))

    def test_eligible_negative_is_error(self):
        self.assert_invalid(order(subtotal=100_000, eligible=-1))

    def test_eligible_wrong_types_are_error(self):
        for value in [True, False, 10.5, 10.0, "0", None, [0]]:
            with self.subTest(eligible=value):
                self.assert_invalid(order(subtotal=100_000, eligible=value))

    def test_missing_eligible_is_error(self):
        item = {"id": "T1", "subtotal": 100_000, "shipping": 30_000}
        self.assert_invalid(item)

    def test_invalid_subtotal_still_error_with_valid_eligible(self):
        self.assert_invalid(order(subtotal=True, eligible=0))
        self.assert_invalid(order(subtotal=-1, eligible=0))

    def test_invalid_shipping_is_error(self):
        self.assert_invalid(order(shipping="30000"))

    def test_invalid_id_is_error(self):
        self.assert_invalid(order(id_=""), expected_id="")

    def test_eligible_zero_and_equal_subtotal_are_valid(self):
        self.assertNotIn("error", v2.calculate(order(subtotal=100_000, eligible=0)))
        self.assertNotIn("error", v2.calculate(order(subtotal=100_000, eligible=100_000)))

    def test_batch_continues_after_invalid_item(self):
        items = [order(id_="A"), order(id_="B", eligible=999_999_999), order(id_="C")]
        out = v2.process(items)
        self.assertEqual([r["id"] for r in out], ["A", "B", "C"])
        self.assertEqual(out[1], {"id": "B", "error": "INVALID_INPUT"})
        self.assertNotIn("error", out[0])
        self.assertNotIn("error", out[2])

    def test_top_level_must_be_list(self):
        with self.assertRaises(ValueError):
            v2.process(order())


class SampleV2(unittest.TestCase):
    EXPECTED = [
        {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 30_000},
        {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 30_001},
        {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 529_999},
    ]

    def test_sample_via_function(self):
        data = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(v2.process(data), self.EXPECTED)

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


class RegressionV1VsV2(unittest.TestCase):
    """Với eligible = subtotal, v2 phải cho kết quả giống hệt v1 trên cùng dữ liệu."""

    @staticmethod
    def dataset():
        items = []
        # Các giá trị biên quanh mọi ngưỡng của v1
        boundary_subtotals = [
            0, 1, 499_999, 500_000, 500_001, 1_049_999, 1_050_000, 1_050_001,
            1_124_999, 1_125_000, 1_125_001, 1_000_000_000, 999_999_999,
        ]
        shippings = [0, 1, 30_000, 1_000_000_000]
        for s in boundary_subtotals:
            for sh in shippings:
                items.append({"id": f"B-{s}-{sh}", "subtotal": s, "shipping": sh})
        # Dải giá trị đều đặn
        for i, s in enumerate(range(0, 1_200_001, 7_919)):
            items.append({"id": f"R-{i}", "subtotal": s, "shipping": (i * 37) % 60_000})
        # Dữ liệu không hợp lệ (v1 và v2 phải cùng trả lỗi)
        items += [
            {"id": "X1", "subtotal": True, "shipping": 1},
            {"id": "X2", "subtotal": 10.5, "shipping": 1},
            {"id": "X3", "subtotal": 100, "shipping": "1"},
            {"id": "", "subtotal": 100, "shipping": 1},
            {"id": "X5", "subtotal": -1, "shipping": 1},
            {"id": "X6", "subtotal": 1_000_000_001, "shipping": 1},
            {"id": "X7", "shipping": 1},
            "not-a-dict",
        ]
        return items

    def test_v2_with_eligible_equal_subtotal_matches_v1(self):
        items = self.dataset()
        v1_out = v1.process(items)
        v2_items = []
        for it in items:
            if isinstance(it, dict):
                copy = dict(it)
                copy["eligible"] = it.get("subtotal")
                v2_items.append(copy)
            else:
                v2_items.append(it)
        v2_out = v2.process(v2_items)
        self.assertEqual(len(v1_out), len(items))
        self.assertEqual(v2_out, v1_out)

    def test_regression_dataset_is_diverse(self):
        # Đảm bảo bộ hồi quy có cả đơn hợp lệ, đơn lỗi, có giảm, có freeship.
        out = v1.process(self.dataset())
        valid = [r for r in out if "error" not in r]
        self.assertTrue(any(r["automatic_discount"] > 0 for r in valid))
        self.assertTrue(any(r["shipping"] == 0 for r in valid))
        self.assertTrue(any(r["automatic_discount"] == 90_000 for r in valid))
        self.assertTrue(any("error" in r for r in out))


if __name__ == "__main__":
    unittest.main(verbosity=2)
