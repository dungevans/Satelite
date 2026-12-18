# Phản hồi & Đối chiếu Chi tiết — Đợt Sửa theo `REVIEW_PAPER_2026-12-17_0953.md` & `REVIEW_VA_CACH_SUA_MAIN_2026-12-17_0953.md` (File Answer #05)

- **Ngày hoàn tất:** 2026-12-17
- **Tài liệu phản biện:**
  - `docs/springer/REVIEW/REVIEW_PAPER_2026-12-17_0953.md`
  - `docs/springer/REVIEW/REVIEW_VA_CACH_SUA_MAIN_2026-12-17_0953.md`
- **Tệp đã cập nhật:**
  - `docs/springer/main.tex`
  - `docs/springer/main.pdf` (`10` trang, `main.log` = `CLEAN`, toàn bộ font `emb=yes`)

---

## 1. Xử lý Bốn Điểm P0 (Tránh hiểu sai kết quả)

| Mã P0 | Vấn đề trong bản trước | Cách đã sửa trong `main.tex` | Trang xác minh (`main.pdf`) |
|---|---|---|---|
| **P0 #1** | Câu cuối Conclusion (`MILPs suit 10–250 ms budgets whereas learned policies suit tighter budgets or larger meshes`) rộng hơn phạm vi đo (P95 của MILP trên TLE vượt 10 ms; RH-MILP trên mesh là 265,83 ms > 250 ms; chưa chạy RH-MILP tại $S=64, 128$). | Thay trọn bộ **Conclusion** theo Mục 3.8 của hướng dẫn: bỏ khuyến nghị ngân sách tổng quát, nêu đúng kết quả đã đo (mesh: Graph PPO đạt $84.4\%$ lượng truyền của RH-MILP với thời gian quyết định trung bình thấp hơn; $W=6$ cải thiện ở $40$ và $50$~s khi liên kết mới chưa thể truyền trong 4 khe; TLE: 2 MILP dẫn đầu trung bình và CI hai chiều chưa xác lập lợi thế cho graph message passing). | **Trang 10** (`6 Conclusion`) |
| **P0 #2** | Đang so P95 của Local MLP (`3.14 ms`) với trung bình của Graph PPO (`3.64 ms`), và dùng `"5.5× vs. Graph PPO"` thiếu chủ ngữ. | Thay đoạn **Orbital traces.** theo Mục 3.6: so trực tiếp trung bình quyết định của hai MILP (`8.76` vs `20.03 ms`, với Myopic ít hơn `0.21%` lưu lượng trung bình) và bỏ cặp so sánh lệch đại lượng P95 vs mean. Thời gian đầy đủ của các phương pháp giữ thống nhất trong **Bảng 1**. | **Trang 7** (Bảng 1) & **Trang 8** (`Orbital traces.`) |
| **P0 #3** | Cụm `"matched Local MLP"` gợi ý kết luận tương đương thống kê; phân tích giữ chung tập đích ngày 01/12 ghép lẫn với 9/9 cấu hình. | Thay đoạn **Orbital traces.** theo Mục 3.6: diễn đạt trung tính đúng theo bằng chứng (`Its two-way intervals relative to Local MLP included zero in every setting`, `Paired intervals for RH-MILP minus Myopic MILP included zero in eight of the nine settings`, đồng thời nêu rõ 9 cấu hình dùng chung cửa sổ và từ cùng một bộ TLE). | **Trang 8** (`Orbital traces.`) |
| **P0 #4** | Câu kết luận `"with fewer starts and more ready links"` dễ bị hiểu là tác động chung cho cả trường hợp có đủ 4 đầu vào phụ; dễ nhầm tắt đầu vào quan sát với tắt trễ vật lý. | Gắn chặt hành vi giảm khởi tạo (`112.6 -> 48.9`), giảm $\rho_{\mathrm{ATP}}$ (`24.2% -> 11.5%`) và tăng liên kết sẵn sàng (`10.34 -> 12.21`) với trường hợp **thiếu 4 đầu vào phụ**, đồng thời nêu rõ khi có đủ 4 đầu vào phụ thì CI cả ba thay đổi hành vi đều chứa $0$. Chú thích **Bảng 2** ghi rõ `(physical delay: 20 s)` ở cả 4 ô. | **Trang 7** (`Acquisition state and switching behavior.`), **Trang 8** (Bảng 2), **Trang 10** (`6 Conclusion`) |

