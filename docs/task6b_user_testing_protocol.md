# Quy trình Thử nghiệm Người dùng & Đo Thời gian Phản hồi (Task 6b)

Tài liệu hướng dẫn thực hiện buổi thử nghiệm thực tế cho phân hệ **Định giá JD & Phân tích Kỹ năng** với **5–10 sinh viên**, đồng thời ghi nhận thời gian phản hồi và mức độ hữu ích của các gợi ý kỹ năng/cảnh báo.

---

## 1. Chuẩn bị trước buổi thử nghiệm

1. Khởi chạy ứng dụng web từ thư mục gốc dự án:
   ```bash
   streamlit run app.py
   ```
2. Trên thanh điều hướng đầu trang, chọn phân hệ **`🎯 Định giá JD & Phân tích Kỹ năng`**.
3. Trao đổi rõ với người tham gia về quy ước bảo mật: toàn bộ văn bản JD và danh sách kỹ năng chỉ được xử lý tạm thời trên RAM trong phiên làm việc, **không lưu vào tệp hay cơ sở dữ liệu**.

---

## 2. Kịch bản thử nghiệm cho từng sinh viên (5–10 người)

Mỗi người tham gia thực hiện 2 tác vụ chính:

- **Tác vụ 1 — Phân tích từ JD (`📝 Phân tích từ JD`):**
  - Dán 1 tin tuyển dụng thực tế mà sinh viên quan tâm (hoặc sử dụng 1 trong 3 JD mẫu có sẵn), nhập mức lương đề xuất (nếu tin có công khai) và bấm **`🚀 Dự đoán lương & Phân tích JD`**.
- **Tác vụ 2 — Ước lượng từ danh sách kỹ năng (`🛠️ Ước lượng từ danh sách kỹ năng`):**
  - Chọn nhóm vị trí mục tiêu, cấp bậc (*Intern*, *Fresher*, *Junior*…), số năm kinh nghiệm, khu vực và các kỹ năng hiện có, sau đó bấm **`✨ Ước lượng lương & Kiểm tra kỹ năng`**.
- **Ghi nhận kết quả & độ trễ:**
  - Đọc giá trị **Thời gian xử lý (ms)** ngay tại dòng tóm tắt hồ sơ bên dưới 4 thẻ KPI (`P10`, `P50`, `P90`, `Độ tin cậy`).
  - Ghi nhận đánh giá của sinh viên về khoảng lương dự kiến, danh sách kỹ năng cốt lõi còn thiếu, cảnh báo "Đòi hỏi cao" (nếu có) và mức độ dễ sử dụng.

---

## 3. Biểu mẫu tổng hợp kết quả thử nghiệm

| STT | Mã SV (Ẩn danh) | Chế độ thử | Vị trí / Cấp bậc | Thời gian xử lý (ms) | Khoảng P10–P50–P90 (tr) | Gợi ý kỹ năng hợp lý? (1–5) | Dễ sử dụng? (1–5) | Nhận xét / Đề xuất |
|---|---|---|---|---:|---|---:|---:|---|
| 1 | SV-01 | JD + Kỹ năng | | | | | | |
| 2 | SV-02 | JD + Kỹ năng | | | | | | |
| 3 | SV-03 | JD + Kỹ năng | | | | | | |
| 4 | SV-04 | JD + Kỹ năng | | | | | | |
| 5 | SV-05 | JD + Kỹ năng | | | | | | |
| 6 | SV-06 | *(tùy chọn)* | | | | | | |
| 7 | SV-07 | *(tùy chọn)* | | | | | | |
| 8 | SV-08 | *(tùy chọn)* | | | | | | |

---

## 4. Đo kiểm độ trễ tự động qua dòng lệnh (Benchmark)

Ngoài việc ghi nhận trực tiếp trên giao diện web, nhóm có thể chạy kịch bản đo độ trễ tự động trên 5 hồ sơ đại diện (không ghi tệp ra đĩa) bằng lệnh:

```bash
python scripts/benchmark_task6b.py
```
