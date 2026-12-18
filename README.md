# ATP-Aware Dual-Guided Graph PPO for LEO Laser Links (`v0.3.0`)

Benchmark và mã nguồn nghiên cứu Python phục vụ đánh giá bài toán **thiết lập liên kết quang liên vệ tinh (LISL)** trên chòm sao LEO có **trễ bắt, bám và hướng búp tia (ATP: Acquisition, Tracking, and Pointing)** nhân quả, kết hợp bộ giải định tuyến đa luồng + tối ưu tốc độ LP (SciPy HiGHS) và đối chứng đầy đủ với các baseline kinh điển lẫn tối ưu toán học (`DuJo`, `Myopic MILP`, `Rolling MILP`).

## 1. Kiến trúc & Điểm mới ở phiên bản `v0.3.0`

- **Môi trường Gymnasium chuẩn hóa (`OBS_VERSION = 3`)**: Mô hình hóa chính xác máy trạng thái ATP nhân quả $b_{e,t} = c_{e,t}(1-c_{e,t-1})$, $a_{e,t} = c_{e,t}\mathbb{1}[h_{e,t} \ge d_e]$, trong đó các link đang acquisition vẫn chiếm dụng LCT nhưng chưa truyền được dữ liệu. Observation bao gồm trạng thái ATP, độ lợi biên đối ngẫu khe trước (`price`, `dual_potential`, `edge_load`), dự báo tầm nhìn cục bộ, và chỉ số vệ tinh chứa đầu cuối (`terminal_satellite`).
- **Kiến trúc `GraphActorCritic` tách nhánh Actor/Critic**:
  - **Pre-Norm + LayerScale Message Passing (`_GraphLayer`)** với hai thành phần truyền tin đồng thời: truyền tin qua các liên kết ISL *đang khả kiến* (`action_mask`) và **gộp thông tin bộ định tuyến trên bo mạch vệ tinh** (*intra-satellite router pooling* qua `terminal_satellite`), khắc phục hiện tượng cô lập thành phần liên thông ở đồ thị terminal.
  - **Critic tách biệt (`v_node_in`, `v_edge_in`, `v_graph_layers`)** và **clip gradient độc lập** giữa `actor_parameters()` và `critic_parameters()`, tránh hiện tượng gradient MSE hàm giá trị áp đảo Actor.
  - **Khởi tạo trực giao quy mô nhỏ** cho `edge_query`, `edge_key` và tầng cuối `_GraphLayer` giúp kiểm soát KL ban đầu ($\approx 2.5\times 10^{-7}$).
  - **Causal Behavioral Cloning warm-start tùy chọn** (`--bc-epochs`, mặc định `0` cho huấn luyện PPO thuần từ đầu ở `dynamic_mesh`; bật cho `starlink_tle` dùng teacher nhân quả `myopic_milp` chỉ trên tập `train`).
- **Bộ baseline đầy đủ**: `greedy`, `exact_mwm`, `persistence`, `dual_greedy`, `dujo` (tái hiện công thức Gu et al., 2026 trên đồ thị động/ATP), `myopic_milp` (1-slot), `rolling_milp` (causal lookahead) và `clairvoyant_rolling_milp` (cận trên ngoại tuyến).
- **Mô hình kênh FSO & TLE/SGP4 thực nghiệm**: Hỗ trợ mô hình suy hao chùm tia Gaussian FSO (`fso_gaussian_capacity_gbps`), tải theo mật độ dân số/hotspot địa lý (`geo_hotspot`), và chia bộ dữ liệu Starlink 2 mặt phẳng theo chu kỳ 24 giờ không chồng lấn (`scripts/build_tle_dataset.py`).

## 2. Cài đặt

Yêu cầu Python 3.10–3.13 (khuyến nghị 3.11), `torch`, `numpy`, `scipy`, `networkx`, `gymnasium`, tùy chọn `sgp4` cho TLE:

```bash
cd leo_graph_rl_env
pip install -e ".[tle]"
python -m leo_graph_rl.smoke
python -m pytest -q
```

Hoặc sử dụng script tự động `scripts/setup_linux_mac.sh` / `scripts/setup_windows.ps1`.

## 3. Tóm tắt kết quả thực nghiệm (`results/paper_v03/`)

