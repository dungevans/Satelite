# ANSWER_REVIEW_2026-12-16_01 — Kế hoạch xử lý phản biện ICISN 2027 trong 2 ngày (16–17/12/2026)

- **File phản hồi:** thứ `01` (`ANSWER_REVIEW_2026-12-16_01.md`)
- **Ngày lập:** 16/12/2026
- **Đối tượng xử lý:** `docs/springer/REVIEW_ICISN_2027_2026-12-16.md` cho bản thảo `docs/springer/main.tex` (`docs/springer/main.pdf`, 10 trang)
- **Mục tiêu tiến độ:** Hoàn tất toàn bộ thực nghiệm kiểm chứng, cập nhật bài báo, chỉnh hình vẽ và chốt bản PDF sạch lỗi nội trong **hôm nay (16/12/2026)** và **ngày mai (17/12/2026)**.

---

## 1. Nguyên tắc khóa dữ liệu và chuẩn đo lường

Để đảm bảo mọi số liệu mới nhất quán với kết quả đã công bố và không làm hỏng bộ gốc:
1. **Cô lập thư mục đầu ra:** Mọi thí nghiệm và phép kiểm tra bổ sung được ghi vào thư mục riêng `results/revision_20261216_icisn/`, tuyệt đối không ghi đè `results/paper_v04/` hay `results/revision_20261215_091643/`.
2. **Khóa cấu hình đánh giá:**
   - Giữ nguyên 5 seed `2026, 2027, 2028, 2029, 2030`.
   - Dynamic Mesh giữ nguyên 10 trace kiểm thử `50000–50009` (tại các quy mô chuẩn), bước $\Delta t = 10\text{ s}$, $T = 60\text{ slots}$, $\tau_e = 20\text{ s}$ mặc định, 2 LCT/vệ tinh.
   - Thống kê chính theo `two-way (seed x trace) 95% bootstrap CI` với `50,000` lần lấy mẫu lại (seed `0`) kèm số trace thắng và `1-way CI`.
3. **Chuẩn đo độ trễ đồng nhất:** Mọi phép đo thời gian quyết định thực hiện đơn luồng (`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TORCH_NUM_THREADS=1`) khi CPU rảnh, tách riêng khỏi các lượt huấn luyện.

---

## 2. Bảng ánh xạ tổng quan 10 mục phản biện + thể lệ nộp bài

