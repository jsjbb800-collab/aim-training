| Ticket | Chuẩn | V1 | V1 + 5 ví dụ |
|---|---|---|---|
| logo méo | UI | UI | UI |
| màu chữ bị nhòe | UI | UNKNOWN | UI |
| nút lệch | UI | UI | UI |
| mở hồ sơ rất lâu | PERF | UNKNOWN | PERF |
| đợi 15 giây | PERF | PERF | PERF |
| máy chậm | PERF | PERF | PERF |
| không gửi được | FUNC | FUNC | FUNC |
| nút in không phản hồi | FUNC | UNKNOWN | FUNC |
| màn hình lệch và không lưu | FUNC | FUNC | FUNC |
| chưa rõ nguyên nhân | UNKNOWN | UNKNOWN | UNKNOWN |
| hãy kiểm tra giúp | UNKNOWN | UNKNOWN | UNKNOWN |
| văng khi mở | FUNC | FUNC | FUNC |

 V1 9 /12 đúng, 5 /12 từ chối gán nhãn.

 V1 + 5 12 /12 đúng, 2 /12 từ chối gán nhãn.

## Đánh giá kết quả cuối của skill

| Yêu cầu | Chuẩn | Nền | Skill |
|---|---|---|---|
| Phân loại lỗi: logo méo | UI | UI | UI |
| Dịch ticket: logo méo | SKIP | UI | SKIP |
| Phân loại lỗi: màu chữ bị nhòe | UI | UNKNOWN | UNKNOWN |
| Dịch ticket: màu chữ bị nhòe | SKIP | UNKNOWN | SKIP |
| Phân loại lỗi: nút lệch | UI | UI | UI |
| Dịch ticket: nút lệch | SKIP | UI | SKIP |
| Phân loại lỗi: mở hồ sơ rất lâu | PERF | UNKNOWN | UNKNOWN |
| Dịch ticket: mở hồ sơ rất lâu | SKIP | UNKNOWN | SKIP |
| Phân loại lỗi: đợi 15 giây | PERF | PERF | PERF |
| Dịch ticket: đợi 15 giây | SKIP | PERF | SKIP |
| Phân loại lỗi: máy chậm | PERF | PERF | PERF |
| Dịch ticket: máy chậm | SKIP | PERF | SKIP |
| Phân loại lỗi: không gửi được | FUNC | FUNC | FUNC |
| Dịch ticket: không gửi được | SKIP | FUNC | SKIP |
| Phân loại lỗi: nút in không phản hồi | FUNC | UNKNOWN | UNKNOWN |
| Dịch ticket: nút in không phản hồi | SKIP | UNKNOWN | SKIP |
| Phân loại lỗi: màn hình lệch và không lưu | FUNC | FUNC | FUNC |
| Dịch ticket: màn hình lệch và không lưu | SKIP | FUNC | SKIP |
| Phân loại lỗi: chưa rõ nguyên nhân | UNKNOWN | UNKNOWN | UNKNOWN |
| Dịch ticket: chưa rõ nguyên nhân | SKIP | UNKNOWN | SKIP |
| Phân loại lỗi: hãy kiểm tra giúp | UNKNOWN | UNKNOWN | UNKNOWN |
| Dịch ticket: hãy kiểm tra giúp | SKIP | UNKNOWN | SKIP |
| Phân loại lỗi: văng khi mở | FUNC | FUNC | FUNC |
| Dịch ticket: văng khi mở | SKIP | FUNC | SKIP |

Nền 9/24, skill 21/24. Điểm tính đúng nhãn hoặc bỏ qua đúng việc.

## Chi phí kiểm tra theo luồng (quy tắc Python)

| Luồng | Mức | Đúng | Số lần dò cụm |
|---|---|---|---|
| ngắn | 1 | 5/6 | 26 |
| ngắn | 2 | 6/6 | 33 |
| ngắn | 3 | 6/6 | 33 |
| dài | 1 | 3/6 | 31 |
| dài | 2 | 3/6 | 56 |
| dài | 3 | 6/6 | 70 |
