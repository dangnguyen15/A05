# Bài thực hành kỹ thuật

Giải pháp cho bài kiểm tra kỹ thuật A05, gồm:
- **Bài 1:** làm sạch và kiểm toán dữ liệu đơn hàng (`orders.csv`, `report.txt`).
- **Bài 2 và Bài 3:** engine tính thanh toán `v1` và `v2` (`v2` thêm trường `eligible`), kèm kiểm thử tự động và kiểm thử hồi quy.

Toàn bộ mã nguồn chỉ dùng thư viện chuẩn của Python 3.9+, không có phụ thuộc bên thứ ba.

## 1. Cấu trúc thư mục

Danh sách dưới đây khớp với các file hiện có trong thư mục `d:\A05`.

```
A05/
├── README.md                     # Tài liệu này
├── .gitignore                    # Loại trừ __pycache__, .venv, file IDE/OS
├── DE_BAI.md                     # Đề bài (bản Markdown)
├── DE_BAI.docx                   # Đề bài (bản Word)
│
├── # --- Bài 1: Làm sạch & kiểm toán dữ liệu ---
├── orders.csv                    # Dữ liệu đơn hàng gốc (50 dòng dữ liệu, header ở dòng 1)
├── report.txt                    # Báo cáo nháp gốc (giữ nguyên để đối chiếu)
├── clean_orders.py               # Script làm sạch, sinh 3 file đầu ra và in đối chiếu kiểm toán
├── clean.csv                     # Đầu ra: 20 đơn hợp lệ (order_id, customer_id, revenue_vnd)
├── excluded.csv                  # Đầu ra: 30 đơn bị loại (row, order_id, reason)
├── summary.json                  # Đầu ra: valid_orders, revenue_vnd, revenue_by_customer
│
├── # --- Bài 2 & Bài 3: Engine tính thanh toán ---
├── starter.py                    # Mã nguồn mẫu ban đầu của đề
├── sample_v1.json                # Dữ liệu mẫu cho v1
├── sample_v2.json                # Dữ liệu mẫu cho v2 (có trường eligible)
├── solution_v1.py                # Bài 2: phiên bản v1
├── solution_v2.py                # Bài 3: phiên bản v2 (thêm eligible)
├── test_v1.py                    # Kiểm thử tự động cho v1 (20 test)
├── test_v2.py                    # Kiểm thử tự động cho v2 + hồi quy v1 vs v2 (22 test)
└── actual_outputs/               # Kết quả chạy thực tế trên dữ liệu mẫu
    ├── output_v1.json
    └── output_v2.json
```

`__pycache__/` được Python tự sinh khi chạy và đã nằm trong `.gitignore`, nên không liệt kê ở đây.

## 2. Hướng dẫn chạy & kiểm thử

Mở terminal tại thư mục gốc `A05`. Cờ `-I` chạy Python ở chế độ cô lập, không nạp file trong thư mục hiện tại như module.

### Bài 1: Làm sạch dữ liệu & kiểm toán

```
python -I clean_orders.py
```

Lệnh này ghi lại `clean.csv`, `excluded.csv`, `summary.json` và in bảng đối chiếu kiểm toán ra màn hình.

### Bài 2: Tính thanh toán — v1

```
python -I solution_v1.py sample_v1.json
```

Đọc từ stdin:

```
# Windows PowerShell
Get-Content sample_v1.json | python -I solution_v1.py

# Linux / macOS / Git Bash
cat sample_v1.json | python -I solution_v1.py
```

Kiểm thử tự động (20 test):

```
python -I test_v1.py
```

### Bài 3: Tính thanh toán — v2

```
python -I solution_v2.py sample_v2.json
```

Đọc từ stdin:

```
# Windows PowerShell
Get-Content sample_v2.json | python -I solution_v2.py

# Linux / macOS / Git Bash
cat sample_v2.json | python -I solution_v2.py
```

Kiểm thử tự động và hồi quy (22 test):

```
python -I test_v2.py
```

## 3. Giải thích & trả lời từng câu hỏi

### Bài 1: Kiểm tra và sửa báo cáo

File `report.txt` được giữ nguyên. Kết quả sau khi làm sạch được xuất ra `clean.csv`, `excluded.csv`, `summary.json`.

#### a) Kết quả làm sạch

