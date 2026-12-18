# Báo cáo hoàn thiện lần 03 — Đóng toàn bộ P0, P1 và an toàn mã nguồn (17/12/2026)

**Tài liệu đối chiếu:** [REVIEW_ANSWER_2026-12-17_02.md](REVIEW_ANSWER_2026-12-17_02.md)  
**Bản thảo đã cập nhật:** [main.tex](../main.tex) và [main.pdf](../main.pdf) (`10` trang, `0` cảnh báo, `38/38` font nhúng)  
**Bộ kiểm thử:** [test_icisn_revision.py](../../../tests/test_icisn_revision.py) (`65/65` test đạt trong `pytest`)

Bản trả lời 03 ghi nhận toàn bộ chỉnh sửa đối với **5 mục P0**, **5 mục P1**, **6 khuyến nghị an toàn mã nguồn** và **2 đính chính diễn đạt** từ bản 02. Không huấn luyện lại mô hình hay sửa dữ liệu gốc; mọi số liệu trong bản thảo được đồng bộ trực tiếp từ các kết quả lưu sẵn dưới `results/`.

---

## 1. Tóm tắt kiểm tra cuối cùng

| Hạng mục kiểm tra | Kết quả quan sát được | Ghi chú |
|---|---|---|
| Biên dịch PDF (`tectonic -X compile main.tex --keep-logs`) | **10 trang**, log **`CLEAN`** | Không có `Overfull`, `Underfull`, `Warning`, `Error`, `Undefined`, hay `too wide` |
| Nhúng font (`pdffonts main.pdf`) | **38/38 font đều `emb=yes`** | Toàn bộ chữ và công thức trong hình PDF đều nhúng đầy đủ |
| Kiểm tra ký tự cấm & thuật ngữ mã nguồn | **`NO_FORBIDDEN`**, **`NO_BACKTICK`** | Không rò tên biến/tên file nội bộ vào bài báo |
| Soát ảnh toàn bộ 10 trang (`115 DPI`) | **Đạt** | `Table 1` (tr. 7), `Table 2` + `Table 3` (tr. 8), `Fig. 3` + `Fig. 4` (tr. 9) nằm trước `Section 6 Conclusion` (tr. 9–10) |
| Kiểm thử tự động (`pytest -q`) | **65/65 đạt `[100%]`** | Gồm 3 test cũ và 3 test mới khóa công thức `2×2`, replay `t+2`, chống ghi đè TLE & kiểm tra cache |

---

## 2. Quy ước thống kê thống nhất (đóng P0.1)

Để loại bỏ tình trạng dùng lẫn quy ước giữa `Section 5.1`, `Table 2` và `Section 5.2`:

| Nhóm đối chứng | Quy ước chính trong bài (`50.000` lần lặp, RNG `seed=0`) | Kiểm tra độ nhạy công bố kèm | Cơ sở áp dụng |
|---|---|---|---|
| Các chính sách huấn luyện độc lập (`Table 2`, `Table 3` / `2×2`, `preview=4`, `S=16..128`, `TLE`) | **Independent-seed two-way bootstrap** | Với `2×2`: báo cáo kèm **shared-seed** CI và kiểm tra **leave-one-seed-out** | Cùng nhãn seed `2026..2030` không khớp quỹ đạo rollout/cập nhật giữa hai biến thể khác kiến trúc hoặc khác đặc trưng |
| `BC + PPO` so với `BC-only` (`TLE`) | **Paired-seed two-way bootstrap** | — | Dùng chung chính trọng số ngay sau giai đoạn `BC` (`+38.2` Gbit, `[-148.6, 230.7]`) |

