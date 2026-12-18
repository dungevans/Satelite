# Phản hồi & Đối chiếu Chi tiết — Đợt Sửa theo `REVIEW_KET_QUA_VA_BAI_BAO_2026-12-17.md` (File Answer #04)

- **Ngày hoàn tất:** 2026-12-17
- **Tài liệu phản biện:** `docs/springer/REVIEW_KET_QUA_VA_BAI_BAO_2026-12-17.md`
- **Tệp đã cập nhật:**
  - `docs/springer/make_lncs_figures.py`
  - `docs/springer/fig3_atp_delay_sweep.pdf`
  - `docs/springer/fig4_constellation_scaling.pdf`
  - `docs/springer/main.tex`
  - `docs/springer/main.pdf` (`10` trang, `main.log` = `CLEAN`, `38/38` font embedded — theo 8 đối tượng font trong `pdffonts`, toàn bộ `emb=yes`)

---

## 1. Kiểm chứng & Bổ sung Cơ chế Hành vi / Thống kê từ CSV Gốc (Mục 2 của Review)

Toàn bộ các con số hành vi và kiểm tra độ nhạy đã được đối chiếu lại trực tiếp từ `per_trace.csv` (5 seed × 10 trace = 50 giá trị/biến thể, bootstrap hai chiều 50.000 lần với `seed=0`) trước khi đưa vào bản thảo:

| Kiểm chứng từ Review | Số liệu đã xác minh trên CSV gốc | Vị trí trong `main.pdf` |
|---|---|---|
| **Hành vi chuyển mạch 2×2 (không có 4 tín hiệu bổ sung: `Y10 − Y00`)** | • `starts`: $112.56 \to 48.94$/episode ($-63.62$; indep. 2-way CI $[-105.86, -23.84]$)<br>• $\rho_{\mathrm{ATP}}$: $24.2\% \to 11.5\%$ ($-0.127$; $[-0.212, -0.046]$)<br>• Ready links/slot: $10.338 \to 12.208$ ($+1.870$; $[0.676, 3.128]$)<br>• Reachable pairs: $7.737 \to 9.733$ ($+1.996$; $[0.889, 3.351]$) | **Trang 7** (Mục 5.2, *Direct ATP ablation and switching behavior*) |
| **Hành vi chuyển mạch 2×2 (khi có đủ 4 tín hiệu bổ sung: `Y11 − Y01`)** | • `starts`: $55.94 \to 59.26$/ep ($+3.32$; CI $[-11.02, 17.74]$)<br>• $\rho_{\mathrm{ATP}}$: $13.3\% \to 14.0\%$ ($+0.007$; $[-0.026, 0.041]$)<br>• Ready links/slot: $11.815 \to 11.786$ ($-0.029$; $[-0.620, 0.534]$)<br>• Reachable pairs: $9.205 \to 9.096$ ($-0.109$; $[-0.836, 0.587]$)<br>*(Toàn bộ CI hành vi đều cắt 0)* | **Trang 7** (Mục 5.2) |
| **Leave-one-seed-out (LOSO) 2×2 trên 5 tập 4-seed** | • Tác động chính (*direct ATP main effect*) dương ở **$5/5$** tập dưới **cả hai** quy tắc bootstrap.<br>• Tương tác (*interaction*) cắt 0 ở **$2/5$** tập (independent-seed: bỏ 2029 $[-1180.2, 399.4]$; bỏ 2030 $[-2414.5, 159.8]$) và **$3/5$** tập (shared-seed: bỏ 2028, 2029, 2030). Đã phân biệt chính xác cả hai con số, giữ nguyên seed 2029 trong trung bình 5 seed. | **Trang 7** (Mục 5.2) & **Trang 10** (Mục 6 Conclusion) |
| **9 tổ hợp Starlink TLE (1–3 Dec 2026)** | Graph PPO thấp hơn RH-MILP **$9.4\%$–$26.4\%$** (`2026-12-01 slot0`: $2799.8$ vs $3091.2$ là $9.43\%$; `2026-12-02 fixed` là $26.40\%$). CI hiệu `RH-MILP − Myopic MILP` cắt 0 ở **$8/9$** cấu hình (chỉ 1 Dec *fixed* $+39.1$~Gbit). CI `Graph PPO − Local MLP` cắt 0 ở $9/9$ cấu hình. | **Trang 7–8** (Mục 5.2, *Starlink TLE benchmarks and robustness*) |
| **Diễn giải $W=6$ ở $30$~s (tránh lập luận nhân quả sai)** | Sửa theo đúng dữ liệu: ở $30$~s, $W=6$ chạm ngưỡng $250$~ms trong $459/600$ quyết định ($22.5\%$ vs $2.0\%$ gap), và **tuy nhiên chỉ đổi budget ở $W$ cố định mới tách được chất lượng nghiệm khỏi độ dài lookahead** (*varying budgets at fixed $W$ isolates quality from lookahead*). | **Trang 8–9** (Mục 5.3, *Horizon bounds, tie-breaking, and delay sensitivity*) |
| **Ngưỡng $5$~ms P95 trên mesh** | Tách rõ **decision latency P95** ($4.63$~ms vs RH-MILP $265.83$~ms) với **full-step latency P95** ($7.87$~ms; Grid dẫn đầu ở $3.03$~ms), tránh nói chung chung là dưới $5$~ms. | **Trang 7** (Mục 5.2, *Throughput and decision latency*) |
| **Tách riêng 5-trace vs 10-trace ở $S=16\to128$** | Tách rõ sweep 5 trace/cỡ trong Hình 4 ($S=128$: $9028.2$ vs Local MLP $8513.6$, Grid $8393.8$; latency $17.16$ vs MRate $41.29$ và Duration $37.57$~ms) với sweep 10 trace $50000$–$50009$ (CI cắt 0 ở mọi cỡ; dec. P95 ở $S=128$ là **$20.27$~ms vs Local MLP $16.93$~ms**). | **Trang 9** (Mục 5.3, *Transfer to larger meshes*, Hình 4) |

