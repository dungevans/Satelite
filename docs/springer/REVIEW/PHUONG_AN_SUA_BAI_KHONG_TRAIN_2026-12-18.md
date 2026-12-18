# Ba phương án sửa bài với kết quả hiện có

Áp dụng cho [main_gpt.tex](../main_gpt.tex) bản 00:46 ngày 18/12/2026. Các đoạn LaTeX dưới đây là đề xuất biên tập, chưa chèn vào bản thảo. Cả ba phương án đều dùng dữ liệu đã lưu, không cần huấn luyện, chạy suy luận hoặc mô phỏng thêm.

## 1. Chọn câu hỏi mà bài sẽ trả lời

| Phương án | Câu hỏi chính | Bằng chứng mạnh nhất | Đánh đổi |
|---|---|---|---|
| A. Sửa tối thiểu | Khi nào quan sát ATP có ích? | Giữ nguyên các bảng, sửa Abstract, đoạn TLE và Conclusion | Ít thay đổi nhất nhưng người đọc vẫn phải ghép hai trang để thấy sự đảo dấu |
| **B. Đặt hai môi trường cạnh nhau** | Lợi ích của quan sát ATP có lặp lại khi đổi môi trường và nhóm đầu vào không? | Bảng 2×2 cho cả hai môi trường, hành vi chuyển liên kết, độ nhạy theo seed | Phải tổ chức lại mục 5.2 và 5.3, đổi lại có một kết quả trung tâm rõ ràng |
| C. Tập trung vào lập kế hoạch | Khi nào bộ lập lịch có thể tính đến lưu lượng của một liên kết mới? | Điều kiện theo khe, quét trễ với W = 4 và 6, phản ứng của solver với phần thưởng phụ | Phải đổi tiêu đề, mở đầu và kết luận. Điều kiện theo khe là hệ quả của mô hình. Giới hạn thời gian solver khiến việc tách riêng ảnh hưởng của W khó bảo vệ |

**Tôi chọn B.** Giữ tiêu đề hiện tại. Bài có thể bảo vệ một phát hiện thực nghiệm có điều kiện. Khi bỏ bốn đầu vào phụ, việc cung cấp thông tin ATP trực tiếp cho các chính sách học đi kèm hai thay đổi trái chiều trên mesh và TLE. Khi giữ bốn đầu vào, ở cả hai bộ thí nghiệm chưa có bằng chứng rõ về lợi ích gia tăng. Một kết quả âm được trình bày đúng phạm vi có giá trị hơn một tuyên bố thắng chung thiếu bằng chứng.

Nếu chỉ kịp sửa tối thiểu, lấy các đoạn ở mục 2, 3.1, 4.2 và 5 dưới đây. Nếu chọn C, tiêu đề có thể là *Planning Horizons for Laser Link Scheduling under Quantized Acquisition Delays*. Chỉ kết luận về các giá trị W, độ trễ và ngân sách solver đã thử. Với cùng 250 ms, W = 6 chạm giới hạn trong 459/600 quyết định tại 30 s.

## 2. Abstract và Introduction theo phương án B

### Abstract · Thay đoạn dòng 25, giữ keywords

```latex
A laser terminal cannot carry traffic while acquiring a new peer. We study whether a scheduler benefits from observing acquisition progress in low Earth orbit networks with two terminals per satellite. We train graph policies with and without explicit link age and readiness, independently varying four supplementary inputs related to prior selection, setup delay, price availability and recent load. Without these inputs, the estimated change in mean delivery was $+14.3\%$ on ten synthetic mesh traces (95\% CI $[5.2\%,27.9\%]$) and $-13.4\%$ on ten nominal orbital windows with synthetic demand (95\% CI $[-27.9\%,-2.2\%]$). With the supplementary inputs available, both intervals for the incremental effect included zero. On the mesh, the full graph policy delivered 84.4\% of a four-slot planner's volume at 3.89 versus 207.05~ms per decision. Both mixed-integer planners led in mean delivery on the orbital benchmark.
```

Chỉ giữ một kết quả phụ về thời gian và một câu so sánh MILP. Để kiểm tra trễ 0 s trong phần Results. Cách này đưa con số âm vào đúng vị trí bên cạnh con số dương.

### Đoạn cuối Introduction · Dòng 34

```latex
A scheduler may infer part of a link's acquisition state from recent routing feedback. We therefore ask how much explicit age and readiness add to the information already available. We address this question with a factorial experiment on a dynamic mesh and on orbit-derived traces. We then examine changes in switching behavior and use separate delay experiments to quantify the traffic lost while links are acquired.
```

Câu hỏi thứ nhất liên quan đến thông tin mà chính sách nhận được. Câu hỏi thứ hai liên quan đến trễ vật lý. Trong cả bốn ô factorial, thiết lập liên kết vẫn mất 20 s.

