# ANSWER_REVIEW_2026-12-17_02 — Báo cáo phản hồi điểm-đối-điểm sau chỉnh sửa hoàn chỉnh

- **File phản hồi:** thứ `02` (`ANSWER_REVIEW_2026-12-17_02.md`)
- **Ngày hoàn tất:** `17/12/2026`
- **Tài liệu phản biện được trả lời:** `docs/springer/REVIEW_ICISN_2027_2026-12-16.md` và `docs/springer/ANSWER_REVIEW/REVIEW_ANSWER_2026-12-16_01.md`
- **Bản thảo sau chỉnh sửa:** `docs/springer/main.tex` -> `docs/springer/main.pdf` (**10 trang**, log biên dịch `CLEAN` với `0` Overfull/Underfull/Warning, `100%` font nhúng `emb: yes`).
- **Kiểm thử tự động:** `62` unit test đạt `100%` (`pytest -q`, bao gồm `tests/test_icisn_revision.py`).
- **Tài nguyên dữ liệu mới:** Lưu tách biệt hoàn toàn dưới `results/revision_20261216_icisn/`, không thay đổi `results/paper_v04/`, `results/revision_20261215_091643/` hay `data/processed/starlink_suite/`.

---

## Bảng tổng hợp trạng thái 10/10 mục phản biện

| Mục | Vấn đề phản biện nêu | Trạng thái | Cách xử lý & cập nhật chính |
| :--- | :--- | :--- | :--- |
| **1** | Khuyến nghị `Myopic MILP` mâu thuẫn với Bảng 1 | **Đã xử lý** | Đổi sang diễn đạt trung lập khớp Bảng 1 (`0.21%` thấp hơn `RH-MILP`, `8.76` vs. `20.03 ms/slot`), bỏ câu khẳng định tối đa lưu lượng. |
| **2** | Thiếu đối chiếu trực tiếp với bài lập lịch LISL bằng RL | **Đã xử lý** | Thêm trích dẫn và đối chiếu xác minh được với **Wang et al. (IEEE TCOMM 2024)** trong Introduction & References. |
| **3** | Lý do chọn GNN còn yếu; thiếu ghép cặp tại $S=64, 128$ | **Đã xử lý + kiểm chứng** | Chạy inference ghép cặp 10 trace ở $S \in \{16, 32, 64, 128\}$; cập nhật Mục 5.2–5.3 với 1-way/2-way CI và hạ lập trường về "kiến trúc khả thi". |
| **4** | Số `10.1%` gộp 6 biến; cần thiết kế $2 \times 2$ | **Đã xử lý + train mới** | Train 5 seed biến thể `no_recent_use_only` (`Y10`), phân tích $2 \times 2$ bootstrap chung chỉ số; chứng minh hiệu ứng chính `Direct ATP` dương (`+764.0 Gbit`) & tương tác âm (`-1056.2 Gbit`). |
| **5** | Bất đối xứng dự báo (`12` vs `4–6` khe) | **Đã xử lý + train mới** | Train 5 seed `Graph PPO` với `preview_slots = 4` (`9887.3 Gbit`, CI cắt 0 vs `12` khe); làm rõ khác biệt loại thông tin dự báo với MILP. |
| **6** | Khóa `STOP` / ép matching cực đại | **Đã xử lý + kiểm chứng** | Phát lại 2 nhánh tích lũy trọn 60 khe đo non-maximal, đổi đường đi & $\Delta\text{Gbit}$ trên Mesh & TLE; cập nhật mô tả miền hành động. |
| **7** | TLE chỉ 1 ngày & đổi gateway làm đổi nhu cầu | **Đã xử lý + kiểm chứng** | Chạy TLE qua 3 ngày (`01–03/12/2026`) × 3 chế độ gateway (`top_degree`, `slot0_degree`, `fixed`) + đối chứng giữ cố định tập đích (`58595.6 Gbit`). |
| **8** | Đảo thứ hạng ở ATP dài trộn vật lý và $d_e/5$ | **Đã thu hẹp phạm vi** | Hoãn train $40\text{ s}$ theo đề xuất ưu tiên; bổ sung lưu ý dịch chuyển đặc trưng $d_e/5$ và rào kết luận thành độ nhạy chuyển giao trọng số `20 s`. |
| **9** | Thiếu gắn `53.2x` với ngân sách P95 & dùng nhầm `"power"` | **Đã xử lý + lập bảng** | Bỏ chữ `"power"`; bổ sung phân tích lọc theo ngân sách P95 quan sát được (`dec_p95` & `total_p95`) tách riêng quyết định và cả bước. |
| **10** | Sai trường hợp biên `d >= W`, dẫn chiếu Duration & vị trí Hình 4 | **Đã xử lý triệt để** | Sửa điều kiện biên sang $d_e \ge W$ (hoặc $d_e \ge H$ cuối tập), sửa `Duration` -> `Fig. 4`, đưa `Fig. 4` về trang 9 cùng Mục 5.3 trước `Conclusion`. |

