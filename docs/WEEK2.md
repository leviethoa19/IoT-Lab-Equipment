# Tuần 2 — STM32 và đầu đọc RFID

Phần mềm đã có firmware biên dịch cho STM32F429ZI, gateway serial và kiểm thử cục bộ. Đã nạp firmware, nhận hello/pong và đọc được một UID thật qua COM5. Đã kiểm tra bật/tắt LED qua thanh ghi GPIO trên board. Phần hiển thị hiện dùng LED và terminal laptop. LCD chưa được lập trình trong bản này.

## Chạy phần mềm trước khi lắp

Mở terminal tại thư mục repo `C:\Users\OS\Documents\GitHub\IoT-Lab-Equipment`.

```powershell
.venv/Scripts/python.exe -m gateway.main --simulate
.venv/Scripts/python.exe -m unittest discover -s tests -v
```

Sau khi clone sang máy khác, tạo môi trường bằng `python -m venv .venv`, sau đó `.venv/Scripts/python.exe -m pip install -r gateway/requirements.txt`. Nếu chưa có DB, chạy `python init_db.py`. Demo chỉ tra UID và báo LED. Không tạo giao dịch, không xác minh khuôn mặt.

## Công cụ và cách build

Máy hiện tại đã có GNU Arm GCC 14.2.1 và OpenOCD 0.12.0-7 trong `.tools`, PySerial 3.5 trong `.venv`. Các thư mục lớn này không đưa lên Git. Để chuẩn bị lại trên Windows x64, chạy `python tools/setup_tools.py`. Script tải công cụ portable, kiểm tra SHA256, không cài toàn hệ thống và không chạm phần cứng.

```powershell
python firmware/build.py
```

Kết quả `firmware/build/station.elf`, `station.hex`, `station.bin`. Điểm nạp Flash là `0x08000000`. Dùng HSI nội 16 MHz, SPI4 500 kHz Mode 0, USART1 115200 8N1. Firmware dùng CMSIS và thanh ghi trực tiếp để biên dịch độc lập. Chưa có project STM32CubeIDE `.ioc`, HAL hoặc giao diện LCD. Có thể dùng file ELF để debug sau khi cấu hình IDE.

## Bước phần cứng 1 — chỉ kết nối STM32

1. Chưa nối RC522. Cắm cáp USB có truyền dữ liệu vào cổng **ST-LINK Mini-B** trên board và laptop. Không dùng cổng USB USER cho bước này.
2. Ghi lại đúng tên board và mã revision `MB1075 ...`. Kiểm tra hai jumper CN4 vẫn nối ST-LINK với MCU trên board theo tài liệu UM1670.
3. Chạy `.venv/Scripts/python.exe -m gateway.main --list-ports` để xem COM.
4. Chạy `python firmware/device.py probe` để phát hiện ST-LINK. Lệnh probe không nạp firmware.

Nếu có lỗi driver hoặc không thấy ST-LINK, dừng ở đây để chẩn đoán cáp, driver và jumper. Không thay driver bừa hoặc hàn cầu khi chưa đối chiếu revision. Trạng thái trước khi bàn giao được ghi ở `docs/week2-verification.txt`.

## Nạp firmware sau khi xác nhận đúng board

Nạp sẽ thay chương trình hiện có trong Flash của STM32. Lệnh dưới tự sao lưu toàn bộ 2 MB Flash nội vào `.backups/`, rồi mới nạp và verify. Nếu sao lưu thất bại, script không nạp. Bản sao lưu không bao gồm RAM, SDRAM ngoài hoặc option bytes.

```powershell
python firmware/device.py flash
```

Mình chưa thực hiện lệnh nạp. Sau khi nạp, LED PG13/PG14 tắt khi chờ. Khi đọc được UID hợp lệ, PG13 xanh sáng khoảng 700 ms rồi tự tắt, kể cả khi gateway chưa mở. ERROR bật PG14 đỏ khoảng 1,2 giây. RC522 chưa nối sẽ báo `connected:false`, đây là kết quả dự kiến ở bước này.

```powershell
.venv/Scripts/python.exe -m gateway.main --port COM5
```

Thay `COM5` bằng cổng thực tế, không mở hai ứng dụng trên cùng COM. Gateway gửi `PING`, STM32 trả `pong`. Nhấn RESET khi gateway đang mở để thấy dòng `hello` và `reader` lúc khởi động. Nhấn USER để đổi BORROW/RETURN và xem sự kiện `mode`. `Ctrl+C` dừng gateway.

## Bước phần cứng 2 — lắp RC522

Rút USB và các nguồn trước khi lắp. Bảng này thay đề xuất SPI2 PB13/PB14/PB15 cũ. PB14/PB15 phụ thuộc cầu hàn SB26/SB27 nên bản mới dùng SPI4 trên PE2/PE5/PE6, đều có trên header theo tài liệu ST. Đối chiếu tên chân in trên board và pin 1 trước khi cắm, chưa có ảnh board thực tế của bạn để xác nhận hướng nhìn.

| Chân trên RC522 | Chân STM32 | Header theo UM1670 |
|---|---|---|
| 3.3V | 3V/3.3V của board | Chọn chân nguồn theo nhãn board |
| GND | GND | Chọn theo nhãn board |
| SCK | PE2 — SPI4_SCK | P1-15 |
| MISO | PE5 — SPI4_MISO | P1-14 |
| MOSI | PE6 — SPI4_MOSI | P1-11 |
| SDA/SS | PE4 — GPIO CS | P1-13 |
| RST | PD2 — GPIO reset | P1-40 |
| IRQ | Để trống | Không sử dụng |