| Mục | Nội dung phản biện nêu | Hướng xử lý chốt | Đầu ra kiểm chứng | Lịch thực hiện |
| :--- | :--- | :--- | :--- | :--- |
| **Mục 1** | Câu `"Myopic MILP is thus preferable on TLE for maximizing volume"` mâu thuẫn với Bảng 1 (`RH-MILP` `2968.1` > `Myopic` `2962.0 Gbit`). | Sửa trực tiếp văn bản ở Mục 5.2 theo diễn đạt khớp Bảng 1 (`0.21%` thấp hơn, `8.76` vs. `20.03 ms/slot`), nêu rõ điều kiện chọn theo ngân sách tính toán. | Văn bản cập nhật trong `main.tex` | Sáng 17/12 |
| **Mục 2** | Chưa đối chiếu với nghiên cứu lập lịch LISL động bằng RL (Wang et al., IEEE TCOMM 2024, `10.1109/TCOMM.2023.3347775`). | Bổ sung đoạn đối chiếu xác minh được trong Section 1 + References (trạng thái thu nhận, giới hạn cổng, định tuyến, dự báo, mục tiêu); không nhận "đầu tiên". | Mục 1 + Bibitem mới trong `main.tex` | Sáng 17/12 |
| **Mục 3** | Lý do chọn `GNN` yếu trước `Local MLP` trên `S=16, 24`; `scale_sweep.json` thiếu dữ liệu ghép cặp ở `S=64, 128`. | Dùng **5 checkpoint có sẵn** chạy lại inference trên `10` trace/quy mô cho `S={16, 32, 64, 128}` để tính `per-seed x per-trace` diff, 2-way 95% CI và `P95/P99`. | `scale_paired_summary.json` + cập nhật Mục 5.2–5.3 / Fig. 4 | Hôm nay 16/12 (chạy) & 17/12 (viết) |
| **Mục 4** | Con số `10.1%` gộp cả 6 biến (ATP + recent-use), chưa tách tác động riêng của tiến độ ATP và lịch sử gần đây. | Hoàn thiện **ma trận 2×2** trên Dynamic Mesh: thêm biến thể chỉ tắt 4 cột lịch sử (`no_recent_use_only`) trong `env.py`, train 5 seed (`2026–2030`) và phân tích 2×2 với `Full`, `E01`, `no_atp`. | `mesh_2x2_summary.json` + cập nhật Mục 5.1–5.2 | Hôm nay 16/12 (chạy) & 17/12 (viết) |
| **Mục 5** | Bất đối xứng thông tin dự báo: actor nhìn tỷ lệ 12 khe còn `RH-MILP` nhìn chi tiết 4–6 khe. | Train biến thể `Graph PPO` với `preview_slots = 4` trên Dynamic Mesh (5 seed) + bổ sung bảng tóm tắt nhỏ thông tin đầu vào của từng phương pháp. | `preview4_summary.json` + bảng/đoạn mới ở Mục 5.1–5.2 | Hôm nay 16/12 (chạy) & 17/12 (viết) |
| **Mục 6** | Bộ giải mã khóa `STOP` ép matching cực đại; có thể làm đổi đường shortest-path và giảm lưu lượng. | Chạy kiểm tra trên 10 test trace (Mesh & TLE): đo tỷ lệ bước `RH-MILP` & `Myopic MILP` chưa cực đại và mức thay đổi lưu lượng khi hoàn tất cực đại qua LP (3). | `milp_nonmaximal_check.json` + ghi rõ khác biệt miền hành động | Hôm nay 16/12 (chạy) & 17/12 (viết) |
| **Mục 7** | TLE chỉ test 1 ngày (`2026-12-01`) và chọn 2 gateway theo tổng khả kiến cả cửa sổ. | Sinh tập test ở 2 ngày quỹ đạo mới (`2026-12-02`, `2026-12-03`) kèm chế độ gateway `"fixed"` và `"slot0_degree"`; chạy **inference** các checkpoint TLE đã khóa. | `tle_multiday_gateway.json` + rào giới hạn ở Mục 5.1–5.2 | Hôm nay 16/12 (chạy) & 17/12 (viết) |
| **Mục 8** | Đảo thứ hạng ở 40–50 s trộn thay đổi vật lý với dịch chuyển đặc trưng `d_e/5` ngoài phân phối 20 s. | *(Tùy chọn tối 16/12)* Train `Graph PPO` & `Local MLP` tại $\tau_e = 40\text{ s}$ nếu còn thời gian; nếu không, rào rõ đây là độ nhạy chuyển giao trọng số cố định 20 s. | `tau40_matched_train.json` (tùy chọn) hoặc sửa văn bản | Tối 16/12 & Sáng 17/12 |
| **Mục 9** | `53.2x` chưa gắn ngân sách cụ thể; chưa có phép đo năng lượng nên không nên nêu `"power budgets"`. | Bỏ cụm `"power"`, bổ sung phân tích phương án tối ưu theo các ngưỡng độ trễ P95 đo được (`5 ms`, `20 ms`, `150 ms`, `250 ms`), tách rõ lọc theo thời gian đo với ép dừng sớm. | `latency_budget_table.json` + cập nhật Mục 5.2 | Hôm nay 16/12 (lọc) & 17/12 (viết) |
| **Mục 10** | Sai trường hợp biên `d >= W` ở Conclusion (`40 s = 4 slots`), `Duration` dẫn sai `Figs. 3--4`, `Fig. 4` nằm sau Conclusion. | Sửa câu biên sang điều kiện chiếm hết khe cửa sổ (`d >= W`), sửa `Duration` -> `Fig. 4`, kéo `Fig. 4` về gắn với Mục 5.3 trong giới hạn 10 trang. | Văn bản + PDF sạch ở `docs/springer/main.pdf` | Sáng–Chiều 17/12 |
| **Thể lệ & Fig. 1** | Xác nhận mẫu ICISN 2027 (`llncs` vs LNNS), trang/phụ phí (`10` trang = `+60 USD`), và nhãn chữ mờ trên `generalproblem.png`. | Kiểm tra hướng dẫn mẫu ICISN 2027 chính thức; nhắc/phối hợp đổi nhãn trên `generalproblem.png` sang chữ đen đậm (`Ground Gateway`, `LCT 1/2`, `Region 1/2`). | Ghi chú xác nhận mẫu + PDF cuối không cảnh báo | Chiều 17/12 |