---

## Phản hồi chi tiết từng mục (Point-by-Point Response)

### Mục 1 — Mâu thuẫn khuyến nghị `Myopic MILP` với Bảng 1
1. **Nhận xét gốc:** Bảng 1 cho thấy `RH-MILP` đạt `2968.1 Gbit` (`20.03 ms/slot`) cao hơn `Myopic MILP` `2962.0 Gbit` (`8.76 ms/slot`), nên câu *"Myopic MILP is thus preferable on TLE for maximizing volume"* mâu thuẫn với số liệu.
2. **Thay đổi đã thực hiện:** Loại bỏ câu khuyến nghị trên; thay bằng mô tả trung lập khớp số liệu Bảng 1 và nhấn mạnh không khẳng định tương đương thống kê; bổ sung nhận định điều kiện sử dụng (tiết kiệm ms chỉ có ý nghĩa dưới ngân sách độ trễ/tính toán chặt hơn hoặc mạng lớn hơn, không suy diễn sang phần cứng bay).
3. **Vị trí trong bài:** Trang 7–8, Mục 5.2 (*Throughput, observed P95 budgets, and TLE checks*).
4. **Tệp dữ liệu & kiểm thử:** Bảng 1 và `results/paper_v04/starlink_tle/aggregated_summary.json`; `results/revision_20261215_091643/review_checks/p06_uniform_latency.json`.
5. **Kết quả định lượng đã xác minh:** Trên TLE, `Myopic MILP` đạt lưu lượng trung bình thấp hơn `0.21%` so với `RH-MILP` (`2962.0` vs. `2968.1 Gbit`) trong khi tiêu tốn `8.76` vs. `20.03 ms/slot` (`RH-MILP` chậm hơn `5.5x` so với `Graph PPO` `3.64 ms/slot`).
6. **Giới hạn còn lại:** Chưa có CI ghép cặp trực tiếp giữa `Myopic MILP` và `RH-MILP` trên TLE nên không kết luận tương đương hay vượt trội thống kê.

---

