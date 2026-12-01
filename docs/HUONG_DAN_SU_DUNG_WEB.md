# Hướng dẫn Sử dụng Ứng dụng Web — Thị trường Tuyển dụng IT Việt Nam

> **Dự án:** IT4930 — Khoa học Dữ liệu (Nhóm 10)  
> **Giao diện hỗ trợ:** FastAPI + Apache ECharts (`http://127.0.0.1:8000`) và Streamlit + Plotly (`http://localhost:8501`)

---

## 1. Chuẩn bị và Khởi chạy ứng dụng

Mở Terminal / PowerShell tại thư mục gốc của dự án và thực hiện:

```powershell
# Tạo môi trường ảo (khuyến nghị Python 3.11 hoặc 3.12)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Cài đặt đầy đủ thư viện cho ứng dụng web và mô hình dự đoán
pip install -r requirements_task6.txt
```

*(Trên macOS/Linux, thay lệnh kích hoạt bằng `source .venv/bin/activate`.)*

Chọn một trong hai giao diện để khởi chạy:

```powershell
# Giao diện Web FastAPI + Apache ECharts -> mở http://127.0.0.1:8000
python web_app.py

# Hoặc giao diện Streamlit + Plotly -> mở http://localhost:8501
streamlit run app.py
```

---

## 2. Điều hướng và chuyển đổi góc nhìn

Ở phần đầu trang có hai thành phần điều khiển chính:

- **Chuyển đổi phân hệ:**
  - **`Bản đồ Thị trường`**: Phân tích xu hướng tuyển dụng, khu vực, kỹ năng, mặt bằng lương và so sánh loại công ty.
  - **`Định giá JD & Kỹ năng`**: Dán JD tuyển dụng hoặc chọn bộ kỹ năng cá nhân để ước lượng khoảng lương `[P10 – P50 – P90]`, kiểm tra kỹ năng còn thiếu và đánh giá cờ "Đòi hỏi cao".
- **Chuyển đổi góc nhìn (`HR / Tuyển dụng` ↔ `Ứng viên`):**
  - Cập nhật tức thời thanh tóm tắt hành động đầu trang, nhãn thẻ chỉ số kỹ năng, phân nhóm 4 góc phần tư trên ma trận kỹ năng và toàn bộ dòng **kết luận hành động (Actionable Takeaway)** dưới từng biểu đồ.

---

## 3. Hướng dẫn Phân hệ 1 — `Bản đồ Thị trường IT`

### 3.1. Bộ lọc toàn cục đồng bộ
Các bộ lọc áp dụng xuyên suốt trên toàn bộ KPI và 5 chuyên đề (lọc trực tiếp với các bảng có chiều tương ứng, đồng thời tự động highlight hoặc bổ sung mốc tham chiếu đối với các bảng tổng hợp):
- **Nhóm vị trí:** Chọn một hoặc nhiều nhóm vị trí IT (để trống để xem toàn bộ 17 nhóm).
- **Cấp bậc:** *Intern*, *Fresher*, *Junior*, *Middle*, *Senior*, *Lead*, *Manager*, *Director*.
- **Thành phố / Khu vực:** *Hồ Chí Minh*, *Hà Nội*, *Đà Nẵng*, *Tỉnh khác / nhiều tỉnh*.
- **Loại công ty:** *Product*, *Outsourcing*, *Startup*, *Ngân hàng/Tài chính*, *Headhunt*, *Ngoài IT* (và *Chưa xác định*).
- **Nền tảng tuyển dụng:** *ITviec*, *VietnamWorks*, *CareerViet*, *TopDev*.
- **Khung thời gian đồng bộ (7 tuần):** Bật mặc định để phân tích giai đoạn cả 4 nền tảng được thu thập đồng bộ (`07/09–25/10`); tắt nếu muốn xem toàn chuỗi thời gian mở rộng.

