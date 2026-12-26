# Kịch bản bảo vệ và nội dung thuyết trình

## Giới thiệu trong 30 giây

Em xây dựng hệ thống quản lý mượn–trả thiết bị phòng thực hành. STM32 đọc thẻ RFID và gửi dữ liệu qua laptop lên MQTT broker qua Internet. Khi mượn, webcam đối chiếu khuôn mặt với chủ thẻ, server kiểm tra thiết bị và lưu giao dịch. Website cho phép xem ai đang giữ thiết bị, lịch sử và các lượt quá hạn.

## Trình diễn khoảng 5 phút

1. Giới thiệu STM32, RC522, LCD và webcam laptop. Chỉ rõ broker Internet trên web.
2. Quét thẻ sinh viên, giải thích LED xanh chỉ báo đọc thẻ.
3. Xác minh khuôn mặt, chọn thiết bị trên web khi chỉ có một thẻ vật lý.
4. Chờ SUCCESS trên LCD, xem trạng thái Đang mượn và bản ghi FACE_1_TO_1.
5. Chuyển Trả, quét thẻ sinh viên và chọn cùng thiết bị. Xem lịch sử có thời điểm trả.
6. Giải thích chống giao dịch lặp, mất mạng, quá hạn và giới hạn chống giả mạo khuôn mặt.

Khi trình diễn danh sách mượn, chỉ ra nút Đang bảo trì hoặc Đang được mượn bị khóa. Khi chuyển sang Trả, danh sách yêu cầu quét thẻ trước và chỉ hiện thiết bị sinh viên vừa quét đang giữ. Sau khi trả thành công, thiết bị đó biến mất khỏi danh sách trả.

## Cấu trúc slide đề xuất

1. Tên đề tài, tác giả và mục tiêu.
2. Vấn đề quản lý mượn–trả thủ công và nhu cầu tra cứu người đang giữ.
3. Kiến trúc STM32, gateway laptop, MQTT, backend, DB và web.
4. Mạch RC522 SPI4, UART ST-LINK, LCD và LED.
5. Nghiệp vụ và sơ đồ cơ sở dữ liệu.
6. Xác minh 1:1 bằng YuNet và SFace, lưu đặc trưng cục bộ.
7. Demo và kết quả kiểm thử có bằng chứng.
8. Hạn chế và hướng phát triển.

## Các câu hỏi thường gặp

**Vì sao dùng laptop gateway?** Thầy cho phép kết nối MCU qua laptop. Cách này tận dụng webcam, Wi-Fi và STM32 có sẵn, phù hợp một người triển khai.

**Dữ liệu có thực sự qua Internet không?** Khi chọn cấu hình EMQX, gateway publish và server subscribe thông qua broker.emqx.io qua Wi-Fi. Hai tiến trình logic ở cùng laptop, broker ở ngoài mạng. Giao diện phân biệt MQTT cục bộ và Internet.

**RFID có xác nhận người cầm đúng là chủ thẻ không?** UID chỉ nhận diện tài khoản, webcam thực hiện đối chiếu 1:1. Phiên bản cơ bản chưa chống giả mạo bằng ảnh/video.

**Một thẻ trắng demo được gì?** Dùng để nhận diện sinh viên, sau đó chọn thiết bị trên web. Phần đọc tag thiết bị đã được hỗ trợ để dùng khi có thêm tag vật lý.

**Nếu MQTT giao lặp?** request_id duy nhất và kết quả lưu trong DB bảo đảm một yêu cầu chỉ tạo một lượt mượn. Unique index còn ngăn hai lượt mượn mở cùng thiết bị.

**Nếu mất mạng sau khi gửi?** Giữ yêu cầu pending, gửi lại cùng ID để đối soát. Không tự báo thành công hoặc tự tạo ID mới.

**Chứng minh thiết bị đã được trả vật lý thế nào?** Bản này ghi nhận thao tác trả qua thẻ/chọn thiết bị. Có thể bổ sung nhân viên xác nhận hoặc cảm biến ở phiên bản sau.

Không trình bày demo thành một hệ thống bảo mật triển khai thật, không khẳng định độ chính xác AI từ số mẫu nhỏ.
