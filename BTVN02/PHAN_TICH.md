# PHAN_TICH.md — Giải nén chuỗi lệnh robot

## 1. Phân tích Input / Output

| Hàm | Input | Output khi hợp lệ | Khi gặp dữ liệu sai / bẫy |
|---|---|---|---|
| `decode_v1(commands)` | `commands: str` | Chuỗi `str` đã giải nén đầy đủ. Ví dụ `3[R]U` → `RRRU`. | Bẫy 1: `10[U]` → `UUUUUUUUUU`, `R2[]L` → `RL`, `""` → `""`. Bẫy 2–4: ném `ValueError("Chuỗi lệnh không hợp lệ")`. Bẫy 5: bản đệ quy có thể ném `RecursionError` ở độ sâu 3.000 với giới hạn đệ quy mặc định. |
| `decode_v2(commands)` | `commands: str` | Chuỗi `str` đã giải nén đầy đủ, giống `decode_v1`. | Bẫy 1: xử lý đúng số nhiều chữ số, nhóm rỗng và chuỗi rỗng. Bẫy 2–4: ném đúng `ValueError("Chuỗi lệnh không hợp lệ")`. Bẫy 5: giải mã 3.000 tầng thành `R`, không dùng đệ quy. |
| `route_message(commands)` | `commands: str` | Chuỗi thông báo `"{độ dài} bước: {nội dung}"`. Nếu dài hơn 12, chỉ hiện 12 ký tự đầu rồi thêm `...`. | Chuỗi sai: trả `Từ chối: Chuỗi lệnh không hợp lệ`. Chuỗi lồng 3.000 tầng: trả `1 bước: R`. Hàm chỉ tạo tối đa 12 ký tự đầu, nhưng vẫn tính đúng tổng số bước. |

**Quy ước kiểm tra:** Chỉ chấp nhận `L`, `R`, `U`, `D`, chữ số ASCII và cặp ngoặc vuông đúng cấu trúc. Số lặp phải lớn hơn 0 và phải đứng ngay trước `[`. Nhóm rỗng như `2[]` hợp lệ. Đầu vào không phải `str` cũng bị từ chối bằng `ValueError` với cùng thông báo.

## 2. Giải pháp 1 — Phân tích cú pháp đệ quy

### Ý tưởng

Khi gặp một chữ cái, thêm chữ cái vào đoạn hiện tại. Khi gặp số `k` theo sau bởi `[`, hàm gọi lại chính nó để giải mã phần bên trong ngoặc, sau đó nhân kết quả với `k`; dấu `]` kết thúc lời gọi hiện tại. Cách này ngắn gọn, gần với cấu trúc lồng nhau của dữ liệu, nhưng mỗi tầng ngoặc tiêu thụ một tầng lời gọi đệ quy.

### Minh họa `2[L3[R]]D`

- Hàm ngoài đọc `2[` và gọi hàm con.
- Hàm con đọc `L`, sau đó đọc `3[` và gọi hàm cháu.
- Hàm cháu đọc `R`; gặp `]` thì trả `"R"`.
- Hàm con nhân `"R" * 3` thành `"RRR"`, ghép với `L` thành `"LRRR"` rồi trả về.
- Hàm ngoài nhân `"LRRR" * 2` thành `"LRRRLRRR"`, ghép `D` và trả `"LRRRLRRRD"`.

### Mã giả

```text
HÀM decode_v1(chuỗi):
    vị_trí = 0

    HÀM đọc_một_đoạn(có_ngoặc_đóng):
        danh_sách_kết_quả = []

        TRONG KHI còn ký tự:
            NẾU là L/R/U/D:
                thêm ký tự vào danh_sách_kết_quả
                tăng vị_trí

            NẾU là chữ số:
                đọc hết dãy chữ số thành k
                yêu cầu k > 0 và ký tự kế tiếp là '['
                bỏ qua '['
                đoạn_con = đọc_một_đoạn(ĐÚNG)
                thêm đoạn_con lặp k lần vào danh_sách_kết_quả

            NẾU là ']':
                yêu cầu có_ngoặc_đóng
                bỏ qua ']'
                trả về nối danh_sách_kết_quả

            NẾU là ký tự khác:
                báo ValueError

        NẾU có_ngoặc_đóng:
            báo ValueError vì thiếu ']'
        trả về nối danh_sách_kết_quả

    trả về đọc_một_đoạn(SAI)
```