### 3.2. Dải chỉ số tổng quan (KPI)
- **Tổng tin IT hợp lệ:** Tổng quy mô bộ dữ liệu tin tuyển dụng IT đã làm sạch (`2.686` tin).
- **Tin khớp bộ lọc (ô ≥5):** Số tin công khai khớp bộ lọc hiện tại, kèm số lượng ô `<5` tin đã được ẩn để đảm bảo độ tin cậy thống kê.
- **Tin có mức lương:** Số tin có công khai lương chuẩn hóa khớp bộ lọc hiện tại.
- **Lương trung vị phân khúc:** Mức lương trung vị (triệu VND/tháng) so với mốc toàn thị trường (`35.0` tr/tháng).
- **Kỹ năng điểm nghẽn (HR) / Kỹ năng đòn bẩy lương (Ứng viên):** Số kỹ năng nằm ở góc phần tư nhu cầu cao × độ khan hiếm/giá trị cao.

### 3.3. Nội dung 5 chuyên đề phân tích
1. **Xu hướng & Dự báo**
   - Xem lượng tin tuyển dụng **Theo tuần** hoặc **Theo ngày** phân tách theo từng nền tảng.
   - Kiểm định xu hướng tăng/giảm theo nhóm vị trí trên khung **7 tuần đồng bộ (4 nền tảng)** hoặc **10 tuần mở rộng (ITviec & VietnamWorks)**, tự động đánh dấu (`★`) các vị trí đang lọc.
   - Biểu đồ và bảng **Dự báo nhu cầu tuần tiếp theo** kèm khoảng tin cậy 80%.
2. **Khu vực & Nhu cầu**
   - Phân bố nhu cầu công khai theo khu vực và bản đồ nhiệt **Vị trí × Khu vực** (các tổ hợp dưới 5 tin hiển thị `<5`).
   - Bảng chi tiết **Vị trí × Cấp bậc × Khu vực** kèm tỷ trọng và chỉ số tập trung địa lý (`LQ`).
3. **Kỹ năng & Độ khan hiếm**
   - **Ma trận 4 góc phần tư Nhu cầu × Độ khan hiếm (`Skill Scarcity Index`)**: Kết hợp tín hiệu nhu cầu, chênh lệch lương Ridge (%) và tầm quan trọng SHAP để nhận diện nhóm kỹ năng điểm nghẽn / đòn bẩy lương.
   - Xếp hạng Top kỹ năng (tùy chỉnh số lượng, tiêu chí sắp xếp và nhóm công nghệ) kèm bảng ưu tiên.
   - Đồ thị **Mạng liên kết kỹ năng** hỗ trợ lọc số nút và di chuột để xem cụm kỹ năng đi kèm.
4. **Mặt bằng lương**
   - Bản đồ nhiệt lương trung vị theo **Vị trí × Cấp bậc** (ẩn ô dưới 5 tin).
   - Biểu đồ phân phối lương (Boxplot) theo **Cấp bậc** và **Khu vực**, kèm đường tham chiếu loại công ty nếu người dùng đang lọc theo chiều Loại công ty.
   - Bảng mẫu đối chiếu lương thực tế và khoảng dự đoán `[P10 – P50 – P90]` của từng tin tuyển dụng. *(Lưu ý: bảng hiển thị từng tin đơn lẻ khác nhau về nền tảng và công ty nên mức dự đoán phản ánh đồng thời cả cấp bậc, kỹ năng và nguồn đăng.)*
5. **Loại công ty (Drill-down)**
   - So sánh trung vị lương thực tế với dự đoán `P50` giữa các loại doanh nghiệp (đường chuẩn 35.0 tr của toàn thị trường).
   - Biểu đồ sai số `MAE`, độ rộng khoảng 80% và độ phủ 80% theo từng loại hình.
   - **Mô phỏng đối chứng trực tiếp từ mô hình Task 5:** Cố định hồ sơ theo bộ lọc toàn cục để so sánh khoảng `[P10 – P50 – P90]` giữa cả 6 loại hình doanh nghiệp (bao gồm *Startup* kèm ghi chú mẫu OOF `<5`).
   - Ma trận tham chiếu **Vị trí × Loại công ty** trích từ bảng mã hóa mục tiêu của mô hình và bảng hồ sơ chi tiết từng loại hình.