### 3.1. Dynamic Mesh (16 vệ tinh, 60 khe $\times$ 10 s, $\tau_{\mathrm{ATP}}=20\text{ s}$, 10 trace test, 5 seeds PPO `2026–2030`)

| Method | Delivered (Gbit) | 95% Bootstrap CI | Starts | $\rho_{\mathrm{ATP}}$ | Jain | Decision Latency |
|---|---:|---:|---:|---:|---:|---|
| Greedy | 4460.2 $\pm$ 935.7 | [3929.5, 5011.7] | 156.8 | 37.2% | 0.618 | 0.04 ms/slot |
| Exact MWM | 3572.8 $\pm$ 830.3 | [3102.5, 4085.9] | 269.1 | 52.0% | 0.674 | 0.90 ms/slot |
| Persistence | 7572.1 $\pm$ 1151.9 | [6886.8, 8236.9] | 64.1 | 15.8% | 0.666 | 0.04 ms/slot |
| Dual Greedy | 8352.8 $\pm$ 1021.4 | [7732.7, 8931.0] | 75.8 | 18.9% | 0.712 | 0.06 ms/slot |
| DuJo (Gu et al., 2026) | 6553.6 $\pm$ 1210.8 | [5840.0, 7248.6] | 336.7 | 63.7% | 0.757 | 140.14 ms/slot |
| Myopic MILP (1-slot) | 7781.4 $\pm$ 942.5 | [7236.4, 8325.0] | 254.2 | 51.3% | 0.837 | 115.12 ms/slot |
| Rolling MILP (Causal) | 11834.1 $\pm$ 611.5 | [11467.7, 12175.3] | 134.8 | 31.9% | 0.919 | 205.40 ms/slot |
| Clairvoyant Rolling MILP (Upper Bound) | 11985.3 $\pm$ 584.4 | [11658.5, 12335.5] | 132.2 | 31.2% | 0.933 | 205.10 ms/slot |
| **Graph PPO (Full, 5 seeds)** | **9748.9 $\pm$ 496.9** | **[9329.2, 10149.1]** | **55.9** | **13.3%** | **0.806** | **8.02 ms/slot*** |
| MLP PPO (5 seeds) | 9633.5 $\pm$ 685.3 | [9143.4, 10106.4] | 44.7 | 10.7% | 0.790 | 7.03 ms/slot* |
| Graph PPO (No Dual, 5 seeds) | 10000.4 $\pm$ 572.7 | [9659.0, 10321.7] | 51.1 | 12.1% | 0.802 | — |
| Graph PPO (No ATP Obs, 5 seeds) | 6782.6 $\pm$ 1890.9 | [6551.7, 7041.3] | 158.6 | 35.0% | 0.644 | — |
| Graph PPO (Delay Surr., 5 seeds) | 9785.0 $\pm$ 460.0 | [9400.6, 10166.0] | 66.4 | 15.4% | 0.818 | — |

*\*Độ trễ đơn tiến trình không tải đo ở `scale_sweep` (`S=16`); khi chạy đánh giá song song 12 worker chia sẻ CPU là `22.45 ms/slot` (`Graph`) và `17.18 ms/slot` (`MLP`).*

### 3.2. Khái quát hóa Zero-Shot (`16 → 128` vệ tinh), Biến thiên ATP ($\tau_{\mathrm{ATP}}$) và Tải (`0.6×–1.5×`)

- **Zero-shot Constellation Scaling** (mô hình học ở `S=16` chuyển thẳng sang `S=32, 64, 128`):
  - `S=16`: `Graph PPO = 10266.4` Gbit (`8.02 ms`) vs `MLP = 9816.7` vs `Rolling MILP = 10965.6` (`247.78 ms`).
  - `S=32`: `Graph PPO = 10267.7` Gbit (`13.83 ms`) — vượt `Rolling MILP` (`9323.3`, `268.01 ms`), `MLP PPO` (`9981.7`) và `DuJo` (`5322.6`, `478.37 ms`).
  - `S=64`: `Graph PPO = 9673.4` Gbit (`25.20 ms`) vs `MLP = 9484.5`, `Dual Greedy = 7399.5`, `Persistence = 6643.1`.
  - `S=128`: `Graph PPO = 9351.9` Gbit (`49.38 ms`) vs `Persistence = 5805.2`, `Dual Greedy = 5772.5` (**+61% throughput**).
