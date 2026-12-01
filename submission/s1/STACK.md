# Stack GPU

Nguồn quan sát là [env.json](../../results/env.json).

| Tầng | Quan sát |
|---|---|
| GPU | Tesla T4, 15360 MiB, compute capability 7.5 |
| Driver NVIDIA | 580.82.07 |
| CUDA của wheel PyTorch | 13.0 |
| cuDNN | Mã phiên bản 92800 |
| PyTorch | 2.14.1+cu130 |
| Python | 3.13.16 |

Driver kết nối framework với thiết bị. PyTorch phân phối CUDA runtime và các thư viện phù hợp trong môi trường cài đặt. Giá trị CUDA từ nvidia-smi mô tả khả năng driver.

Nếu driver không đáp ứng runtime, lỗi có thể xuất hiện lúc khởi tạo CUDA hoặc chạy kernel, chẳng hạn thông báo driver insufficient. Cần kiểm tra bảng tương thích theo cả major và minor. CUDA cùng major có cơ chế minor compatibility với giới hạn tính năng. [NVIDIA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)

Một kernel chỉ có cubin sm_90 không chạy được trên T4 sm_75. Cần build có sm_75 hoặc PTX tương thích với thiết bị và driver. Kiểm tra kiến trúc wheel và dependency trước khi quy lỗi cho Python. [CUDA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/)
