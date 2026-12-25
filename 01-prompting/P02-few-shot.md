# P02 – Phân loại báo lỗi

## Prompt V1
```text
Phân loại báo lỗi theo dấu hiệu đầu tiên. Chọn UI (giao diện), FUNC (chức năng), PERF (tốc độ) hoặc UNKNOWN (thiếu thông tin).
Chỉ trả một đối tượng JSON có khóa label và giá trị là một trong bốn nhãn trên.
Báo lỗi: {{ticket}}
```

## Prompt V2
```text
Phân loại báo lỗi thành UI (giao diện), FUNC (chức năng), PERF (tốc độ) hoặc UNKNOWN (thiếu thông tin).
Nếu nhiều lỗi cùng xuất hiện, ưu tiên FUNC > PERF > UI. Nếu chỉ biết một thành phần không xuất hiện nhưng chưa rõ có phải hiển thị hay không, chọn UNKNOWN.
Chỉ trả một đối tượng JSON có khóa label và giá trị là một trong bốn nhãn trên.

Ví dụ 1: Logo bị méo.
{"label": "UI"}
Ví dụ 2: Bấm Đăng xuất nhưng tài khoản vẫn đăng nhập.
{"label": "FUNC"}
Ví dụ 3: Mở báo cáo mất 20 giây.
{"label": "PERF"}
Ví dụ 4: Không thấy mục Ưu đãi.
{"label": "UNKNOWN"}
Ví dụ 5: Màu chữ sai và không gửi được tin nhắn.
{"label": "FUNC"}

Báo lỗi: {{ticket}}
```

## Tập kiểm tra cố định và kết quả

Dùng cùng sáu câu ngoài ví dụ cho cả hai phiên bản. Đây là phép so sánh thủ công theo quy tắc của từng prompt, không phải hai lượt gọi API độc lập. Nhãn chuẩn theo quy ước phân loại của nhóm ví dụ V2. Bảng chỉ ghi giá trị label cho gọn.

| Báo lỗi | Chuẩn | V1 | V2 |
|---|---|---|---|
| Nút Gửi bị lệch sang trái | UI | UI | UI |
| Nhấn Lưu nhưng dữ liệu biến mất | FUNC | FUNC | FUNC |
| Danh sách mất 12 giây để tải | PERF | PERF | PERF |
| Không thấy nút Xác nhận | UNKNOWN | UI | UNKNOWN |
| Chữ chồng nhau và nút Thanh toán không hoạt động | FUNC | UI | FUNC |
| Trang hồ sơ bị lỗi | UNKNOWN | UNKNOWN | UNKNOWN |

- V1 đúng 4/6 câu.
- V2 đúng 6/6 câu.

V1 chọn UI ở câu 4 vì có nhắc đến nút. V2 giữ UNKNOWN vì chưa biết người dùng có quyền thấy nút đó hay không. Ở câu 5, V2 ưu tiên lỗi không thanh toán được. V2 thay đổi cả quy tắc và ví dụ nên chưa thể tách riêng tác dụng của ví dụ.