* **Tổng số dòng dữ liệu (không tính header):** `50` (dòng 2 đến dòng 51 trong CSV).
* **Đơn hợp lệ (`clean.csv`):** `20` đơn, tổng doanh thu `9,582,500 VND`. Đơn `O006` (`25 USD`) được quy đổi thành `612,500 VND` theo tỷ giá `1 USD = 24,500 VND`. Đơn `O030` có `0 VND` vẫn được tính là hợp lệ.
* **Đơn bị loại (`excluded.csv`):** `30` dòng, phân loại theo đúng thứ tự ưu tiên `DUPLICATE` → `STATUS` → `MISSING_AMOUNT` → `NEGATIVE_AMOUNT` → `CURRENCY`:
  * `DUPLICATE`: **5 dòng** (dòng 30, 33, 38, 39, 50 — tương ứng các đơn `O012`, `O030`, `O002`, `O001`, `O006`)
  * `STATUS`: **22 dòng** (trạng thái `PENDING`, `CANCELLED` hoặc `REFUNDED`)
  * `MISSING_AMOUNT`: **1 dòng** (dòng 12 — đơn `O012`, cột amount trống, không tự điền)
  * `NEGATIVE_AMOUNT`: **1 dòng** (dòng 21 — đơn `O018`, giá trị `-100`)
  * `CURRENCY`: **1 dòng** (dòng 23 — đơn `O024`, đơn vị `EUR`)

#### b) Các sai sót trong `report.txt`

Báo cáo nháp ghi: *"số dòng = 50; doanh thu = 24,470,150 VND (cộng trực tiếp cột amount)"*. Mình tái lập phép cộng thô cột `amount` trên toàn bộ `orders.csv` và được đúng `24,470,150`, nên có thể giải thích toàn bộ độ lệch. Báo cáo nháp có các sai sót sau:

1. **Nhầm 50 dòng với 45 đơn duy nhất:** `orders.csv` có 50 dòng dữ liệu nhưng chỉ có **45 mã `order_id` duy nhất**, vì 5 mã bị lặp đúng một lần (`O001`, `O002`, `O006`, `O012`, `O030`). Báo cáo nháp đếm 50 như thể đây là 50 đơn khác nhau.
2. **Không lọc trạng thái:** Cộng cả 22 dòng có trạng thái khác `COMPLETED` (`PENDING`, `CANCELLED`, `REFUNDED`) vào doanh thu.
3. **Không kiểm tra tính hợp lệ của số tiền:** Cộng cả giá trị âm (`-100` ở đơn `O018`) vào tổng, và đếm cả dòng thiếu số tiền (`O012`) trong số 50 dòng.
4. **Không khử trùng lặp:** Cộng lặp các bản sao của 5 mã trùng (`O001`, `O002`, `O006`, `O012`, `O030`).
5. **Cộng khác đơn vị tiền tệ:** Cộng trực tiếp `25 USD` (`O006`) và `200 EUR` (`O024`) như thể là VND, không quy đổi và không loại ngoại tệ không hỗ trợ.

#### c) Khách hàng có doanh thu cao nhất

* **`C02`**, doanh thu hợp lệ `2,290,000 VND` (chi tiết trong `summary.json`).

#### d) Có thể xác định lợi nhuận và phân bổ ngân sách không? Cần thêm dữ liệu gì?

* **Kết luận:** Không thể xác định lợi nhuận, và không nên cấp toàn bộ ngân sách ưu đãi cho `C02` chỉ dựa trên dữ liệu hiện có. Báo cáo nháp đưa ra kết luận "doanh thu cao nhất = lợi nhuận cao nhất" là không có cơ sở.
* **Lý do:**
  * Doanh thu không đồng nghĩa với lợi nhuận. Khách mua nhiều có thể chủ yếu mua hàng biên lợi nhuận thấp, hàng khuyến mãi sâu, hoặc phát sinh nhiều chi phí vận hành và hoàn trả.
  * Dồn 100% ngân sách vào một khách hàng tạo rủi ro tập trung và bỏ qua các khách khác có doanh thu đáng kể, như `C07` (`1,792,500 VND`) và `C03` (`1,620,000 VND`).
* **Dữ liệu cần thêm:**
  1. Giá vốn hàng bán (COGS) theo sản phẩm hoặc theo đơn.
  2. Chi phí vận hành và giao dịch: phí vận chuyển doanh nghiệp chịu, phí cổng thanh toán, phí sàn, thuế.
  3. Chi phí khuyến mãi và marketing: giá trị voucher đã áp dụng trên từng đơn và chi phí thu hút khách (CAC).
  4. Dữ liệu sau bán: tỷ lệ hoàn trả hoặc khiếu nại sau khi đơn `COMPLETED`, tần suất mua lại (LTV).

#### e) Cách đối chiếu kết quả

