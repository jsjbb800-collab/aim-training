# G6 · Ai quyết định gọi một hay hai worker?

> Khách hỏi “Theo bên vận chuyển, A15 đang ở đâu?” thì hỏi riêng vận chuyển là đủ. Khi khách hỏi “Hai bên đã thống nhất việc giao A15 chưa?”, phải hỏi cả hai nguồn. Hai câu hỏi dùng cùng một mã đơn.

Bài thực hành có Codex hỗ trợ, dùng mô hình Qwen thật và dữ liệu đơn giả từ G5. Người gọi truyền ý định đã phân loại trước. Python lập kế hoạch theo ý định, chia công việc, theo dõi tài nguyên, kiểm chứng và chọn bản tổng hợp. Mỗi worker dùng Qwen với ngữ cảnh riêng. Hai worker dùng chung trọng số trong một tiến trình để giảm bộ nhớ. Không có dịch vụ gửi tin, không ghi đơn hàng.

| Mở theo tình huống | Xem gì trong trace |
|---|---|
| [Chỉ hỏi CRM](evidence/A15-crm.json) | plan chỉ có crm, nguồn này ghi đã giao |
| [Chỉ hỏi vận chuyển](evidence/A15-carrier.json) | plan chỉ có carrier, nguồn này ghi đang đi |
| [Đối chiếu hai nguồn](evidence/A15-compare.json) | plan có hai vai trò, rounds cho thấy bản trước và sau, synthesis vẫn ghi conflict |
| [Không đủ quyền](evidence/denied.json) | failed nêu tên carrier. Không được suy ra cả hai đã thống nhất |
| [Cạn token](evidence/low_tokens.json) | verified_extract giữ bằng chứng đã có, best_draft trống vì chưa đủ ngân sách chấm |

## Đọc ba checkpoint

1. [O01](O01.md) so sánh chuyển tuyến với điều phối. Xem [router.py](router.py) trước, tiếp đến hàm plan và Supervisor.run trong [orchestrator.py](orchestrator.py).
2. [O02](O02.md) giải thích Ledger, work, Breaker và các lỗi thử có chủ đích trong [exercise.py](exercise.py).
3. [O03](O03.md) giải thích [evaluator.py](evaluator.py) và [calibrate.py](calibrate.py). Chấm một bản tổng hợp khác với quyết định có được phép thông báo đã giao hay chưa.

## Chạy lại

Từ gốc repo với môi trường Python 3.12 và trọng số đã thiết lập theo [G4](../04-agent/README.md). Giữ các thư mục 03–06 cạnh nhau. Hai file test chạy với tokenizer và bản ghi có sẵn. Lệnh chạy thử thực cần thêm model ONNX. Lệnh router.py ghi routing.json vào thư mục hiện tại nên chạy trong runs để giữ nguyên bằng chứng đã nộp.

```bash
export G4_MODEL="$PWD/04-agent/weights"
cd 06-orchestrator
python -m unittest -v
mkdir -p runs
(cd runs && python ../router.py)
python exercise.py runs
```

[14 bài kiểm thử đã chạy](evidence/tests.txt). [test_control.py](test_control.py) dùng bộ chọn giả để ép lỗi, [test_evidence.py](test_evidence.py) đọc lại trace Qwen, cộng từng lần đặt ngân sách và chấm lại kết quả. Thời gian, UUID, jitter và thứ tự hoàn tất có thể thay đổi. Gọi lần lượt từng yêu cầu trên cùng Supervisor. Đây là lab một máy, chưa thử nhiều khách dùng đồng thời.

## Tái tạo hiệu chỉnh từ dữ liệu công khai

Nguồn [SummEval](https://github.com/Yale-LILY/SummEval) qua [bản MTEB cố định](https://huggingface.co/datasets/mteb/summeval/tree/bfc121155064afa2d81b5505682ffc0d96f4334c). Cần Internet để tải dữ liệu, không cần khóa. Tệp tải chỉ dùng cục bộ. Repo giữ mã mẫu, điểm và thống kê để kiểm tra lại.

```bash
python -m pip install pyarrow==19.0.1
curl -fsSL https://huggingface.co/datasets/mteb/summeval/resolve/bfc121155064afa2d81b5505682ffc0d96f4334c/data/test-00000-of-00001-35901af5f6649399.parquet -o runs/ratings.parquet
python calibrate.py runs/ratings.parquet runs/calibration.json
```

Script kiểm tra SHA-256 trước khi đọc. Bộ chấm sử dụng ngưỡng đã lưu ở evidence/calibration.json. Đọc giới hạn chuyển miền ở [O03](O03.md) trước khi áp dụng cho bài khác.
