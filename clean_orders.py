"""
Bài 1:
Chạy file clean_orders.py
Sinh: clean.csv, excluded.csv, summary.json
"""
from __future__ import annotations
import csv
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
IN_CSV = BASE / "orders.csv"
CLEAN_CSV = BASE / "clean.csv"
EXCLUDED_CSV = BASE / "excluded.csv"
SUMMARY_JSON = BASE / "summary.json"

USD_TO_VND = 24500
SUPPORTED_CURRENCIES = {"VND", "USD"}

INT_PATTERN = re.compile(r"[+-]?\d+")
DECIMAL_PATTERN = re.compile(r"[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?")


def classify_amount(raw: str) -> tuple[int | None, str | None]:
    """
    Kiểm tra và chuẩn hóa giá trị cột amount.
    Trả về:
        (số_tiền_nguyên, None) nếu hợp lệ (số nguyên >= 0, bao gồm cả 0).
        (None, lý_do_loại) nếu không hợp lệ:
            - MISSING_AMOUNT: Giá trị rỗng, NaN hoặc không phải số (không tự điền 0).
            - NEGATIVE_AMOUNT: Số nguyên âm (< 0) hoặc số thập phân (không phải số nguyên).
    """
    text = (raw or "").strip()
    if text == "":
        return None, "MISSING_AMOUNT"
    if INT_PATTERN.fullmatch(text):
        value = int(text)
    elif DECIMAL_PATTERN.fullmatch(text):
        return None, "NEGATIVE_AMOUNT"
    else:
        return None, "MISSING_AMOUNT"
    if value < 0:
        return None, "NEGATIVE_AMOUNT"
    return value, None


def load_rows():
    with IN_CSV.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def clean_rows(rows: list[dict]) -> tuple[list[dict], list[tuple]]:
    """
    Duyệt tuần tự từng dòng dữ liệu (header là dòng 1, dữ liệu bắt đầu từ dòng 2).
    Nguyên tắc:
        - Nếu order_id trùng lặp: giữ lại lần xuất hiện đầu tiên, loại các bản sao phía sau.
        - Nếu một dòng vi phạm nhiều quy tắc: chỉ ghi nhận 1 lý do có độ ưu tiên cao nhất.
    """
    seen_ids = set()
    clean, excluded = [], []
    for row_no, rec in enumerate(rows, start=2):
        order_id = (rec.get("order_id") or "").strip()
        customer_id = (rec.get("customer_id") or "").strip()
        status = (rec.get("status") or "").strip()
        currency = (rec.get("currency") or "").strip()

        # 1. DUPLICATE
        if order_id in seen_ids:
            excluded.append((row_no, order_id, "DUPLICATE"))
            continue
        seen_ids.add(order_id)

        # 2. STATUS
        if status != "COMPLETED":
            excluded.append((row_no, order_id, "STATUS"))
            continue

        # 3-4. MISSING_AMOUNT / NEGATIVE_AMOUNT
        amount, reason = classify_amount(rec.get("amount"))
        if reason:
            excluded.append((row_no, order_id, reason))
            continue

        # 5. CURRENCY
        if currency not in SUPPORTED_CURRENCIES:
            excluded.append((row_no, order_id, "CURRENCY"))
            continue

        revenue = amount * USD_TO_VND if currency == "USD" else amount
        clean.append(
            {"order_id": order_id, "customer_id": customer_id, "revenue_vnd": revenue}
        )
    return clean, excluded


def build_summary(clean):
    by_customer = {}
    for r in clean:
        by_customer[r["customer_id"]] = by_customer.get(r["customer_id"], 0) + r["revenue_vnd"]
    return {
        "valid_orders": len(clean),
        "revenue_vnd": sum(r["revenue_vnd"] for r in clean),
        "revenue_by_customer": dict(sorted(by_customer.items())),
    }


def write_outputs(clean, excluded, summary):
    with CLEAN_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["order_id", "customer_id", "revenue_vnd"])
        for r in clean:
            w.writerow([r["order_id"], r["customer_id"], r["revenue_vnd"]])

    with EXCLUDED_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["row", "order_id", "reason"])
        for row_no, oid, reason in excluded:
            w.writerow([row_no, oid, reason])

    with SUMMARY_JSON.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")


def raw_amount_sum(rows):
    """Tổng cột amount thô, cộng trực tiếp (cách báo cáo nháp đã làm) - chỉ để đối chiếu."""
    total = 0
    for rec in rows:
        text = (rec.get("amount") or "").strip()
        if INT_PATTERN.fullmatch(text):
            total += int(text)
    return total


def audit(rows, clean, excluded, summary):
    checks = []

    def check(name, ok):
        checks.append((name, ok))

    total_rows = len(rows)
    check("len(clean) + len(excluded) == tổng số dòng dữ liệu",
          len(clean) + len(excluded) == total_rows)
    check("mỗi dòng nguồn đúng một kết quả (không trùng số dòng)",
          len({row for row, _, _ in excluded}) == len(excluded))
    clean_ids = [r["order_id"] for r in clean]
    check("không có order_id trùng trong clean.csv", len(clean_ids) == len(set(clean_ids)))
    check("tổng revenue_by_customer == revenue_vnd",
          sum(summary["revenue_by_customer"].values()) == summary["revenue_vnd"])
    check("valid_orders == số dòng clean",
          summary["valid_orders"] == len(clean))

    print("=" * 60)
    print("ĐỐI CHIẾU KIỂM TOÁN")
    print("=" * 60)
    print(f"Tổng số dòng dữ liệu (không tính header): {total_rows}")
    print(f"Số dòng sạch (clean.csv)                : {len(clean)}")
    print(f"Số dòng loại (excluded.csv)             : {len(excluded)}")
    print("Phân loại lý do loại:")
    reasons = ["DUPLICATE", "STATUS", "MISSING_AMOUNT", "NEGATIVE_AMOUNT", "CURRENCY"]
    for rsn in reasons:
        print(f"  - {rsn:<16}: {sum(1 for _, _, r in excluded if r == rsn)}")
    print(f"Tổng doanh thu hợp lệ (VND)             : {summary['revenue_vnd']:,}")

    by_cust = summary["revenue_by_customer"]
    if by_cust:
        top_val = max(by_cust.values())
        tops = [c for c, v in by_cust.items() if v == top_val]
        print(f"Khách hàng doanh thu cao nhất           : {', '.join(tops)} "
              f"({top_val:,} VND)")

    print("-" * 60)
    print("Đối chiếu báo cáo nháp (report.txt):")
    raw = raw_amount_sum(rows)
    print(f"  Tổng cột amount thô (cộng trực tiếp)  : {raw:,}")
    print(f"  Báo cáo nháp ghi                      : 24,470,150")
    print(f"  Chênh lệch                            : {raw - 24470150:,}")
    print("-" * 60)
    print("Kiểm tra:")
    all_ok = True
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
        all_ok = all_ok and ok
    print("=" * 60)
    return all_ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = load_rows()
    clean, excluded = clean_rows(rows)
    summary = build_summary(clean)
    write_outputs(clean, excluded, summary)
    ok = audit(rows, clean, excluded, summary)
    print(f"finish: {CLEAN_CSV.name}, {EXCLUDED_CSV.name}, {SUMMARY_JSON.name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
