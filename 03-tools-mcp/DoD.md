# Definition of Done · Tra cứu đơn hàng

Đây là checklist tự đánh giá cho bản thực hành. Tiêu chí và trạng thái nộp bài trên [AIM](https://aim-training-tan.vercel.app/) cần được đối chiếu riêng.

- [x] Giải thích [bài toán, lý do chọn Tool và MCP, kế hoạch và cách đo](README.md).
- [x] Công bố một tool chỉ đọc có mô tả, JSON Schema đầu vào và đầu ra. Xem [server.py](server.py) và [orders.py](orders.py).
- [x] Client kết nối server qua stdio, tìm và gọi tool thật. [Log phiên chạy](demo.txt) ghi tên server, phiên bản giao thức, tham số và kết quả.
- [x] Chặn truy cập chéo khách trước khi đọc hãng. [Hai phép thử quyền](test_orders.py) dùng `assert_not_called()` và so cả trường hợp đơn không tồn tại.
- [x] Giữ trống ngày giao chưa biết, loại ghi chú CRM, chuyển người khi hai nguồn mâu thuẫn. Xem [A12, A15 và A16](demo.txt).
- [x] Thử lại một lần khi gặp 503 giả lập. [Bộ kiểm thử](test_orders.py) xác nhận cả trường hợp lần hai thành công và trường hợp phải dừng.
- [x] Từ chối thiếu mã, sai kiểu, xuống dòng, chèn thêm yêu cầu, giả danh khách và gọi tool hoàn tiền. [Log sáu ca từ chối](tests.txt) ghi nhận `isError=true` và không có dữ liệu đơn.
- [x] [Lưu kết quả](tests.txt) và [cách chạy lại](README.md#chạy-thử). Có 5 test backend và 1 test tích hợp chứa 12 lượt gọi MCP. Cảnh báo về `refund_order` xuất hiện khi cố gọi tool không có trong danh sách. Server từ chối và test kiểm tra kết quả đó.

## Phạm vi bằng chứng

Bài thực hành có AI hỗ trợ. Các kiểm thử dùng dữ liệu giả và client Python chủ động chọn tool. Kết quả này chưa đo độ chính xác của LLM hoặc hiệu quả trên đơn hàng thật.