### Mục 2 — Đối chiếu công trình lập lịch LISL động bằng RL (Wang et al., IEEE TCOMM 2024)
1. **Nhận xét gốc:** Danh mục tham khảo chưa đối chiếu với nghiên cứu MADRL cho lập lịch LISL động kết hợp định tuyến (IEEE TCOMM 2024, `10.1109/TCOMM.2023.3347775`).
2. **Thay đổi đã thực hiện:** Bổ sung `\bibitem{wang2024}` (trích dẫn [4] trong PDF) và thêm đoạn đối chiếu trực tiếp ngay trong Introduction (chỉ nêu các điểm đã xác minh từ tóm tắt IEEE chính thức, không dùng từ "tiết kiệm tín hiệu" hay tuyên bố "đầu tiên").
3. **Vị trí trong bài:** Trang 1–2, Mục 1 (*Introduction*), đoạn 2–3; Trang 10, *References* `[4]`.
4. **Tệp dữ liệu & kiểm thử:** Đã xác minh thông tin xuất bản *IEEE Trans. Commun.*, vol. 72, no. 5, pp. 2762–2778 (2024) và tóm tắt kỹ thuật IEEE Xplore (`10375570`).
5. **Kết quả định lượng đã xác minh:** Không áp dụng (cập nhật tổng quan tài liệu).
6. **Giới hạn còn lại:** Chưa đối chiếu chi tiết cơ chế trễ thu nhận và độ dài nhìn trước bên trong toàn văn của `[4]`; sự khác biệt chỉ dựa trên phạm vi cấu hình (3 LISL cố định + 1 LISL động, MADRL + compressed sensing hướng năng lượng và độ trễ truyền thông vs. vòng lặp LP định tuyến cố định để cô lập đánh đổi giữ/chuyển dưới trễ ATP và phân tích horizon RH-MILP).

---

### Mục 3 — Lý do chọn GNN và ghép cặp `Graph PPO` vs. `Local MLP` trên quy mô lớn ($S = 16 \to 128$)
1. **Nhận xét gốc:** `2-way CI` giữa `Graph PPO` và `Local MLP` cắt 0 ở $S=16, 24$, và `scale_sweep.json` chỉ có số trung bình trên 5 trace nên thiếu căn cứ ghép cặp tại $S=64, 128$.
2. **Thay đổi đã thực hiện:** Dùng nguyên 5 checkpoint đã khóa của `Graph PPO` và `Local MLP` (Dynamic Mesh), chạy đánh giá ghép cặp trên tập mở rộng `10` trace (`50000–50009`) tại $S \in \{16, 32, 64, 128\}$ (lưu đủ `400` dòng theo episode và `24,000` dòng độ trễ từng khe). Giữ nguyên Hình 4 gắn nhãn tập 5 trace ban đầu và báo cáo riêng kết quả ghép cặp 10 trace trong bài; điều chỉnh lập trường xem GNN là một thiết kế quan hệ khả thi, không khẳng định thắng tuyệt đối về thống kê.
3. **Vị trí trong bài:** Trang 1 (*Abstract*), Trang 8 (Mục 5.2), Trang 9 (Mục 5.3 + chú thích Fig. 4), Trang 10 (Mục 6).
4. **Tệp dữ liệu & kiểm thử:** `scripts/run_icisn_checks.py` (`scale-paired`), `results/revision_20261216_icisn/scale_paired/scale_paired_summary.json`, `per_episode.csv`, `per_slot_latency.csv`.
5. **Kết quả định lượng đã xác minh:**
   - Kiểm tra tái tạo tại `S=16`: `Graph PPO = 9965.4` vs. `Local MLP = 9633.5 Gbit` (`diff = +331.9`, `8/10` wins, khớp tuyệt đối Bảng 1).
   - Trên tập mở rộng 10 trace:
     - `S=32`: `9779.8 vs. 9258.9 Gbit`, diff `+520.9` (`10/10` wins), `1-way CI [348.8, 685.9]`, `2-way CI [-127.9, 1184.1]`, `dec_p95 = 5.81 ms` (MLP `4.69 ms`).
     - `S=64`: `9547.1 vs. 9091.3 Gbit`, diff `+455.8` (`9/10` wins), `1-way CI [163.1, 802.0]`, `2-way CI [-368.0, 1439.8]`, `dec_p95 = 10.43 ms` (MLP `8.47 ms`).
     - `S=128`: `9279.7 vs. 8939.8 Gbit`, diff `+339.9` (`7/10` wins), `1-way CI [83.6, 603.7]`, `2-way CI [-537.5, 1256.2]`, `dec_p95 = 20.27 ms` (`total_p95 = 24.65 ms`; MLP `16.93 ms`).
