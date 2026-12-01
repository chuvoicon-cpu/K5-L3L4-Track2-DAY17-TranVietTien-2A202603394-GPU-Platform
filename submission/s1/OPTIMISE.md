# Thực nghiệm S1

Bản tổng hợp có hỗ trợ AI, dựa trên JSON GPU do học viên cung cấp từ Colab. Các giả thuyết được trao đổi trong phiên làm việc trước từng thay đổi. Tài liệu tổng hợp được viết sau phép đo.

Profile baseline có median chờ dữ liệu 5.984 ms và move+compute 16.491 ms mỗi step. Move+compute gộp cả truyền dữ liệu và tính toán. Throughput inference đo end-to-end, còn p95 là thời gian mỗi batch sau truyền input lên GPU.

| Tag | Train ảnh/s | Loss cuối | Infer ảnh/s | p95 batch ms | Cold s | Agreement |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 842.95 | 1.9167 | 1409.29 | 5.74 | 0.1874 | 100% |
| infer-batch64-v2 | 840.25 | 1.9462 | 2084.25 | 7.54 | 0.3148 | 100% |
| infer64-workers2-v2 | 778.02 | 1.8756 | 2492.90 | 15.57 | 0.3433 | 100% |
| infer64-workers2-amp-train-v2 | 750.04 | 1.8274 | 2740.99 | 13.62 | 0.3533 | 100% |

1. Batch inference 16 lên 64 nhằm giảm overhead mỗi ảnh và tăng mức sử dụng GPU. Train giữ batch 16. Inference tăng 1.48 lần so baseline, p95 batch tăng. Commit caa6011 lưu code tương ứng.
2. Tăng NUM_WORKERS từ 0 lên 2 nhằm chồng lấp chuẩn bị dữ liệu. Inference tăng từ 2084 lên 2493 ảnh/s nhưng train giảm từ 840 xuống 778 ảnh/s. Chi phí tạo process, truyền batch và giới hạn CPU có thể ảnh hưởng. Cần nhiều lần lặp và profile CPU để xác nhận nguyên nhân. Commit d04832b.
3. AMP FP16 cùng GradScaler chỉ áp dụng cho train, nhằm tận dụng Tensor Core của T4. Train thực tế giảm từ 778 xuống 750 ảnh/s. Loss cuối vẫn trong 1.15 lần baseline. Batch nhỏ và overhead scaler là các giả thuyết cần kiểm chứng. Inference vẫn FP32 và thay đổi trọng số sau train, nên mức tăng inference trong lượt này chưa xác lập quan hệ nhân quả với AMP. Commit d21de2d.

Lượt AMP được export vì có throughput inference cao nhất trong các lượt hiện có. Đạt khoảng 1.94 lần baseline. Ngưỡng công khai T4 là 3 lần và đang chưa hiệu chuẩn. Tốc độ train cũng chưa đạt ngưỡng tăng tốc công khai.

Các lượt change-me và infer-batch64 trước v2 là phép đo lặp với code cũ. Mỗi tag tối ưu chính đã có hash khác và commit riêng. Kết quả chỉ có một lần cho mỗi cấu hình nên còn nhiễu hệ thống và ảnh hưởng warmup. Benchmark kiểm agreement với FP32 cùng trọng số, chưa chứng minh accuracy ứng dụng kiện hàng.

[Raw benchmark](../../results/s1/) · [Profile](../../results/s1/profile_baseline_summary.json) · [Export](../../results/s1.json)