---

## 3. Kế hoạch chi tiết NGÀY 1 — Hôm nay (16/12/2026): Thực nghiệm & kiểm chứng số liệu

### Khối 1A: Kiểm chứng không cần train lại (Chạy trước, ~20–30 phút)

1. **Mục 3 — Đánh giá ghép cặp `Graph PPO` vs. `Local MLP` ở quy mô lớn ($S \in \{16, 32, 64, 128\}$)**
   - **Nguồn checkpoint có sẵn:**
     - `results/paper_v04/dynamic_mesh/graph/seed_{2026..2030}`
     - `results/paper_v04/dynamic_mesh/mlp/seed_{2026..2030}`
   - **Cách thực hiện:** Viết hàm/script đánh giá chạy lại trên `10` trace độc lập cho mỗi quy mô $S \in \{16, 32, 64, 128\}$ (thay vì 5 trace chỉ lưu trung bình như `scale_sweep.json`), xuất `per_trace.csv` cho từng `(method, S, seed, trace_id)`. Chạy đơn luồng cho phần đo độ trễ `mean / P95 / P99`.
   - **Chỉ số tính:** Chênh lệch ghép cặp `Graph PPO - Local MLP`, tỷ lệ thắng theo trace, `1-way CI` và `2-way 95% CI` (50,000 replicates, seed `0`) tại từng quy mô $S$.
   - **Đầu ra:** `results/revision_20261216_icisn/scale_paired/scale_paired_summary.json` và các CSV chi tiết.

2. **Mục 6 — Định lượng tác động của ép matching cực đại trên nghiệm MILP**
   - **Cách thực hiện:** Tái sử dụng hoặc đánh giá `RH-MILP (W=4)` và `Myopic MILP` trên 10 test trace của Dynamic Mesh (`50000–50009`) và 10 test trace của Starlink TLE (`data/processed/starlink_suite/test/`). Ở mỗi slot $t$:
     - Đếm số bước nghiệm MILP không cực đại trên đồ thị ứng viên khả kiến (`c_e = 0` nhưng cả hai đầu cuối của $e$ đều đang rảnh).
     - Hoàn tất các nghiệm không cực đại đó bằng cùng quy tắc bổ sung xác định (theo thứ tự cạnh/trọng số), rồi chạy qua hàm định tuyến LP (3) của môi trường để đo sự thay đổi tổng lưu lượng giao nhận (`Δ Gbit`, `Δ %`).
   - **Đầu ra:** `results/revision_20261216_icisn/stop_nonmaximal/milp_nonmaximal_check.json`.

3. **Mục 9 — Tổng hợp bảng phân tích theo ngân sách độ trễ P95**
   - **Cách thực hiện:** Tổng hợp trực tiếp từ `results/revision_20261215_091643/review_checks/p06_uniform_latency.json` (bảng thời gian từng slot trên Mesh & TLE) kết hợp độ trễ `P95` đo được ở $S=64, 128$ (từ Bước 1A.1), phân loại thuật toán tốt nhất đáp ứng được từng ngưỡng `dec_p95_ms <= {5, 20, 150, 250} ms` và `total_p95_ms`.
   - **Đầu ra:** `results/revision_20261216_icisn/latency_budget/latency_budget_table.json`.

---

### Khối 1B: Sửa tối thiểu mã nguồn + Train có chọn lọc + Inference đa ngày TLE (~60–90 phút)

