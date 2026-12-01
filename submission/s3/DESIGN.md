# Thiết kế LogiX-VN Parcel Classifier

Thiết kế đề xuất có hỗ trợ AI. Tải, giá và latency dịch vụ là giả định để sizing. Hệ thống chưa triển khai Kubernetes và chưa được load test.

## 1. Ứng dụng và tải

Một request mang một ảnh cùng parcel_id. Từ một trạm lên 100 trạm, giả định mỗi trạm peak 30 ảnh/s, toàn hệ thống 3000 request/s và trung bình 300 request/s. Mục tiêu p95 end-to-end 200 ms. Nếu lượng ảnh tăng gấp đôi, tính lại replica với 6000 request/s, giữ headroom và tăng capacity queue. CIFAR-10 chỉ đại diện kích thước workload, model cần train trên dữ liệu kiện hàng trước ứng dụng thực tế.

## 2. Nút thắt và bằng chứng

S1 đo 2740.99 ảnh/s với batch 64 trên T4. Chọn năng lực thiết kế bằng 70% số này để dành chỗ cho decode, mạng và batching. CPU preprocess giả định 500 request/s/replica và cần benchmark riêng. S2 queue policy có p95 wait 2 s so CPU 166 s ở trace lab. Các số S2 minh họa lựa chọn tín hiệu scale, cần hiệu chuẩn lại cho dịch vụ 200 ms.

## 3. Sizing

CPU cần ceil(3000/(500×0.7)) = 9 replica. GPU cần ceil(3000/(1918.695×0.7)) = 3 replica, mỗi replica một T4.

Little's Law dùng W trung bình giả định 0.01 s cho CPU và 0.05 s cho GPU, L tương ứng 30 và 150. S1 p95 là mỗi batch, còn W trong Little là trung bình thời gian ở tầng. Budget SLO đề xuất CPU 20 ms, queue/batching 80 ms, GPU 50 ms, network/result 50 ms. Các budget cần kiểm chứng bằng trace end-to-end.

Tải đến trong cold start benchmark là 3000×0.353309 = 1059.93 request. Cold đo được chưa gồm pull image, schedule và node startup. Nếu deploy cold là 30 s, tải đến là 90000 request. Backlog ròng còn tùy capacity của pod Ready. Giữ tối thiểu hai GPU ấm và scale trước giờ cao điểm để bảo vệ SLO.

## 4. Kiến trúc

```mermaid
flowchart LR
    Camera --> API[CPU decode và kiểm tra]
    API --> Queue[Hàng đợi bền vững]
    Queue --> GPU[T4 phân loại theo batch]
    GPU --> DB[Lưu theo parcel_id]
    DB --> Result[Kết quả]
```

CPU và GPU dùng Deployment riêng. Queue do dịch vụ bền vững quản lý, retry có giới hạn và dead-letter queue. Batch tối đa 64 và thời gian gom tối đa 10 ms là cấu hình dự kiến. CPU có thể scale theo utilization sau load test. GPU scale theo queue depth và tuổi bản ghi lâu nhất, giữ minimum 2 và maximum 8. HPA custom metric cần adapter và metric thực tế trước triển khai.

## 5. GPU và quota

T4 phù hợp bằng chứng S1. Chọn dedicated một GPU/pod để latency dễ dự đoán. Time slicing giảm chi phí cho tải thưa nhưng các pod tranh tài nguyên. MPS cần đo isolation, còn T4 không hỗ trợ MIG. Namespace dự kiến quota 8 GPU. Với nhiều team, có thể dùng Kueue cho batch jobs và dành riêng capacity inference.

## 6. Manifest

Ba file ở manifests mô tả CPU, GPU và autoscaler. Registry example.invalid là chỗ giữ tên cho image ứng dụng chưa được xây dựng. API HTTP phải cung cấp /live và /ready, /ready chỉ trả thành công sau khi nạp model và warmup. GPU node cần driver và NVIDIA device plugin. Queue, storage, registry và custom metrics adapter cần được cấu hình khi triển khai. Kiểm tra hiện tại là YAML và consistency checker, chưa có server-side validation trên cluster. [GPU scheduling](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/) · [Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)

## 7. Hỏng hóc

- Ảnh từ camera hỏng hoặc quá lớn. Phát hiện qua decode_error_rate và input_bytes. Xử lý bằng Giới hạn dung lượng, đưa ảnh lỗi vào dead-letter queue.
- Model tải lỗi hoặc GPU OOM. Phát hiện qua readiness thất bại, restart_count, GPU memory. Xử lý bằng Giữ pod cũ Ready, rollback model, giới hạn batch.
- Retry làm một kiện bị phân loại nhiều lần. Phát hiện qua duplicate parcel_id và retry_rate. Xử lý bằng Idempotency key parcel_id, ack sau khi lưu kết quả.
- Burst camera vượt khả năng GPU. Phát hiện qua oldest_message_age và queue_depth. Xử lý bằng Scale theo backlog, giới hạn hàng đợi, trả backpressure.

## 8. Chi phí và lựa chọn

Giá giả định 0.50 USD/GPU-giờ, dùng để lập ngân sách và cần thay bằng báo giá khi thuê. Minimum hai GPU là 48 GPU-giờ/ngày. Giữ peak 3 GPU cả ngày là 72 GPU-giờ/ngày. Kịch bản 22 giờ dùng 2 GPU và 2 giờ dùng 3 GPU tốn 25.00 USD/ngày. Với 300×86400 request/ngày, chi phí GPU là 0.000965 USD/1000 request. Cần cộng CPU, queue, lưu trữ, mạng và vận hành khi tính tổng.

Phương án rẻ hơn dùng một GPU minimum, tốn 24 GPU-giờ/ngày trước peak. Giá phải trả là mất dự phòng khi GPU lỗi và backlog tăng trong cold start. Scale-to-zero phù hợp batch offline hơn vì cold deploy có thể vượt SLO. Thay đổi giá GPU gấp đôi sẽ làm thành phần chi phí GPU gấp đôi.
