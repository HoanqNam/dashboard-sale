# DashBoard Sale (bản công khai)

Trang tĩnh hiển thị số liệu chat khách hàng. Số điện thoại khách đã được ẩn.

- `index.html`, `app.js`, `dash-lite.js`, `style.css`, `d3.min.js`: giao diện và phần tính số liệu.
- `data.json`: dữ liệu đã lọc (không có SĐT, không có nội dung chat). Được tạo lại sau mỗi lần cập nhật dữ liệu.
- `tools/build_data.py`: tạo `data.json` từ dữ liệu Google Sheet.

Chạy thử trên máy: `python3 -m http.server` rồi mở http://localhost:8000