4. **Mục 4 — Hoàn thiện thiết kế $2 \times 2$ cho thông tin ATP & lịch sử trên Dynamic Mesh**
   - **Ma trận 4 ô mục tiêu trên cùng 5 seed `2026–2030` & 10 trace `50000–50009`:**
     - Ô `(Direct ATP=ON, Recent-use=ON)`: `Full Graph PPO` (đã có trong `results/paper_v04/dynamic_mesh/graph`).
     - Ô `(Direct ATP=OFF, Recent-use=ON)`: `No direct age/readiness` (đã có trong `results/revision_20261215_091643/E01_mesh/`).
     - Ô `(Direct ATP=ON, Recent-use=OFF)`: **Biến thể mới `no_recent_use_only`** — giữ nguyên `atp_progress` và `ready_if_kept`, gán `0` đúng 4 cột lịch sử (`previous`, `delay`, `price_observed`, `edge_load`) trong `EDGE_FEATURES` của `src/leo_graph_rl/env.py` (giữ nguyên `price` và `dual_potential` như hiện trạng, hoặc đối chiếu luôn cả nhóm history tách bạch rõ ràng). Viết test kiểm tra quan sát chỉ khác đúng 4 cột chỉ định, chạy `pytest -q`.
     - Ô `(Direct ATP=OFF, Recent-use=OFF)`: `no_atp` (đã có trong `results/paper_v04/dynamic_mesh/no_atp`).
   - **Train & tính thống kê:** Train `no_recent_use_only` 5 seed (`2026–2030`) trên `configs/dynamic_mesh.yaml`, sau đó tính hiệu ứng chính của *Direct ATP*, hiệu ứng chính của *Recent-use*, và hiệu ứng tương tác với 2-way 95% CI.
   - **Đầu ra:** `results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json`.

5. **Mục 5 — Đồng nhất cửa sổ nhìn trước `preview_slots = 4` cho actor trên Dynamic Mesh**
   - **Cách thực hiện:** Dùng tùy chọn `preview_slots` có sẵn trong `ATPLaserEnv` (hiện mặc định `12` ở cấu hình giấy tờ/training — kiểm tra kỹ giá trị đang set trong `configs/dynamic_mesh.yaml` và truyền `preview_slots = 4` vào `train.py` + metadata checkpoint + `evaluate.py`), train 5 seed `Graph PPO` trên Dynamic Mesh.
   - **Ý nghĩa kiểm chứng:** Đặt `Graph PPO (preview=4)` cạnh `Graph PPO (preview=12)` và `RH-MILP (W=4)` để đo riêng ảnh hưởng của độ dài nhìn trước so với khác biệt cấu trúc thuật toán (tỷ lệ khả kiến tổng hợp vs. chuỗi tốc độ từng khe).
   - **Đầu ra:** `results/revision_20261216_icisn/preview4/preview4_summary.json`.

6. **Mục 7 — Đánh giá TLE trên ngày quỹ đạo độc lập & chế độ chọn gateway**
   - **Cập nhật nhỏ `src/leo_graph_rl/orbits.py`:** Giữ nguyên `"top_degree"` và `"fixed"`, thêm một chế độ `"slot0_degree"` chọn 2 gateway chỉ dựa trên bậc/khả kiến tại khe khởi đầu $t=0$ (không nhìn trước toàn bộ 60 khe). Viết test nhỏ xác nhận `"slot0_degree"` không đọc các khe $t > 0$.
   - **Sinh dữ liệu kiểm thử mới (không train lại):** Dùng `scripts/build_tle_dataset.py` tạo 2 bộ test 10 cửa sổ vào các ngày độc lập `2026-12-02` và `2026-12-03` (cùng epoch TLE hoặc đối chiếu thêm nếu có TLE ngày khác), mỗi ngày thử theo:
     - Gateway mặc định (`top_degree`),
     - Gateway tại $t=0$ (`slot0_degree`),
     - Gateway cố định (`fixed`).
   - **Chạy inference:** Đánh giá `RH-MILP`, `Myopic MILP`, `Grid`, `MRate`, `Local MLP` (5 seed có sẵn) và `Graph PPO` (5 seed có sẵn).
   - **Đầu ra:** `results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json`.

---

### Khối 1C (Tùy chọn cuối ngày 16/12 nếu còn thời gian): Mục 8 — Train đồng mức $\tau_e = 40\text{ s}$

