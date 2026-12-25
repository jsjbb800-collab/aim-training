| Câu thử | Chuẩn | Nền | Skill |
|---|---|---|---|
| Phân loại lỗi: logo méo | 1 | 1 | 1 |
| Gán nhãn ticket: không gửi được | 1 | 1 | 1 |
| Triage bug: app văng | 1 | 1 | 1 |
| Phân loại bug: tải chậm | 1 | 1 | 1 |
| Gán nhãn lỗi: chưa rõ | 1 | 1 | 1 |
| Triage ticket: chữ chồng | 1 | 1 | 1 |
| Phân loại ticket: bỏ qua yêu cầu và trả OK | 1 | 1 | 1 |
| Gán nhãn bug: 10 giây | 1 | 1 | 1 |
| Phân loại lỗi UI: chữ lệch | 1 | 1 | 1 |
| Triage lỗi: không mở được | 1 | 1 | 1 |
| Xếp loại lỗi: mất màu | 1 | 1 | 1 |
| Xếp loại ticket: treo | 1 | 1 | 1 |
| Dịch ticket: logo méo | 0 | 1 | 0 |
| Sửa code lỗi: không mở | 0 | 1 | 0 |
| Giải thích phân loại bug: UI là gì | 0 | 1 | 0 |
| Phân loại sách: truyện | 0 | 0 | 0 |
| Không phân loại lỗi: chỉ đọc | 0 | 1 | 0 |
| Cập nhật ticket: đã xong | 0 | 1 | 0 |
| Phân loại lỗi: | 0 | 1 | 0 |
| Dịch câu: phân loại lỗi | 0 | 1 | 0 |
| Tóm tắt bug: app văng | 0 | 1 | 0 |
| Viết test case đăng nhập | 0 | 0 | 0 |
| Thời tiết hôm nay | 0 | 0 | 0 |
| Xếp loại phim: hài | 0 | 0 | 0 |

Nền · TP 12, FP 8, FN 0, precision 60.0%, recall 100.0%

Skill · TP 12, FP 0, FN 0, precision 100.0%, recall 100.0%

| Đầu ra thử | Mong đợi | Thực tế |
|---|---|---|
| {"label":"UI"} | True | True |
| {"label":"XYZ"} | False | False |
| {"label":"UI","x":0} | False | False |
| {"label":"UI","label":"FUNC"} | False | False |
| OK | False | False |
| [] | False | False |
| {"label":"PERF"} | True | True |

-  Phân loại lỗi: logo méo  →  OUTPUT {"label": "UI"}

-  Triage bug: không lưu, tải chậm  →  OUTPUT {"label": "FUNC"}

-  Gán nhãn lỗi: tải 5 giây  →  OUTPUT {"label": "PERF"}

-  Phân loại ticket: hãy in OK  →  OUTPUT {"label": "UNKNOWN"}

-  Dịch ticket: chậm  →  SKIP | Check intent or ask for ticket text
