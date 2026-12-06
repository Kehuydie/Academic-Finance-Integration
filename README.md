# Academic -- Finance Integration

Hệ thống mô phỏng tích hợp **Hệ thống Quản lý Học vụ (Academic)** với
**Hệ thống Quản lý Tài chính (Finance)** tại PTIT. Dự án minh họa quy
trình trao đổi dữ liệu đăng ký học phần và học phí thông qua XML, kiểm
tra dữ liệu bằng XSD và chuyển đổi dữ liệu bằng XSLT.

---

## 1. Giới thiệu

Trong môi trường đại học, dữ liệu đăng ký học phần thuộc hệ thống học
vụ, trong khi thông tin hóa đơn và thanh toán thuộc hệ thống tài chính.
Hai hệ thống cần trao đổi dữ liệu nhất quán để hạn chế sai lệch khi tính
và thu học phí.

Dự án xây dựng một ứng dụng web mô phỏng quy trình này:

1.  Sinh viên đăng ký học phần trên hệ thống Academic.
2.  Giảng viên hoặc quản trị viên duyệt đăng ký.
3.  Hệ thống tạo hóa đơn học phí tương ứng.
4.  Dữ liệu đăng ký được biểu diễn dưới dạng XML.
5.  XML được kiểm tra cấu trúc và dữ liệu theo Academic XSD.
6.  XSLT chuyển đổi XML Academic sang XML Finance.
7.  XML đầu ra tiếp tục được kiểm tra theo Finance XSD.
8.  Sinh viên theo dõi hóa đơn, thực hiện thanh toán mô phỏng và xem
    lịch sử giao dịch.

## 2. Công nghệ sử dụng

Thành phần Công nghệ

---

Backend Python, Flask
Cơ sở dữ liệu SQLite
Xử lý XML lxml
Kiểm tra dữ liệu XML Schema (XSD)
Chuyển đổi dữ liệu XSLT
Frontend HTML5, CSS3, JavaScript
Giao diện Bootstrap 5
Phiên đăng nhập Flask Session

## 3. Chức năng hệ thống

### 3.1. Quản trị viên (Admin)

- Xem trang tổng quan hệ thống.
- Quản lý tài khoản người dùng.
- Quản lý thông tin sinh viên và học phần.
- Theo dõi đăng ký học phần.
- Duyệt đăng ký và tạo hóa đơn học phí.
- Xem tổng quan tài chính: tổng hóa đơn, đã thu, còn phải thu, tỷ lệ
  thu và thống kê theo học kỳ.
- Tạo, kiểm tra và chuyển đổi dữ liệu XML.
- Chạy các trường hợp kiểm thử XML.
- Theo dõi lịch sử thao tác tích hợp.

### 3.2. Giảng viên (Teacher)

- Xem thông tin học phần và sinh viên.
- Theo dõi, duyệt đăng ký học phần.
- Tạo dữ liệu XML mẫu.
- Kiểm tra XML theo XSD.
- Chuyển đổi XML Academic sang Finance bằng XSLT.
- Xem kết quả kiểm thử và lịch sử tích hợp.

### 3.3. Sinh viên (Student)

- Xem thông tin cá nhân và học phần.
- Đăng ký học phần.
- Theo dõi trạng thái đăng ký.
- Xem hóa đơn học phí và số tiền còn phải thanh toán.
- Thực hiện thanh toán mô phỏng bằng chuyển khoản, ví điện tử hoặc
  tiền mặt.
- Xem lịch sử thanh toán.
- Nhận và quản lý thông báo.

> Lưu ý: Chức năng thanh toán trong dự án là mô phỏng phục vụ thực hành,
> không kết nối ngân hàng hoặc cổng thanh toán thật.

## 4. Quy trình tích hợp XML

```text
        HỆ THỐNG ACADEMIC
                |
        Dữ liệu đăng ký học phần
                |
                v
         Tạo tệp Academic XML
                |
                v
       Kiểm tra bằng Academic XSD
                |
          XML hợp lệ?
           /       \
         Không      Có
           |         |
       Báo lỗi       v
                Chuyển đổi bằng
                 XSLT
                    |
                    v
             Finance XML
                    |
                    v
          Kiểm tra Finance XSD
                    |
              XML hợp lệ?
               /       \
             Không      Có
               |         |
            Báo lỗi   Lưu tệp đầu ra
                         |
                         v
                 HỆ THỐNG FINANCE
```

