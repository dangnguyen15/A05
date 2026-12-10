"""
Bài 2/3 - phiên bản v2.
Thay đổi so với v1:
- eligible bắt buộc, là int trong [0, subtotal].
- automatic_discount dựa trên eligible thay cho subtotal.
- Miễn phí ship và total vẫn dựa trên subtotal đầy đủ.

Chạy solution_v2.py với sample_v2.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

MAX_MONEY = 1_000_000_000
AUTO_DISCOUNT_THRESHOLD = 500_000      # giảm khi eligible > ngưỡng này
AUTO_DISCOUNT_PERCENT = 8              # 8%, làm tròn xuống
AUTO_DISCOUNT_CAP = 90_000             # tối đa 90,000 VND
FREE_SHIPPING_THRESHOLD = 1_050_000    # subtotal >= ngưỡng này thì miễn phí ship
INVALID_INPUT = "INVALID_INPUT"


def _is_int(val: Any) -> bool:
    # bool là lớp con của int trong Python nên phải chặn riêng.
    return isinstance(val, int) and not isinstance(val, bool)


def _is_valid_money(val: Any) -> bool:
    return _is_int(val) and 0 <= val <= MAX_MONEY


def validate(item: Any) -> bool:
    if not isinstance(item, dict):
        return False
    if "id" not in item or "subtotal" not in item or "shipping" not in item or "eligible" not in item:
        return False
    item_id = item["id"]
    if not (isinstance(item_id, str) and len(item_id) > 0):
        return False
    if not (_is_valid_money(item["subtotal"]) and _is_valid_money(item["shipping"])):
        return False
    eligible = item["eligible"]
    # eligible là int trong [0, subtotal]; dùng subtotal đã kiểm tra ở trên.
    return _is_int(eligible) and 0 <= eligible <= item["subtotal"]


def calculate(item: Any) -> dict:
    """Tính một đơn hàng. Đơn sai trả về {id, error}, không ném lỗi ra ngoài."""
    if not validate(item):
        item_id = item.get("id") if isinstance(item, dict) else None
        return {"id": item_id, "error": INVALID_INPUT}

    subtotal = item["subtotal"]
    shipping = item["shipping"]
    eligible = item["eligible"]

    # Giảm giá tính trên eligible, không phải subtotal.
    if eligible > AUTO_DISCOUNT_THRESHOLD:
        automatic_discount = min((eligible * AUTO_DISCOUNT_PERCENT) // 100, AUTO_DISCOUNT_CAP)
    else:
        automatic_discount = 0

    voucher_discount = 0  # không áp dụng voucher
    # Miễn phí ship dựa trên subtotal đầy đủ trước giảm.
    shipping_out = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else shipping
    total = subtotal - automatic_discount - voucher_discount + shipping_out

    return {
        "id": item["id"],
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": shipping_out,
        "total": total,
    }


def process(items: Any) -> list[dict]:
    if not isinstance(items, list):
        raise ValueError("Đầu vào phải là một mảng JSON")
    return [calculate(item) for item in items]


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = sys.argv[1:] if argv is None else argv
    try:
        if args:
            data = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        else:
            data = json.load(sys.stdin)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Lỗi đọc đầu vào: {exc}", file=sys.stderr)
        return 1
    try:
        results = process(data)
    except ValueError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