---

## 4. Hướng dẫn Phân hệ 2 — `Định giá JD & Phân tích Kỹ năng`

> **Quy ước bảo mật:** Toàn bộ nội dung JD và danh sách kỹ năng do người dùng nhập chỉ được xử lý tạm thời trên RAM trong phiên hiện tại, không ghi xuống tệp, cơ sở dữ liệu hay bộ nhớ trình duyệt.

### 4.1. Chế độ `Phân tích từ JD`
1. Chọn nhanh một trong 3 JD mẫu có sẵn để kiểm thử hoặc nhập trực tiếp **Tiêu đề công việc** và **Nội dung JD** (tiếng Việt hoặc tiếng Anh).
2. Tùy chọn bổ sung ngữ cảnh: **Khu vực** (mặc định tự nhận diện từ JD), **Loại công ty**, **Nền tảng tham chiếu** và **Lương đề xuất (tr VND)** (bỏ trống hoặc nhập `0` nếu ẩn lương).
3. Bấm **Dự đoán lương & Phân tích JD**.

### 4.2. Chế độ `Ước lượng từ danh sách kỹ năng`
1. Chọn thông tin hồ sơ: **Nhóm vị trí**, **Cấp bậc**, **Số năm kinh nghiệm**, **Khu vực**, **Hình thức làm việc**, **Loại công ty** và **Lương kỳ vọng** (tùy chọn).
2. Tìm và chọn kỹ năng trong danh mục **169 kỹ năng chuẩn hóa**, có thể nhập bổ sung kỹ năng khác cách nhau bởi dấu phẩy.
3. Bấm **Ước lượng lương & Kiểm tra kỹ năng**.

### 4.3. Cách đọc kết quả chẩn đoán
- **4 thẻ chỉ số chính:** `P10`, `P50`, `P90` (triệu VND/tháng), **Độ tin cậy** và **Thời gian xử lý (ms)**.
- **Đánh giá mức độ yêu cầu (Cờ cảnh báo):** *Hợp lý*, *Cảnh báo nhẹ* hoặc *Đòi hỏi cao* kèm điểm rủi ro `/100` và giải thích chi tiết từng tiêu chí kích hoạt.
- **2 biểu đồ trực quan kèm kết luận hành động:** Khoảng lương dự kiến `[P10 – P50 – P90]` (có mốc đề xuất & tham chiếu ITviec) và các yếu tố kéo tăng/giảm lương mạnh nhất (TreeSHAP).
- **Phân tích kỹ năng (3 cột):** Độ phủ kỹ năng cốt lõi (%), kỹ năng đã khớp, kỹ năng cốt lõi còn thiếu cần ưu tiên và kỹ năng nâng cao gợi ý.

---

## 5. Một số lưu ý khi sử dụng và cài đặt

- **Thông báo thiếu `lightgbm` ở phân hệ Định giá JD:** Mô hình lương tại `outputs/task5/models/salary_model_bundle.joblib` yêu cầu thư viện `lightgbm`. Nếu môi trường gặp lỗi cài đặt, hãy dùng Python 3.11 hoặc 3.12 trong `.venv` rồi chạy `pip install -r requirements_task6.txt`.
- **Bộ lọc hẹp trả về 0 tin:** Khi kết hợp đồng thời nhiều điều kiện lọc hiếm (ví dụ vị trí ngách × cấp bậc cao × khu vực nhỏ), bảng dữ liệu công khai có thể không có ô đạt ngưỡng ≥5 tin. Hãy bấm **Đặt lại** hoặc nới rộng bộ lọc để xem bức tranh tổng quan hơn.