Ba dòng $2{\times}2$ trên Dynamic Mesh trong `Table 2` (tr. 8) được đồng bộ từ cùng một lần chạy `compute_2x2_bootstrap` (`results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json`):
- `No direct age/readiness` (`Y11 - Y01`): `+236.0` (9/10), CI độc lập **`[-331.5, 882.0]`** (shared-seed: `[-159.3, 726.2]`).
- `No 4 suppl. features` (`Y11 - Y10`): `-378.9` (2/10), CI độc lập **`[-919.9, 116.7]`** (shared-seed: `[-1041.5, 175.8]`).
- `No ATP/recent-use (6 inputs)` (`Y11 - Y00`): `+913.3` (10/10), CI độc lập **`[86.7, 1932.1]`** (shared-seed: `[265.6, 1721.2]`).

---

## 3. Đối chiếu từng mục P0 (1–5) và P1 (6–10) trong bản thảo

| Mục | Nội dung chỉnh sửa đã thực hiện | Vị trí xác nhận trong `main.pdf` |
|---|---|---|
| **P0.1** | Thống nhất independent-seed 2-way CI ở Abstract, `5.1`, `Table 2`, `Table 3` và `5.2`; phân tách rõ paired-seed chỉ dành cho `BC-only` và shared-seed chỉ là sensitivity cho `2×2`. | Trang 1 (`Abstract`), Trang 6 (`5.1`), Trang 7–8 (`Table 2`, `Table 3`, `5.2`) |
| **P0.2** | Sửa dấu và phạm vi `preview=4`: ghi rõ chính sách 12-slot đạt nhiều hơn 4-slot `+78.1` Gbit (`9965.4` vs. `9887.3 ± 414.7`; indep. CI `[-438.9, 592.0]`; inference shift `9970.7 ± 395.7`), và chỉ thay chiều dài preview của actor trong khi `RH-MILP` vẫn nhận dự báo từng khe. | Trang 8 (`5.2 — Preview, completion, and training variants`) |
| **P0.3** | Giữ một chiều duy nhất cho `10.1%`: mô hình đầy đủ truyền nhiều hơn `10.1%` trung bình so với biến thể bỏ 6 đầu vào ATP/recent-use (`+913.3` Gbit; `[86.7, 1932.1]`), tách hẳn khỏi hiệu ứng chính `+764.0` Gbit. | Trang 1 (`Abstract`), Trang 7 (`5.2 — Feature-group ablation (2×2)`) |
| **P0.4** | Bổ sung `Table 3` đối chiếu **cùng thao tác bật Direct ATP** dưới hai bối cảnh (`+1292.1 [497.7, 2278.2]` khi tắt 4 biến phụ vs. `+236.0 [-331.5, 882.0]` khi bật 4 biến phụ) thay cho đặt `+1292.1` cạnh `-378.9`; bỏ `"indicating substitutability"`; ghi rõ `delay` giữ hằng `20` s, giá trễ vẫn bật, cờ giá vẫn lộ readiness khe trước; công bố kết quả bỏ từng seed (`5/5` main effect dương, `3/5` interaction CI chứa 0 do ảnh hưởng seed `2029` vẫn giữ nguyên) và không kết luận `Y10` tối ưu. | Trang 7–8 (`Table 3` & `5.2 — Feature-group ablation (2×2)`) |
| **P0.5** | Viết lại `Conclusion` theo đúng phạm vi bằng chứng: tách hiệu ứng Direct ATP có điều kiện (`+1292.1` vs. `+236.0`) khỏi đối chứng `Graph PPO` vs. `RH-MILP`; đổi `$H$` sang `$W_t = \min(W, T-t)$`; ghi rõ $d_e \ge W_t$ chỉ chặn liên kết **mới khởi tạo** mang lưu lượng trong cửa sổ (liên kết đã sẵn sàng vẫn dùng được); khóa điều kiện tie-break ở mạng ban đầu rỗng tại `40, 50` s trên HiGHS (`W=6` cải thiện `40–50` s, giới hạn thời gian làm giảm `30` s); ghi `"among the six methods tested"`; dùng `"included zero"`. | Trang 9–10 (`Section 6 Conclusion`) |
| **P1.6** | Tách rạch ròi câu tốc độ (`17.16` ms vs. `MRate` `41.29` và `Duration` `37.57` ms/slot tại `S=128`) khỏi câu lưu lượng (`9028.2` Gbit so với `Local MLP` `8513.6` và `Grid` `8393.8` Gbit); nêu rõ ở sweep 10 trace là ghép cặp theo trace với lấy mẫu lại seed độc lập; bỏ `"due to MLP seed variance"`, chỉ nêu SD theo seed của `Local MLP` lớn hơn và mọi CI hai chiều chứa `0`. | Trang 9 (`5.3 — Transfer to larger meshes`) |
| **P1.7** | Thay `"gave no gain"` bằng `"two-way intervals did not establish a gain"` cho `BC+PPO` và chuẩn hóa độ dài; khôi phục rõ nhãn *post hoc* cho kiểm tra chọn checkpoint `update > 0` trên TLE (`2592.5 ± 208.2` Gbit, đổi dấu `-21.0 -> +75.6`). | Trang 8 (`5.2 — Preview, completion, and training variants`) |
| **P1.8** | Ghi rõ `Table 1` ghép lưu lượng test chuẩn với độ trễ từ lượt đo đơn luồng riêng; lọc theo 4 ngưỡng P95 quan sát được rời rạc (`5, 20, 150, 250` ms; `TLE RH-MILP` P95 `29.48` ms dẫn đầu mốc `150–250` ms); ghi `"among the six evaluated methods across all nine settings"` (có chia sẻ ngày/cửa sổ); làm rõ `58595.6` Gbit là tổng nhu cầu trung bình mỗi episode của đối chứng giảm tập đích ngày 01/12. | Trang 6 (`5.1`), Trang 7 (`5.2`) |
| **P1.9** | Sửa `Abstract` thành `"three-layer graph actor with a separate one-layer critic"`, ưu tiên hiệu ứng có điều kiện `+1292.1` vs. `+236.0`; chia `5.2` và `5.3` thành các đoạn ngắn có tiêu đề đậm rõ; chuyển liệt kê 4 ô sang `Table 3`; tăng `Fig. 4` lên `0.76\linewidth` (lớn hơn `0.75` cũ) và đặt cùng `Fig. 3` (`0.50\linewidth`) ngay đầu Trang 9 trước `Section 6 Conclusion`. | Trang 1 (`Abstract`), Trang 7–9 (`5.2`, `5.3`, `Fig. 3–4`) |
| **P1.10** | Tách câu dài ở `Section 1` thành hai câu rõ ràng đối chiếu Wang et al. [4] với nhóm snapshot và khẳng định trọng tâm bài là quyết định giữ-hay-chuyển cổng LCT dưới giới hạn 2 LCT và trễ ATP trong vòng lặp LP chung. | Trang 1–2 (`Section 1`) |

