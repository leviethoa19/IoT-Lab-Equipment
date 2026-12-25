# LabLink — quản lý mượn–trả thiết bị phòng thực hành

STM32F429I-DISC1 + RC522 + webcam laptop + MQTT + FastAPI + SQLite.

## Chạy ứng dụng

Trên laptop đã thiết lập, chạy **START_LAB.cmd** rồi mở http://127.0.0.1:8000 trong Chrome hoặc Edge. Không chạy gateway tuần 2 đồng thời vì sẽ tranh COM5. Cài mới bằng INSTALL_LAB.cmd, cần Python và kết nối Internet để tải dependencies/model.

## Chức năng

- RFID nhận diện sinh viên và tag thiết bị, hoặc chọn thiết bị trên web khi chỉ có một thẻ.
- Xác minh khuôn mặt 1:1 bằng YuNet/SFace, chỉ lưu vector trên laptop.
- Mượn, trả, chống mượn trùng, chống ghi trùng request, đối soát khi mất mạng.
- Dashboard, danh mục thiết bị/sinh viên, lịch sử, quá hạn và xuất CSV.
- LCD và LED trên board, gateway serial, MQTT Internet có TLS và mã hóa nội dung.

## Tài liệu

- [Vận hành và cài đặt](docs/OPERATIONS.md)
- [Kiến trúc và cơ sở dữ liệu](docs/ARCHITECTURE.md)
- [Trạng thái nghiệm thu có bằng chứng](docs/VALIDATION.md)
- [Báo cáo triển khai](docs/REPORT.md)
- [Kịch bản bảo vệ](docs/DEFENSE.md)
- [Hướng dẫn đấu nối và thử tuần 2](docs/WEEK2.md)
- [Hồ sơ tuần 1](BAT_DAU_TAI_DAY.html), tài liệu lịch sử thiết kế

## Kiểm thử

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -v
python firmware/build.py
```

Nguồn CMSIS và init ILI9341 được giữ kèm license trong firmware/vendor. Models chính thức tải bằng tools/setup_models.py, có SHA256 và nguồn trong models/manifest.json. Firmware build vào firmware/build, thư mục này không commit.

## MQTT

Mặc định của máy cài mới là broker cục bộ, chỉ bind 127.0.0.1. Máy demo hiện tại dùng broker Internet đã được chủ project cho phép. Để chọn EMQX test chạy `.venv/Scripts/python.exe tools/set_broker.py emqx-test` rồi khởi động lại. Không gửi thông tin thật tới broker mới khi chưa có sự đồng ý của người tham gia. Không gửi ảnh hoặc vector khuôn mặt qua MQTT.

## Dữ liệu riêng tư

.env, SQLite có dữ liệu thật, private_faces và các bản sao lưu Flash không đưa lên Git. Chạy python init_db.py để tạo dữ liệu mẫu mới nếu chưa có DB. Bản demo chưa có chống giả mạo bằng ảnh/video. Xem VALIDATION.md để biết hạng mục đã thử thật và hạng mục còn chờ.

## Quản lý sinh viên

Đã có Sửa thông tin, Gán/thay thẻ, Hủy gán thẻ và Xóa khuôn mặt riêng biệt. Xem [hướng dẫn quản lý sinh viên](docs/STUDENT_MANAGEMENT.md). Tổng bộ kiểm thử hiện tại 66 test đạt.