6. **Giới hạn còn lại:** Mặc dù `1-way CI` theo trace đều dương ở $S=32, 64, 128$, toàn bộ `2-way CI` đều cắt `0` do phương sai giữa 5 seed của `Local MLP` (`seed SD ~ 685–909 Gbit` vs. `317–582 Gbit` của `Graph PPO`).

---

### Mục 4 — Tách đóng góp trong thiết kế $2 \times 2$ trên Dynamic Mesh
1. **Nhận xét gốc:** Mức tăng `10.1%` (`+913.3 Gbit`) so sánh biến thể đầy đủ với biến thể tắt đồng thời 6 đặc trưng nên chưa tách được vai trò riêng của tiến độ ATP trực tiếp và 4 đặc trưng bổ sung.
2. **Thay đổi đã thực hiện:** Bổ sung cờ `hide_recent_use` trong `env.py`, `train.py`, `evaluate.py` khóa cứng 4 cột bổ sung (`previous`, `delay`, `price_observed`, `edge_load`) trong khi giữ `atp_progress`, `ready_if_kept`, `price`, `dual_potential`; viết test đơn vị kiểm tra che đúng 4 cột và lưu/nạp checkpoint; huấn luyện đủ 5 seed (`2026–2030`) cho ô `Y10` (`no_recent_use_only`) trên cùng cấu hình và tính hiệu ứng $2 \times 2$ bằng bootstrap chung chỉ số `(seed, trace)` (`50,000` lần).
3. **Vị trí trong bài:** Trang 1 (*Abstract*), Trang 2 (Mục 1), Trang 7 (Mục 5.1), Trang 8 (Table 2 + Mục 5.2), Trang 10 (Mục 6).
4. **Tệp dữ liệu & kiểm thử:** `tests/test_icisn_revision.py` (`test_hide_recent_use_masks_exact_four_columns_and_roundtrips`), `results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json` (ghép cùng `paper_v04/dynamic_mesh/graph`, `revision_20261215_091643/E01_mesh/no_atp_progress`, `paper_v04/dynamic_mesh/no_atp`; tất cả đều xác minh `obs_version=3`, `preview_slots=12`).
5. **Kết quả định lượng đã xác minh:**
   - 4 ô ($2 \times 2$): `Y11 = 9965.4 ± 435.5`, `Y01 = 9729.4 ± 528.0`, `Y10 = 10344.2 ± 377.9`, `Y00 = 9052.1 ± 1052.1 Gbit`.
   - **Hiệu ứng chính Direct ATP:** `+764.0 Gbit`, `2-way CI [266.4, 1430.2]` (shared-seed) / `[264.8, 1344.1]` (indep-seed) -> **dương có ý nghĩa**.
   - **Hiệu ứng chính 4 biến bổ sung:** `+149.2 Gbit`, `CI [-174.0, 447.7]` / `[-367.8, 721.3]`.
   - **Tương tác `(Y11-Y01)-(Y10-Y00)`:** `-1056.2 Gbit`, `CI [-2441.3, -55.8]` / `[-2183.9, -25.3]` -> **tương tác âm có ý nghĩa** (thay thế chức năng: khi tắt 4 biến bổ sung, `Y10 - Y00 = +1292.1 Gbit`, `CI [440.0, 2597.7]` / `[497.7, 2278.2]`; khi bật Direct ATP, thêm 4 biến bổ sung cho `-378.9 Gbit`, `CI [-919.9, 116.7]`).
6. **Giới hạn còn lại:** `price` (giá trễ khe $t-1$) vẫn nằm trong quan sát khi `price_observed` bị tắt, nên không diễn giải là loại bỏ hoàn toàn mọi dấu vết trạng thái quá khứ; thử nghiệm `2 × 2` thực hiện trên Dynamic Mesh.

---

