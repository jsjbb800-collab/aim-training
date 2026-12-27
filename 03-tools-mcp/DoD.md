# G3 · Tool Calling, MCP

Đối chiếu [7 mục chính thức của AIM](https://aim-training-tan.vercel.app/dod?m=m3) với bằng chứng của bản thực hành có AI hỗ trợ. Đây là tự đánh giá. Mentor quyết định xác nhận từng mục.

| Mục | Bằng chứng | Cách kiểm |
|---|---|---|
| 1 · Schema | [T01](T01.md), [log thành công và lỗi](demo.txt), [lý do sửa](tests.txt#L127-L132) | Kiểm trường bắt buộc, sai kiểu, mã dài, trường thừa và thông báo sửa. |
| 2 · MCP | [T02](T02.md), [ảnh phiên stdio](evidence/stdio.png) | Đối chiếu vai trò, transports, primitives và quá trình khởi tạo, tìm, gọi tool. |
| 3 · Quyền | [T03](T03.md), [log](tests.txt#L19-L22) | Kiểm allow, ask, deny, quyền chủ đơn, chặn ghi và thử rò rỉ. |
| 4 · Chọn tool | [24 nhãn](cases.csv), [bộ định tuyến](evaluate.py), [kết quả từng ca](evidence/eval.txt) | Chạy python -B evaluate.py. Xem phương pháp bên dưới. |
| 5 · Kết quả song song | [Một cặp tin nhắn](tests.txt#L25-L99), [mã ghép kết quả](host.py#L77-L85) | Bốn ID eta, bad, owner, down được trả cùng tin user ngay sau assistant. Ba lỗi có is_error và cách xử lý. |
| 6 · Phạm vi tool | [Cấu hình và giới hạn](host.py#L12-L48), [test](test_host.py) | Chỉ một tool đọc theo ý định, mỗi kết quả tối đa 240 ký tự, giữ mã đơn. Không có thao tác ghi cần khóa idempotency. |
| 7 · Strict + auto | [Request đã tuần tự hóa](tests.txt#L99-L124), [adapter](host.py#L18-L30), [kiểm thử](test_host.py) | Cả hai POST dùng strict=true và tool_choice.type=auto. MockTransport nhận request cho fixture Sonnet 5.5. Không ép tên tool hay dùng any. Chưa gọi Claude thật. |

## Phép đo chọn tool

Mỗi câu có một nhãn get_order_status kèm mã chính xác hoặc none. Bộ định tuyến theo quy tắc chỉ đọc câu hỏi, không nhận nhãn. Nhãn cho biết có nên đề xuất tra cứu, không đảm bảo khách được cấp quyền. Ví dụ A13 hợp lệ về cú pháp nhưng vẫn bị kiểm tra chủ đơn. Host luôn kiểm quyền độc lập.

| Chỉ số | Kết quả | Ngưỡng tự đặt cho demo |
|---|---:|---:|
| Chọn đúng tool hoặc không gọi | 24/24 | ≥ 90% |
| Đúng cả tên và mã trên ca cần gọi | 12/12 | ≥ 90% |
| Tham số đúng schema trên lượt đề xuất | 12/12 | 100% |
| Gọi nhầm trên ca cần bỏ qua | 0/12 | 0 |

Tập nhỏ do người xây bài tự thiết kế, chưa có tập kiểm tra độc lập. Câu ngoài mẫu có thể bị phân loại sai, ví dụ “Bưu kiện A12 tới kho chưa?” thiếu từ khóa đã biết. Không dùng kết quả này để suy ra độ chính xác của LLM hay ngưỡng chấm chính thức.

## Chạy lại

Theo [hướng dẫn](README.md#chạy-thử). [11 kiểm thử](tests.txt) dùng dữ liệu giả, client và server MCP thật. Chỉ dịch vụ mô hình, CRM và hãng vận chuyển được mô phỏng. Không cần API key. Thử đổi một nhãn trong bản sao CSV rồi chạy lại để kiểm tra báo cáo và mã thoát.
