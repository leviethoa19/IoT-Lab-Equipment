# Thiết kế hệ thống

```mermaid
flowchart LR
 R[RC522 RFID] <-->|SPI4| S[STM32F429I-DISC1]
 S <-->|UART qua ST-LINK| G[Gateway trạm trên laptop]
 W[Webcam qua trình duyệt] -->|Ảnh trong RAM| F[YuNet và SFace trên laptop]
 F -->|Bằng chứng có hạn dùng| G
 G <-->|TLS và Fernet qua Wi-Fi Internet| M[MQTT broker]
 M <-->|TLS và Fernet| B[Backend FastAPI]
 B <--> D[(SQLite)]
 U[Web quản lý tại localhost] <-->|REST| B
 B --> L[LCD và LED qua gateway]
```

## Cấu trúc dữ liệu

students, devices, rfid_tags, face_profiles, loans, requests và event_logs là bảng nghiệp vụ. face_proofs lưu bằng chứng xác minh có hạn 90 giây, gắn đúng sinh viên và station, tiêu thụ một lần khi mượn thành công. pending_transactions lưu yêu cầu cần đối soát. runtime_events phục vụ nhật ký web, giới hạn 500 dòng gần nhất.

Chỉ một lượt mượn mở cho mỗi thiết bị nhờ unique partial index. Trạng thái thiết bị được suy ra từ lượt mượn mở và cờ bảo trì. requests lưu payload chuẩn hóa cùng kết quả để chống ghi trùng. Giao dịch dùng BEGIN IMMEDIATE để kiểm tra và cập nhật nguyên tử.

## Trạng thái trạm

WAIT_STUDENT → VERIFY_FACE → WAIT_DEVICE → WAIT_SERVER → RESULT.

Khi trả bỏ qua VERIFY_FACE. Khi hết hạn trước khi gửi yêu cầu, trạm quay về WAIT_STUDENT. Khi đã gửi, trạm giữ request_id đến khi có kết quả được backend lưu. Sau khi khởi động lại, tiếp tục đọc pending_transactions. LCD hiển thị tiếng Anh ngắn gọn, web hiển thị tiếng Việt.

## Ranh giới xác minh

Không nhận cờ face_verified từ client như bằng chứng thành công. API xác minh chạy model trên ảnh và sinh proof trong DB. MQTT yêu cầu mượn phải có proof_id hợp lệ, đúng sinh viên/trạm, chưa hết hạn và chưa dùng. Mỗi lần retry của cùng request_id nhận lại kết quả đã lưu. Khóa Fernet chỉ có trên laptop để chống đọc hoặc sửa bản tin ở broker công cộng. Đây là triển khai demo một laptop, chưa tách gateway và server sang hai máy độc lập.

## API

Hợp đồng hiện tại nằm trong contracts/openapi.json, có các route /api/state, /api/students, /api/devices, /api/loans, /api/faces, /api/face/verify và /api/session. Header X-Lab-Token được cấp trong trang gốc mỗi lần server khởi động. Chỉ bind web native vào 127.0.0.1, kiểm tra Host và Origin. Không public trực tiếp API demo ra Internet.