## 3. Sửa phương pháp và bảng chính

### 3.1. Behavioral cloning · Dòng 148

Thay câu đếm cố định 5 matching chưa cực đại. [Log của Y10, seed 2029](../../../results/tle_extension_3Oe2fIQb/Y10/seed_2029/train.log) ghi 6. Giữ công thức BC và số epoch hiện có.

```latex
For each orbital training run with behavioral cloning (BC), four-slot RH-MILP provides 960 decisions over 16 training windows. We deterministically complete any nonmaximal teacher matching before cloning.
```

Dùng cụm “with behavioral cloning” vì Bảng 3 còn có đối chứng PPO huấn luyện từ đầu. Ở dòng 171, ghi rõ checkpoint update 0 chỉ tham gia lựa chọn khi có BC và validation.

### 3.2. Bảng 1 · Thay bảng dòng 178–192

Bảng mới giữ cùng nhãn tham chiếu. Mỗi hàng là một phép so sánh có đối chứng, theo chiều bật trừ tắt. Hai cột giữa ghi trung bình, KTC nằm ở cột cuối. Tránh nhồi thêm tỷ lệ và số lần thắng vào cùng bảng.

```latex
\begin{table}[htbp]
\centering\footnotesize
\caption{Mean delivery in Gbit per episode at a 20~s setup delay. Each row compares separately trained policies on the same ten test traces, averaged over five training seeds. The last column gives the difference and its two-way 95\% bootstrap CI.}
\label{tab:2x2}
\setlength{\tabcolsep}{3pt}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrr@{}}
\toprule
Suite & Supplementary & \multicolumn{2}{c}{Direct ATP state} & Difference \\
\cmidrule(lr){3-4}
      & inputs & Off & On & On minus off [95\% CI] \\
\midrule
Mesh & Withheld  & 9052.1 & 10344.2 & $+1292.1\;[497.7,2278.2]$ \\
Mesh & Available & 9729.4 &  9965.4 & $+236.0\;[-331.5,882.0]$ \\
\midrule
TLE  & Withheld  & 2804.4 &  2428.2 & $-376.2\;[-811.9,-60.3]$ \\
TLE  & Available & 2689.1 &  2668.1 & $-21.0\;[-231.9,171.1]$ \\
\bottomrule
\end{tabular*}
\end{table}
```

Số liệu lấy từ [ma trận mesh](../../../results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json) và [ma trận TLE](../../../results/tle_extension_3Oe2fIQb/tle_factorial.json). TLE dùng KTC của lần lấy mẫu chung cho bốn ô, vì vậy hai cận chênh nhẹ so với lần bootstrap riêng từng cặp ở Bảng 3 cũ. Ước lượng điểm không đổi.

**Bảng 2** giữ các đối chứng, dung lượng và thời gian. **Bảng 3** có thể bỏ hàng “No direct ATP state” vì trùng Bảng 1 mới. Giữ “No supplementary inputs” để giải thích vì sao lấy chính sách đầy đủ làm tham chiếu. Nếu giữ “Neither input group”, đồng bộ KTC TLE thành $[-368.5,36.2]$ theo cùng lần bootstrap factorial. Không nhầm +239,9 Gbit của Y11 − Y10 với −376,2 Gbit của Y10 − Y00.

## 4. Viết gọn Results

### 4.1. Mục 5.2 · Đặt phân tích hai môi trường ngay sau Bảng 1

Đoạn sau thay phần diễn giải ở dòng 194–198 và phần kết quả factorial TLE ở dòng 252. Sau khi chuyển, xóa đoạn cũ ở 5.3 để tránh lặp.

```latex
Table~\ref{tab:2x2} shows opposite changes in mean delivery when the four supplementary inputs were withheld. Adding age and readiness increased delivery on the mesh and reduced it on the nominal orbital windows. With the supplementary inputs available, both confidence intervals included zero. The price observation flag reveals whether a link was ready in the preceding slot, which may limit the additional information in the explicit state.

\noindent\textbf{Switching behavior.} Without supplementary inputs, the mesh policies observing acquisition state started 48.9 links per episode versus 112.6 for their counterparts. Mean ready links per slot rose from 10.34 to 12.21. On orbital traces, the intervals for changes in starts, acquisition share and ready links all included zero.

\noindent\textbf{Sensitivity.} The orbital difference without supplementary inputs remained negative in all five leave-one-seed-out analyses. Four of the five intervals excluded zero under independent seed resampling. The interaction estimate was sensitive to seed omission on the mesh and to the seed resampling scheme on orbital traces. We therefore emphasize the within-condition comparisons.

We use the full graph policy as the reference in Table~\ref{tab:main}. The mesh variant with direct state and no supplementary inputs had the highest sample mean, but its advantage over the reference was uncertain.
```