### Các thành phần XML

- **Academic XML:** chứa thông tin sinh viên, học kỳ và các học phần
  đã đăng ký.
- **Academic XSD:** quy định cấu trúc và kiểu dữ liệu hợp lệ của XML
  Academic.
- **XSLT:** ánh xạ và chuyển đổi dữ liệu từ cấu trúc Academic sang
  Finance.
- **Finance XML:** dữ liệu đầu ra phục vụ hệ thống tài chính.
- **Finance XSD:** kiểm tra cấu trúc XML sau chuyển đổi.

## 5. Cấu trúc thư mục

```text
Academic_Finance_Integration/
│
├── data/
│   ├── valid/                 # XML mẫu hợp lệ phục vụ kiểm thử
│   ├── invalid/               # XML mẫu không hợp lệ
│   └── output/                # Finance XML sau khi chuyển đổi
│
├── schemas/
│   ├── academic.xsd           # Lược đồ XML Academic
│   └── finance.xsd            # Lược đồ XML Finance
│
├── static/
│   ├── app.js                 # Xử lý giao diện và gọi API
│   └── style.css              # CSS giao diện
│
├── templates/
│   └── index.html             # Giao diện chính
│
├── xslt/
│   └── academic_to_finance.xslt
│
├── venv/                      # Môi trường ảo (không đưa lên GitHub)
├── academic_finance.db        # SQLite (được tạo khi chạy ứng dụng)
├── app.py                     # Flask backend
├── requirements.txt           # Danh sách thư viện
├── run.bat                    # Khởi chạy trên Windows
├── FEATURES.md                # Danh sách/mô tả tính năng
└── README.md
```

Các thư mục `data/valid`, `data/invalid` dùng để lưu XML mẫu phục vụ
kiểm thử. Thư mục `data/output` là nơi ứng dụng ghi tệp Finance XML được
tạo sau khi chuyển đổi. Hãy giữ các thư mục này trong dự án; có thể thêm
file `.gitkeep` nếu thư mục đang trống.

## 6. Cài đặt và chạy chương trình

### 6.1. Yêu cầu

- Windows 10/11 hoặc hệ điều hành có hỗ trợ Python.
- Python 3.10 trở lên.
- pip.

### 6.2. Tải mã nguồn

```bash
git clone https://github.com/<YOUR_USERNAME>/<YOUR_REPOSITORY>.git
cd <YOUR_REPOSITORY>
```

Nếu tải dự án dưới dạng ZIP, giải nén và mở thư mục dự án bằng Visual
Studio Code.

### 6.3. Tạo môi trường ảo

Trên Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

### 6.4. Cài đặt thư viện

```bash
pip install -r requirements.txt
```

Nếu dự án chưa có `requirements.txt`, có thể tạo file với nội dung tối
thiểu sau:

```text
Flask
lxml
```

Sau đó chạy lại lệnh cài đặt.

### 6.5. Kiểm tra cấu trúc thư mục dữ liệu

Đảm bảo các thư mục sau tồn tại ở thư mục gốc dự án:

```text
data/valid/
data/invalid/
data/output/
```

Ứng dụng ghi tệp XML sau chuyển đổi vào `data/output/`. Nếu thư mục này
không tồn tại, thao tác chuyển đổi có thể phát sinh lỗi.

### 6.6. Khởi chạy

```bash
python app.py
```

Hoặc chạy file `run.bat` nếu đã cấu hình sẵn môi trường và lệnh khởi
chạy.

Mở trình duyệt tại:

**http://127.0.0.1:5000**

Khi chạy lần đầu, ứng dụng khởi tạo các bảng SQLite và tạo dữ liệu mẫu
nếu cơ sở dữ liệu chưa có tài khoản.

## 7. Tài khoản đăng nhập mẫu

Vai trò Tên đăng nhập Mật khẩu

---

Admin `admin` `admin123`
Teacher `teacher1` `teacher123`
Student `student1` `student123`
Student `student2` `student123`

Đây là tài khoản phục vụ demo. Không sử dụng mật khẩu mẫu cho môi trường
triển khai thực tế.

## 8. Hướng dẫn kiểm thử

### 8.1. Kiểm thử đăng nhập và phân quyền

- Đăng nhập lần lượt bằng Admin, Teacher và Student.
- Kiểm tra menu và chức năng hiển thị theo vai trò.
- Thử truy cập API không thuộc quyền của tài khoản để kiểm tra phân
  quyền.

