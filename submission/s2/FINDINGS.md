# Thực nghiệm S2

Dự đoán được lưu ở commit 99dea39 trước matrix. Chú thích đầu file dự đoán được xóa sau phép đo, các giá trị và lý do giữ nguyên. Hash dự đoán trong matrix.json đối chiếu với phiên bản ở commit 99dea39. Code S2 được sửa trước matrix đầu tiên và đã kiểm tra trên dữ liệu kiểm thử.

Matrix dùng 8 worker. W1 có 16 task, W2 có 16 task, W3 có 96 task. Start-up pool nằm trong vùng đo.

| Workload | Mode | Dự đoán speed-up | Đo speed-up |
|---|---|---:|---:|
| w1 | threads | 0.95 | 0.74 |
| w1 | processes | 3.50 | 2.97 |
| w1 | async | 1.00 | 1.11 |
| w2 | threads | 3.00 | 4.16 |
| w2 | processes | 2.50 | 3.26 |
| w2 | async | 1.00 | 0.96 |
| w3 | threads | 7.00 | 7.36 |
| w3 | processes | 5.00 | 4.14 |
| w3 | async | 7.50 | 7.46 |

W1 giữ GIL nên threads khó tăng tốc. Process có khả năng dùng nhiều lõi nhưng 16 task có thể chưa đủ amortize spawn. W2 nhả GIL trong hashlib nên threads có thể chạy C song song. Async W1/W2 gọi CPU đồng bộ trong event loop nên bị tuần tự hóa. W3 chờ socket và hưởng lợi từ chồng lấp IO. Sai lệch dự đoán chịu ảnh hưởng CPU khả dụng, tải nền và overhead pool. Các số trong bảng là kết quả thực tế kể cả khi chậm hơn dự đoán.

## Spawn và sharding

Process runner dùng hàm top-level với partial, tránh lambda không pickle được. Demo mở pool trong main guard và giữ start method spawn. Async dùng Semaphore cùng gather để giới hạn concurrency và giữ thứ tự.

Shard dùng full parcel ID và CRC32 ổn định giữa process. Kết quả 6000 kiện, xử lý đúng một lần 6000, mất 0, trùng 0, imbalance 1.0233. Hash ngẫu nhiên của chuỗi Python có thể khác giữa process, còn chia theo depot tạo skew. CRC32 phù hợp phân vùng dữ liệu lab, các đầu vào đối kháng cần cơ chế hash khác.

## Đường scaling và Amdahl

| n | Giây | Speed-up | Efficiency |
|---:|---:|---:|---:|
| 1 | 4.1998 | 1.000 | 1.000 |
| 2 | 2.3261 | 1.806 | 0.903 |
| 4 | 1.9275 | 2.179 | 0.545 |
| 8 | 1.5031 | 2.794 | 0.349 |

Fit bình phương tối thiểu trên 1/S = s + (1-s)/n cho s thô = 0.2455, giá trị giới hạn vật lý [0,1] = 0.2455. Mô hình giả định workload cố định, core tương đương và overhead nhỏ. Spawn, quota CPU và tải nền có thể làm fit vượt miền hoặc sai số lớn. Cần báo cả đường đo và giới hạn này.

## CPU và queue policy

Cùng seed 1004, cold start 0.353309 s lấy từ S1.

| Policy | p95 wait s | Worker-giây | Cost |
|---|---:|---:|---:|
| CPU | 166 | 249.0 | 33036.00 |
| Queue | 2 | 415.0 | 415.60 |

CPU mô phỏng chỉ đạt khoảng 15% khi worker IO bận, thấp hơn target 60%. Queue policy bổ sung capacity cho backlog, tính cả worker đang start và đợi hai chu kỳ trống trước giảm scale. Cost gồm worker-giây và 0.2 lần task-giây chờ vượt SLO 2 s. Độ dài cửa sổ drain là max(5 s, cold/2), một lựa chọn heuristic đã kiểm tra trên seed bổ sung 101–110 với cold 0.35/10/25/40 s. Đây là kết quả simulation. Chế độ live chưa được đo trong bài nộp này.

[Matrix](../../results/s2/matrix.json) · [Scaling](../../results/s2/scale_w1_processes.json) · [Shard](../../results/s2/shard.json) · [CPU](../../results/s2/autoscale_cpu_sim.json) · [Queue](../../results/s2/autoscale_queue_sim.json)
