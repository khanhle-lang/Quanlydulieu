# Hệ thống quản lý công ty

Ứng dụng desktop quản lý nhân viên, phòng ban, chấm công, nghỉ phép, tiền lương và dashboard; giao diện dùng Tkinter có sẵn trong Python, dữ liệu lưu trong SQLite. CLI cũ vẫn có thể chạy bằng `python -m company_management.cli.app`.

## Yêu cầu và chạy
- Python 3.11 trở lên; không cần cài thư viện ngoài.
- Chạy tại thư mục dự án: `python main.py`. CSDL tự tạo ở `data/company.db`.
- Cửa sổ desktop mở khi chạy `python main.py`; dùng thanh điều hướng bên trái. Ngày sinh hoạt nhập dạng `DD/MM/YYYY`, kỳ lương `YYYY-MM`, tiền nhập là VND nguyên. Chạy trên Python cài kèm Tkinter (thường đã có trên Windows).

## Chạy kiểm thử
`python -m unittest discover -s tests -v`

## Cấu trúc
- `main.py`: điểm khởi chạy.
- `company_management/database.py`: schema, kết nối SQLite, bật khóa ngoại.
- `company_management/services.py`: thao tác nghiệp vụ và xác thực.
- `company_management/gui.py`: giao diện desktop Tkinter.
- `company_management/cli/app.py`: giao diện dòng lệnh thay thế.
- `tests/`: kiểm thử dùng CSDL tạm.
- `data/`: dữ liệu ứng dụng.

## Thiết kế dữ liệu
SQLite gồm `departments`, `employees`, `attendance`, `leaves`, `salaries`. Khóa ngoại liên kết nhân viên với phòng ban và các hồ sơ nghiệp vụ; mã nhân viên/phòng ban và kỳ lương theo nhân viên là duy nhất. Tiền lưu dạng số nguyên VND, không dùng số thực. Ngày giờ ISO 8601.

## Nghiệp vụ
- Mã nhân viên và phòng ban không trùng; không xóa phòng ban đang có nhân viên.
- Nhân viên inactive không được chấm công; mỗi ngày chỉ một lần check-in, check-out cần có check-in.
- Đơn nghỉ phải có khoảng ngày hợp lệ; đơn pending/approved không được chồng lấn; chỉ đơn pending được duyệt, từ chối hoặc hủy.
- Lương ròng = lương cơ bản + thưởng - khấu trừ; không tạo hai bản ghi cùng nhân viên/kỳ.

Một số màn hình quản trị chi tiết (như sửa toàn bộ thông tin phòng ban, đánh dấu lương đã trả và lọc báo cáo nâng cao) chưa có trong MVP.
