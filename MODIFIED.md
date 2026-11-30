# MODIFIED — Tổng hợp các bổ sung cho Task 6 (Ứng dụng Web)

Tài liệu này giúp các thành viên trong **Nhóm 10** nắm rõ phạm vi thay đổi khi tích hợp **Task 6** (Dashboard thị trường & Công cụ định giá JD/kỹ năng) vào kho mã nguồn hiện có của **Task 5**.

> **Nguyên tắc tích hợp:** Toàn bộ mã nguồn, dữ liệu đầu ra và kiểm thử gốc của Task 5 được **giữ nguyên 100%, không chỉnh sửa hoặc ghi đè**. Mọi thành phần của Task 6 đều nằm trong các file mới liệt kê bên dưới.

---

## 1. Thành phần gốc của dự án (Giữ nguyên)

- `README.md`, `requirements.txt`, `.gitignore`
- `src/task5/*`
- `outputs/task5/*`
- `notebooks/*`
- `tests/test_task5.py`

---

## 2. Danh sách các file mới bổ sung cho Task 6

### Khởi chạy, cấu hình và thư viện
| Đường dẫn | Vai trò |
|---|---|
| `app.py` | Điểm khởi chạy chính (`streamlit run app.py`), kết nối 2 phân hệ **Bản đồ Thị trường IT** và **Định giá JD & Phân tích Kỹ năng**. |
| `.streamlit/config.toml` | Cấu hình giao diện sáng (Light theme) đồng bộ với biểu đồ Plotly và chế độ thanh công cụ tối giản. |
| `requirements_task6.txt` | Danh sách thư viện chạy đầy đủ cả Task 5 và Task 6 (bổ sung `streamlit`, `plotly` mà không làm thay đổi `requirements.txt` gốc). |

### Mã nguồn ứng dụng (`src/task6/`)
| Đường dẫn | Vai trò |
|---|---|
| `src/task6/__init__.py` | Khởi tạo gói `src.task6`. |
| `src/task6/styles.py` | Định dạng giao diện (thẻ KPI, thanh điều hướng, thẻ kỹ năng, bố cục trang). |
| `src/task6/data_service.py` | Nạp 14 bảng tổng hợp từ `outputs/task5/tables/*.csv`, lọc dữ liệu giữ nguyên quy tắc ẩn ô `<5` tin; tự động kết hợp thêm dữ liệu chi tiết Task 3/4 nếu có trong `data/raw_group/`. |
| `src/task6/skill_analytics.py` | Danh mục 169 kỹ năng chuẩn hóa, dữ liệu mạng liên kết kỹ năng, phân tích kỹ năng còn thiếu (`analyze_skill_gap`) và chấm điểm cảnh báo "Đòi hỏi cao" (`evaluate_over_demanding_flag`). |
| `src/task6/predictor_wrapper.py` | Lớp bao gọi mô hình `SalaryIntervalPredictor` của Task 5 theo chế độ stateless trên RAM, đo thời gian xử lý và kiểm tra phụ thuộc đầu vào. |
| `src/task6/charts.py` | Các hàm dựng biểu đồ tương tác Plotly dùng chung cho cả 2 phân hệ. |
| `src/task6/ui_dashboard_6a.py` | Giao diện phân hệ **Bản đồ Thị trường IT** (bộ lọc sidebar, 4 thẻ KPI, 5 tab chuyên đề). |
| `src/task6/ui_estimator_6b.py` | Giao diện phân hệ **Định giá JD & Phân tích Kỹ năng** (2 tab nhập liệu: dán JD / chọn danh sách kỹ năng và khối hiển thị kết quả chẩn đoán). |

### Kiểm thử, đo hiệu năng và tài liệu
| Đường dẫn | Vai trò |
|---|---|
| `tests/test_task6.py` | Bộ kiểm thử tự động cho nạp dữ liệu, quy tắc ẩn ô `<5`, phân tích kỹ năng, cờ cảnh báo, biểu đồ Plotly và tích hợp mô hình dự đoán. |
| `scripts/benchmark_task6b.py` | Script dòng lệnh đo độ trễ suy luận (`model_ms`, `total_ms`) trên 5 hồ sơ mẫu đại diện. |
| `README_TASK6.md` | Hướng dẫn cài đặt, khởi chạy nhanh và tổng quan kiến trúc Task 6. |
| `docs/HUONG_DAN_SU_DUNG_WEB.md` | Tài liệu hướng dẫn sử dụng chi tiết giao diện web cho thành viên nhóm và người dùng thử. |
| `docs/task6b_user_testing_protocol.md` | Quy trình và biểu mẫu thử nghiệm với 5–10 sinh viên, ghi nhận thời gian phản hồi và mức độ hữu ích. |
| `MODIFIED.md` | File tổng hợp các bổ sung mới (tài liệu này). |