### Mục 5 — Bất đối xứng thông tin dự báo & thử nghiệm `preview_slots = 4`
1. **Nhận xét gốc:** Actor nhìn tỷ lệ khả kiến `12` khe còn `RH-MILP` nhận chuỗi khả kiến + tốc độ chi tiết `4–6` khe; cần làm rõ khác biệt và kiểm tra độ nhạy `4` khe.
2. **Thay đổi đã thực hiện:** Hỗ trợ `--preview-slots` xuyên suốt `train.py -> config -> checkpoint -> evaluate.py`; kiểm thử đơn vị phân biệt tỷ lệ `0`, `1/4`, `1/12` cho cửa sổ `3`, `4`, `12` tại khe 0; train đủ 5 seed `Graph PPO (preview = 4)` trên Dynamic Mesh và thử thêm nhánh chuyển giao suy luận (`Graph-12` đánh giá ở `preview = 4`); mô tả tường minh sự bất đối xứng thông tin ở Mục 5.1–5.2.
3. **Vị trí trong bài:** Trang 6 (Mục 5.1 *Comparators and ablations*), Trang 8 (Mục 5.2).
4. **Tệp dữ liệu & kiểm thử:** `tests/test_icisn_revision.py` (`test_preview_slots_3_4_12_distinguish_slot3_visibility`), `results/revision_20261216_icisn/preview4/preview4_summary.json`.
5. **Kết quả định lượng đã xác minh:**
   - `Graph-12`: `9965.4 ± 435.5 Gbit` vs. `Graph-4 (huấn luyện đồng bộ)`: `9887.3 ± 414.7 Gbit` (`diff = +78.1 Gbit`, `7/10` wins, `1-way CI [-15.1, 170.0]`, `2-way indep CI [-438.9, 592.0]`, `paired CI [-545.0, 731.3]`).
   - Nhánh chuyển giao suy luận `Graph-12 -> preview 4`: `9970.7 ± 395.7 Gbit` (`diff = -5.3 Gbit`, `2-way CI [-108.4, 115.9]`).
6. **Giới hạn còn lại:** Kết quả cho thấy độ dài nhìn trước (`12` vs `4`) của actor không phải nguyên nhân tạo khoảng cách với `RH-MILP (11812.2 Gbit)`; tuy vậy `Graph-4` vẫn chỉ nhận tỷ lệ khả kiến gộp chứ chưa nhận chuỗi tốc độ theo từng khe như `RH-MILP`.

---

### Mục 6 — Giới hạn miền hành động & phát lại 2 nhánh trọn 60 khe cho matching cực đại
1. **Nhận xét gốc:** Bộ giải mã khóa `STOP` ép matching cực đại; thêm cạnh ở một khe có trễ $d=2$ không làm đổi ngay khe đó nhưng có thể tích lũy và làm đổi đường ngắn nhất ở các khe sau.
2. **Thay đổi đã thực hiện:** Cài đặt phép phát lại 2 nhánh trọn 60 khe trên chuỗi hành động gốc (Nhánh A gốc vs. Nhánh B hoàn tất cực đại theo quy tắc xác định, tự cập nhật ATP & LP qua cả 60 khe) trên cả Mesh & TLE cho `RH-MILP` và `Myopic MILP`; chuẩn hóa mô tả miền hành động trong Mục 4.2 và Mục 5.1 theo đúng chuẩn *"mỗi LCT ghép tối đa một cạnh, mỗi vệ tinh có hai LCT, chính sách học ép cực đại còn MILP được phép để trống cổng"*.
3. **Vị trí trong bài:** Trang 5 (Mục 4.2), Trang 6 (Mục 5.1), Trang 8 (Mục 5.2).
4. **Tệp dữ liệu & kiểm thử:** `scripts/run_icisn_checks.py` (`stop-nonmaximal`), `results/revision_20261216_icisn/stop_nonmaximal/milp_nonmaximal_check.json`.
5. **Kết quả định lượng đã xác minh:**
   - `Dynamic Mesh / RH-MILP`: `118/600` khe không cực đại (`19.7%`), thêm `160` cạnh (`57` cạnh đã đủ tuổi trước khi thêm; `95` edge-slots đạt ready ở B; `40` khe đổi đường ngắn nhất LP), tổng lưu lượng từ `11830.49 -> 11882.99 Gbit` (`+52.50 Gbit`, `+0.44%`).
   - `Dynamic Mesh / Myopic MILP`: `8/600` khe (`1.3%`), thêm `9` cạnh (`1` đủ tuổi trước; `5` ready slots; `3` khe đổi đường), `7779.76 -> 7779.76 Gbit` (`0.00 Gbit`).
   - `Starlink TLE / RH-MILP`: `19/600` khe (`3.2%`), `19` cạnh (`17` đủ tuổi; `21` ready slots; `0` khe đổi đường), `2968.12 -> 2968.12 Gbit` (`0.00 Gbit`).
   - `Starlink TLE / Myopic MILP`: `26/600` khe (`4.3%`), `27` cạnh (`24` đủ tuổi; `29` ready slots; `0` khe đổi đường), `2961.96 -> 2961.96 Gbit` (`0.00 Gbit`).
