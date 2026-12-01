# MODIFIED — Tổng hợp các thành phần bổ sung cho Task 6 (Ứng dụng Web)

Tài liệu này giúp các thành viên trong **Nhóm 10** nắm rõ phạm vi tích hợp của **Task 6** (Dashboard thị trường & Công cụ định giá JD/kỹ năng) trên nền kho mã nguồn của **Task 5**.

> **Nguyên tắc tích hợp:** Toàn bộ mã nguồn, dữ liệu đầu ra và kiểm thử gốc của Task 5 được **giữ nguyên 100%, không chỉnh sửa hoặc ghi đè**. Mọi thành phần của Task 6 đều nằm trong các file liệt kê bên dưới.

---

## 1. Thành phần gốc của dự án (Giữ nguyên)

- `README.md`, `requirements.txt`, `.gitignore`
- `src/task5/*`
- `outputs/task5/*`
- `notebooks/*`
- `tests/test_task5.py`

---

## 2. Danh sách các file thuộc Task 6

### Khởi chạy, cấu hình và thư viện
| Đường dẫn | Vai trò |
|---|---|
| `web_app.py` | Điểm khởi chạy ứng dụng Web FastAPI + Apache ECharts (`python web_app.py` / `uvicorn web_app:app`), chạy suy luận stateless trên RAM. |
| `web/index.html`, `web/styles.css`, `web/charts.js`, `web/app.js` | Giao diện web tương tác với Apache ECharts 5, bộ lọc toàn cục đồng bộ, chuyển đổi góc nhìn HR/Ứng viên, Ma trận Khan hiếm kỹ năng, Drill-down loại công ty và kết luận hành động dưới mỗi biểu đồ. |
| `app.py` | Điểm khởi chạy ứng dụng Streamlit + Plotly (`streamlit run app.py`), dùng chung tầng phân tích và suy luận của `src/task6/`. |
| `.streamlit/config.toml` | Cấu hình giao diện sáng (Light theme) cho phiên bản Streamlit. |
| `requirements_task6.txt` | Danh sách thư viện chạy đầy đủ Task 5 và Task 6 (bổ sung `streamlit`, `plotly`, `fastapi`, `uvicorn`, `httpx` mà không thay đổi `requirements.txt` gốc). |

### Mã nguồn ứng dụng (`src/task6/`)
| Đường dẫn | Vai trò |
|---|---|
| `src/task6/__init__.py` | Khởi tạo gói `src.task6`. |
| `src/task6/styles.py` | Định dạng giao diện cho phiên bản Streamlit (thẻ KPI, thanh điều hướng, thẻ kỹ năng, thanh kết luận hành động). |
| `src/task6/data_service.py` | Nạp 14 bảng tổng hợp từ `outputs/task5/tables/*.csv`, lọc chuỗi thời gian 7 tuần đồng bộ (`core_7w_sync`), đồng bộ bộ lọc toàn cục, trích xuất `te_maps` (`role_group × company_type`) và tổng hợp drill-down theo loại công ty. |
| `src/task6/skill_analytics.py` | Danh mục 169 kỹ năng chuẩn hóa, tính **Chỉ số Khan hiếm Kỹ năng (`Skill Scarcity Index`)** & phân loại 4 góc phần tư, dựng mạng liên kết kỹ năng, phân tích kỹ năng còn thiếu (`analyze_skill_gap`) và đánh giá cờ cảnh báo "Đòi hỏi cao" (`evaluate_over_demanding_flag`). |
| `src/task6/insights.py` | Sinh tự động 1 câu kết luận hành động (Actionable Takeaway) theo bộ lọc hiện tại và góc nhìn (`HR` / `Ứng viên`) cho từng biểu đồ. |
| `src/task6/api_server.py` | Backend FastAPI cung cấp REST API (`/api/health`, `/api/meta`, `/api/dashboard`, `/api/estimate/jd`, `/api/estimate/skills`) và phục vụ giao diện `web/`, xử lý stateless trên RAM. |
| `src/task6/predictor_wrapper.py` | Lớp bao gọi mô hình `SalaryIntervalPredictor` của Task 5 trên RAM, chuẩn hóa nhận diện tiêu đề/cấp bậc, đo độ trễ và kiểm tra phụ thuộc đầu vào. |
| `src/task6/charts.py` | Các hàm dựng biểu đồ tương tác Plotly cho phiên bản Streamlit (xu hướng, khu vực, ma trận khan hiếm kỹ năng, mạng kỹ năng, mặt bằng lương và so sánh loại công ty). |
| `src/task6/ui_dashboard_6a.py` | Giao diện phân hệ **Bản đồ Thị trường IT** trên Streamlit. |
| `src/task6/ui_estimator_6b.py` | Giao diện phân hệ **Định giá JD & Phân tích Kỹ năng** trên Streamlit. |

### Kiểm thử, đo hiệu năng và tài liệu
| Đường dẫn | Vai trò |
|---|---|
| `tests/test_task6.py` | Bộ kiểm thử tự động cho nạp dữ liệu, quy tắc ẩn ô `<5`, chuỗi 7 tuần đồng bộ, Chỉ số Khan hiếm kỹ năng, drill-down loại công ty, API FastAPI, biểu đồ Plotly và tính stateless của mô hình dự đoán. |
| `scripts/benchmark_task6b.py` | Script dòng lệnh đo độ trễ suy luận (`model_ms`, `total_ms`) trên 5 hồ sơ mẫu đại diện. |
| `README_TASK6.md` | Hướng dẫn cài đặt, khởi chạy nhanh và tổng quan kiến trúc Task 6. |
| `docs/HUONG_DAN_SU_DUNG_WEB.md` | Tài liệu hướng dẫn sử dụng chi tiết từng màn hình, bộ lọc và cách đọc kết quả trên web. |
| `docs/task6b_user_testing_protocol.md` | Quy trình và biểu mẫu thử nghiệm với 5–10 sinh viên, ghi nhận thời gian phản hồi và mức độ hữu ích. |
| `MODIFIED.md` | Tài liệu tổng hợp phạm vi mã nguồn Task 6. |