Hàm `audit()` trong `clean_orders.py` thực hiện **5 kiểm tra** (mỗi kiểm tra in `[PASS]` hoặc `[FAIL]`):

1. `len(clean) + len(excluded) == tổng số dòng dữ liệu`: 20 + 30 = 50.
2. Mỗi số dòng nguồn trong `excluded.csv` xuất hiện đúng một lần (không trùng số dòng).
3. Không có `order_id` trùng lặp trong `clean.csv`.
4. Tổng `revenue_by_customer` bằng `revenue_vnd` trong `summary.json` (`9,582,500 VND`).
5. `valid_orders` bằng số dòng trong `clean.csv` (20 đơn).

Ngoài 5 kiểm tra trên, một đối chiếu riêng (không thuộc danh sách PASS/FAIL): tổng thô cột `amount` trên `orders.csv` là `24,470,150`, khớp đúng số trong `report.txt`, nên độ lệch giữa báo cáo nháp và kết quả đúng đã được giải thích ở mục b).

Kết quả chạy thực tế `python -I clean_orders.py` (phần đối chiếu):

```
============================================================
ĐỐI CHIẾU KIỂM TOÁN
============================================================
Tổng số dòng dữ liệu (không tính header): 50
Số dòng sạch (clean.csv)                : 20
Số dòng loại (excluded.csv)             : 30
Phân loại lý do loại:
  - DUPLICATE       : 5
  - STATUS          : 22
  - MISSING_AMOUNT  : 1
  - NEGATIVE_AMOUNT : 1
  - CURRENCY        : 1
Tổng doanh thu hợp lệ (VND)             : 9,582,500
Khách hàng doanh thu cao nhất           : C02 (2,290,000 VND)
------------------------------------------------------------
Đối chiếu báo cáo nháp (report.txt):
  Tổng cột amount thô (cộng trực tiếp)  : 24,470,150
  Báo cáo nháp ghi                      : 24,470,150
  Chênh lệch                            : 0
------------------------------------------------------------
Kiểm tra:
  [PASS] len(clean) + len(excluded) == tổng số dòng dữ liệu
  [PASS] mỗi dòng nguồn đúng một kết quả (không trùng số dòng)
  [PASS] không có order_id trùng trong clean.csv
  [PASS] tổng revenue_by_customer == revenue_vnd
  [PASS] valid_orders == số dòng clean
============================================================
```

### Bài 2: Tính thanh toán — v1 (`solution_v1.py`)

* **Cấu trúc:** `validate()` kiểm tra đầu vào, `calculate()` tính từng đơn, `process()` xử lý cả mảng. Một đơn lỗi trả `{"id", "error": "INVALID_INPUT"}` và không dừng các đơn khác.
* **Kiểu dữ liệu:** `subtotal` và `shipping` phải là `int` trong `[0, 1,000,000,000]`. `bool` bị chặn riêng vì `bool` là lớp con của `int` trong Python. `float`, `str`, `None`, số âm và số vượt ngưỡng đều bị loại.
* **Giảm 8%:** dùng phép chia nguyên `(subtotal * 8) // 100`, tránh sai số của số thực. Trần `90,000 VND` đạt từ `subtotal >= 1,125,000`.
* **Kết quả chạy thực tế (`actual_outputs/output_v1.json`):**

```json
[
  {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
  {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
  {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 529999}
]
```

(Bản đầy đủ có định dạng thụt lề nằm trong `actual_outputs/output_v1.json`.)

### Bài 3: Trường `eligible` — v2 (`solution_v2.py`)

#### a) Phần đã thay đổi so với v1

1. **Validation `eligible`:** bắt buộc có trong mỗi phần tử; phải là `int` (chặn `bool`, `float`, `str`, `None`); và `0 <= eligible <= subtotal`. Vi phạm thì trả `{"id", "error": "INVALID_INPUT"}`.
2. **Giảm giá tự động:** dựa trên `eligible`: nếu `eligible > 500,000` thì `min((eligible * 8) // 100, 90,000)`, ngược lại `0`.
3. **Miễn phí giao hàng và tổng thanh toán:** vẫn dựa trên `subtotal` đầy đủ. `shipping = 0` khi `subtotal >= 1,050,000`; `total = subtotal - automatic_discount - voucher_discount + shipping`.

#### b) Kiểm thử và hồi quy