6. **Giới hạn còn lại:** Đây là phép đo cố định chuỗi quyết định nền (không giải lại `MILP` thích nghi theo trạng thái mới của nhánh B và chưa đánh giá biến thể RL được phép chọn `STOP` sớm).

---

### Mục 7 — Kiểm chứng đa ngày TLE (`1–3 Dec 2026`), 3 chế độ gateway & đối chứng tập đích đồng nhất
1. **Nhận xét gốc:** TLE ban đầu chỉ chạy 1 ngày (`2026-12-01`) và chọn 2 gateway bằng tổng khả kiến cả cửa sổ; ngoài ra `geo_hotspot` đặt `demand = 0` tại nút nguồn nên đổi gateway làm đổi tổng nhu cầu.
2. **Thay đổi đã thực hiện:** Bổ sung `gateway_mode = "slot0_degree"` trong `orbits.py` (đã kiểm thử bằng 2 đồ thị giống hệt khe 0 nhưng khác hẳn tập cạnh tương lai); giữ nguyên lịch UTC `16/6/10` xuất vào thư mục cô lập; chạy đánh giá qua **3 ngày** (`2026-12-01`, `02`, `03`) × **3 chế độ** (`top_degree`, `slot0_degree`, `fixed` `{0,12}`), cộng thêm **đối chứng phụ giữ cố định tập đích** trên `2026-12-01` (`demand` bằng `0` trên hợp các nút gateway của cả 3 chế độ, tổng nhu cầu đồng nhất `58595.6 Gbit`).
3. **Vị trí trong bài:** Trang 7 (Mục 5.1), Trang 8 (Mục 5.2), Trang 10 (Mục 6).
4. **Tệp dữ liệu & kiểm thử:** `tests/test_icisn_revision.py` (`test_slot0_degree_ignores_future_edges_and_connectivity`), `results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json`.
5. **Kết quả định lượng đã xác minh:**
   - Độ trùng gateway `top_degree` vs. `slot0_degree`: trùng tuyệt đối `7/10`, `8/10`, `9/10` cửa sổ ở 3 ngày (trung bình `1.7`, `1.7`, `1.9 / 2` gateway); với `fixed`: `0.0`, `0.0`, `0.1 / 2`.
   - Trên **9/9** tổ hợp `(ngày × chế độ)`, `RH-MILP` / `Myopic MILP` đều đứng đầu (ví dụ `2026-12-01 slot0_degree`: `RH = 3091.2`, `Myo = 3087.1` vs. `Graph = 2799.8`, `MLP = 2751.1 Gbit`; `2026-12-02 top_degree`: `4059.8` vs. `3522.0 Gbit`; `2026-12-03 slot0_degree`: `Myo = 4123.1`, `RH = 4115.1` vs. `Graph = 3339.6 Gbit`), còn `2-way CI` của `Graph PPO - Local MLP` cắt `0` ở tất cả `9/9` cấu hình.
   - Đối chứng giữ cố định tập đích (`2026-12-01`, `58595.6 Gbit`): `top_degree` (`RH=2763.5`, `Myo=2758.4`, `MLP=2355.4`, `Graph=2330.4`); `slot0_degree` (`2886.2`, `2885.7`, `2422.5`, `2462.1`); `fixed` (`3752.4`, `3723.4`, `2879.7`, `2779.6 Gbit`).
