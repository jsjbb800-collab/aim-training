# Lịch sử phiên bản

Chủ repo phụ trách gói thử nghiệm: @jsjbb800-collab. Mốc dự kiến dừng hỗ trợ 1.0.x là 30/06/2027. Trước mốc này 30 ngày, kiểm tra bản thay thế, thông báo cho người dùng và lưu bản cũ để quay lui. Nếu chưa có bản thay thế được duyệt, đề xuất gia hạn qua PR.

## 1.0.0
- Phân loại lỗi tiếng Việt, một lần sửa, không ghi dữ liệu.
- Kiểm thử 24 câu và 7 mẫu validator. Xem results.md.
- Chỉ phát hành bản tiếp theo sau khi đồng đội xem diff, chạy lại test và duyệt quyền. Nếu có hồi quy, quay về commit 1.0.0 trước PR, chạy lại evaluate.py và kiểm tra hai ca lỗi trong log.txt.

## 1.0.1 · Đề xuất
- Bỏ cụm “không chậm” trước khi tìm lỗi tốc độ. Giữ các dấu hiệu khác. Chưa xử lý mọi cách phủ định.
- Chạy python3 -B regression.py ở hai phiên bản với cùng tệp kiểm tra. Xem before.txt (2/4) và after.txt (4/4).
- Bộ 24 câu, 7 mẫu validator và 5 ca cuối trong evaluate.py cho kết quả không đổi. Không thêm quyền.
