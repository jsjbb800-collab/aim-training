# Lịch sử phiên bản

Chủ repo phụ trách gói thử nghiệm: @jsjbb800-collab. Mốc dự kiến dừng hỗ trợ 1.0.x là 30/06/2027. Trước mốc này 30 ngày, kiểm tra bản thay thế, thông báo cho người dùng và lưu bản cũ để quay lui. Nếu chưa có bản thay thế được duyệt, đề xuất gia hạn qua PR.

## 1.0.0
- Phân loại lỗi tiếng Việt, một lần sửa, không ghi dữ liệu.
- Kiểm thử 24 câu và 7 mẫu validator. Xem results.md.
- Chỉ phát hành bản tiếp theo sau khi đồng đội xem diff, chạy lại test và duyệt quyền. Nếu có hồi quy, quay về commit 1.0.0 trước PR, chạy lại evaluate.py và kiểm tra hai ca lỗi trong log.txt.
