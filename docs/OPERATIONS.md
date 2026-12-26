# Vận hành LabLink

## Khởi động lại trên laptop hiện tại

1. Cắm STM32 vào USB ST-LINK, giữ mạch RC522 đúng cấu hình SPI4. Dây RST phải ở PD2 (P1-40 cột trong khi nhìn mặt sau), tránh nhầm PD3 (P1-39 cột ngoài cùng hàng) vì PD3 dùng cho LCD.
2. Chạy `START_LAB.cmd` trong thư mục project. Chỉ chạy một server, không mở thêm gateway tuần 2 trên cùng COM5.
3. Mở http://127.0.0.1:8000 trong Chrome hoặc Edge. Nếu vừa cập nhật server, nhấn F5.
4. Kiểm tra Serial đã nối, MQTT trực tuyến và đúng phạm vi Internet hoặc cục bộ trên giao diện.

Lần đầu trên máy khác chạy `INSTALL_LAB.cmd`. Python 3.10 trở lên được hỗ trợ ở mã ứng dụng, môi trường Windows hiện tại đã kiểm tra bằng Python 3.14.6. Máy cài mới cần tải model chính thức và thư viện, dung lượng trên 100 MB. Không sao chép `.env` chứa khóa bí mật cho người khác.

## Thao tác mượn

Chọn Mượn, quét thẻ sinh viên, xác minh webcam 1:1 rồi quét tag thiết bị hoặc chọn thiết bị trên web. Chờ kết quả server. Khi thành công, database lưu một lượt mượn với `FACE_1_TO_1`, LCD hiển thị SUCCESS và web cập nhật danh sách.

Danh sách mượn vẫn hiển thị thiết bị bảo trì hoặc đang được mượn, nhưng nút chọn bị vô hiệu hóa và ghi rõ lý do. Chỉ thiết bị có sẵn được chọn sau khi xác minh khuôn mặt. Server kiểm tra lại trạng thái trước khi gửi giao dịch để xử lý trường hợp dữ liệu thay đổi sau khi tải giao diện.

## Thao tác trả

Chọn Trả, quét đúng thẻ người đã mượn, chọn hoặc quét thiết bị. Không yêu cầu webcam khi trả. Thời gian trả được ghi và thiết bị trở về Có sẵn. Việc quét là ghi nhận khai báo trả, không có cảm biến xác nhận thiết bị vật lý đã được đặt lại phòng.

Trước khi quét thẻ, danh sách yêu cầu quét thẻ sinh viên. Sau khi quét, chỉ hiển thị các thiết bị có lượt mượn chưa trả của sinh viên đó. Nếu không có lượt mượn mở, giao diện báo không có thiết bị đang mượn. Thiết bị đã trả sẽ biến mất khỏi danh sách này.

## Chỉ có một thẻ trắng

Gán thẻ trắng cho sinh viên. Sau khi xác minh, dùng danh sách thiết bị trên web để chọn. Các thiết bị demo có mã UID mẫu trong SQLite phục vụ lựa chọn này. Nhật ký ghi `WEB_SELECTION`, không khẳng định đã đọc tag thiết bị vật lý. Khi có tag thật, vào Thiết bị → Gán thẻ để thay mã mẫu.

## Đăng ký khuôn mặt

Trong Sinh viên, chọn Đăng ký khuôn mặt, đánh dấu đồng ý, mở webcam và chụp 3 ảnh. YuNet phát hiện một mặt, SFace tạo vector đặc trưng. Chỉ lưu vector, model và thời điểm đồng ý trong `private_faces` và SQLite, không lưu ảnh gốc. Xóa hồ sơ bằng nút Xóa hồ sơ nếu không sử dụng nữa. Khóa thư mục dự án bằng tài khoản Windows của chủ máy, không chia sẻ dữ liệu sinh trắc học.

Ngưỡng cosine mặc định 0,45 là lựa chọn thận trọng cho demo, chưa hiệu chỉnh trên tập dữ liệu của lớp. Chưa có cơ chế chống giả mạo bằng ảnh hoặc video. Không tuyên bố độ chính xác thực tế từ một lần demo thành công.