---

## 2. Xử lý Sáu Điểm P1 (Phương pháp, Trình bày, Hình & Bảng)

| Mã P1 | Điểm cần sửa | Cách đã sửa & Kiểm chứng mã nguồn | Trang xác minh (`main.pdf`) |
|---|---|---|---|
| **P1 #5** | Abstract dùng `"four supplementary cues"` trước khi giải thích; Introduction dùng `"today"` / `"routes saturate"`, câu hỏi nghiên cứu chưa đặt trước danh sách đóng góp. | Cập nhật trọn bộ **Abstract** (Mục 3.1: liệt kê rõ `prior selection, setup delay, a price observation flag, and lagged load`, bỏ dấu `+` ở `1,292.1 Gbit`, đổi sang `53.2 times as long per decision on average`) và 3 đoạn **Introduction** (Mục 3.2: đặt câu hỏi nghiên cứu ngay trước đoạn đóng góp, bỏ `"today"` và `"nearby routes saturate"`, nêu đóng góp decoder là tạo matching cực đại hợp lệ). | **Trang 1–2** (`Abstract`, `1 Introduction`) |
| **P1 #6** | Mục 3 chưa nêu rõ lịch mất liên kết nào được biết trước; từ `"so"` nối giải mã tham lam với mục tiêu chiết khấu; diễn đạt `> 30 s` chưa chuẩn theo khe lượng tử hóa; sửa ký hiệu nhầm `\mathcal R_j` ở phần eval. | Cập nhật **Mục 3** theo Mục 3.3 và làm rõ lịch khả kiến biết trước `(periodic outages on the synthetic mesh and orbital visibility on TLE traces, excluding future demand and slot-t prices)`; tách câu giải mã tham lam khỏi mục tiêu $\gamma=0.99$; giải thích trễ $30$~s chừa 1 khe và trễ dài hơn làm tròn lên khe đầy đủ chiếm trọn 4 khe dưới $W_t=\min(W,T-t)$; bỏ câu lặp dư sau Eq. (9) vì Mục 3 đã nêu rõ. | **Trang 3–4** (`3 Problem Formulation`) & **Trang 5** (`4.2`) |
| **P1 #7** | `"Myopic MILP, no ATP"` dễ hiểu nhầm là miễn chi phí ATP; `"maximal decoding forbids leaving feasible ports idle"` chưa chuẩn về đồ thị; chưa gắn nhãn từng tham số quang ở Mục 5.1. | Cập nhật **Mục 4.2** (Mục 3.4: `"Decoding terminates when no visible candidate edge joins two idle terminals. The resulting matching is maximal, although some terminals may remain idle. The MILP planners may leave a feasible pair unused."`) và **Mục 5.1**: ghi rõ Myopic MILP bỏ qua ATP khi tối ưu nhưng chịu cùng ATP vật lý khi đánh giá; gắn đầy đủ nhãn vật lý từ `src/leo_graph_rl/orbits.py` (`wavelength 1.55 µm, beam divergence 100 µrad, peak power 20 W, bandwidth 1 GHz, aperture area 0.01 m², responsivity 0.5 A/W, noise current 0.3 µA, pointing jitter 10 µrad, outage probability ε = 10⁻³`). | **Trang 5** (`4.2`) & **Trang 6** (`5.1`) |
| **P1 #8** | Giao thức thống kê thiếu mô tả bootstrap theo cửa sổ cho 2 MILP, thiếu ghép cặp BC, và thiếu phạm vi full-step timing; giảm lặp các phân số LOSO ở Conclusion. | Thay **Statistical and runtime protocol.** theo Mục 3.5; nêu rõ ghép đôi `BC-only` và `BC+PPO` theo checkpoint hậu cloning, và bootstrap hiệu ghép đôi trên 10 cửa sổ cho 2 MILP. Giữ độ nhạy LOSO một lần ở Mục 5.2 (`2/5` indep., `3/5` shared; `main effect` dương ở `5/5`). Mức `10.1%` được gắn đúng câu chỉ định riêng cho biến thể bỏ cả 6 đầu vào (`Bảng 3`). | **Trang 6–7** (`Statistical and runtime protocol.`, `Acquisition state...`) |
| **P1 #9** | `"40 path changes"` chưa phân biệt khe với cặp đổi đường và thiếu điều kiện chuỗi hành động nền cố định; câu `W=6` ở 30 s mang tính khẳng định nhân quả; đảo hạng ở 40–50 s cần nhấn mạnh dùng trọng số học tại 20 s. | Thay **Sensitivity checks.** (Mục 3.6: `"Reachability or selected paths differed in 40 of 600 slots"` trên chuỗi quyết định RH-MILP cố định) và **Planning horizon.** (Mục 3.7: `"Varying the solver budget at a fixed horizon would help assess how solution quality affected delivery"`, nêu rõ cả Graph PPO và Local MLP đều dùng trọng số huấn luyện tại $20$~s khi đánh giá ở $40$–$50$~s). | **Trang 8–9** (`Sensitivity checks.`, `Planning horizon.`) |
| **P1 #10** | Đoạn scaling dễ làm lẫn tập 5 trace (`9,028.2 Gbit`) với tập 10 trace (`+339.9 Gbit`, `20.27 ms` P95); chú thích Hình 4 thiếu nêu 5 trace là tập con của 10 trace. | Thay **Transfer to larger meshes.** theo Mục 3.7, tách rạch ròi tập 5 trace (Hình 4) với mẫu mở rộng 10 trace; xác minh từ `scripts/run_paper_experiments.py` (`seed=50000 + i`) rằng 5 trace là `50000--50004`, cập nhật chú thích **Hình 4** nêu rõ điều này và bỏ con số $S=16$ lặp lại. | **Trang 9** (`Transfer to larger meshes.`, **Hình 4**) |

