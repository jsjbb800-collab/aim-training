# Học lại từ bài đã nộp · Dev → FDE

**Bắt đầu bằng câu này** — “Phân loại lỗi dịch vụ: trang chậm” sẽ trả PERF hay bỏ qua? Hãy đoán trước khi xem [S04](S04.md). Câu này cho thấy một lỗi tưởng do AI thực ra nằm ở code chọn tác vụ.

Mỗi bài có một tình huống trong repo, cách đọc kết quả, một bài tự làm và lời giải có thể mở sau. Mở link **Bài gốc** nếu muốn so với bài đã nộp.

| Bài | Câu hỏi cần tự trả lời |
|---|---|
| [P01](P01.md) | Khi nào phải trả “Chưa rõ”? |
| [P02](P02.md) | Từ 4/6 lên 6/6, điều gì thực sự thay đổi? |
| [P03](P03.md) | Vì sao JSON đúng vẫn có thể gây lỗi? |
| [S01](S01.md) | Từ một prompt đến một skill chạy được |
| [S03](S03.md) | Đọc 24 ca kiểm thử mà không nhầm chỉ số |
| [S04](S04.md) | Vì sao “dịch vụ” lại bị hiểu là “dịch”? |
| [S05](S05.md) | Một script nhỏ cần bao nhiêu quyền? |
| [S06](S06.md) | Sửa một lần rồi dừng có nghĩa gì? |
| [S07](S07.md) | Theo dấu một lỗi từ báo cáo đến PR |
| [DoD](DoD.md) | Đọc báo cáo mà không nói quá kết quả |

## Cách ôn

- **Buổi 1** · P01–P03. Viết một prompt cho biên bản họp, tự tạo ca thiếu dữ kiện và ca có lệnh gây nhiễu.
- **Buổi 2** · S01, S03, S04. Đoán khi nào agent chạy, rồi đối chiếu với log. AIM không giao S02 riêng. Phần nạp ba tầng nằm trong S01.
- **Buổi 3** · S05–S07. Chạy nhánh lỗi, đọc PR, viết thêm một ca hồi quy.
- **Cuối buổi** · Mở DoD và giải thích cho khách hàng điều kết quả đã chứng minh và điều còn chưa biết.

## Chạy trên máy

Các lệnh trong bài giả định đang ở thư mục gốc của repo, dùng Python 3.10+ và dữ liệu giả. Riêng dod-lab cần thêm jsonschema. Đọc trên điện thoại vẫn có thể làm các câu dự đoán trước khi mở lời giải.

[Từ khóa và tình huống tra cứu đơn hàng](../dev-to-fde/README.md) · [Bộ thử DoD](../../dod-lab/README.md)