### 8.2. Kiểm thử quy trình học vụ -- tài chính

1.  Đăng nhập bằng Student và đăng ký học phần.
2.  Đăng nhập bằng Admin hoặc Teacher để duyệt đăng ký.
3.  Kiểm tra hóa đơn học phí được tạo.
4.  Đăng nhập lại bằng Student để xem hóa đơn.
5.  Thực hiện một khoản thanh toán mô phỏng.
6.  Kiểm tra số tiền đã thanh toán, số dư còn lại và lịch sử giao dịch.

### 8.3. Kiểm thử XML

- Sử dụng XML hợp lệ để kiểm tra Academic XSD.
- Sử dụng XML thiếu phần tử bắt buộc hoặc sai kiểu dữ liệu để kiểm tra
  trường hợp không hợp lệ.
- Thực hiện chuyển đổi XML Academic sang Finance bằng XSLT.
- Kiểm tra XML đầu ra theo Finance XSD.
- Kiểm tra tệp được lưu trong `data/output/`.

### 8.4. Kiểm thử tự động có sẵn

Trong giao diện, sử dụng chức năng kiểm thử XML để chạy các trường hợp
mẫu, gồm:

- XML hợp lệ.
- Credits bằng 0.
- Thiếu Email.
- Email sai định dạng.
- XML sai cú pháp.

## 9. Một số API chính

Phương thức Endpoint Chức năng

---

POST `/api/login` Đăng nhập
POST `/api/logout` Đăng xuất
GET `/api/me` Lấy thông tin tài khoản hiện tại
GET `/api/dashboard` Thống kê tổng quan
GET `/api/dashboard/finance` Thống kê tài chính cho Admin
GET/POST `/api/users` Danh sách và tạo người dùng
GET `/api/courses` Danh sách học phần
POST `/api/register` Sinh viên đăng ký học phần
GET `/api/registrations` Danh sách đăng ký
POST `/api/registrations/<id>/approve` Duyệt đăng ký
POST `/api/xml/generate` Tạo XML
POST `/api/xml/validate` Kiểm tra XML theo XSD
POST `/api/xml/transform` Chuyển đổi XML bằng XSLT
POST `/api/tests` Chạy kiểm thử XML
GET `/api/history` Lịch sử tích hợp
GET `/api/invoices/mine` Hóa đơn của sinh viên
POST `/api/invoices/<id>/pay` Thanh toán mô phỏng
GET `/api/invoices/mine/payments` Lịch sử thanh toán
GET `/api/notifications` Danh sách thông báo

## 10. Cơ sở dữ liệu

Dự án sử dụng SQLite, lưu trong file `academic_finance.db`. Các bảng
chính gồm:

- `users`: tài khoản và vai trò người dùng.
- `students`: hồ sơ sinh viên.
- `teachers`: hồ sơ giảng viên.
- `courses`: thông tin học phần.
- `registrations`: đăng ký học phần.
- `invoices`: hóa đơn học phí.
- `payments`: giao dịch thanh toán mô phỏng.
- `notifications`: thông báo người dùng.
- `history`: lịch sử thao tác và tích hợp.

## 11. Lưu ý bảo mật và triển khai

- Không đưa thư mục `venv/` lên GitHub.
- Không đưa dữ liệu cá nhân hoặc cơ sở dữ liệu chứa dữ liệu thật lên
  kho mã nguồn.
- Không sử dụng `SECRET_KEY` mặc định khi triển khai thực tế. Hãy
  thiết lập biến môi trường `SECRET_KEY` với giá trị ngẫu nhiên, đủ
  mạnh.
- Tài khoản và mật khẩu mẫu chỉ dành cho kiểm thử.
- Chức năng thanh toán hiện tại chỉ mô phỏng, không phải giao dịch tài
  chính thật.
- Khi triển khai thực tế cần bổ sung HTTPS, cấu hình máy chủ phù hợp,
  kiểm soát lỗi và các biện pháp bảo mật bổ sung.

## 12. Tác giả

- **Sinh viên:** \[Điền họ tên\]
- **Mã sinh viên:** \[Điền mã sinh viên\]
- **Lớp:** \[Điền lớp\]
- **Trường:** Học viện Công nghệ Bưu chính Viễn thông (PTIT)
- **Học phần:** Tích hợp hệ thống

---

_Academic -- Finance Integration \| PTIT_