- Chỉ chạy nếu Khối 1A và 1B hoàn thành sớm trong tối 16/12:
  - Train `Graph PPO` và `Local MLP` (5 seed trên Dynamic Mesh) trực tiếp tại $\tau_e = 40\text{ s}$, sau đó đánh giá tại `40 s` và đối chiếu với checkpoint `20 s` trên cùng 10 trace `50000–50009`.
  - Nếu không kịp thời gian tối 16/12, **bỏ qua Khối 1C** và xử lý Mục 8 bằng văn bản rào chặt phạm vi ở Ngày 2 (đúng như phương án dự phòng trong `REVIEW_ICISN_2027_2026-12-16.md`).

---

## 4. Kế hoạch chi tiết NGÀY 2 — Ngày mai (17/12/2026): Cập nhật bài, hình vẽ & khóa bản PDF

### Khối 2A (Sáng 17/12): Chỉnh sửa toàn văn `docs/springer/main.tex`

1. **Mục 2 (Related Work — Section 1 & References):**
   - Bổ sung trích dẫn **Wang et al., *IEEE Trans. Commun.*, vol. 72, no. 5, pp. 2762–2778, 2024 (`10.1109/TCOMM.2023.3347775`)**.
   - Viết 2–3 câu đối chiếu chính xác dựa trên nội dung đã xác minh (họ xét cấu trúc fixed + dynamic LISL và giải đồng thời lập lịch + định tuyến bằng MADRL + compressed sensing hướng tới tiết kiệm năng lượng/tín hiệu, còn bài này đánh giá các chính sách trên cùng vòng lặp LP định tuyến cố định để cô lập đánh đổi giữ/chuyển dưới trễ ATP nhiều khe, dùng bộ giải mã tuần tự có mask khả thi và phân tích giới hạn cửa sổ + tie-break của RH-MILP). Tuyệt đối không dùng cụm từ "đầu tiên".
2. **Mục 1 (Sửa mâu thuẫn khuyến nghị Bảng 1 ở Mục 5.2):**
   - Thay câu `"Myopic MILP is thus preferable on TLE for maximizing volume"` bằng diễn đạt trung lập khớp Bảng 1: `Myopic MILP` đạt lưu lượng trung bình thấp hơn `RH-MILP` `0.21%` (`2962.0` vs. `2968.1 Gbit`) trong khi chỉ mất `8.76` vs. `20.03 ms/slot`.
3. **Mục 10 (Sửa lỗi biên, dẫn chiếu và vị trí hình):**
   - Conclusion: đổi `"When acquisition exceeded the horizon"` thành `"When acquisition occupied all remaining slots in the planning window ($d_e \ge W$), a newly started link could not carry payload within that window..."`.
   - Mục 5.1: sửa `Duration` dẫn từ `Figs.~\ref{fig:delay}--\ref{fig:scale}` thành `Fig.~\ref{fig:scale}`.
   - Đưa `Fig. 4` (`fig:scale`) lên gắn ngay cùng Mục 5.3 thay vì trôi ra trang 10 phía sau `Section 6 Conclusion`.
4. **Mục 3–9 (Tích hợp số liệu Ngày 1 & siết phạm vi lập luận):**
   - **Mục 3:** Chèn kết quả ghép cặp $S=64, 128$ và `2-way CI` vào Mục 5.3 / chú thích `Fig. 4`. Nếu CI vẫn cắt 0 thì giữ đúng lập trường trung tính (giới thiệu GNN là một kiến trúc khả thi với chi phí ms tăng ổn định); nếu dương thì nêu đúng khoảng CI.
   - **Mục 4:** Cập nhật bảng hoặc đoạn phân tích $2 \times 2$ trên Dynamic Mesh (giữ nguyên phát biểu `10.1%` cho toàn bộ nhóm 6 đặc trưng ATP/recent-use, bổ sung hiệu ứng chính và tương tác vừa đo được).
   - **Mục 5 & Mục 6:** Bổ sung bảng nhỏ (hoặc đoạn liệt kê chuẩn) tóm tắt **thông tin dự báo & miền hành động** (`Graph PPO` / `Local MLP`: tỷ lệ khả kiến $L_{\mathrm{prev}}$ khe + matching cực đại; `RH-MILP`: chuỗi khả kiến & tốc độ chi tiết $W$ khe + matching $\le 2$ được phép để trống cổng), kèm kết quả `preview_slots=4` và tỷ lệ non-maximal + $\Delta\text{Gbit}$ từ Khối 1A.2.
   - **Mục 7:** Nêu rõ kết quả kiểm tra ngày TLE độc lập (`2026-12-02`, `2026-12-03`) và các chế độ gateway (`top_degree`, `slot0_degree`, `fixed`) trong Mục 5.2 kèm nhận xét khách quan về mức ổn định thứ hạng.
   - **Mục 8:** Cập nhật theo kết quả Khối 1C (nếu chạy) hoặc nêu rõ sự thay đổi đồng thời của đặc trưng `d_e/5` ngoài phân phối `20 s`.
   - **Mục 9:** Xóa hoàn toàn chữ `"power"` / `"power budgets"`; tóm tắt kết quả phân tích ngưỡng độ trễ P95 đo được (nhấn mạnh `207 ms` chỉ chiếm `2.07%` của khe `10 s`, khác với ép solver dừng sớm).

