# Phân loại lỗi cho tester · 1.0.1

Agent Python cục bộ dùng quy tắc, chạy với Python 3.9+ trong thư mục 02-skills. Agent chọn bằng từ khóa, đọc và đối chiếu tên trong SKILL.md rồi thực hiện quy trình đã viết trong agent.py. Các quy tắc được mã hóa thủ công. Sửa mô tả Markdown riêng lẻ sẽ không tự đổi hành vi chương trình. Đây là bản demo có thể chạy lại, không đo khả năng chọn skill của LLM.

## S01 · Đóng gói

Mở [thư mục skill](bug-labeler/) và [ảnh lần chạy](bug-labeler/run.jpg). Dùng lệnh sau để thử.

```sh
python3 agent.py 'Phân loại lỗi: logo méo'
```

## S03 · Kiểm thử trước và sau

Chạy `python3 -B evaluate.py`. Xem [24 câu có nhãn và kiểm tra đầu ra](results.md). 1 nghĩa là gọi, 0 nghĩa là bỏ qua. Cột Nền dùng cách tìm từ lỗi, bug hoặc ticket trong toàn câu khi chưa có bộ chọn skill. Cột Skill chỉ đọc ý định trước dấu hai chấm, cần dữ liệu và loại các yêu cầu ngoài phạm vi. So sánh quyết định gọi cùng tác vụ, không đo độ chính xác của LLM.

- Nền gọi nhầm 8 lần. Ví dụ “Dịch ticket” có chữ ticket nhưng mục tiêu là dịch.
- [Bản thử đầu](v0.md) hết gọi nhầm nhưng bỏ sót hai câu “xếp loại”. Để tái hiện, bỏ cụm “xếp loại” khỏi INTENT của bản 1.0.0.
- Bản 1.0.0 bổ sung cụm này, nhận đúng 12/12 câu cần gọi và bỏ qua 12/12 câu còn lại. Bộ này đã dùng để chỉnh quy tắc, cần thêm tập độc lập trước khi triển khai.
- Tự rà soát mã nguồn và các import thư viện chuẩn, kiểm tra đối số cố định, giới hạn dữ liệu, mã thoát và timeout. Chưa có review của đồng đội. Validator chỉ kiểm cấu trúc, có thể chấp nhận nhãn đúng cú pháp nhưng sai nghĩa.

## S04 · Khi nào gọi

[Mô tả trong SKILL.md](bug-labeler/SKILL.md) và [kết quả từng câu](results.md). Điều kiện gọi gồm ý định, đối tượng và dữ liệu. Tách phần yêu cầu để tránh lấy lệnh trong ticket làm lý do gọi. Câu “Giải thích phân loại bug” là câu lý thuyết. Phân loại một bug thực tế mới cần skill.

Precision = TP / (TP + FP). Recall = TP / (TP + FN). TP là gọi đúng, FP là gọi nhầm, FN là bỏ sót. Với tập này, độ chính xác của các lần gọi tăng từ 60% lên 100% trong khi tỷ lệ tìm thấy giữ ở 100%.

## S05 · Quyền tối thiểu

[Agent](agent.py) chỉ chạy [validator cố định](bug-labeler/scripts/check.py). Không giao quyền cập nhật ticket cho chương trình.

| Tài nguyên | Cần gì | Lý do |
|---|---|---|
| SKILL.md và mã Python | Đọc | Kiểm tên gói và tải mã |
| Trình thông dịch Python | Chạy tiến trình con giới hạn 3 giây | Xác minh JSON bằng cùng một script với cờ -I |
| stdin và stdout | Đọc tối đa 1.025 ký tự, trả kết quả | Từ chối quá 1.024 ký tự, không ghép dữ liệu vào lệnh shell |
| Ghi file nghiệp vụ, mạng, token | Không yêu cầu | Chỉ trả nhãn để người dùng xem |

Các giới hạn trên mô tả mã nguồn. Python -I không tạo sandbox. Khi chia sẻ cần môi trường chỉ đọc, tắt mạng và không chứa bí mật. Chỉ dùng dữ liệu giả vì tham số dòng lệnh có thể lưu trong lịch sử.

## S06 · Kiểm tra và sửa

[Quy trình](bug-labeler/SKILL.md) và [log chạy thật](log.txt). Cờ --fault chủ động tạo khóa type thay cho label để kiểm tra nhánh sửa. Cờ --twice tạo hai lần lỗi để xác minh điểm dừng. Tối đa hai lần kiểm, một lần sửa. Không ghi ticket.

## S07 · Vòng đời

[Changelog và hướng dẫn quay lui](CHANGELOG.md). Xem kết quả mới trong PR trước khi quyết định gộp.
