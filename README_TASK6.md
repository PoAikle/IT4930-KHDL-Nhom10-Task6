# Ứng dụng Web Phân tích Thị trường IT & Định giá JD (Task 6 — Nhóm 10)

Ứng dụng web tương tác kế thừa trực tiếp các bảng tổng hợp và mô hình dự đoán khoảng lương từ **Task 5** (`outputs/task5/`), hỗ trợ hai giao diện dùng chung một tầng xử lý dữ liệu và suy luận trên RAM:
- **Giao diện Web FastAPI + Apache ECharts (`web_app.py`)**: Bố cục báo cáo dữ liệu trực quan, phản hồi nhanh, hỗ trợ chuyển đổi góc nhìn *HR / Tuyển dụng* và *Ứng viên*.
- **Giao diện Streamlit + Plotly (`app.py`)**: Phiên bản Streamlit bám sát yêu cầu trình bày Task 6a/6b.

Toàn bộ mã nguồn, cấu hình và tài liệu của Task 6 được tổ chức tách riêng nhằm bảo toàn nguyên trạng nhánh Task 5.

---

## 1. Cài đặt và Khởi chạy nhanh

> **Yêu cầu môi trường:** Khuyến nghị **Python 3.11 hoặc 3.12** (đảm bảo đầy đủ bản cài đặt dựng sẵn cho `lightgbm` và `shap`).

### Bước 1: Tạo môi trường ảo và cài đặt thư viện

Tại thư mục gốc của dự án:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements_task6.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements_task6.txt
```

### Bước 2: Khởi chạy ứng dụng web

**Lựa chọn 1 — Giao diện Web FastAPI + Apache ECharts:**
```bash
python web_app.py
```
Mở trình duyệt tại `http://127.0.0.1:8000` (hoặc chạy ở chế độ tự nạp lại khi phát triển: `uvicorn web_app:app --reload`).

**Lựa chọn 2 — Giao diện Streamlit + Plotly:**
```bash
streamlit run app.py
```
Trình duyệt sẽ tự động mở tại địa chỉ `http://localhost:8501`.

### Bước 3: Kiểm thử tự động và đo độ trễ suy luận

```bash
pytest -v tests/test_task6.py
python scripts/benchmark_task6b.py
```

---

## 2. Tổng quan chức năng

Ứng dụng gồm 2 phân hệ chính, chuyển đổi trực tiếp qua thanh điều hướng ở đầu trang:

### Phân hệ 1 — `Bản đồ Thị trường IT` (Task 6a)
- **Bộ lọc toàn cục đồng bộ:** Lọc theo *Nhóm vị trí*, *Cấp bậc*, *Thành phố / Khu vực*, *Loại công ty* (`Product`, `Outsourcing`, `Startup`, `Ngân hàng/Tài chính`, `Headhunt`, `Ngoài IT`), *Nền tảng tuyển dụng* (`ITviec`, `VietnamWorks`, `CareerViet`, `TopDev`) và *Khung thời gian đồng bộ (7 tuần)*. Các bảng không có chiều lọc trực tiếp sẽ tự động nhấn mạnh (highlight) hoặc hiển thị mốc tham chiếu theo đúng nhóm đang chọn.
- **Chuyển đổi góc nhìn (`HR / Tuyển dụng` ↔ `Ứng viên`):** Tự động điều chỉnh thanh tóm tắt đầu trang, nhãn phân nhóm kỹ năng và câu kết luận hành động (Actionable Takeaway) ngay bên dưới từng biểu đồ theo đúng bộ lọc hiện tại.
- **5 nhóm chuyên đề tương tác:**
  1. **Xu hướng & Dự báo:** Diễn biến số lượng tin theo tuần/ngày và nền tảng, kiểm định xu hướng tăng/giảm theo vị trí (7 tuần và 10 tuần mở rộng) và dự báo nhu cầu tuần tới kèm khoảng tin cậy 80%.
  2. **Khu vực & Nhu cầu:** Phân bố tin tuyển dụng theo khu vực và bản đồ nhiệt `Vị trí × Khu vực` (ẩn các ô `<5` tin theo quy ước thống kê của nhóm), kèm chỉ số tập trung địa lý `LQ`.
  3. **Kỹ năng & Độ khan hiếm:** Xếp hạng 169 kỹ năng theo Chỉ số Khan hiếm (`Skill Scarcity Index` kết hợp nhu cầu, Ridge % và SHAP), biểu đồ **Ma trận 4 góc phần tư Nhu cầu × Độ khan hiếm**, và đồ thị **Mạng liên kết kỹ năng**.
  4. **Mặt bằng lương:** Bản đồ nhiệt lương trung vị `Vị trí × Cấp bậc` (ẩn ô `<5` tin), biểu đồ phân phối lương theo cấp bậc/khu vực (kèm đường tham chiếu loại công ty khi lọc) và bảng đối chiếu khoảng dự đoán `[P10 – P50 – P90]`.
  5. **Loại công ty (Drill-down):** So sánh mặt bằng lương thực tế và dự đoán `P50`, phân tích sai số `MAE` và độ rộng khoảng 80%, ma trận tham chiếu `Vị trí × Loại công ty`, và mô phỏng đối chứng trực tiếp từ mô hình Task 5 cho từng loại hình doanh nghiệp.

### Phân hệ 2 — `Định giá JD & Phân tích Kỹ năng` (Task 6b)
- **2 chế độ đầu vào:**
  1. **Phân tích từ JD:** Dán trực tiếp mô tả công việc (tiếng Việt hoặc tiếng Anh) hoặc chọn nhanh 3 JD mẫu có sẵn.
  2. **Ước lượng từ danh sách kỹ năng:** Chọn nhóm vị trí, cấp bậc, số năm kinh nghiệm, khu vực, hình thức làm việc, loại công ty và bộ kỹ năng hiện có (từ danh mục 169 kỹ năng chuẩn hóa hoặc nhập bổ sung).
- **Kết quả chẩn đoán trả về tức thời:**
  - **Khoảng lương dự kiến `[P10 – P50 – P90]`** kèm độ tin cậy, thời gian xử lý (`ms`), mốc tham chiếu thị trường và biểu đồ các yếu tố kéo tăng/giảm lương mạnh nhất (TreeSHAP).
  - **Phân tích kỹ năng còn thiếu:** Tỷ lệ phủ kỹ năng cốt lõi, nhóm kỹ năng đã khớp, kỹ năng cốt lõi cần bổ sung và kỹ năng nâng cao gợi ý.
  - **Cảnh báo JD "Đòi hỏi cao":** Đánh giá đa tiêu chí dựa trên mật độ kỹ năng theo cấp bậc, số năm kinh nghiệm, phạm vi đa mảng và mức lương đề xuất so với thị trường.
- **Nguyên tắc xử lý dữ liệu (Stateless):** Nội dung JD và danh sách kỹ năng chỉ được xử lý tạm thời trên RAM trong phiên làm việc, không ghi tệp và không lưu vào cơ sở dữ liệu hay bộ nhớ trình duyệt.

---

## 3. Tài liệu liên quan

| Tài liệu | Nội dung |
|---|---|
| `docs/HUONG_DAN_SU_DUNG_WEB.md` | Hướng dẫn sử dụng chi tiết từng màn hình, bộ lọc và cách đọc kết quả trên web. |
| `docs/task6b_user_testing_protocol.md` | Quy trình và biểu mẫu thử nghiệm người dùng (5–10 sinh viên) kèm đo thời gian phản hồi. |
| `MODIFIED.md` | Danh sách đầy đủ các file của Task 6 và phạm vi giữ nguyên của nhánh Task 5. |