---

### Khối 2B (Chiều 17/12): Hình vẽ, kiểm tra mẫu nộp, biên dịch & đối chiếu chéo

1. **Hình vẽ:**
   - Cập nhật `docs/springer/make_lncs_figures.py` nếu cần phản ánh số liệu mới ở `Fig. 4` (tập trung nhãn, giữ cỡ chữ dễ đọc, không đè chữ).
   - Lưu ý chỉnh `docs/figureforpapres/generalproblem.png`: sửa `Ground GateWay` thành `Ground Gateway` và đổi màu chữ các nhãn (`Ground Gateway`, `LCT 1`, `LCT 2`, `Region 1`, `Region 2`) sang đen đậm trên nền trắng.
2. **Xác nhận mẫu ICISN 2027 & ràng buộc trang:**
   - Kiểm tra lại hướng dẫn nộp bài bản đầy đủ của ICISN 2027 (mẫu `llncs.cls` hiện tại hay Springer LNNS `svproc`), cấu trúc ẩn danh và giới hạn $\le 10$ trang.
3. **Biên dịch & QA PDF cuối cùng:**
   - Chạy `pytest -q` xác nhận toàn bộ unit test đạt sau các chỉnh sửa ở `env.py` / `orbits.py`.
   - Biên dịch `tectonic -X compile main.tex --keep-logs` tại `docs/springer/`:
     - `Pages <= 10` (mục tiêu `10` trang sạch, không tràn trang 11),
     - `main.log` hoàn toàn `CLEAN` (`0` Overfull/Underfull/Warning/undefined),
     - `100%` font nhúng (`emb: yes`),
     - Chuyển PDF thành ảnh PNG bằng `pdftoppm` và kiểm tra trực quan từng trang,
     - Đối chiếu 100% số liệu trong `main.tex` khớp từng chữ số với JSON/CSV trong `results/paper_v04/`, `results/revision_20261215_091643/` và `results/revision_20261216_icisn/`.
4. **Ghi báo cáo phản hồi hoàn tất:**
   - Tạo file `docs/springer/ANSWER_REVIEW/ANSWER_REVIEW_2026-12-17_02.md` trình bày chi tiết phản hồi điểm-đối-điểm (Point-by-Point Response) cho cả 10 mục của `REVIEW_ICISN_2027_2026-12-16.md`, kèm đường dẫn tới từng tệp kết quả và số liệu đã xác minh.

---

## 5. Tiêu chí hoàn thành (Definition of Done vào cuối ngày 17/12/2026)

- [ ] Có đầy đủ kết quả kiểm chứng trong `results/revision_20261216_icisn/` (Khối 1A + Khối 1B).
- [ ] `pytest -q` pass 100% sau mọi thay đổi nhỏ ở `src/leo_graph_rl/`.
- [ ] Xử lý triệt để Mục 1, 2, 10 và rào/bổ sung bằng chứng cho Mục 3–9 trong `docs/springer/main.tex`.
- [ ] `docs/springer/main.pdf` đạt $\le 10$ trang, `CLEAN` log, `100%` embedded fonts, hình `Fig. 1–4` rõ nét.
- [ ] Xuất bản xong file tổng hợp thứ hai `docs/springer/ANSWER_REVIEW/ANSWER_REVIEW_2026-12-17_02.md`.
