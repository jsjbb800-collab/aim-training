[Mục lục](README.md) · [Bài gốc](../../dod-lab/README.md)

# DoD · Đọc báo cáo mà không nói quá kết quả

**Từ khóa** · Grounding · Abstention · Template hash · Effort sweep

## Lần theo một dòng kết quả

Trong [holdout.json](../../dod-lab/holdout.json), “màu chữ bị nhòe” có nhãn chuẩn UI. Bản nền không có từ “nhòe”, nên trả UNKNOWN. Phiên bản có ví dụ lấy đúng cụm “nhòe” từ [examples.json](../../dod-lab/examples.json) rồi thêm vào bảng tra. Grounding trong demo kiểm cụm trích có thật trong câu, không tự chứng minh rằng mô hình hiểu nghĩa.

**Tỷ lệ từ chối** đếm số câu trả UNKNOWN chia tổng số câu. Bản đầu có 5/12, sau còn 2/12. Hai câu thực sự thiếu dữ kiện vẫn được từ chối đúng. Cố ép con số này về 0 sẽ làm sai cả hai câu.

## Điều gì đã được kiểm chứng?

- [Template](../../dod-lab/prompt-v1.txt) tách phần ổn định và dữ liệu thay đổi. [audit.py](../../dod-lab/audit.py) dùng substitute để báo thiếu biến, escape để giữ dữ liệu trong thẻ và ghi hash cấu hình vào [calls.txt](../../dod-lab/calls.txt). Hash giống nhau giúp nhận biết cùng cấu hình chứ không đảm bảo câu trả lời giống nhau.
- Validator từ chối trường thừa, trích dẫn quá 80 ký tự hoặc không khớp dữ liệu. Đây là kiểm sau khi tạo output. Strict output ràng buộc ngay lúc sinh bằng cơ chế của model hoặc API.
- Ba mức trong [results.md](../../dod-lab/results.md) thay số cụm từ được dò trong Python. Chúng chưa đo chi phí reasoning của LLM.

## Ba việc cần làm nếu có môi trường LLM

1. **G1.2** · Chạy prompt có và không có ví dụ trên cùng holdout mới. Lưu kết quả mỗi dòng, giữ nguyên quy tắc.
2. **G1.7** · Bật strict schema nếu API hỗ trợ. Kiểm thêm phạm vi giá trị và quyền bằng code.
3. **G1.9** · Thử các mức reasoning có hỗ trợ trên từng loại việc. So độ đúng, độ trễ và chi phí. Lưu cấu hình cùng kết quả quan sát được.

## Tự làm trong 2 phút

Nếu hai mức đều đúng 6/6 trên câu ngắn, bạn chọn mức nào?

<details>
<summary>Mở lời giải sau khi đã thử</summary>

Chọn mức có chi phí và độ trễ thấp hơn nếu đáp ứng yêu cầu. Nếu số liệu bằng nhau, chưa có cơ sở nói một mức tốt hơn. Sáu câu là quá ít để kết luận cho mọi khách hàng.

</details>

## Mang sang dự án FDE

Đừng dùng số phép dò Python để dự báo chi phí token. Đo đúng hệ thống định đưa vào vận hành.

[Bài tiếp theo · P01](P01.md)
