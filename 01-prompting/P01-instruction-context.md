# P01 – Instruction & context design

## Mục tiêu
Chuyển yêu cầu của màn hình đăng nhập thành tiêu chí nghiệm thu để tester dễ kiểm tra.

## System prompt
```xml
<system>Bạn là tester. Chỉ dùng thông tin trong yêu cầu để tránh tự thêm tính năng.</system>
```

## User prompt
Thay phần trong thẻ data bằng từng yêu cầu bên dưới.

```xml
<instructions>
Tách mỗi yêu cầu thành điều kiện (given), thao tác (when) và kết quả (then) để tester dễ làm theo.
Giữ nguyên nội dung thông báo để so sánh với giao diện.
Nếu thiếu thông tin, ghi "Chưa rõ" vào trường tương ứng để tránh đoán.
Chỉ trả về một đối tượng JSON có đúng ba trường chuỗi như mẫu để chương trình đọc được.
</instructions>
<format>{"given":"Điều kiện","when":"Thao tác","then":"Kết quả"}</format>
<data>{{Yêu cầu}}</data>
```

## Năm ví dụ

### 1. Đăng nhập thành công

Email và mật khẩu đúng. Nhấn Đăng nhập thì mở trang chủ.

```json
{
  "given": "Email và mật khẩu đúng",
  "when": "Nhấn Đăng nhập",
  "then": "Mở trang chủ"
}
```

### 2. Sai mật khẩu

Mật khẩu sai. Nhấn Đăng nhập thì hiện “Sai mật khẩu”.

```json
{
  "given": "Mật khẩu sai",
  "when": "Nhấn Đăng nhập",
  "then": "Hiện “Sai mật khẩu”"
}
```

### 3. Thiếu email

Ô email trống. Nhấn Đăng nhập thì hiện “Vui lòng nhập email”.

```json
{
  "given": "Ô email trống",
  "when": "Nhấn Đăng nhập",
  "then": "Hiện “Vui lòng nhập email”"
}
```

### 4. Xem mật khẩu

Mật khẩu đang bị ẩn. Nhấn biểu tượng con mắt thì hiển thị mật khẩu.

```json
{
  "given": "Mật khẩu đang bị ẩn",
  "when": "Nhấn biểu tượng con mắt",
  "then": "Hiển thị mật khẩu"
}
```

### 5. Thiếu kết quả

Đang ở trang đăng nhập. Nhấn Quên mật khẩu.

```json
{
  "given": "Đang ở trang đăng nhập",
  "when": "Nhấn Quên mật khẩu",
  "then": "Chưa rõ"
}
```
