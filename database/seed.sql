INSERT INTO students(id,student_code,full_name,class_name) VALUES
 (1,'DEMO001','Sinh viên demo A','IoT demo'),
 (2,'DEMO002','Sinh viên demo B','IoT demo'),
 (3,'DEMO003','Sinh viên demo C','IoT demo');
INSERT INTO devices(id,device_code,name) VALUES
 (1,'TB001','Arduino Uno demo'), (2,'TB002','Đồng hồ vạn năng demo'),
 (3,'TB003','Bộ cảm biến demo'), (4,'TB004','Breadboard demo'),
 (5,'TB005','Bộ dây nối demo');
INSERT INTO rfid_tags(uid,student_id,device_id) VALUES
 ('A1000001',1,NULL),('A1000002',2,NULL),('A1000003',3,NULL),
 ('D1000001',NULL,1),('D1000002',NULL,2),('D1000003',NULL,3),
 ('D1000004',NULL,4),('D1000005',NULL,5);
-- UID giả lập. Thay bằng UID đọc từ RC522 khi có phần cứng.
-- Chưa đăng ký ảnh hoặc đặc trưng khuôn mặt.
