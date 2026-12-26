# Bằng chứng kiểm thử và trạng thái nghiệm thu

## Đã xác nhận

- Firmware biên dịch được cho STM32F429ZI, nạp và verify qua ST-LINK.
- RC522 đã đọc UID thật, UART hai chiều qua COM5.
- LED PG13/PG14 được kiểm tra trạng thái GPIO bật và tự tắt.
- Hồ sơ khuôn mặt đăng ký qua browser webcam, đặc trưng lưu local.
- Một lượt mượn FACE_1_TO_1 và trả thành công qua MQTT cục bộ, người dùng đã xác nhận lịch sử.
- Client đã nhận CONNACK và subscribe broker.emqx.io qua TLS8883.
- LCD hiển thị LABLINK được người dùng xác nhận.
- Bộ kiểm thử phần mềm hiện có 49 test, kiểm tra nghiệp vụ, proof hết hạn/sai người/sai trạm/dùng lại, API, dữ liệu, protocol serial và model với ảnh không có mặt.
- Kiểm thử MQTT cục bộ mã hóa với DB riêng xác nhận mượn, retry và trả. Proof ở test transport được seed để cô lập lớp MQTT, không phải bằng chứng AI thật.

## Sự cố đã xử lý

- Lỗi RC522 sau bản LCD đã được khoanh vùng do dây RST ở PD3. Người dùng xác nhận chuyển về PD2. Sau khi nạp lại bản LCD đầy đủ, đọc thanh ghi RC522 ổn định 10/10 lần ở 0xB2. Mục này đã xử lý và người dùng đã xác nhận RFID, PG13 và LCD hoạt động đúng trong vòng mượn–trả qua Internet.
## Nghiệm thu Internet

- Đã xác nhận một vòng mượn–trả thật qua broker.emqx.io, người dùng xác nhận và database lưu FACE_1_TO_1 cùng thời gian trả. Không còn yêu cầu pending.
## Giới hạn kiểm thử

- Chưa thử người khác để đánh giá từ chối khuôn mặt không khớp trong điều kiện lớp học.
- Docker Compose chưa chạy do chưa có Docker trên máy.

Kết quả trên phân biệt kiểm thử tự động với nghiệm thu phần cứng thật. Các giới hạn còn lại không được tính là đã đánh giá.

## Bổ sung quản lý sinh viên

Tại mốc bổ sung quản lý sinh viên, 66 test Python đạt, gồm 17 test mới cho sửa thông tin và vòng đời gán thẻ. Đã kiểm tra biểu mẫu Sửa thông tin và các nút thao tác trên UI thật. Không dùng hồ sơ thật để thử xóa hoặc hủy gán.

## Bổ sung danh sách chọn thiết bị

- Tổng hiện tại 73 test Python và 8 test JavaScript đạt. Kiểm tra cú pháp `frontend/app.js` đạt.
- Test JavaScript kiểm tra khóa thiết bị bảo trì/đang được mượn, điều kiện phiên, chỉ hiện lượt mượn của đúng sinh viên, đổi sinh viên và loại thiết bị đã trả.
- 7 test Python mới kiểm tra chặn lựa chọn không hợp lệ trước khi publish MQTT, gồm thiết bị bảo trì, đang được mượn, chưa mượn, sai người mượn và trạng thái thay đổi sau khi tải UI.
- Đã kiểm tra UI thật hiển thị nút bị khóa cho thiết bị bảo trì/đang được mượn và danh sách trả trống kèm yêu cầu quét thẻ khi chưa nhận diện sinh viên.
- Ở lần kiểm tra giao diện này, ứng dụng báo chưa kết nối STM32. Chưa thực hiện vòng quét thẻ thật cho riêng bản cập nhật danh sách; việc lọc theo sinh viên được kiểm chứng bằng test tự động với dữ liệu thử.

Chạy lại bằng `node --test tests/test_device_choices.js`, `node --check frontend/app.js` và `.venv/Scripts/python.exe -m unittest discover -s tests -q`.