---

## 3. Cập nhật Bảng, Hình & Bố cục Trang

- **Bảng 2 (`Trang 8`):** Đổi nhãn cột `\textbf{4 Suppl.\ Inputs}`, sửa chú thích thành `Effect of observing acquisition age and readiness with four supplementary inputs off vs.\ on (physical delay: 20 s).` (2 dòng gọn gàng).
- **Bảng 3 (`Trang 8`):** Đổi `No 4 suppl.\ inputs`, giữ `No congestion fdbk.\ (4 inputs)` để tránh tràn lề (`0` Overfull \hbox), cập nhật chú thích nêu rõ cách đếm *wins* (`test traces with positive seed-mean difference`) và `individual 95% two-way CIs`.
- **Hình 3 & Hình 4 (`Trang 9`):** Đặt `Fig. 3` (`0.50\linewidth`) và `Fig. 4` (`0.75\linewidth`) cùng nằm ở đầu **Trang 9** ngay phía trên phần nội dung chính của Mục 5.3, không ngắt ngang bất kỳ câu so sánh số liệu nào. Mục `6 Conclusion` nằm nguyên vẹn từ đầu **Trang 10** cùng toàn bộ 12 tài liệu tham khảo.

---

## 4. Kết quả Kiểm tra Kỹ thuật Sau Lần Biên dịch Cuối

- `NO_FORBIDDEN` (`hide_atp`, `hide_dual`, `hide_recent_use`, `slot0_degree`, `top_degree`, `preview_slots`, `per_trace`, `model.pt`, `TODO`, `TBD`, `FIXME`): **0 vi phạm**.
- `NO_BACKTICK` (ký tự `` ` `` trong `main.tex`): **0 vi phạm**.
- `/home/dung/.local/bin/tectonic -X compile main.tex --keep-logs`: biên dịch thành công (`main.pdf`, `2.04 MiB`).
- `pdfinfo main.pdf | grep Pages`: **`Pages: 10`** (đạt giới hạn $\le 10$ trang).
- `grep -nE 'Overfull|Underfull|Warning|Error|Undefined|too wide' main.log || echo CLEAN`: **`CLEAN`** (không có bất kỳ cảnh báo dàn trang, tràn lề hay tham chiếu lỗi nào).
- `pdffonts main.pdf | awk 'NR<=2 || $5 != "yes"'`: **tất cả các font đều `emb=yes`**.
- Kiểm tra trực quan bằng PNG (`115 DPI`) toàn bộ 10 trang (`page-01.png`–`page-10.png`) xác nhận bố cục cân đối, bảng biểu và hình vẽ rõ nét.
