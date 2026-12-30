# G5 · Khi hai agent đọc hai nguồn khác nhau

**Khách hỏi “A15 đã giao chưa?”** Mở [phiên CRM](evidence/crm.json) và [phiên vận chuyển](evidence/carrier.json), tìm A15. Cả hai đều đọc đúng nguồn của mình. Một bên ghi đã giao, bên kia ghi đang vận chuyển. Kết luận tốt nhất là ghi nhận bất đồng và nhờ người đối soát. Nếu chỉ nghe một bên, khách có thể nhận nhầm thông báo đã giao.

Bài lab có Codex hỗ trợ. Hai tiến trình Qwen thật cùng phiên bản, mỗi tiến trình có prompt, bộ nhớ, thư mục Git và tệp xuất riêng. Dữ liệu giả lập gồm ba đơn bài 03 và ba đơn B. Các agent phân loại bằng một ký tự T hoặc D. Python kiểm tra quyền, dựng bản ghi có cấu trúc và tích hợp. Đây là các phiên agent hẹp chạy local, không có hai người dùng hay hai tài khoản AI độc lập.

1. [M01 · Tổ chức hai phiên và đo chi phí](M01.md) giải thích cách tránh đè file và đọc bằng chứng chạy đồng thời.
2. [M02 · Giao việc](M02.md) chỉ ra những gì mỗi bên được xem và những gì phải trả về.
3. [M03 · Xử lý mâu thuẫn](M03.md) theo dõi quyết định cuối cho cả sáu đơn.

## Cách tự kiểm tra

Từ gốc repo, dùng Python 3.12 và môi trường [G4](../04-agent/README.md). Bốn bài kiểm thử đọc lại tệp, chỉ cần Pydantic và tokenizers. Chạy hai phiên mới cần cả trọng số Qwen. Chọn tên và đường dẫn worktree chưa dùng. Trong bản clone mới, hai nhánh nội bộ 05-crm, 05-carrier chưa được checkout. Không chạy git worktree add lần nữa nếu chúng đã tồn tại.

```bash
export G4_MODEL="$PWD/04-agent/weights"
export PYTHONDONTWRITEBYTECODE=1
cd 05-multi-agent
python -m unittest -v
# Tái hiện thí nghiệm từ đúng mốc trước khi nhập hai kết quả
git worktree add -b 05-crm /tmp/lab-crm de2ed04
git worktree add -b 05-carrier /tmp/lab-carrier de2ed04
python parallel.py /tmp/lab-crm /tmp/lab-carrier
```

Mỗi worktree nhận một JSON trong 05-multi-agent/evidence. Ở nhánh tích hợp dành cho thí nghiệm, nhập hai tệp với Git, chạy `python team.py single`, `python integrate.py` và `python -m unittest -v`. Các lệnh tạo kết quả ghi lại tệp evidence, nên giữ riêng bản nộp. Mốc thời gian, UUID và độ trễ sẽ thay đổi.

## Đọc code theo thứ tự

[briefs.json](briefs.json) giới hạn nhiệm vụ → [parallel.py](parallel.py) mở hai phiên → [team.py](team.py) đọc dữ liệu, gọi model → [integrate.py](integrate.py) đối chiếu → [test_team.py](test_team.py) thử cả dữ liệu sai. [Kết quả thực chạy](evidence/merged.json) và [log test](evidence/tests.txt).