RC522 dùng 3.3V. SDA trên module này là chân chip select khi dùng SPI. Sau khi nối xong mới cấp điện lại và nhấn RESET. Mong đợi `reader` có `connected:true`, thường version 145 hoặc 146. Giá trị khác cần xem lại module. Giá trị 0/255 báo không đọc được thanh ghi version. `connected:true` chỉ là kiểm tra thanh ghi ban đầu, chưa bảo đảm quét thẻ thành công.

## Kiểm tra UART nếu VCP không hoạt động

USART1 PA9 TX và PA10 RX nối ST-LINK qua SB11/SB15, mặc định được nối trên DISC1 theo UM1670. Cần đối chiếu revision nếu board bị sửa hoặc không đúng mẫu. Có thể xuất hiện COM nhưng không có dữ liệu nếu đường nối chưa đúng.

Nếu dùng USB–UART rời, cần xác nhận đường ST-LINK_TX đã được cách ly khỏi PA10 trước khi nối adapter TX để tránh hai nguồn cùng lái một chân. Sau khi cách ly, nối adapter RX ← PA9, TX → PA10 và GND chung. Không nối VCC adapter nếu board đã được cấp qua USB. Chưa hướng dẫn cắt/hàn cụ thể khi chưa xác nhận revision.

## Bước phần cứng 3 — thẻ thật và dữ liệu

1. Đưa một thẻ đến RC522, xem `type:card`, `uid`, `action` trên terminal.
2. Lấy thẻ ra ít nhất 0,6 giây rồi quét lại. Kiểm tra tối thiểu hai thẻ có UID khác nhau. Khi giữ thẻ nguyên vị trí, mục tiêu là chỉ phát một sự kiện, cần xác nhận bằng thẻ thật.
3. Ban đầu UID thật chưa đăng ký nên gateway trả ERROR và LED đỏ sáng. Đăng ký UID vừa đọc bằng lệnh dưới, thay UID ví dụ bằng UID thật.

```powershell
.venv/Scripts/python.exe -m gateway.register_tag --student-code DEMO001 --uid A1B2C3D4
.venv/Scripts/python.exe -m gateway.register_tag --device-code TB001 --uid 11223344
```

Đây là thao tác thay UID mẫu trong DB local. Nó từ chối UID đã dùng cho đối tượng khác. UID lưu dạng hex viết hoa, hỗ trợ 4, 7 hoặc 10 byte. Chưa đưa UID hay thông tin cá nhân thật lên Git.

4. Quét lại thẻ đã đăng ký. Laptop hiển thị STUDENT/DEVICE cùng tên, gửi OK và LED xanh sáng. LED xanh báo đọc UID hoặc phản hồi OK, chưa có nghĩa là mượn thành công. Tuần 2 chưa kết nối giao dịch server.

## Tiêu chí nghiệm thu phần cứng còn chờ

- ST-LINK được phát hiện, sao lưu và nạp verify thành công.
- PG13 sáng khi đọc UID, tự tắt khi chờ, USER đổi BORROW/RETURN.
- Laptop nhận hello/pong và board nhận OK/ERROR.
- RC522 đọc được ít nhất hai UID khác nhau.
- Quét thẻ đăng ký được phân loại đúng, thẻ lạ được báo lỗi.
- Kiểm tra giữ thẻ, lấy ra quét lại, ngắt cáp và mở lại cổng.

Không báo hoàn tất các mục trên trước khi thử trực tiếp. Driver RC522 mới được biên dịch, chưa kiểm thử RF, thời gian chờ và chống quét lặp trên module thật. LCD, MQTT Internet, webcam và mượn–trả hoàn chỉnh thuộc các bước tiếp theo.

## Tài liệu tham chiếu

- [Sơ đồ ST MB1075 E01](https://www.st.com/resource/en/schematic_pack/mb1075-f429i-e01_schematic.pdf).
- [UM1670 — bản lưu tại Farnell](https://www.farnell.com/datasheets/2363768.pdf), phần VCP, solder bridges, bảng 6 header.
- [Datasheet STM32F429](https://www.st.com/resource/en/datasheet/stm32f429zi.pdf), alternate functions SPI4.
- [Datasheet NXP MFRC522](https://www.nxp.com/docs/en/data-sheet/MFRC522.pdf).
- [GNU Arm GCC xPack](https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/tag/v14.2.1-1.1).
- [OpenOCD xPack](https://github.com/xpack-dev-tools/openocd-xpack/releases/tag/v0.12.0-7).

Nguồn CMSIS được giữ kèm license và SHA256 trong `firmware/vendor/sources.json`. Mã ứng dụng dự án do mình soạn cho bài tập, chưa gán license công khai cho toàn repo.

## Điều chỉnh LED sau khi thử board

PG13 xanh sáng 700 ms khi firmware đọc được UID hợp lệ, không cần gateway. PG14 đỏ sáng 1,2 giây khi nhận ERROR hoặc khởi tạo reader không phản hồi. Không có heartbeat nhấp nháy khi chờ. OK cũng bật PG13 700 ms. Kiểm tra thanh ghi ODR cho kết quả xanh 0x2000, đỏ 0x4000, sau timeout trở về 0. Kết quả lưu tại led-hardware-check.json. Đã đăng ký một thẻ sinh viên thật trong DB local, không đưa UID thật lên Git. Cần quét lại để xác nhận quan sát LED với thẻ sau bản sửa.