## 3. Giải pháp 2 — Tạo cây cú pháp và duyệt bằng stack

### Ý tưởng

Giải pháp này không gọi hàm đệ quy. Lượt đầu quét chuỗi và dùng stack để tạo cây: chữ cái là nút lá, mỗi nhóm `k[...]` là nút gồm số lần lặp và danh sách nút con; đồng thời tính trước độ dài kết quả của từng đoạn. Lượt hai duyệt cây bằng stack tường minh để tạo kết quả; với `route_message`, lượt duyệt dừng ngay khi đã tạo 12 ký tự đầu.

### Minh họa `2[L3[R]]D`

Sau lượt phân tích, cây tương đương:

```text
[
  (2, [
        "L",
        (3, ["R"], 1)
      ], 4),
  "D"
]
```

Nút nhóm trong cùng có độ dài `1`; nhóm `3[R]` có độ dài `3`; đoạn `L3[R]` có độ dài `4`; nhóm ngoài có độ dài `2 * 4 = 8`. Cộng thêm `D`, tổng độ dài là `9`. Stack duyệt cây lần lượt phát `L`, `RRR`, `L`, `RRR`, `D`, tạo ra `LRRRLRRRD`.

### Mã giả

```text
HÀM parse_tree(chuỗi):
    tạo cây gốc rỗng; current = cây gốc
    stack = rỗng; độ_dài_hiện_tại = 0

    DUYỆT từng ký tự:
        NẾU là L/R/U/D:
            thêm nút chữ vào current
            tăng độ_dài_hiện_tại lên 1

        NẾU là số k:
            yêu cầu k > 0 và ký tự tiếp theo là '['
            đẩy (current, k, độ_dài_hiện_tại) vào stack
            tạo danh sách con mới; đặt độ_dài_hiện_tại = 0

        NẾU là ']':
            yêu cầu stack không rỗng
            lấy (cha, k, độ_dài_cha) khỏi stack
            thêm nút (k, danh_sách_con, độ_dài_con) vào cha
            current = cha
            độ_dài_hiện_tại = độ_dài_cha + k * độ_dài_con

        NẾU là ký tự khác:
            báo ValueError

    yêu cầu stack rỗng
    trả về (cây_gốc, tổng_độ_dài)

HÀM render(cây, giới_hạn):
    stack = [(cây, vị_trí_0, số_lượt_1)]
    output = rỗng

    TRONG KHI stack còn phần tử và output chưa đủ giới_hạn:
        lấy nút tiếp theo theo frame trên đỉnh stack
        NẾU nút là chữ cái:
            thêm chữ vào output
        NẾU nút là nhóm lặp có độ dài con > 0:
            đẩy frame duyệt danh sách con với số_lượt = k

    trả về output
```

**Tối ưu cho nhóm rỗng:** Cây lưu `child_length` cho mỗi nhóm. Nếu độ dài con bằng 0, bộ duyệt bỏ qua nhóm ngay, không lặp hàng tỷ lần với các chuỗi kiểu `999999999999[]`.

## 4. Đo thời gian và đếm thao tác

### Cách đo

- Dùng `timeit.repeat`, mỗi lượt gọi hàm 3 lần, chạy 3 lượt và lấy thời gian trung bình tốt nhất.
- Chuỗi lồng có dạng `"1[" * d + "R" + "]" * d`, kết quả luôn là `"R"`.
- Chuỗi phẳng gồm 100.000 ký tự hợp lệ (`"LRUD" * 25.000`).
- Để đo giải pháp đệ quy ở độ sâu 1.000–4.000, riêng tiến trình benchmark tạm nâng `sys.setrecursionlimit(10000)`. Mã nộp không tự thay đổi giới hạn này; vì vậy `decode_v1` vẫn có thể lỗi ở độ sâu lớn khi chạy với cấu hình Python mặc định.
- Bộ đếm của V1 ghi số ký tự được tạo qua phép nhân chuỗi và `join`. Bộ đếm của V2 ghi số tham chiếu nút được thêm vào cây cú pháp và số ký tự được đưa vào output.

### Kết quả đo