6. **Giới hạn còn lại:** Ba ngày liên tiếp lan truyền từ cùng một bộ TLE epoch `30 Nov 2026` chỉ đo độ nhạy mô phỏng theo ngày chứ chưa phải 3 mẫu quỹ đạo độc lập hoàn toàn.

---

### Mục 8 — Đảo thứ hạng ở ATP dài (`40–50 s`)
1. **Nhận xét gốc:** Khi kiểm tra trọng số `20 s` ở `40–50 s`, vừa có thay đổi vật lý vừa có dịch chuyển đặc trưng $d_e/5$ ngoài giá trị huấn luyện.
2. **Thay đổi đã thực hiện:** Hoãn thí nghiệm train tại $40\text{ s}$ theo thứ tự ưu tiên; bổ sung tường minh vào Mục 5.3 việc dịch chuyển đặc trưng $d_e/5$ ra ngoài điều kiện huấn luyện cố định `20 s`, thu hẹp kết luận về đúng *"độ nhạy chuyển giao ngoài độ trễ huấn luyện"* thay vì quy cho nguyên nhân vật lý đơn thuần.
3. **Vị trí trong bài:** Trang 9, Mục 5.3 (*Delay sensitivity and mesh transfer*).
4. **Tệp dữ liệu & kiểm thử:** `results/revision_20261215_091643/E06/e06_atp_sweep.json`.
5. **Kết quả định lượng đã xác minh:** Với trọng số `20 s`, chênh lệch trung bình mẫu `Graph PPO` so với `Local MLP` đổi dấu từ `+11.6%` (`0 s`) sang `-2.5%` (`40 s`: `7811.1` vs. `8008.9 Gbit`) và `-4.6%` (`50 s`: `6878.5` vs. `7206.8 Gbit`).
6. **Giới hạn còn lại:** Chưa tách riêng ảnh hưởng vật lý do ít cơ hội chuyển mạch với ảnh hưởng ngoài phân phối của đầu vào $d_e/5$ và vẫn chưa train lại tại `40–50 s`.

---

