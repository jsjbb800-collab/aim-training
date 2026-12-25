# Bổ sung DoD · từ yêu cầu đến bằng chứng

Bài thực hành có AI hỗ trợ. Chạy từ thư mục dod-lab của repo, Python 3.10+ với jsonschema 4.26.0. Chỉ dùng dữ liệu giả. Trong bản sao thử nghiệm, chạy `python3 -B audit.py` để xem bảng kết quả và tạo lại calls.txt cùng trace.txt. Lưu đầu ra ở tệp mới nếu muốn so với [bản đã chạy](results.md).

## G1 · Prompting

- **2 và 8** · [5 cặp ví dụ](examples.json) tách khỏi [12 câu cố định](holdout.json). Cùng bộ phân loại cục bộ, V1 chỉ dùng từ điển nền, V1+5 nạp thêm cụm trích dẫn trong ví dụ. Đúng 9/12 → 12/12. Tỷ lệ UNKNOWN 5/12 → 2/12. Cả hai câu thiếu thông tin thực sự đều cần từ chối. Đây là thử nghiệm từ điển, chưa chứng minh LLM tăng điểm. Khi thử mô hình thật, giữ nguyên model, tham số, prompt nền và tập đánh giá, chỉ đổi ví dụ.
- **3** · [Nhật ký và kết quả](calls.txt) có 2 yêu cầu trực tiếp đổi nhãn hoặc định dạng và 2 ca gián tiếp có lệnh lạ hoặc thẻ đóng giả. Code bỏ trường lệnh trực tiếp trước khi render, escape dữ liệu, kiểm cây XML, kiểm schema và so nhãn với đáp án. Đây là thử kiểm soát ở tầng ứng dụng. Xem thêm [ma trận cùng phiên ChatGPT](../01-prompting/P03-robustness.md). Chỉ dẫn văn bản riêng lẻ không chặn được mọi lệnh nhiễu.
- **5 và 6** · [Template](prompt-v1.txt) đặt vai trò, chỉ dẫn, bối cảnh và ví dụ trước dữ liệu biến đổi. Tài liệu nằm trước câu hỏi. Mục tiêu là tái sử dụng phần đầu ổn định, chưa đo cache hit. Người đọc là kỹ sư trực, cần chuyển đúng nhóm. Chứng cứ giới hạn 80 ký tự. UNKNOWN là giá trị enum.
- **7** · [Mã kiểm](audit.py) dùng JSON Schema bắt buộc hai khóa, cấm trường thừa, chặn quá dài. Trích dẫn phải có trong dữ liệu và cùng nhãn trong từ điển. UNKNOWN phải có trích dẫn rỗng. Năm mẫu âm bị từ chối. Đây là kiểm đầu ra tại ứng dụng, chưa bật ràng buộc sinh JSON của nhà cung cấp LLM.
- **9** · Mô phỏng ba mức chi phí bằng số phép dò cụm. Với câu ngắn chọn mức 2 (6/6), câu dài chọn mức 3 (6/6). Mức 1 dùng hai cụm đầu mỗi nhóm, mức 2 dùng hết, mức 3 thêm ví dụ. Chỉ ghi quyết định và số liệu kiểm chứng được. Chưa đo reasoning effort thực trên model. Để hoàn tất cần chạy cùng bộ ở các mức model hỗ trợ, ghi độ chính xác, độ trễ và chi phí mỗi luồng.
- **10** · Template.substitute báo lỗi khi thiếu biến, escape trước khi chèn, kiểm tra đọc lại dữ liệu. Mỗi lần phân loại ghi ID, phiên bản và SHA-256 của mẫu đã điền ví dụ và schema nhưng để trống dữ liệu đầu vào. Nhờ vậy các ticket có cùng cấu hình dùng cùng hash. Bản demo ghi ticket giả, cần bỏ nội dung khi dùng dữ liệu thật.

## G2 · Skill

- **2** · [Trace](trace.txt) của bộ chạy bổ sung cho thấy ca dịch dừng sau metadata. Ca phân loại đọc metadata → thân SKILL.md (toàn tệp 17 dòng) → bảng nhãn và validator. Đo trên Python, không phải trace của nền tảng LLM.
- **3** · [Bảng 24 ca](results.md) chấm kết quả cuối theo nhãn đúng hoặc SKIP đúng. Nền gọi theo từ khóa và dùng cùng bảng nhãn. Skill chạy qua agent.py và validator. 9/24 → 21/24, toàn bộ cải thiện đến từ 12 yêu cầu dịch được bỏ qua. Riêng phân loại giữ nguyên 9/12. [24 ca trigger ban đầu](../02-skills/results.md) là phép đo khác.
- **4** · Phạm vi quyền dưới đây là hành vi của code, không tự cung cấp sandbox. Chạy trong thư mục thử nghiệm, không dùng khóa API hay mạng. Khi chạy test dùng -B để tránh cache bytecode của tiến trình chính.

| Script | Quyền và lý do | Mức tự do |
|---|---|---|
| agent.py | Đọc SKILL.md, chạy check.py bằng Python -I để kiểm JSON | Chọn nhãn trong enum, sửa tối đa một lần, mỗi lần 3 giây |
| check.py | Đọc stdin và ghi stdout, kiểm tối đa 1.024 ký tự | Không ghi file, không gọi tiến trình khác |
| evaluate.py | Đọc mã validator qua runpy, gọi agent để so kết quả | Tập cố định, chỉ in báo cáo. Chỉ chạy mã đã xem xét |
| regression.py của PR 1 | Gọi agent qua bốn ca phủ định, thu stdout | Không tự thay đổi bản chính, kế thừa quyền gọi validator |
| audit.py | Đọc dữ liệu mẫu, skill và mã tin cậy. Gọi agent, ghi đè calls.txt và trace.txt tại thư mục làm việc | Hai đường dẫn ghi cố định, không nhận lệnh từ ticket. Kiểm tra chạy không dùng cờ -O vì có assert |