---

## 2. Ánh xạ Toàn bộ Mục 3 & Mục 4 của Review vào `main.pdf` (Bản 10 trang)

| Thành phần bài báo | Thay đổi đã thực hiện | Trang xác minh (`main.pdf`) |
|---|---|---|
| **Abstract** | • Mở đầu trực tiếp câu hỏi nghiên cứu: *khi nào bộ lập lịch hưởng lợi từ việc quan sát trực tiếp tiến độ ATP*.<br>• Nêu đủ 3 thành phần phương pháp: 3-layer graph actor + 1-layer critic + feasibility-masked autoregressive decoder.<br>• Rút số liệu `10.1%` xuống Mục 5.2; nêu kết quả có điều kiện $+1292.1$ vs $+236.0$~Gbit và $84.4\%$ tại $53.2\times$, cùng TLE MILPs dẫn đầu. | **Trang 1** |
| **1. Introduction** | • Đặt câu hỏi nghiên cứu trực tiếp sau phần đối chiếu Wang et al. và các snapshot matchers (`when explicit ATP progress improves delivery given lagged link-use cues`), bám sát mục 4 mẫu gợi ý của reviewer. | **Trang 1–2** |
| **2. System Model** | • Thống nhất bộ ba trạng thái: **selected** ($c_{e,t}=1$), **acquiring** ($h_{e,t}<d_e, a_{e,t}=0$), **ready** ($h_{e,t}\ge d_e, a_{e,t}=1$).<br>• Cập nhật caption Fig. 1 dùng **ready links (blue)** nhất quán.<br>• Nêu rõ ở đầu mục 2.2: *chỉ các liên kết ở trạng thái ready ($a_{e,t}=1$) mới cung cấp dung lượng trong LP (3)*. | **Trang 2–3** |
| **3. Problem Formulation** | • Giới thiệu ký hiệu cửa sổ còn lại $W_t=\min(W, T-t)$ và điều kiện hữu ích $d_e \le W_t - 1$ ngay tại Mục 3 (trước khi dùng lại ở Conclusion).<br>• Chú thích rõ evaluation dùng greedy deterministic decoding trên tập ghép cực đại còn training tối ưu $\sum_{t=0}^\infty \gamma^t r_t$. | **Trang 3–4** |
| **4. ATP-Aware Graph Scheduling** | • Bổ sung câu giải thích vai trò nhóm đặc trưng trước mô tả kiến trúc (hold age/retained readiness phản ánh thời gian chờ còn lại; lagged prices/flags/loads phản ánh giá trị tắc nghẽn của giữ tuyến cũ).<br>• Bổ sung 2 dòng sau Eq. (9) nêu cách giải mã tham lam tất định khi evaluation. | **Trang 4–6** |
| **5.1 Environments, Comparators, and Protocol** | • Sửa phát biểu: *delivered episode volume (Gbit) is our primary measure*, còn two-way bootstrap 95% CI đo *uncertainty*, tránh gọi cả hai ngang hàng là "primary metric".<br>• Đặt rõ thời điểm trích dẫn Agarwal et al. [12], tách rõ tên `5 ms` P95 vs full-step và thiết lập 9 cấu hình TLE. | **Trang 6–7** |
| **5.2 Main Performance, Feature Groups, and Training Variants** | • **Đảo thứ tự bảng:** đưa **Table 2** (`Mesh 2×2 factorial`) lên trước **Table 3** (`Delivery differences`) đúng theo trình tự lập luận.<br>• Thêm trọn vẹn đoạn phân tích hành vi chuyển mạch có điều kiện (`starts`, $\rho_{\mathrm{ATP}}$, ready links, reachable pairs, LOSO 2/5 vs 3/5) và đoạn **Starlink TLE benchmarks and robustness** (9 settings $9.4\%$–$26.4\%$, 8/9 RH-Myopic CIs).<br>• Gọn lại đoạn **Preview, completion, and training variants** (giữ nguyên mọi số liệu chính + non-maximal counts). | **Trang 7–8** |
| **5.3 Planning Horizon Limits & Fig. 3–4** | • Tái tạo `fig3_atp_delay_sweep.pdf` và `fig4_constellation_scaling.pdf` bằng `make_lncs_figures.py` với cỡ chữ lớn hơn (`9.2–10.0 pt`), chú thích $W=4$ thoáng hơn, không cắt chữ, không đè trục.<br>• Sửa diễn giải không nhân quả cho $W=6$ ở $30$~s ($459/600$) và tách riêng hai bộ scaling (5 traces vs 10 traces). | **Trang 8–9** |
| **6. Conclusion & References** | • Cập nhật kết luận nhất quán: $5/5$ LOSO dương cho tác động chính, $2/5$ (indep.) vs $3/5$ (shared) cắt 0 cho tương tác, ngưỡng hữu ích $d_e \ge W_t$ với $W_t=\min(W,T-t)$, giải thích non-causal về $W=6$, và khuyến nghị chọn MILP ($10$–$250$~ms) vs policy học được (budget chặt hoặc mesh lớn).<br>• Thu vừa khít **10 trang** cùng toàn bộ 12 tài liệu tham khảo ở trang 10. | **Trang 10** |

