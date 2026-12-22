# IoT Lab Equipment Management

Hệ thống quản lý mượn–trả thiết bị phòng thực hành bằng STM32F429I-DISC1, RFID và webcam laptop.

## Tiến độ tuần 1

- Thiết kế kiến trúc, nghiệp vụ, cơ sở dữ liệu và kế hoạch phần cứng trong [hồ sơ thiết kế](BAT_DAU_TAI_DAY.html). Tải hoặc clone repo rồi mở file HTML bằng trình duyệt.
- SQLite với 3 sinh viên, 5 thiết bị và 8 UID mẫu, được tạo từ SQL.
- Mô phỏng mượn–trả và chống xử lý trùng yêu cầu.
- 14 bài kiểm thử, hợp đồng API và thiết kế MQTT.

## Chạy thử

Cần Python 3.10 trở lên. Chỉ dùng thư viện chuẩn, chưa cần cắm phần cứng.

```powershell
python init_db.py
python demo.py
python -m unittest discover -s tests -v
```

`init_db.py` tạo `database/lab_demo.sqlite3` và từ chối ghi đè file đã tồn tại. `demo.py` dùng DB tạm riêng. DB nhị phân được loại khỏi Git, cấu trúc và dữ liệu mẫu có trong `database/schema.sql` và `database/seed.sql`.

## Kiến trúc dự kiến

RC522 → STM32 → serial → Python gateway + webcam → MQTT Internet → backend + SQLite → web.

Gateway và backend có thể chạy trên cùng laptop khi phát triển. Webcam dùng để xác minh 1:1 theo chủ thẻ khi mượn.

## Giới hạn hiện tại

Demo nghiệp vụ tuần 1 vẫn dùng UID và xác minh khuôn mặt giả lập. Tuần 2 đã có firmware biên dịch và gateway serial, chưa thử board hoặc đầu đọc thật. Chưa triển khai MQTT Internet, HTTP server, web quản lý và AI thật.

Hạn trả mặc định 7 ngày. Khi trả yêu cầu đúng người mượn, chưa yêu cầu webcam. Không đưa ảnh, vector khuôn mặt, mật khẩu, token hoặc database có dữ liệu cá nhân vào Git.

## Bước cần phần cứng

Tuần 2 cần kết nối STM32 để nạp chương trình và kiểm tra serial HELLO, sau đó mới nối RC522. Chưa chốt vị trí chân lắp thực tế khi chưa xác nhận revision board.

## Tiến độ tuần 2

[Hướng dẫn phần mềm, kết nối và nghiệm thu tuần 2](docs/WEEK2.md).

- Firmware CMSIS cho STM32F429ZI, HSI 16 MHz, UART 115200, RC522 qua SPI4 PE2/PE5/PE6, CS PE4, RST PD2.
- Driver đọc UID, nút USER đổi chế độ, LED và phản hồi serial.
- Python gateway đọc JSON-lines, tra UID trong DB và phản hồi OK/ERROR để kiểm tra đường truyền. Không tạo giao dịch.
- Binary được tạo tại `firmware/build/`, không đưa lên Git. Build bằng `python firmware/build.py`.
- Phần LCD và nghiệm thu trên phần cứng còn chờ. Chưa nạp thay chương trình đang có trên board.

```powershell
.venv/Scripts/python.exe -m gateway.main --simulate
.venv/Scripts/python.exe -m gateway.main --list-ports
```

Công cụ Windows x64 portable được chuẩn bị bằng `python tools/setup_tools.py`, PySerial bằng `python -m pip install -r gateway/requirements.txt` trong môi trường ảo.
