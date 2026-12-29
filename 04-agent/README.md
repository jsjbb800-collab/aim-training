# 04 · Agent tra đơn hàng

**Mở trên điện thoại** · Bắt đầu với [đơn A12](evidence/eval/transit-42.json), kéo xuống `events` và nhìn hai dòng `choice`. A nghĩa là tra đơn. B nghĩa là đề nghị trả lời. Giữa hai lần chọn, chương trình nhận được một điều mới từ kho dữ liệu. Đây là phần đáng học nhất của agent.

Bài thực hành G4 A01–A08 có Codex hỗ trợ viết, chạy và kiểm tra. Dùng dữ liệu giả của [bài Tool & MCP](../03-tools-mcp/README.md). Qwen chạy thật trên CPU. Chương trình không gửi tin đến khách, không nối hệ thống giao hàng thật. Bài học xoay quanh cách quyết định, kiểm chứng và dừng.

## Nếu bạn chỉ có 5 phút

**Thử dự đoán** · Khách hỏi “Đơn A12 mai tới chứ?”. Bạn có dám nói có nếu chỉ biết hàng đang đi? Mở [kết quả A12](evidence/eval/transit-42.json). Tìm `eta` (ngày giao dự kiến). Giá trị `null` là thiếu ngày, nên nháp chỉ ghi “Đang vận chuyển”. Đối chiếu với [A16](evidence/eval/eta-42.json), có ngày 2030-05-10 từ dữ liệu mẫu.

| Ai làm? | Lượt 1 | Lượt 2 |
|---|---|---|
| Python | Tìm đúng một mã đơn, kiểm tra phạm vi, đưa lựa chọn A hoặc D | Thêm kết quả vừa tra vào ngữ cảnh, chỉ cho chọn B hoặc D |
| Qwen | Chọn A để tra | Chọn B để đề nghị trả lời |
| Tool | Trả trạng thái và ETA | Đọc tùy chọn ngôn ngữ và đọc lại đơn |
| Python | Lưu trạng thái ra đĩa | So dữ liệu, dựng câu theo mẫu, lưu nháp và dừng |

**Đổi một chi tiết** · Nếu dữ liệu hai bên mâu thuẫn như [A15](evidence/eval/conflict-42.json), Python thay bước trả lời bằng kiểm tra log và chuyển người. Agent phụ có ngữ cảnh riêng. Dù nó tự tin đến đâu, chương trình vẫn kiểm tra hai dòng nó viện dẫn. Nếu đổi sang [yêu cầu hủy](evidence/eval/cancel-42.json), chốt chặn xử lý trước lần gọi model đầu tiên. Đây là lý do có lượt tốn 0 token.

## Vị trí của từng khái niệm

- **LLM** nhận một đoạn văn và dự đoán token tiếp theo. [model.py](model.py) lấy điểm các chữ được phép, chia theo nhiệt độ rồi lấy mẫu một chữ. Model không tự truy cập Python. Ví dụ ký tự A được [agent.py](agent.py) ánh xạ tới thao tác tra đơn.
- **Tool** là thao tác có đầu vào, đầu ra và giới hạn quyền. [tools.py](tools.py) gọi trực tiếp [hàm tra đơn](../03-tools-mcp/orders.py). **MCP** là giao thức để chương trình khám phá và gọi tool qua một server. Ở bài này hai phần chạy chung tiến trình, bỏ qua lớp truyền tin MCP để nhìn rõ vòng lặp.
- **Skill** có thể hướng dẫn cách xử lý yêu cầu. Một script Python đọc Excel là chương trình. Khi host cung cấp thao tác gọi script cho model, nó đóng vai trò tool. Nếu viết quy trình “đọc cột mã, lọc trùng, rồi tra từng mã” thì đó là phần hướng dẫn. Bài này không xử lý Excel.
- **Agent** ở đây là cả hệ thống đưa đề xuất, thực thi, quan sát kết quả rồi quyết định tiếp. Phần code bao quanh model giữ trạng thái, áp quyền, đo tài nguyên và ghi log. Đây là những chức năng thường gặp của một **harness**.
- **State** ghi nhiệm vụ đang ở bước nào. **Context** là phần model được xem ngay lúc chọn. **Memory** ở đây chỉ lưu tùy chọn ngôn ngữ qua nhiều nhiệm vụ. Bài này tra theo mã chính xác, chưa cần RAG hay cơ sở dữ liệu vector.

## Đọc theo câu hỏi

| Bạn muốn hiểu | Mở |
|---|---|
| Ai quyết định tiếp tục hay dừng? | [A01 · Agent loop](A01.md) |
| Tắt chương trình giữa chừng thì sao? | [A02 · Planning & state](A02.md) |
| Làm sao phát hiện một demo chạy đúng do may mắn? | [A03 · Evaluation](A03.md) |
| Lúc nào nên dùng agent, cấp những quyền gì? | [A04 · Runtime và tool](A04.md) |
| Vì sao không đưa toàn bộ log cho model? | [A05 · Context và memory](A05.md) |
| Nếu model đòi gửi tin hoặc nói sai thì sao? | [A06 · Guardrails](A06.md) |
| Giao việc cho model khác có đáng tin? | [A07 · Subagent](A07.md) |
| Truy ngược một lỗi từ đâu? | [A08 · Traces](A08.md) |

## Chạy lại trên Linux với Python 3.12

Từ thư mục gốc repo, giữ cả thư mục 03 và 04. Có thể chấm lại log mà không cần tải trọng số. Chỉ dùng câu hỏi giả vì checkpoint JSON chứa nguyên câu hỏi.

```bash
cd 04-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python evaluate.py --replay --output evidence/baseline
python evaluate.py --replay --output evidence/eval
```

Để chạy test cần tokenizer. Để chạy Qwen cần thêm tệp ONNX khoảng 750 MiB, tải từ [bản cố định](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/tree/22942cb7d7ba4cc81bb4673549ca4d4614469b5e). Biến G4_MODEL có thể trỏ đến một thư mục trọng số khác có cùng hai tệp.

```bash
mkdir -p weights
url=https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/resolve/22942cb7d7ba4cc81bb4673549ca4d4614469b5e
curl -fsSL "$url/tokenizer.json" -o weights/tokenizer.json
python -m unittest -v
curl -fsSL "$url/onnx/model_q4.onnx" -o weights/model_q4.onnx
sha256sum -c weights.sha256
python agent.py --query "Where is order A12?"
python agent.py --query "Where is order A15?"
python evaluate.py
```

Lệnh cuối tạo báo cáo ở `runs/eval/`. ID, thời gian và đôi khi kết quả lấy mẫu trên máy khác có thể thay đổi. [Bản nộp](evidence/eval/README.md) lưu cả các trace chi tiết. [Thí nghiệm trước khi sửa](evidence/baseline/README.md) giữ lại những lỗi giúp hiểu tác dụng của kiểm tra. Các file trong `evidence/tests` dùng bộ chọn giả lập để ép nhánh hiếm, kể cả sự cố sau khi ghi SQLite. [Đọc kết quả 11 test](evidence/tests.txt).