- **ATP Delay Sweep** (`n=10`): tại $\tau_{\mathrm{ATP}}=50\text{ s}$ ($d=5$ khe, ngoài phân phối huấn luyện $d=2$), `MLP PPO = 7603.2` và `Graph PPO = 7384.4` Gbit vượt toàn bộ baseline gồm `Dual Greedy` (`5482.6`), `Persistence` (`5061.2`), `Rolling MILP` (`4775.7`, do cửa sổ dự báo $H_{\mathrm{win}}=4 < d+1$) và `DuJo` (`2087.4`).
- **Traffic Load Sweep** (`n=5`): `Graph PPO` đạt `7706.8` Gbit ở `0.6×` (vượt `Rolling MILP = 7533.8`), `10266.4` ở `1.0×` và `12327.3` ở `1.5×`.

### 3.3. Starlink 24-Sat FSO TLE Suite (24 giờ tách lớp `train=16, val=6, test=10`, 3 seeds `2026–2028`)

Trên bộ dữ liệu SGP4 + FSO Gaussian, cấu hình `configs/starlink_tle.yaml` dùng warm-start nhân quả `myopic_milp` trên riêng `starlink_suite/train` (`bc_epochs: 25`) rồi tinh chỉnh PPO (`60` updates). Trên `10` cửa sổ test độc lập: `Persistence = 2638.4 ± 867.0`, `Greedy = 2641.0`, `Exact MWM = 2647.0`, `DuJo = 2949.6 ± 960.6`, `Myopic MILP = 2962.0 ± 960.5`, `Rolling MILP = 2968.1 ± 948.9`. Trung bình 3 seed: `Graph PPO (Full) = 2542.6 ± 127.1` (seed `2026` đạt `2660.9`), `MLP PPO = 2551.2 ± 236.1`, `Graph PPO (No Dual) = 2525.6 ± 133.9` — tốc độ suy luận `8.21 ms/slot` nhanh hơn 16$\times$ so với `DuJo` (`133.07 ms/slot`).

## 4. Hạn chế cần nêu trung thực khi viết paper

1. Trên `dynamic_mesh` (`S=16`), bỏ tín hiệu ATP (`No ATP Obs`) làm sụt thông lượng mạnh (`9748.9 → 6782.6`, `starts` tăng `55.9 → 158.6`), nhưng `No Dual` (`10000.4`) và `Delay Surrogate` (`9785.0`) có khoảng tin cậy 95% giao nhau với `Graph PPO (Full)`: vai trò chính của message passing đồ thị thể hiện rõ nhất ở độ ổn định giữa các seed (`std = 496.9` vs `685.3`) và khái quát hóa zero-shot `16 → 128` vệ tinh (`scale-sweep`).
2. Trên `starlink_tle` (`mount_mode: intra_inter_split`, bậc kết nối trung bình thấp), biến động 3 seed của PPO vẫn nằm dưới `Rolling MILP` (`2968.1`) và sát `Persistence` (`2638.4`); bài toán PPO thuần từ đầu ở không gian trạng thái TLE thưa vẫn là hướng nghiên cứu mở.
3. Mô hình định tuyến vẫn là **fixed shortest-path Dijkstra + LP/HiGHS** tại từng khe chứ chưa tối ưu định tuyến đa đường nguyên như DuJo gốc hay mô hình hàng đợi gói (packet-level queueing).

## 5. Lệnh tái lập toàn bộ kết quả & biểu đồ IEEE

```bash
# 1. Tạo bộ trace Starlink 24h không chồng lấn
python scripts/build_tle_dataset.py

# 2. Chạy toàn bộ thực nghiệm (5-seed dynamic_mesh + 3-seed starlink_tle + 3 sweeps + 5 hình IEEE)
bash scripts/reproduce_paper.sh

# Hoặc chạy riêng từng bước:
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TORCH_NUM_THREADS=1 \
  python scripts/run_paper_experiments.py multiseed --workers 12 --out results/paper_v03/dynamic_mesh
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TORCH_NUM_THREADS=1 \
  python scripts/run_paper_experiments.py starlink --workers 9 --out results/paper_v03/starlink_tle
python scripts/plot_paper_figures.py --root results/paper_v03 --out results/paper_v03/figures
```

Báo cáo kiểm thử chi tiết: [`docs/VALIDATION.md`](docs/VALIDATION.md). Giấy phép mã nguồn: [`LICENSE`](LICENSE) (MIT).