## MQTT Internet và cục bộ

Ứng dụng dùng hai client MQTT, một phía trạm và một phía server. Cả hai chạy trên laptop để đơn giản triển khai, dữ liệu vẫn đi qua broker Internet khi cấu hình broker ngoài mạng. REST và SQLite chạy tại laptop, website truy cập localhost.

Broker Internet đã được chủ project cho phép dùng là `broker.emqx.io:8883`. Kết nối dùng TLS kiểm tra chứng chỉ, topic ngẫu nhiên trong `.env`, và bản tin mã hóa/xác thực Fernet. Broker không nhận ảnh hoặc vector khuôn mặt. Đây là hạ tầng thử nghiệm công cộng, có thể mất kết nối. Khi triển khai thật nên dùng broker riêng có tài khoản và ACL.

```powershell
.venv/Scripts/python.exe tools/set_broker.py emqx-test
```

Khởi động lại ứng dụng để áp dụng. Dùng `local` để chuyển về broker chỉ lắng nghe `127.0.0.1:18883`. Cấu hình `public-test` dùng test.mosquitto.org, đã thử nhưng không nhận CONNACK tại thời điểm triển khai. Không tắt kiểm tra chứng chỉ khi xử lý lỗi kết nối.

Nếu sử dụng broker riêng, cập nhật MQTT_HOST, MQTT_PORT, MQTT_USERNAME và MQTT_PASSWORD trong `.env`. Mã hóa nội dung vẫn dùng MQTT_KEY đã sinh. Không in file .env vào báo cáo hay push lên GitHub.

## Mất mạng hoặc mất USB

Không bắt đầu giao dịch khi MQTT offline. Yêu cầu đã gửi được lưu trong `pending_transactions`, gửi lại cùng request_id khi kết nối lại. Server trả kết quả cũ nếu đã xử lý, tránh ghi mượn trùng. Khi đang chờ, không thể bấm bắt đầu lại. Nếu đóng app giữa giao dịch, lần mở tiếp theo tiếp tục đối soát.

Nếu mất USB, cắm lại và chọn lại cổng ở Hướng dẫn. Nhấn RESET nếu cần xem lại thông báo khởi động của reader. Phiên quét hết hạn sau 90 giây để tránh ghép người và thiết bị từ hai lượt khác nhau.

## Sao lưu và khôi phục

Chương trình STM32 gốc được giữ trong `.backups`. Script `firmware/device.py flash` sao lưu 2 MB Flash nội trước khi nạp, không sao lưu option bytes, RAM hoặc SDRAM ngoài. Không chỉnh option bytes trong project này.

Database chứa UID thật và lịch sử được loại khỏi Git. Dừng ứng dụng trước khi sao chép SQLite hoặc dùng API backup của sqlite3. Với WAL, không chỉ sao chép file chính khi app còn đang chạy. Giữ bản sao `.env` và `private_faces` ở nơi riêng tư nếu cần khôi phục đầy đủ hồ sơ.

## Docker Compose

Compose là tùy chọn chạy backend/API phục vụ tái lập, chưa được kiểm thử trên máy này vì chưa có Docker. Nó không thay cho workflow native có USB trên Windows. Cổng web container chỉ publish tới 127.0.0.1, không mount .env. Mặc định LAB_CONTAINER tắt serial và MQTT. Webcam vẫn cần trình duyệt ở laptop, không dùng camera trong container. Dùng START_LAB.cmd để demo phần cứng hoàn chỉnh.

## Sửa sinh viên hoặc đổi thẻ

Vào Sinh viên để dùng Sửa thông tin, Thay thẻ hoặc Hủy gán thẻ. Xóa khuôn mặt chỉ xóa vector đã đăng ký, không xóa tài khoản hoặc lịch sử. Hướng dẫn chi tiết trong STUDENT_MANAGEMENT.md.