Nếu còn chỗ, bổ sung SD giữa seed ở ô TLE tắt đầu vào phụ, từ 126,5 lên 382,4 Gbit khi bật ATP. Không diễn giải dấu ngược nhau thành tác động nhân quả riêng của quỹ đạo. Hai môi trường khác cả số vệ tinh, lưu lượng, gateway, mô hình kênh và quy trình huấn luyện.

### 4.2. Mục 5.3 · Thay đoạn dài về A/B/C ở dòng 254

```latex
\noindent\textbf{Physical acquisition delay.} On the nominal orbital windows, Graph PPO, Myopic MILP and RH-MILP served 4.04\%, 4.52\% and 4.54\% of demand, respectively. Removing acquisition delay increased the mean served share by 0.14--0.22 percentage points across the three schedulers and the two zero-delay evaluations. The mean served share remained below 5\% in every case. Because all evaluations used two terminals per satellite, this comparison cannot isolate the effect of terminal count.
```

Ở dòng 175, thay câu dài về A/B/C bằng ba câu để làm rõ điều kiện giữ cố định.

```latex
We use the same ten nominal orbital windows to compare three conditions. We run each scheduler at 20~s, rerun it at zero delay with learned weights fixed, and replay the original 60-slot schedule at zero delay. We pair windows across conditions and also pair training seeds for Graph PPO.
```

Đoạn này cần [số liệu A/B/C](../../../results/tle_extension_3Oe2fIQb/tle_delay_summary.json) đã có. Mức tăng là **điểm phần trăm** của cầu được phục vụ. Nó khác với thay đổi tương đối của lượng dữ liệu trong thí nghiệm 2×2.

### 4.3. Tùy chọn nếu muốn giải thích kết quả âm rõ hơn

Tôi ưu tiên giữ phép kiểm tra này ở tài liệu bổ sung nếu thiếu chỗ. Nếu đưa vào bài, cần nêu định nghĩa, đánh dấu phân tích hậu kiểm, và không gọi nó là nguyên nhân đã được chứng minh. Có thể lấy từ [phản biện ngày 18/12](REVIEW_MAIN_GPT_2026-12-18_0046.md), không phải chạy lại.

```latex
As an exploratory check, we summed the capacities of ready links leaving the gateway set over each episode. Without supplementary inputs, adding acquisition state coincided with a decrease in this volume from 3,559 to 3,053~Gbit on the nominal orbital windows. The share of destinations reachable from at least one gateway changed by only 0.16 percentage points.
```

Dung lượng các liên kết sẵn sàng ra khỏi nguồn là một đại lượng phụ thuộc vào lịch. Khoảng tin cậy của chênh lệch này chứa 0 khi bỏ seed 2028. Không dùng nó để tuyên bố đã xác định nguyên nhân suy giảm.

## 5. Conclusion · Thay đoạn dòng 284

```latex
The value of observing acquisition progress differed across the two benchmarks. Without supplementary inputs, policies with explicit state started fewer links and delivered more traffic on the mesh. On the nominal orbital windows, they delivered less traffic, with no clear change in switching behavior. With supplementary inputs available, neither benchmark established an incremental delivery gain. Removing physical acquisition delay improved service, but mean demand satisfaction remained below 5\% on the orbital benchmark. For a new link to carry payload within a planning window, the remaining horizon must satisfy $W_t>d_e$, where $d_e=\lceil\tau_e/\Delta t\rceil$. The results leave open how terminal resources, traffic patterns and training procedures contribute to the observed differences.
```

## 6. Kiểm tra cuối trong giới hạn 10 trang

- Giữ công thức tuổi liên kết và ví dụ 31 s ở mục 3. Không quảng bá điều kiện $W_t>d_e$ như một định lý mới hoặc bảo đảm truyền thành công.
- Phân biệt mười cửa sổ TLE danh định dùng cho factorial với chín tổ hợp ngày và gateway dùng để xếp hạng sáu phương pháp. Không mở rộng kết luận −13,4% sang cả chín tổ hợp.
- Giữ số 84,4% cạnh hai thời gian ra quyết định trung bình trên mesh. Trong thân bài vẫn cần ghi Grid và Local MLP nhanh hơn Graph PPO, với KTC chênh lệch lượng dữ liệu chứa 0.
- Đổi “six slots hit the time limit” thành “the six-slot planner reached its time limit”. Phân biệt năm trace trong Hình 4 và mười trace trong phần chữ.
- Sau khi rút phần 5.3, thử tăng Hình 2 và 3 từ 45% lên khoảng 65–75% chiều rộng dòng. Nếu vượt trang, rút chi tiết scaling trước khi cắt kết quả factorial hoặc giảm cỡ chữ.
- Chỉ sau khi tích hợp mới kiểm tra lại tổng số trang, chữ trong hình và tham chiếu bảng. Bản kế hoạch này không thay đổi bản thảo hiện tại.