---

## 4. Củng cố an toàn mã nguồn và kiểm thử (Mục 5 bản phản biện)

1. **`scripts/build_tle_dataset.py`**: thêm tham số `overwrite: bool = False` và cờ CLI `--overwrite`. Khi thư mục đích (`train/`, `val/`, `test/`) đã chứa tệp `.npz` và `overwrite=False`, hàm `build_suite` nâng `FileExistsError` ngay trước khi sửa file (chỉ cho phép xóa `.npz` cũ khi chủ động truyền `--overwrite`).
2. **`scripts/run_icisn_checks.py` — kiểm tra cache trước khi bỏ qua**:
   - Bổ sung `_validate_cached_checkpoint`, `_validate_cached_eval_csv` (ghi kèm `eval_meta.json` chứa SHA-256 checkpoint, `obs_version`, `preview_slots`, `flags`), `_validate_cached_tle_suite` (kiểm tra `16/6/10`, `horizon=60`, `S=24`, chế độ `fixed` đúng gateway `[0, 12]` và `suite_meta.json`), cùng cờ `--force` cho `tle-robustness`, `mesh-2x2`, `preview4`.
   - Khi `cmd_mesh_2x2` tổng hợp kết quả, kiểm tra trực tiếp cả 20 checkpoint `best_model.pt` của bốn ô (`Y11, Y01, Y10, Y00` × 5 seed) khớp chính xác 4 cờ che đặc trưng và `preview_slots=12` trước khi gọi `compute_2x2_bootstrap`.
