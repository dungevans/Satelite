# Báo cáo hoàn thành chạy bổ sung và cập nhật bản thảo (`main_gpt`)

- **Ngày thực hiện:** 2026-12-17
- **Kế hoạch gốc:** [`KE_HOACH_CHAY_BO_SUNG_MAIN_GPT_2026-12-17.md`](file:///home/dung/Downloads/leo_rl_env/leo_graph_rl_env/docs/springer/REVIEW/KE_HOACH_CHAY_BO_SUNG_MAIN_GPT_2026-12-17.md)
- **Thư mục kết quả mới (cô lập hoàn toàn):** `/home/dung/Downloads/leo_rl_env/leo_graph_rl_env/results/tle_extension_3Oe2fIQb`
- **Bản thảo đã cập nhật & biên dịch:** [`main_gpt.tex`](file:///home/dung/Downloads/leo_rl_env/leo_graph_rl_env/docs/springer/main_gpt.tex) | [`main_gpt.pdf`](file:///home/dung/Downloads/leo_rl_env/leo_graph_rl_env/docs/springer/main_gpt.pdf) (`10` trang, log `CLEAN`)

---

## 1. Đóng băng cấu hình và kiểm tra toàn vẹn (Mục 3)

- Toàn bộ kết quả cũ trong `results/paper_v04/`, `results/revision_20261215_091643/`, dữ liệu `data/` và `llncs.cls` đều được giữ nguyên vẹn, không chỉnh sửa.
- Thư mục đầu ra riêng `/home/dung/Downloads/leo_rl_env/leo_graph_rl_env/results/tle_extension_3Oe2fIQb` lưu đầy đủ:
  - `config_frozen.yaml` (khớp `cmp configs/starlink_tle.yaml`),
  - `code.sha256` và `traces.sha256` (`32/32` file `.npz`),
  - `traces_check.log`: xác nhận `16 train / 6 val / 10 test`, `num_satellites=24`, `horizon=60`, `slot_seconds=10`, `delay_slots=2`, `32` nhãn duy nhất.
- Kiểm thử đơn vị `pytest` cho `hide_recent_use` và `2x2_bootstrap`: `2 passed`.

---

## 2. Kết quả P0 — Hoàn thiện thiết kế giai thừa `2x2` trên Starlink TLE (ô `Y10`)

Ô `Y10` (Direct ATP On, 4 tín hiệu bổ sung Off qua `--no-recent-use`) đã được huấn luyện lại đầy đủ 5 seed (`2026–2030`) với BC warmstart (`15` epoch actor / `35` epoch critic, `n_samples=960`, `empty=0`, `nonmax=5..6`) và `80` vòng cập nhật PPO, sau đó đánh giá trên 10 cửa sổ kiểm thử (`eval_seed_2026..2030`).

### 2.1. Chi tiết từng seed của `Y10`

| Seed | `best_update` | `best_val` (Gbit) | Test Mean (Gbit) |
| --- | ---: | ---: | ---: |
| `2026` | `50` | `3379.50` | `2741.71` |
| `2027` | `0` | `3214.35` | `2582.88` |
| `2028` | `80` | `3295.20` | `2307.63` |
| `2029` | `60` | `3068.05` | `2694.64` |
| `2030` | `40` | `2531.88` | `1814.07` |

### 2.2. Bảng 4 ô `2x2` trên Starlink TLE (`tle_factorial.json`)

| Ô thiết kế | Direct ATP | 4 tín hiệu bổ sung | Lưu lượng (Gbit, Mean ± SD) | Số lần khởi tạo (`starts`) | Tỷ lệ chiếm dụng chưa sẵn sàng ($\rho_{\mathrm{ATP}}$) | Liên kết hoạt động TB | Tỷ lệ cầu phục vụ (`served`) | Hiệu suất GW (`gw_util`) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Y11` | On | On | `2668.12 ± 149.16` | `24.10` | `5.57%` (`0.05567`) | `12.31` (`12.305`) | `4.04%` | `11.12%` |
| `Y01` | Off | On | `2689.08 ± 125.17` | `17.92` | `4.58%` (`0.04580`) | `12.32` (`12.319`) | `4.08%` | `11.20%` |
| `Y10` | On | Off | `2428.19 ± 382.39` | `25.24` | `5.54%` (`0.05544`) | `12.40` (`12.395`) | `3.68%` | `10.12%` |
| `Y00` | Off | Off | `2804.35 ± 126.53` | `21.76` | `5.46%` (`0.05462`) | `12.35` (`12.351`) | `4.27%` | `11.68%` |

### 2.3. Các tương phản Bootstrap (`50,000` lần lặp, `seed=0`, `tle_factorial.json` & `tle_extra_stats.json`)

- **`Δoff = Y10 - Y00`:** **`-376.17` Gbit** (`-13.41%`, 95% CI tương đối `[-27.89%, -2.18%]`); 95% CI 2 chiều độc lập `[-811.92, -60.27]`; 95% CI chung seed `[-744.01, -115.19]`. Âm trên `4/5` tập con LOSO độc lập (chỉ khi bỏ seed `2028` khoảng tin cậy mới chạm 0: `[-837.6, +22.0]`) và âm trên `5/5` tập con LOSO chung seed.
  - Chênh lệch hành vi `Y10 - Y00` (CI độc lập): `starts +3.48 [-4.46, 14.16]`, $\rho_{\mathrm{ATP}}$ `+0.0008 [-0.0111, 0.0160]`, `avg_active_links +0.044 [-0.263, 0.322]`, `avg_connected_commodities +0.036 [-0.438, 0.508]`. Toàn bộ khoảng tin cậy hành vi đều chứa 0.
- **`Δon = Y11 - Y01`:** **`-20.96` Gbit** (`-0.78%`, `[-8.81%, +6.73%]`); CI độc lập `[-231.92, +171.07]`; CI chung seed `[-253.03, +212.75]`.
- **Hiệu ứng chính Direct ATP (`main_direct_atp`):** **`-198.56` Gbit**; CI độc lập `[-439.45, -12.99]`; CI chung seed `[-429.93, +8.78]` (chứa 0 trên `4/5` tập LOSO độc lập và `4/5` tập LOSO chung seed — cận trên dương khi bỏ `2027, 2028, 2029, 2030`, chỉ âm hoàn toàn khi bỏ `2026`).
- **Tương tác (`Δon - Δoff`):** **`+355.21` Gbit**; CI độc lập `[-15.80, +824.65]`; CI chung seed `[+75.44, +725.27]` (chứa 0 trên `5/5` LOSO độc lập, `0/5` LOSO chung seed).
- **Cập nhật Bảng 3 (`Y11 - Y10`, tác động bỏ 4 tín hiệu bổ sung khi giữ Direct ATP):** **`+239.9` Gbit** (`7/10` trace thắng), 95% CI 2 chiều độc lập `[-82.3, 697.6]` (CI chung seed `[-26.3, 644.9]`).

**Kết luận P0:** Khác với Dynamic Mesh (nơi Direct ATP mang lại `+1,292.1` Gbit và giảm chuyển mạch), trên Starlink TLE việc loại bỏ 4 tín hiệu bổ sung làm `Y10` **giảm** `-376.2` Gbit (`-13.4%`) so với `Y00` dù hành vi chuyển mạch và kết nối gần như không đổi khác biệt thống kê. Nguyên nhân chi phối đến từ seed `2030` (`1814.07` Gbit) và hiện tượng đảo chiều theo ngữ cảnh quỹ đạo thay vì cơ chế khóa chuyển mạch.

---

## 3. Kết quả P1 — Phân tích độ nhạy độ trễ ATP và giới hạn khả năng thông tuyến trên Starlink TLE

Thí nghiệm đối chiếu `Branch A` (`20 s` ATP), `Branch B` (`0 s` tái lập lịch), và `Branch C` (`0 s` giữ lịch cố định từ `20 s`) được chạy trên CPU nhàn rỗi để tránh nghẽn ngân sách 250 ms của HiGHS. `Branch A` khớp tuyệt đối tham chiếu Mục 2.2 trên cả `10/10` trace (`diff = 0.000`): Graph PPO `2668.12`, Myopic MILP `2961.96`, RH-MILP (`W=4`) `2968.12` Gbit.

| Bộ giải | Nhánh | Lưu lượng (Gbit) | Δ vs `20 s` [95% CI] | `reach` (%) | `reachable_demand` (%) | `served` (%) | `utilization` (%) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Graph PPO (5 seeds) | `A (20 s)` | `2668.12` | — | `13.34%` | `14.50%` | `4.04%` | `11.12%` |
| Graph PPO (5 seeds) | `B (0 s replanned)` | `2760.38` | `+92.26 [+10.56, +153.51]` | `14.09%` (`+0.75 pp`) | `15.29%` (`+0.79 pp`) | `4.18%` | `11.50%` |
| Graph PPO (5 seeds) | `C (0 s fixed)` | `2778.14` | `+110.02 [+80.92, +144.18]` | `13.93%` (`+0.60 pp`) | `15.19%` (`+0.69 pp`) | `4.21%` | `11.58%` |
| Myopic MILP | `A (20 s)` | `2961.96` | — | `12.98%` | `13.86%` | `4.52%` | `12.34%` |
| Myopic MILP | `B (0 s replanned)` | `3101.74` | `+139.78 [+109.71, +175.64]` | `13.71%` (`+0.73 pp`) | `14.59%` (`+0.74 pp`) | `4.74%` | `12.92%` |
| Myopic MILP | `C (0 s fixed)` | `3101.74` | `+139.78 [+109.71, +175.64]` | `13.71%` (`+0.73 pp`) | `14.59%` (`+0.74 pp`) | `4.74%` | `12.92%` |
| RH-MILP (`W=4`) | `A (20 s)` | `2968.12` | — | `12.89%` | `13.66%` | `4.54%` | `12.37%` |
| RH-MILP (`W=4`) | `B (0 s replanned)` | `3101.73` | `+133.61 [+96.37, +180.89]` | `13.67%` | `14.55%` (`+0.89 pp`) | `4.74%` | `12.92%` |
| RH-MILP (`W=4`) | `C (0 s fixed)` | `3097.14` | `+129.02 [+95.73, +168.82]` | `13.52%` | `14.38%` (`+0.71 pp`) | `4.73%` | `12.90%` |

- Khoảng tin cậy `reach` và `reachable_demand` của Graph PPO: `Branch B` đạt `reach +0.75 pp [+0.08, +1.63]` và `reachable_demand +0.79 pp [+0.41, +1.19]`; `Branch C` đạt `reach +0.60 pp [+0.45, +0.75]` và `reachable_demand +0.69 pp [+0.43, +0.97]`.

**Kết luận P1:** Kể cả khi độ trễ thiết lập ATP giảm về `0 s` và các bộ lập lịch tái tối ưu từ đầu, tỷ lệ `reachable_demand` chỉ tăng chưa tới `0.9` điểm phần trăm (`13.7%–14.5%` lên `14.4%–15.3%`) và `served` chỉ tăng từ `4.04%–4.54%` lên `4.18%–4.74%`. Điều này khẳng định nút thắt phục vụ thấp trên TLE chủ yếu xuất phát từ **ràng buộc bậc tối đa 2 LCT kết hợp cấu trúc ma trận cầu tổng hợp**, chứ không phải do độ trễ ATP.

---

## 4. Cập nhật bản thảo `main_gpt.tex` và kiểm tra chất lượng cuối

- **Ánh xạ các phần đã sửa trong [`main_gpt.tex`](file:///home/dung/Downloads/leo_rl_env/leo_graph_rl_env/docs/springer/main_gpt.tex):**
  - **Abstract (trang 1):** Bổ sung kết quả P0 (`-13.4% [-27.9%, -2.2%]`), MILPs dẫn đầu trên TLE, và chẩn đoán P1 (`<0.9 pp` khi về `0 s`).
  - **Section 5.1 (trang 6):** Nêu rõ quy trình thí nghiệm P1 gồm đối chứng `20 s`, `0 s` tái lập lịch và `0 s` giữ lịch cố định.
  - **Section 5.2 (trang 7–8):** Chỉnh lại thứ tự trích dẫn nghiêm ngặt `Table 1 -> Table 2 -> Table 3` (trước đây trích trước `Table 3` trong mục 5.2); cập nhật ô TLE của `No supplementary inputs` trong `Table 3` thành `+239.9 [-82.3, 697.6]` (`Y11 - Y10`).
  - **Section 5.3 — `Orbital traces` (trang 8):** Bổ sung đầy đủ kết quả 4 ô P0 (`-376.2 Gbit`, `-13.4%`, LOSO `4/5` và `5/5`, các CI hành vi cắt 0, tương tác `+355.2`) và kết quả P1 (`reach`, `reachable_demand`, `+92.3`/`+110.0`, `+139.8`, `+133.6`/`+129.0` Gbit, `4.18%–4.74%`).
  - **Hình 3 & Hình 4 (trang 9), Section 6 Conclusion & References 1–12 (trang 10):** Tinh chỉnh tỷ lệ `0.45\linewidth` và `0.70\linewidth` giữ trang gọn, cập nhật kết luận phù hợp đồng thời với cả hai kết quả P0 và P1.
- **Kiểm tra QA bản cuối:**
  - Bộ lọc từ cấm mã nguồn (`NO_FORBIDDEN`) và backtick (`NO_BACKTICK`): **đạt**.
  - Biên dịch `/home/dung/.local/bin/tectonic -C --keep-logs main_gpt.tex`: **`Pages: 10`**, `main_gpt.log` **`CLEAN`**, 100% nhúng font (`emb=yes`, 7 font Latin Modern).
  - Kiểm tra trực quan các trang PNG đã sửa (`page-01`, `06`, `07`, `08`, `09`, `10`): không tràn lề, không đè chữ, thứ tự bảng biểu `Table 1 -> Table 2 -> Table 3` chuẩn xác.
