# Báo cáo triển khai hệ thống LabLink

## Mục tiêu và phạm vi

Hệ thống hỗ trợ nhận diện sinh viên, mượn–trả thiết bị, tra cứu người đang giữ và lịch sử giao dịch. Mô hình có một STM32F429I-DISC1, một RC522, laptop có webcam và Wi-Fi. Phạm vi demo dùng dữ liệu mẫu của ba sinh viên và năm thiết bị, một thẻ sinh viên vật lý và chọn thiết bị trên web.

## Phần cứng và kết nối

RC522 sử dụng SPI4, SCK PE2, MISO PE5, MOSI PE6, CS PE4, reset PD2, nguồn 3V và GND. UART USART1 PA9/PA10 qua ST-LINK VCP ở 115200 baud. Firmware dùng CMSIS, HSI 16 MHz và LCD onboard qua LTDC với framebuffer nội SRAM. Không cần module Wi-Fi hoặc camera riêng.

## Phần mềm

FastAPI phục vụ web và REST trên laptop. Gateway serial quản lý phiên, xác minh webcam dùng OpenCV YuNet/SFace, dữ liệu nghiệp vụ lưu SQLite. Hai client MQTT trao đổi qua broker Internet. Bản tin được TLS và Fernet bảo vệ. Ảnh chỉ dùng trong RAM, vector khuôn mặt lưu cục bộ theo sự đồng ý của người tham gia.

## Nghiệp vụ và tính toàn vẹn dữ liệu

Mượn yêu cầu tài khoản hoạt động, xác minh khuôn mặt hợp lệ và thiết bị chưa có lượt mượn mở. Trả yêu cầu đúng người mượn và lượt mượn còn mở. Thời gian mượn, hạn trả, thời gian trả và phương thức xác minh được lưu. request_id chống xử lý lặp, unique partial index chống hai lượt mượn cùng thiết bị. Mất mạng dùng yêu cầu pending và retry cùng ID để đối soát.

## Kết quả đã có bằng chứng

STM32 và RC522 đã đọc UID thật, UART hai chiều hoạt động, firmware được nạp và verify. Người dùng đã đăng ký hồ sơ webcam, thực hiện mượn với FACE_1_TO_1 và trả thành công qua broker cục bộ. Một vòng mượn–trả qua EMQX Internet đã được người dùng xác nhận và đối chiếu bằng database. LCD và PG13 hoạt động đúng sau khi chuyển dây RST về PD2. Bộ kiểm thử tự động gồm 49 test đã đạt. Kết quả nghiệm thu và giới hạn kiểm thử ghi tại VALIDATION.md.

## Hạn chế và phát triển

AI chưa có chống giả mạo bằng ảnh/video, chưa đánh giá độ chính xác trên tập kiểm thử của lớp. Chọn thiết bị trên web chưa xác nhận thiết bị vật lý đã trả. Broker công cộng chỉ phục vụ demo, nên dùng broker riêng có ACL khi triển khai thật. Web bind localhost, chưa thiết kế phân quyền nhiều quản trị viên. Docker Compose là cấu hình tái lập backend, chưa thử trên máy hiện tại và không thay thế native workflow có USB trên Windows.

## Tài liệu tham khảo

- STMicroelectronics, UM1670 và schematic MB1075, https://www.st.com/resource/en/user_manual/um1670-.pdf
- STMicroelectronics, driver LCD ILI9341, https://github.com/STMicroelectronics/stm32-ili9341
- NXP, MFRC522 datasheet, https://www.nxp.com/docs/en/data-sheet/MFRC522.pdf
- OpenCV, DNN face detection and recognition, https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html
- Eclipse Paho MQTT Python, https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html
- EMQX public broker, https://www.emqx.com/en/mqtt/public-mqtt5-broker
- Cryptography Fernet, https://cryptography.io/en/latest/fernet/
