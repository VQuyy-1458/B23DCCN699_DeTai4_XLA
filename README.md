# Nét Mực
Đề tài 4 · Xây dựng phần mềm chuyển ảnh thành tranh vẽ. Ứng dụng chạy tại localhost, dùng Python, NumPy, Pillow, Flask và pydicom. Các phép lọc được cài trong engine.py. Không sử dụng OpenCV.

## Khởi động
Trên máy đã chuẩn bị, nhấp **Mo-NetMuc.cmd** rồi mở địa chỉ hiển thị. Trên máy khác, cài Python 3.12, chạy `python -m pip install -r requirements.txt` và `python app.py`. Mở http://127.0.0.1:8765. Dừng server bằng Ctrl+C trong cửa sổ chạy.

## Tổng hợp ba bài tham khảo
| Bài mẫu | Điểm đáng học | Cách áp dụng trong Nét Mực |
|---|---|---|
| B23DCCN029 – SketchLab | Tách primitive, pipeline và dịch vụ xuất ảnh. Preview nhỏ nhưng xuất từ ảnh gốc. | Tách engine khỏi HTTP, luôn gửi lại ảnh nguồn khi xuất, so sánh hai khung cùng tỷ lệ. |
| B23DCCN032 – XuLyAnhBTL | So sánh các bộ dò biên, XDoG, lọc giữ biên và kiểm chứng trên các nhóm ảnh. | Một chế độ XDoG có thể xem riêng nét biên. Test đáp ứng Sobel và khả năng giữ biên của bilateral. |
| B23DCCN060 – Artistic Image Converter | Màu nước, phối màu và nhập DICOM. | Màu nước kết hợp bilateral với Gaussian. Đọc DICOM đơn sắc một khung và xử lý MONOCHROME1. |

Ba bài được dùng làm tài liệu tham khảo về chức năng và cách tổ chức. Mã xử lý, giao diện và ảnh mô phỏng trong bản này được viết riêng.

## Thuật toán
- Chuyển mức xám theo Y = 0,299R + 0,587G + 0,114B. Trên ảnh đã chuẩn hóa, Gaussian tách thành hai lượt tích chập một chiều, bán kính bằng ceil(3σ).
- Chì graphite sử dụng color dodge giữa mức xám và nền làm mịn, sau đó làm đậm nét Sobel. Tham số σ điều chỉnh tỷ lệ chi tiết.
- Mực XDoG dùng hai ảnh Gaussian ở σ và 1,6σ. Hiệu có trọng số khuếch đại biên. Ngưỡng mềm tanh tạo vùng mực liên tục.
- Hoạt hình lọc bilateral trên ba kênh, lượng tử hóa bảng màu và nhấn viền Sobel. Màu nước thêm Gaussian, nâng nền sáng và phối nét nhẹ hơn.
- Cường độ trộn ảnh gốc với kết quả. Các khung trung gian hiển thị ảnh xám, ảnh sau làm mịn hoặc nét biên trước bước phối cuối.

## Nghiệm thu
1. Chọn phong cảnh, so sánh chì graphite với mực XDoG. Kéo cường độ về 0 để đối chiếu với ảnh gốc.
2. Chọn bo mạch và chế độ hoạt hình. Xem bước sau làm mịn rồi chuyển sang nét biên để kiểm tra đường dẫn mạch.
3. Mở static/phantom.dcm. So sánh các vùng sáng tối. Đây là dữ liệu mô phỏng dùng cho minh họa thuật toán.
4. Mở ảnh lớn hơn 1000 px. Đổi PNG/JPEG, xuất tranh và so kích thước với ảnh nguồn. Bản xem trước tính trên ảnh thu nhỏ nên mật độ nét có thể khác bản xuất.
5. Chạy `python -m unittest -v test_project`. Các phép kiểm thử bao gồm bất biến trên ảnh phẳng, bảo toàn biên bậc thang, ba nhóm ảnh, bốn phong cách, tệp lỗi, kích thước và định dạng xuất.
6. Mở **So sánh bộ lọc · Xem vùng ảnh ở 100%**. Bấm lên ảnh để so cùng một vùng ở kích thước gốc trong bốn khung. Khung tranh dùng phong cách và cường độ hiện tại. Hai bộ lọc so sánh dùng cùng σ không gian từ thanh **Độ mịn**, cùng bán kính ceil(3σ), và bilateral dùng thêm σ mức màu bằng 0,09 trên thang 0–1.
7. Chọn **Phantom có nhiễu cố định** để lặp lại phép đo trên cùng một ảnh. Ảnh chuẩn gồm hai mức xám 70 và 175, thêm nhiễu Gaussian với độ lệch chuẩn 9 và hạt giống 42. Trong vùng phẳng, độ lệch chuẩn của sai số càng thấp thì nhiễu còn lại càng ít. Tại ranh giới, độ tương phản càng gần mức chuẩn 105 thì biên được giữ càng tốt. Thời gian chỉ tính bước lọc trên vùng có lề và có thể thay đổi giữa các lần chạy.

## Giới hạn
Ảnh tối đa 10 triệu pixel, yêu cầu HTTP tối đa 32 MiB. DICOM đơn sắc một khung, dữ liệu nén có thể cần thêm bộ giải mã. Ảnh DICOM và ảnh 16-bit được ánh xạ về 8-bit để tạo tranh. Lọc bilateral trên ảnh độ phân giải cao chậm hơn Gaussian. Ảnh mẫu được sinh từ make_samples.py.