| Dữ liệu | Độ dài đầu vào | V1 (ms) | V2 (ms) | V1: ký tự được sao chép | V2: tham chiếu AST | V2: ký tự output |
|---|---:|---:|---:|---:|---:|---:|
| 1.000 tầng | 3.001 | 1,279 | 1,071 | 2.001 | 1.001 | 1 |
| 2.000 tầng | 6.001 | 1,890 | 2,064 | 4.001 | 2.001 | 1 |
| 4.000 tầng | 12.001 | 4,064 | 5,464 | 8.001 | 4.001 | 1 |
| Chuỗi phẳng 100.000 ký tự | 100.000 | 9,782 | 26,456 | 100.000 | 100.000 | 100.000 |

**Diễn giải bộ đếm:** Với `d` tầng `1[...]`, V1 tạo lại chuỗi ở các bước nhân/join nên số ký tự sao chép là `2d + 1`. V2 tạo một nút AST cho mỗi chữ cái/nhóm và chỉ đưa ký tự kết quả thực tế vào output; ở trường hợp lồng 1 ký tự, V2 thêm `d + 1` tham chiếu AST và chỉ 1 ký tự output. Với chuỗi phẳng, V2 có chi phí tạo cây và xuất kết quả nên số tham chiếu/ ký tự được ghi nhận cao hơn; điều này cũng thể hiện trong thời gian đo.

**Môi trường đo:** Python 3.13.5; Linux 6.18.64, kiến trúc x86_64, môi trường 3 CPU logic. Môi trường chạy không cung cấp tên model CPU. Thời gian là số đo của môi trường hiện tại, có thể thay đổi theo máy và tải hệ thống.

## 5. So sánh hai giải pháp

| Tiêu chí | Giải pháp 1 — Đệ quy | Giải pháp 2 — Cây + stack |
|---|---|---|
| Thời gian (Big-O) | `O(n + d*m)` trong trường hợp xấu, do có thể tạo lại chuỗi trung gian ở nhiều tầng. | `O(n + (d+1)*m)` trong trường hợp xấu; phân tích cây `O(n)`, duyệt phát kết quả qua tối đa `d` tầng lặp cho mỗi ký tự. |
| Bộ nhớ phụ (Big-O) | `O(n + m + d)`, gồm các phần kết quả, chuỗi trung gian và `d` tầng lời gọi. | `O(n + m + d)` khi giải nén đầy đủ: cây `O(n)`, output `O(m)`, stack `O(d)`. Chế độ thông báo chỉ giữ cây và tối đa 12 ký tự đầu: `O(n + d + 12)`. |
| Kết quả đo | Nhanh hơn ở chuỗi phẳng 100.000 ký tự; ở độ sâu 4.000 cần nâng giới hạn đệ quy khi benchmark. | Có chi phí cây ở chuỗi phẳng, chậm hơn trong lần đo này; độ sâu 4.000 chạy bình thường không cần nâng giới hạn đệ quy. |
| Dễ đọc, dễ bảo trì | Ý tưởng ngắn và trực quan; luồng điều khiển dễ hiểu nhưng phụ thuộc call stack. | Nhiều cấu trúc phụ hơn (cây, frame stack), nhưng tách riêng phân tích cú pháp và phát kết quả; dễ kiểm soát giới hạn bộ nhớ đầu ra. |
| Phù hợp bối cảnh robot | Không phù hợp làm bộ giải mã chính vì chuỗi sâu có thể gây `RecursionError`. | Phù hợp hơn: không dùng đệ quy, xử lý 3.000 tầng và `route_message` chỉ tạo 12 ký tự đầu. |

### Lựa chọn

Chọn **giải pháp 2** cho `route_message`. Dù phép đo chuỗi phẳng cho thấy V2 chậm hơn do phải tạo cây, yêu cầu quan trọng nhất của robot là không bị lỗi do độ sâu lồng lớn. V2 dùng stack tường minh nên không phụ thuộc giới hạn đệ quy; đồng thời đã tính trước tổng độ dài, vì vậy bảng điều khiển chỉ cần tạo 12 ký tự đầu thay vì giải nén toàn bộ chuỗi dài. Đây là lựa chọn ưu tiên tính ổn định và bộ nhớ đầu ra trong bối cảnh vận hành.

## 6. Chạy tay `2[L3[R]]D`

### Giải pháp 1 — Đệ quy