* `test_v2.py` có các nhóm test riêng cho v2: `eligible > subtotal`, `eligible < 0`, sai kiểu (`True`, `10.5`, `"0"`, `None`, list), thiếu `eligible`, `subtotal >= 1,050,000` với `eligible = 0` (được miễn phí ship nhưng không giảm), các mốc biên của `eligible` và trần `90,000`, và `sample_v2.json`.
* **Hồi quy (`RegressionV1VsV2`):** import trực tiếp `solution_v1` và chạy 212 phần tử (52 giá trị biên, 152 giá trị trải đều, 8 đầu vào lỗi). Với `eligible = subtotal`, kết quả v2 khớp v1 100%.
* **Kết quả chạy thực tế trên `sample_v2.json` (`actual_outputs/output_v2.json`):** giống hệt v1, vì cả 3 đơn mẫu có `eligible == subtotal` và dưới ngưỡng `500,000`.

#### c) Kết quả kiểm thử thực tế

```
Ran 20 tests in 0.260s

OK
```
(`python -I test_v1.py`)

```
Ran 22 tests in 0.212s

OK
```
(`python -I test_v2.py`)

## 4. Giả định, giới hạn & cách sử dụng AI

### Giả định & giới hạn

* **Trùng `order_id` (Bài 1):** kiểm tra so với mọi dòng đã xuất hiện trước đó, kể cả dòng đã bị loại vì lỗi khác. Ví dụ: `O012` ở dòng 12 bị loại `MISSING_AMOUNT`, nên bản sao ở dòng 30 được ghi `DUPLICATE` (lý do ưu tiên cao hơn).
* **Số thập phân (Bài 1):** giá trị không phải số nguyên được xếp vào `NEGATIVE_AMOUNT`, theo quy định "số tiền phải là số nguyên không âm" và 5 mã lý do cố định. Dữ liệu hiện tại không có trường hợp này.
* **Chữ hoặc `NaN` trong cột amount (Bài 1):** xếp vào `MISSING_AMOUNT`. Dữ liệu hiện tại không có trường hợp này.
* **Số dòng (Bài 1):** tính theo thứ tự dòng trong file, giả định không có trường có xuống dòng trong dấu ngoặc kép. Dữ liệu hiện tại không có trường hợp đó.
* **`id` rỗng (Bài 2 và Bài 3):** chuỗi rỗng `""` bị coi là `INVALID_INPUT`. `id` không phải chuỗi (ví dụ số, `null`, list) cũng bị coi là `INVALID_INPUT`.
* **Trường dư thừa (Bài 2 và Bài 3):** mọi trường ngoài `id`, `subtotal`, `shipping` (và `eligible` với v2) đều bị bỏ qua. Riêng `solution_v1.py` bỏ qua `eligible` nếu được truyền vào, nên cùng một file đầu vào có `eligible` vẫn chạy được trên v1.
* **Id trùng nhau:** không kiểm tra; đề yêu cầu id duy nhất nhưng chương trình không từ chối id trùng.
* **Đầu vào không phải mảng JSON:** trả lỗi ra stderr và thoát mã 1. Đề không quy định trường hợp này.
* **Đọc JSON vào bộ nhớ:** `json.load` đọc toàn bộ mảng; chưa dùng streaming cho file rất lớn.
* **Git:** lịch sử cục bộ có 3 commit `Task 1` (`cbb3ec2`), `Task 2` (`f1d71fa`), `Task 3` (`858d9d6`) sau commit gốc `first commit`. README này chưa được commit.

### Cách sử dụng AI & kiểm chứng kết quả

* **Công cụ:** Claude (Claude Code) chạy trong extension VS Code, làm việc trực tiếp trên thư mục dự án và chạy lệnh trong terminal.
* **Claude đã hỗ trợ:**
  1. **Khung mã nguồn:** sinh khung `clean_orders.py`, `solution_v1.py`, `solution_v2.py` theo cấu trúc `validate()` / `calculate()` / `process()`.
  2. **Test biên:** viết bộ `unittest` cho các ngưỡng `500,000`, `500,001`, `1,049,999`, `1,050,000`, `1,124,999`, `1,125,000`, `1,125,001`, các kiểu dữ liệu sai (`bool`, `float`, `str`, `None`) và kiểm thử hồi quy v1 vs v2.
* **Cách kiểm chứng:**
  * Chạy lại toàn bộ lệnh và so sánh output với kết quả tính tay trên `orders.csv` (ví dụ tổng `9,582,500` và phân loại 5 / 22 / 1 / 1 / 1).
  * Xác nhận các file đầu ra không đổi qua lần chạy lại (so sánh SHA-256).
  * Kiểm tra lịch sử thay đổi bằng `git log` và `git diff`.
