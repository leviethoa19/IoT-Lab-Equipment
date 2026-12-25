# Quản lý thông tin sinh viên, thẻ và khuôn mặt

Ba nhóm dữ liệu được quản lý riêng. Các nút trong trang Sinh viên có tác dụng như sau.

| Thao tác | Thay đổi | Dữ liệu giữ lại |
|---|---|---|
| Sửa thông tin | Mã sinh viên, họ tên, lớp, trạng thái tài khoản | Thẻ, khuôn mặt, lịch sử mượn–trả |
| Hủy gán thẻ | Bỏ liên kết UID với sinh viên | Tài khoản, khuôn mặt và lịch sử |
| Thay thẻ | Gán UID mới và bỏ UID cũ khi lưu thành công | Tài khoản, khuôn mặt và lịch sử |
| Xóa khuôn mặt | Xóa vector đặc trưng đã đăng ký và proof chưa dùng | Tài khoản, thẻ RFID, lịch sử |

Ứng dụng không lưu ảnh gốc đã chụp. Vì vậy Xóa khuôn mặt là xóa dữ liệu đặc trưng dùng để xác minh, không phải xóa sinh viên.

## Chỉnh sửa sinh viên

Vào Sinh viên → Sửa thông tin, thay các trường cần chỉnh rồi Lưu thông tin. Mã sinh viên phải duy nhất, họ tên và mã không được trống. Lớp có thể bỏ trống. Khóa tài khoản sẽ chặn mượn mới nhưng vẫn cho phép trả thiết bị đang giữ. Nếu đang ở bước xác minh hoặc chọn thiết bị của sinh viên vừa sửa, phiên hiện tại được đặt lại để quét thẻ mới.

## Đổi sang thẻ khác

Quét thẻ mới để lấy UID, vào sinh viên tương ứng → Thay thẻ, kiểm tra UID rồi lưu. Nếu UID đã thuộc sinh viên hoặc thiết bị khác, thao tác bị từ chối, thẻ cũ vẫn giữ nguyên. Có thể nhập UID viết hoa hoặc có dấu hai chấm/dấu cách, server sẽ chuẩn hóa. Chỉ nhận UID dài 4, 7 hoặc 10 byte.

## Hủy gán hoặc chuyển thẻ cho sinh viên khác

Chọn Hủy gán thẻ và xác nhận. Sinh viên chuyển sang Chưa gán, thẻ cũ không còn nhận diện được người đó. Có thể gán UID đã được giải phóng cho một sinh viên khác bằng Gán thẻ. Lịch sử luôn gắn với ID sinh viên, không chuyển sang người nhận thẻ mới.

Nếu sinh viên còn lượt mượn đang mở, thông tin lượt mượn vẫn giữ nguyên. Cần gán thẻ mới cho sinh viên đó để tiếp tục thao tác trả. Không cho chỉnh thẻ hoặc thông tin của người đang có giao dịch chờ server xác nhận. Các sinh viên khác vẫn có thể được chỉnh sửa.

## API

- PATCH /api/students/{student_id}, nhận một hoặc nhiều trường student_code, full_name, class_name, active (boolean).
- DELETE /api/students/{student_id}/tag, chỉ bỏ liên kết thẻ.
- POST /api/tags, nhận kind=student, owner_id và uid, gán hoặc thay thẻ nguyên tử.
- DELETE /api/faces/{student_id}, chỉ xóa dữ liệu khuôn mặt.

Mọi endpoint trên yêu cầu header X-Lab-Token. UID trùng trả 409, dữ liệu sai trả 400, sinh viên không tồn tại trả 404. Không có endpoint xóa vĩnh viễn tài khoản sinh viên trong phạm vi bổ sung này.

## Kiểm thử

17 kiểm thử hồi quy mới kiểm tra sửa thông tin, mã trùng, hủy gán, chuyển/thay thẻ, trả lượt mượn cũ bằng thẻ mới, giữ nguyên khuôn mặt/lịch sử, hủy phiên xác minh cũ, chống thay đổi khi giao dịch đang chờ và kiểm soát quyền API. Tổng toàn bộ suite 66 test đạt. Dữ liệu thử nằm trong SQLite tạm, không thay đổi hồ sơ thật trên laptop.