---

## 3. Kết quả Kiểm tra Kỹ thuật Sau Lần Biên dịch Cuối

- `NO_FORBIDDEN` (`hide_atp`, `hide_dual`, `hide_recent_use`, `slot0_degree`, `top_degree`, `preview_slots`, `per_trace`, `model.pt`, `TODO`, `TBD`, `FIXME`): **0 vi phạm**.
- `NO_BACKTICK` (ký tự `` ` `` trong `main.tex`): **0 vi phạm**.
- `tectonic -X compile main.tex --keep-logs`: thành công, sinh `main.pdf` (`2.04 MiB`).
- `pdfinfo main.pdf | grep Pages`: **`Pages: 10`** (đạt giới hạn hội nghị ICISN $\le 10$ trang).
- `grep -nE 'Overfull|Underfull|Warning|Error|Undefined|too wide' main.log || echo CLEAN`: **`CLEAN`**.
- `pdffonts main.pdf | awk 'NR<=2 || $5 != "yes"'`: **toàn bộ font đều `emb=yes`**, không còn font lỗi nhúng.
- Kiểm tra trực quan bằng PNG ở `115 DPI` cho toàn bộ 10 trang (`page-01.png` đến `page-10.png`) xác nhận không tràn lề, không chữ chồng trục trong Fig. 3/4, căn đều trang 9–10.

---

## 4. Phần người dùng tự cập nhật thêm (nếu muốn)

- Hình **`docs/figureforpapres/generalproblem.png`** (`Fig. 1`): chỉ còn phần làm đậm nhãn chữ (nếu người dùng muốn xuất lại ảnh rõ hơn từ công cụ vẽ gốc); không thay đổi cấu trúc/vị trí nhúng trong `main.tex`.