| Ký tự / bước | Lời gọi hiện tại | Dữ liệu trung gian | Kết quả |
|---|---|---|---|
| `2` | Ngoài cùng | Đọc số lặp `2` | Chờ `[` |
| `[` | Ngoài cùng | Gọi `parse_sequence(True)` | Vào đoạn con |
| `L` | Đoạn con | `parts = ["L"]` | Chưa trả |
| `3` | Đoạn con | Đọc số lặp `3` | Chờ `[` |
| `[` | Đoạn con | Gọi `parse_sequence(True)` lần nữa | Vào đoạn cháu |
| `R` | Đoạn cháu | `parts = ["R"]` | Chưa trả |
| `]` | Đoạn cháu | Nối `parts` | Trả `"R"` |
| Sau `]` | Đoạn con | `"R" * 3 = "RRR"`; `parts = ["L", "RRR"]` | Chờ `]` |
| `]` | Đoạn con | Nối `parts` | Trả `"LRRR"` |
| Sau `]` | Ngoài cùng | `"LRRR" * 2 = "LRRRLRRR"` | Chờ `D` |
| `D` | Ngoài cùng | `parts` chứa phần lặp và `"D"` | Chưa trả |
| Hết chuỗi | Ngoài cùng | Nối `parts` | `"LRRRLRRRD"` |

### Giải pháp 2 — Cây cú pháp + stack

| Ký tự / bước | Stack khung phân tích | Danh sách hiện tại / độ dài | Kết quả trung gian |
|---|---|---|---|
| `2[` | `[(root, 2, 0)]` | `[]`, dài `0` | Mở nhóm lặp 2 |
| `L` | Không đổi | `["L"]`, dài `1` | Đoạn trong có `L` |
| `3[` | `[(root,2,0), (inner,3,1)]` | `[]`, dài `0` | Mở nhóm lặp 3 |
| `R` | Không đổi | `["R"]`, dài `1` | Đoạn trong cùng là `R` |
| `]` | `[(root,2,0)]` | `inner = ["L", (3,["R"],1)]`, dài `4` | Đóng nhóm 3; độ dài `1 + 3*1 = 4` |
| `]` | `[]` | `root = [(2,inner,4)]`, dài `8` | Đóng nhóm 2; độ dài `2*4 = 8` |
| `D` | `[]` | `root = [(2,inner,4), "D"]`, dài `9` | Tổng độ dài `9` |

Khi duyệt cây để xuất kết quả, stack đi vào nhóm ngoài 2 lượt; trong mỗi lượt, xuất `L` rồi vào nhóm `3[R]` ba lượt để xuất `RRR`; cuối cùng xuất `D`. Kết quả là **`LRRRLRRRD`**.

## 7. Bộ dữ liệu kiểm thử

| Đầu vào | Bẫy / mục tiêu | Kết quả mong đợi tính trước | Kết quả chạy thực tế |
|---|---|---|---|
| `10[U]` | Bẫy 1: số nhiều chữ số | `UUUUUUUUUU` | Đạt |
| `R2[]L` | Bẫy 1: ngoặc rỗng | `RL` | Đạt |
| `""` | Bẫy 1: chuỗi rỗng | `""` | Đạt |
| `3[R` | Bẫy 2: thiếu `]` | `ValueError` đúng thông báo | Đạt |
| `2]R` và `R][` | Bẫy 2: ngoặc sai / thừa | `ValueError` đúng thông báo | Đạt |
| `[R]`, `0[R]`, `3R`, `2[R]3` | Bẫy 3: số sai chỗ / số 0 | `ValueError` đúng thông báo | Đạt |
| `2[x]` | Bẫy 4: ký tự lạ | `ValueError` đúng thông báo | Đạt |
| `"1[" * 3000 + "R" + "]" * 3000` | Bẫy 5: 3.000 tầng | `decode_v2` → `R`; `route_message` → `1 bước: R` | Đạt |

## 8. Kết quả chạy và kiểm thử tự động

Kịch bản `python lenh_robot.py` in đúng:

```text
'3[R]U'      -> 4 bước: RRRU
'2[L3[R]]D'  -> 9 bước: LRRRLRRRD
'10[U]'      -> 10 bước: UUUUUUUUUU
'R2[]L'      -> 2 bước: RL
'3[R'        -> Từ chối: Chuỗi lệnh không hợp lệ
'2]R'        -> Từ chối: Chuỗi lệnh không hợp lệ
'0[R]'       -> Từ chối: Chuỗi lệnh không hợp lệ
'2[x]'       -> Từ chối: Chuỗi lệnh không hợp lệ
Lồng 3.000 tầng: 1 bước: R
```

`pytest -q`: **6 passed**.
