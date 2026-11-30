# Hướng dẫn Sử dụng Ứng dụng Web — Thị trường Tuyển dụng IT Việt Nam

> **Dự án:** IT4930 — Khoa học Dữ liệu (Nhóm 10)  
> **Nền tảng:** Streamlit + Plotly  
> **Địa chỉ truy cập khi chạy cục bộ:** `http://localhost:8501`

---

## 1. Chuẩn bị và Khởi chạy ứng dụng

Mở Terminal / PowerShell tại thư mục gốc của dự án và thực hiện:

```powershell
# Tạo môi trường ảo (khuyến nghị Python 3.11 hoặc 3.12)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Cài đặt đầy đủ thư viện cho ứng dụng web và mô hình dự đoán
pip install -r requirements_task6.txt

# Khởi chạy ứng dụng
streamlit run app.py
```

*(Trên macOS/Linux, thay lệnh kích hoạt bằng `source .venv/bin/activate`.)*

Sau khi chạy lệnh `streamlit run app.py`, trình duyệt sẽ tự động mở tại `http://localhost:8501`.

---

## 2. Chuyển đổi giữa 2 phân hệ chính

Ngay ở phần trên cùng của trang chính là thanh điều hướng gồm 2 phân hệ:

- **`🗺️ Bản đồ Thị trường IT`**: Khám phá bức tranh tổng quan về nhu cầu tuyển dụng, khu vực, kỹ năng, mặt bằng lương và so sánh loại hình công ty.
- **`🎯 Định giá JD & Phân tích Kỹ năng`**: Dán nội dung JD tuyển dụng hoặc chọn bộ kỹ năng cá nhân để ước lượng khoảng lương, kiểm tra kỹ năng còn thiếu và nhận diện JD đòi hỏi vượt chuẩn.

---

## 3. Hướng dẫn Phân hệ 1 — `🗺️ Bản đồ Thị trường IT`

### 3.1. Bộ lọc thị trường (Thanh bên trái — Sidebar)
Các bộ lọc áp dụng trực tiếp lên các thẻ chỉ số tổng quan và biểu đồ liên quan:
- **Nhóm vị trí:** Chọn một hoặc nhiều nhóm vị trí IT (để trống để xem toàn bộ 17 nhóm).
- **Cấp bậc:** Lọc từ *Intern*, *Fresher*, *Junior*, *Middle*, *Senior*, *Lead*, *Manager*, *Director*.
- **Thành phố / Khu vực:** *Hồ Chí Minh*, *Hà Nội*, *Đà Nẵng*, *Tỉnh khác / nhiều tỉnh*.
- **Nền tảng tuyển dụng:** *ITviec*, *VietnamWorks*, *CareerViet*, *TopDev*.
- **Khung thời gian đồng bộ (7 tuần):** Bật mặc định để phân tích trong giai đoạn cả 4 nền tảng được thu thập đồng bộ; tắt nếu muốn xem toàn bộ chuỗi thời gian mở rộng.

### 3.2. Hàng chỉ số tổng quan (4 thẻ KPI)
- **Tổng tin IT hợp lệ:** Tổng quy mô bộ dữ liệu tin tuyển dụng IT đã làm sạch (`2.686` tin).
- **Tin khớp bộ lọc (ô ≥5):** Số tin công khai khớp bộ lọc hiện tại, kèm số lượng ô `<5` tin đã được ẩn để đảm bảo độ tin cậy thống kê.
- **Tin có mức lương:** Số tin có công khai lương chuẩn hóa khớp bộ lọc hiện tại.
- **Lương trung vị:** Mức lương trung vị (triệu VND/tháng) của tập tin đang lọc.

### 3.3. Nội dung 5 tab chuyên đề
1. **`📈 Xu hướng tuyển dụng`**
   - Chuyển đổi xem số lượng tin **Theo tuần** hoặc **Theo ngày** phân tách theo từng nền tảng.
   - Xem biểu đồ xu hướng tăng/giảm theo nhóm vị trí trên khung **7 tuần đồng bộ (4 nền tảng)** hoặc **10 tuần mở rộng (ITviec & VietnamWorks)**.
   - Tra cứu bảng **Dự báo nhu cầu tuần tới** kèm khoảng tin cậy 80%.
2. **`🏙️ Khu vực & Nhu cầu`**
   - Biểu đồ phân bố nhu cầu theo khu vực và bản đồ nhiệt **Vị trí × Khu vực** (các tổ hợp dưới 5 tin hiển thị `<5`).
   - Mở mục **Xem bảng chi tiết nhu cầu theo Vị trí × Cấp bậc × Khu vực** để tra cứu tỷ trọng và chỉ số tập trung địa lý (Location Quotient — LQ).
3. **`🔥 Kỹ năng nổi bật`**
   - Xếp hạng Top kỹ năng (tùy chỉnh từ 10 đến 35 kỹ năng) theo **Tầm quan trọng tới mức lương (SHAP)** hoặc **Mức chênh lệch lương tham chiếu (%)**, hỗ trợ lọc theo nhóm công nghệ.
   - Khám phá **Mạng liên kết kỹ năng** với thanh trượt điều chỉnh số lượng nút hiển thị (20–60 kỹ năng).
4. **`💰 Mặt bằng lương`**
   - Bản đồ nhiệt lương trung vị theo **Vị trí × Cấp bậc** (ẩn ô dưới 5 tin).
   - Hai biểu đồ phân phối lương (Boxplot) theo **Cấp bậc** và **Khu vực**.
   - Mở mục **Xem bảng chi tiết mức lương & khoảng dự đoán [P10 – P50 – P90]** để đối chiếu lương thực tế với khoảng dự đoán của mô hình.