### Mục 9 — Ngân sách độ trễ P95 quan sát được & bỏ `"power budgets"`
1. **Nhận xét gốc:** `207.05 ms` chỉ chiếm `2.07%` khe `10 s` (trên TLE tỷ số là `5.5x`), và bài chưa có phép đo năng lượng để nói về ngân sách công suất (`power budgets`).
2. **Thay đổi đã thực hiện:** Xóa hoàn toàn cụm `"power"` trong toàn bài; bổ sung bảng lọc theo các ngưỡng P95 quan sát được (`5, 20, 150, 250 ms`) tách riêng `dec_p95` và `total_p95`, phân biệt rõ lọc hậu kiểm theo P95 quan sát với cơ chế ép dừng sớm.
3. **Vị trí trong bài:** Trang 7–8, Mục 5.2 (*Throughput, observed P95 budgets, and TLE checks*).
4. **Tệp dữ liệu & kiểm thử:** `results/revision_20261215_091643/review_checks/p06_uniform_latency.json` và `results/revision_20261216_icisn/latency_budget/latency_budget_table.json`.
5. **Kết quả định lượng đã xác minh:**
   - **Dynamic Mesh (`S=16`):** `RH-MILP` có `dec_mean = 207.05 ms` (`2.07%` khe `10 s`) nhưng `dec_p95 = 265.83 ms` (`> 250 ms`); `Graph PPO` (`dec_p95 = 4.63 ms`, `9965.4 Gbit`) đứng đầu mọi mốc `5–250 ms` xét theo `dec_p95` và `20–250 ms` xét theo `total_p95` (`7.87 ms`), còn tại ngưỡng `<= 5 ms` theo `total_p95` chỉ các heuristic như `Grid` (`total_p95 = 3.03 ms`, `9471.3 Gbit`) đạt ngưỡng.
   - **Starlink TLE (`S=24`):** Theo `dec_p95`, `Local MLP` (`3.14 ms`, `2684.1 Gbit`) đứng đầu mức `5 ms`, `Myopic MILP` (`13.31 ms`, `2962.0 Gbit`) đứng đầu mức `20 ms`, và `RH-MILP` (`29.48 ms`, `2968.1 Gbit`) đứng đầu mức `150–250 ms` (`total_p95`: `MRate 3.67 ms` ở `5 ms`).
6. **Giới hạn còn lại:** Chưa đo tiêu thụ điện năng hoặc tốc độ trên phần cứng tính toán hàng không/vũ trụ; bộ lọc P95 dựa trên phân vị quan sát từng khe khi CPU rảnh, không phải cơ chế cắt deadline cứng.

---

### Mục 10 — Điều kiện biên $d_e \ge W$, dẫn chiếu `Duration`, vị trí `Fig. 4` & giới hạn 10 trang
1. **Nhận xét gốc:** Câu kết *"When acquisition exceeded the horizon"* sót biên $d_e = W = 4$ (`40 s`), `Duration` dẫn sai tới `Figs. 3--4`, và `Fig. 4` bị đẩy ra sau Conclusion.
2. **Thay đổi đã thực hiện:**
   - Sửa Mục 6: *"When acquisition occupied all remaining slots in the planning window ($d_e \ge W$, or $d_e \ge H$ near episode end), newly started links could not carry payload within that window..."*.
   - Sửa dẫn chiếu `Duration` trong Mục 5.1 thành `Fig.~\ref{fig:scale}`.
   - Định cỡ `Fig. 3` (`0.65\linewidth`) và `Fig. 4` (`0.75\linewidth`) với `[t]` để **cả Fig. 3 lẫn Fig. 4 nằm trọn trên Trang 9 bên trên Mục 6**, còn **Mục 6 + References [1]–[12] nằm gọn trên Trang 10**.
3. **Vị trí trong bài:** Trang 6 (Mục 5.1), Trang 9 (Fig. 3, Fig. 4 & Mục 5.3), Trang 10 (Mục 6 & References).
4. **Tệp dữ liệu & kiểm thử:** Biên dịch `tectonic -X compile main.tex --keep-logs` cho `Pages: 10`, `main.log` hoàn toàn `CLEAN`, `38/38` font `emb: yes`, đã kiểm tra trực quan `p-01.png`–`p-10.png`.
5. **Kết quả định lượng đã xác minh:** Đạt đúng trần `10` trang của ICISN 2027 với `0` cảnh báo `Overfull`/`Underfull`/`Warning`.
6. **Giới hạn còn lại:** Theo biểu phí công bố của ICISN 2027, bản 10 trang vượt mức cơ bản 6 trang (tương ứng phụ phí dự kiến `\$60`), và cần kiểm tra lại lớp LaTeX chính thức của ban tổ chức (`llncs.cls` vs. LNNS `svproc`) trước khi nộp bản camera-ready; đồng thời nhãn chữ nhỏ trên `docs/figureforpapres/generalproblem.png` (`Ground GateWay`, `LCT 1/2`, `Region 1/2`) nên được tác giả tô đen đậm trước khi upload.
