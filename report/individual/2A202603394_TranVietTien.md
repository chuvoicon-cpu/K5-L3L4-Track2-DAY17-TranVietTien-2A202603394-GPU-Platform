# Báo cáo Lab 17 · Trần Việt Tiến

## Thông tin và nguồn bằng chứng

- Học viên Trần Việt Tiến, MSSV 2A202603394.
- Lab K5, L3/L4, Track 2, Day17.
- Ngày thực nghiệm theo timestamp là 01/12/2026. Ngày học chính thức và deadline cần đối chiếu LMS.
- Liên hệ và URL repo cá nhân chưa được học viên cung cấp. Remote hiện tại là repo đề bài.
- S1 chạy trên Tesla T4 Colab, dùng số đo GPU do học viên tải về. S2 được Codex thực thi trên laptop Linux trong workspace của học viên.
- Báo cáo này được Codex soạn theo yêu cầu, có tham gia chọn thử nghiệm, sửa code, đề xuất dự đoán, chạy S2 và thiết kế S3. Học viên cần tự kiểm chứng, giải thích lại và đối chiếu quy định sử dụng AI của lớp trước khi nộp.

## Cách làm và kết quả

CP1 đã kiểm tra GPU và laptop, lưu [env](../../results/env.json), [local](../../results/local.json) và MSSV. Seed được sinh từ MSSV trước phép đo S2. Môi trường Python laptop và Colab khác phiên bản, nên phép đo chỉ so sánh trong cùng phần thí nghiệm.

CP2 đo baseline và profile trước tối ưu. Profile chờ data 5.984 ms/step và move+compute 16.491 ms/step. Ba thay đổi lần lượt là batch inference 64, hai worker DataLoader và AMP FP16 cho train. Inference tăng từ 1409.29 lên 2740.99 ảnh/s, khoảng 1.945 lần. Train giảm từ 842.95 xuống 750.04 ảnh/s. Loss cuối vẫn trong guard, agreement 100%. Lượt AMP được chọn export theo throughput inference quan sát. Mỗi cấu hình mới có một lần đo nên mức tăng inference sau AMP chưa chứng minh quan hệ nhân quả.

[Stack GPU](../../submission/s1/STACK.md) · [Phân tích tối ưu](../../submission/s1/OPTIMISE.md) · [S1 export](../../results/s1.json) · [Raw và profile](../../results/s1/)

CP3 lưu dự đoán AI ở commit 99dea39 trước matrix. Matrix hoàn tất 12/12 ô trên 8 worker. Code process dùng spawn và callable có thể pickle, async dùng semaphore. Đường scaling W1 đo trên 1/2/4/8 process, phân tích fit Amdahl và giới hạn nằm trong FINDINGS.

CP4 shard 6000 kiện đúng một lần, mất 0, trùng 0. So sánh cùng trace và cold start cho CPU và queue policy, p95 chờ giảm từ 166 s xuống 2 s trong simulation. Việc thêm worker tăng worker-giây nhưng giảm task-giây chờ vượt SLO. Live cluster là phần mở rộng chưa đo.

[Dự đoán](../../submission/s2/predictions.yaml) · [FINDINGS](../../submission/s2/FINDINGS.md) · [S2 export](../../results/s2.json) · [Raw S2](../../results/s2/)

CP5 chọn hệ thống phân loại ảnh kiện hàng từ 1 lên 100 trạm. Tải giả định 3000 request/s peak, trung bình 300 request/s, SLO p95 200 ms. Dùng throughput S1 derate 30% và target utilization 70% để sizing 3 GPU T4 tại peak. CPU giả định 500 request/s/replica cần 9 replica. Hai GPU minimum phục vụ dự phòng và tránh cold start. Manifest mô tả deployment, service và custom metric HPA.

[Design YAML](../../submission/s3/design.yaml) · [Thiết kế tám câu hỏi](../../submission/s3/DESIGN.md) · [CPU](../../submission/s3/manifests/preprocess.yaml) · [GPU](../../submission/s3/manifests/classifier.yaml) · [HPA](../../submission/s3/manifests/autoscale.yaml)

## Quyết định và giới hạn

Chọn throughput ảnh/giây để sizing theo một ảnh/request. Với nhiều ảnh/request phải chia throughput cho số ảnh. Little's Law sử dụng latency trung bình giả định, còn p95 batch S1 phục vụ đánh giá tail của batch. Cold start S1 khoảng 0.3533 s chưa gồm scheduling, image pull và node boot nên cần kịch bản deploy cold 30 s.

NUM_WORKERS=2 làm train chậm trong lần đo dù inference tăng. AMP train cũng chậm hơn. Đây là hai thay đổi có tác động khác mong đợi và cần lặp thêm để xác định nguyên nhân. Trace profiler sử dụng vòng train FP32 riêng.

Các lỗi thao tác ban đầu gồm chỉ đổi tag nhưng chưa đổi cấu hình. Đã phát hiện bằng config và pipeline_sha trong JSON, giữ các JSON gốc và dùng tag v2 khi thực sự sửa code. Commit 2b804cb lưu baseline, caa6011 lưu batch 64, d04832b lưu hai worker, d21de2d lưu AMP và export.

## Tự đánh giá

Kết quả kiểm tra cuối phiên đạt status 14/14, S3 consistency 19/19 và public grader 62/67 điểm script. Test có sẵn đạt 11/11 và 15 file FROZEN khớp hash. [Điểm công khai](../../results/score_public.json)


Bộ chấm công khai kiểm tính nhất quán và một phần hiệu năng. Điểm cuối cùng còn phần TA và seed ẩn. Ngưỡng GPU vẫn chưa hiệu chuẩn. S1 chưa đạt mục tiêu inference 3 lần và train 1.8 lần của public grader. Dữ liệu CIFAR-10 đại diện pipeline ảnh, chưa đủ chứng minh chất lượng phân loại kiện hàng.

Thiết kế S3 chưa triển khai. Registry trong manifest là example.invalid, cần build image thật, cấu hình queue bền vững, storage và custom metrics adapter trước áp dụng. Giá GPU 0.50 USD/giờ là giả định, CPU, mạng và storage chưa được đưa vào con số chi phí GPU. Không thực hiện bonus.

Báo cáo và dự đoán có hỗ trợ AI vượt phạm vi được nêu trong RULES.md của starter. Học viên cần làm việc với TA về mức chấp nhận, tự sửa nội dung theo hiểu biết và xác nhận quyền nộp. Lịch sử được giữ theo thời gian thực, không tái tạo commit trước thời điểm thực hiện.

## Nguồn tham khảo

- Tài liệu README, RULES, RUBRIC, CHECKPOINTS và docs trong repo.
- [PyTorch AMP](https://docs.pytorch.org/docs/2.15/notes/amp_examples.html) cho autocast và gradient scaling.
- [NVIDIA CUDA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html) cho driver/runtime.
- [Kubernetes GPU scheduling](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/) cho GPU resource.
- [Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) cho readiness và startup.
- CIFAR-10 qua torchvision, nguồn Krizhevsky 2009 theo prepare_data.py của lab.