5. **`🏢 Loại công ty`**
   - Biểu đồ và bảng so sánh mặt bằng lương thực tế, trung vị dự đoán `P50`, sai số trung bình MAE và độ phủ khoảng 80% giữa các nhóm doanh nghiệp (*Product*, *Outsourcing*, *Startup*, *Ngân hàng/Tài chính*, *Headhunt*, *Ngoài IT*).

---

## 4. Hướng dẫn Phân hệ 2 — `🎯 Định giá JD & Phân tích Kỹ năng`

> **Quy ước bảo mật:** Toàn bộ nội dung JD và danh sách kỹ năng do người dùng nhập chỉ được xử lý tạm thời trên RAM trong phiên hiện tại, không lưu xuống tệp hoặc cơ sở dữ liệu.

Phân hệ này gồm 2 tab nhập liệu:

### 4.1. Tab `📝 Phân tích từ JD`
Phù hợp khi cần định giá nhanh một tin tuyển dụng thực tế (tiếng Việt hoặc tiếng Anh):
1. Có thể chọn nhanh một trong 3 mẫu tại ô **Chọn nhanh JD mẫu** để trải nghiệm ngay, hoặc bấm **🧹 Xóa nội dung** để nhập mới.
2. Nhập **Tiêu đề công việc (tùy chọn)** và dán nội dung mô tả vào ô **Nội dung mô tả công việc (JD)**.
3. Tùy chọn bổ sung ngữ cảnh ở hàng bên dưới: **Khu vực** (mặc định tự nhận diện từ JD), **Nền tảng tham chiếu**, **Loại công ty**, và **Lương JD đề xuất (tr VND)** (nhập `0` nếu tin ẩn lương).
4. Bấm **`🚀 Dự đoán lương & Phân tích JD`**.

### 4.2. Tab `🛠️ Ước lượng từ danh sách kỹ năng`
Phù hợp khi ứng viên hoặc sinh viên muốn tự ước lượng mức lương và kiểm tra độ phủ kỹ năng theo hồ sơ cá nhân:
1. Chọn các thông tin hồ sơ: **Nhóm vị trí**, **Cấp bậc**, **Số năm kinh nghiệm**, **Khu vực làm việc**, **Hình thức làm việc**, **Loại công ty**, và **Lương kỳ vọng** (nhập `0` nếu bỏ qua).
2. Chọn kỹ năng tại ô **Chọn các kỹ năng hiện có** (hỗ trợ tìm nhanh trong 169 kỹ năng chuẩn hóa) và có thể nhập thêm tại ô **Bổ sung kỹ năng khác (cách nhau bởi dấu phẩy)**.
3. Bấm **`✨ Ước lượng lương & Kiểm tra kỹ năng`**.

### 4.3. Cách đọc kết quả ước lượng & chẩn đoán
- **4 thẻ chỉ số chính:**
  - **Cận dưới (P10)**, **Trung vị dự kiến (P50)**, **Cận trên (P90)** (đơn vị: triệu VND/tháng) biểu diễn khoảng lương dự kiến 80% của thị trường.
  - **Độ tin cậy:** Phản ánh mức độ đầy đủ dữ liệu huấn luyện ở phân khúc tương ứng.
  - Dòng tóm tắt ngay dưới 4 thẻ hiển thị cấu hình hồ sơ đã nhận diện và **Thời gian xử lý (ms)**.
- **Đánh giá mức độ yêu cầu (Cờ cảnh báo):**
  - *Hợp lý* (xanh lá), *Cảnh báo nhẹ* (vàng), hoặc *Đòi hỏi cao* (đỏ) kèm điểm rủi ro `/100` và giải thích từng nguyên nhân cụ thể (ví dụ: yêu cầu quá nhiều kỹ năng/mảng so với cấp bậc, số năm kinh nghiệm lệch cấp bậc, hoặc mức lương đề xuất thấp hơn ngưỡng thị trường).
- **2 biểu đồ trực quan:**
  - *Khoảng lương dự kiến `[P10 – P50 – P90]`*: Hiển thị dải lương cùng vạch đối chiếu mức lương đề xuất và mốc tham chiếu ITviec (nếu có).
  - *Các yếu tố kéo tăng / giảm lương mạnh nhất*: Minh họa đóng góp theo chiều tăng (xanh lá) và giảm (cam) của từng đặc trưng.
- **Phân tích kỹ năng (3 cột):**
  - **Độ phủ kỹ năng cốt lõi (%)** và các thẻ **Kỹ năng đã khớp** (màu xanh lá).
  - **Kỹ năng cốt lõi còn thiếu** cần ưu tiên bổ sung (màu cam), kèm tín hiệu chênh lệch lương tham chiếu (%).
  - **Kỹ năng nâng cao gợi ý** giúp mở rộng trần thu nhập (màu xanh dương).

---

## 5. Một số lưu ý khi sử dụng và cài đặt

- **Thông báo thiếu `lightgbm` ở phân hệ Định giá JD:** Mô hình lương tại `outputs/task5/models/salary_model_bundle.joblib` yêu cầu thư viện `lightgbm`. Nếu môi trường đang dùng phiên bản Python mới chưa có bản cài sẵn (như Python 3.14), hãy tạo môi trường ảo với Python 3.11 hoặc 3.12 rồi cài lại bằng `pip install -r requirements_task6.txt`.
- **Áp dụng cấu hình giao diện:** Nếu có thay đổi file `.streamlit/config.toml`, cần khởi động lại lệnh `streamlit run app.py` để cấu hình mới có hiệu lực.
- **Bộ lọc không trả về dữ liệu lương:** Khi kết hợp đồng thời nhiều điều kiện lọc hẹp ở Sidebar, một số phân khúc có thể không có tin công khai lương. Hãy bỏ bớt điều kiện lọc để xem dữ liệu tổng quan hơn.