3. **`scripts/run_icisn_checks.py` — khóa toàn vẹn ma trận `_load_seed_matrix`**: kiểm tra đủ `expected_traces` dòng, không trùng ID trace giữa các hàng, khớp thứ tự qua 5 seed, đúng shape `(5, 10)` và mọi phần tử hữu hạn (`np.isfinite`).
4. **`scripts/run_icisn_checks.py` — làm rõ tên biến & tách hàm replay (`cmd_stop_nonmaximal`)**: tách `replay_two_branches(...)`, đổi tên `added_ever_ready_b` thành `added_ready_edge_slots_b` với chú thích chính xác đếm số `(t, e)` cạnh bổ sung đang ready ở nhánh B mà chưa ready ở nhánh A, và ghi rõ `path_changed_slots` đếm số khe có từ điển đường đi `lp_a.paths != lp_b.paths` khác nhau (gồm cả thay đổi khả năng kết nối).
5. **`scripts/run_icisn_checks.py` — đối chiếu đầy đủ TLE (`cmd_tle_robustness`)**: kiểm tra bằng nhau về số lượng (`10`), tên tệp UTC, `visible`, `capacity_gbps`, `edge_terminals`, `delay_slots`, `gateway_gbps`, `demand_gbps` giữa bản dựng `2026-12-01 top_degree` và `starlink_suite/test`; kiểm tra nhất quán hình học/kênh giữa 3 chế độ trong từng ngày; và kiểm tra `np.testing.assert_allclose` trên **toàn bộ ma trận `demand_gbps`** giữa cả 3 chế độ trong phép thử giảm tập đích ngày 01/12.
6. **`tests/test_icisn_revision.py`**: bổ sung 3 unit test mới (`test_2x2_bootstrap_known_interaction`, `test_two_branch_replay_added_edge_ready_at_t_plus_2`, `test_build_tle_overwrite_guard_and_cache_validation`); toàn bộ **`65/65` test đạt**.

---

## 5. Đính chính hai điểm diễn đạt trong `ANSWER_REVIEW 02`

- **Mục 5 (`preview4`):** Phép trừ trong `preview4_summary.json` là `Graph-12` trừ `Graph-4` bằng **`+78.1` Gbit** (`9965.4` vs. `9887.3`), tức chính sách 12-slot đạt trung bình cao hơn 4-slot (CI `[-438.9, 592.0]` chứa `0`, chưa loại trừ hoàn toàn vai trò dự báo).
- **Mục 6 (`60-slot replay`):** Giá trị `11830.49 -> 11882.99` Gbit là **trung bình mỗi episode** của lượt replay độc lập (trong đó `9/10` trace tăng và `1/10` trace không đổi; Bảng 1 dùng `11812.2` Gbit cho lượt tham chiếu chuẩn). `40` là số khe có từ điển đường đi ngắn nhất thay đổi (bao gồm thay đổi khả năng kết nối), không phải 40 lần đổi tuyến của luồng đang chạy, và mức chênh lệch `+52.5` Gbit không đo trực tiếp tác dụng của `STOP` trong RL.

---

## 6. Ghi chú trước khi nộp bài

- Các thay đổi mã nguồn chỉ bổ sung kiểm tra an toàn và unit test, không làm thay đổi mô hình hay số liệu đánh giá đã lưu.
- Nhắc người dùng làm tối/rõ thêm nhãn chữ trong `docs/figureforpapres/generalproblem.png` (`Fig. 1`) trước khi tải PDF lên hệ thống hội nghị.
