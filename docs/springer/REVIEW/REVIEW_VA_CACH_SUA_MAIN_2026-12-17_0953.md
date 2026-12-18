# Review và hướng dẫn sửa bài báo về lập lịch LISL dưới trễ ATP

**Bản thảo** — [main.pdf](../main.pdf) và [main.tex](../main.tex) lúc 09 giờ 53 ngày 17/12/2026, 10 trang. Số dòng dưới đây theo bản gốc. Sau khi thay đoạn đầu, nên tìm các mục tiếp theo bằng tiêu đề hoặc nhãn LaTeX.

**Cách sử dụng** — Phần 1–2 nêu vấn đề và thứ tự sửa. Phần 3 có các đoạn tiếng Anh có thể đưa vào LaTeX, kèm vị trí thay cụ thể. Phần 4 hướng dẫn dàn trang và quyết định có cần chạy thêm hay không. Các đoạn thay thế giữ nguyên số liệu chính. Không áp dụng đồng thời câu sửa lẻ và đoạn thay toàn phần cho cùng một vị trí.

## 1. Nhận định của reviewer

**Khuyến nghị cá nhân là Weak Accept nếu chỉnh lại phạm vi kết luận.** Điểm mạnh nhất là Bảng 2. Bài trả lời được khi nào thông tin trực tiếp về tiến độ thu nhận giúp ích cho chính sách. Bằng chứng phụ về số lượt khởi tạo và số liên kết sẵn sàng giúp độc giả hiểu hành vi mạng đằng sau chênh lệch lượng truyền.

Câu hỏi trung tâm nên xuyên suốt từ Introduction đến Conclusion là **khi bộ lập lịch đã biết trạng thái sử dụng liên kết trước đó, việc quan sát thêm tiến độ thu nhận còn giúp truyền được nhiều dữ liệu hơn hay không?**

| Phát hiện | Bằng chứng cần giữ | Phạm vi kết luận |
|---|---|---|
| Vai trò của thông tin ATP | Bật hai đầu vào trực tiếp cho mức tăng 1.292,1 Gbit khi thiếu bốn tín hiệu phụ và 236,0 Gbit khi đã có chúng | Trên mesh, CI của mức tăng thứ hai chứa 0. Chưa biết biến phụ nào giải thích khác biệt |
| Chi phí của việc chuyển liên kết | Ở trường hợp thiếu tín hiệu phụ, số lượt khởi tạo giảm từ 112,6 xuống 48,9 và tỷ lệ chờ giảm từ 24,2% xuống 11,5% | Xu hướng phù hợp với việc giảm chuyển mạch tốn kém. Đây là phân tích hành vi hậu nghiệm |
| Cửa sổ lập kế hoạch | W = 6 dẫn về trung bình ở 40 và 50 giây. W = 4 dẫn ở các mức 0–30 giây đã thử | Điều kiện toán học áp dụng cho liên kết mới. Thứ hạng phụ thuộc mô hình và ngân sách đã thử |
| Giá trị của Graph PPO | Trên mesh, đạt 84,4% lượng truyền của RH-MILP với thời gian quyết định trung bình thấp hơn | Lợi ích tính toán được đo trên CPU. Chưa xác lập lợi ích riêng của GNN so với MLP |
| Tính khái quát trên quỹ đạo | Hai MILP đứng đầu về trung bình trong chín tổ hợp ngày và gateway | Ba ngày mô phỏng liên tiếp từ cùng bộ TLE, nhu cầu tổng hợp và sáu phương pháp được kiểm tra |

## 2. Mười vấn đề và cách sửa theo thứ tự ưu tiên

### P0 — Bốn chỗ có thể khiến độc giả hiểu sai kết quả

**1. Conclusion, dòng 234, trang 10. Khuyến nghị chọn MILP trong khoảng 10–250 ms không đúng trên toàn khoảng.**

Ở mốc 10 ms, P95 quyết định của cả Myopic và RH-MILP trên TLE đều vượt ngưỡng. Ở mốc 250 ms, RH-MILP trên mesh vẫn vượt. Tại 64 và 128 vệ tinh cũng chưa có kết quả RH-MILP tương ứng trong Hình 4 để khẳng định chính sách học thích hợp hơn. Bỏ câu “MILPs suit 10–250 ms budgets whereas learned policies suit tighter budgets or larger meshes”. Giữ một ví dụ có đủ tên phương pháp, kịch bản, đại lượng và phạm vi đo.

| Kịch bản | Phương pháp | Quyết định trung bình, ms | P95 quyết định, ms | P95 cả bước, ms |
|---|---|---:|---:|---:|
| Mesh | Graph PPO | 3,89 | 4,63 | 7,87 |
| Mesh | RH-MILP | 207,05 | 265,83 | 268,22 |
| TLE | Local MLP | 2,60 | 3,14 | 6,05 |
| TLE | Graph PPO | 3,64 | 4,15 | 7,10 |
| TLE | Myopic MILP | 8,76 | 13,31 | 15,66 |
| TLE | RH-MILP | 20,03 | 29,48 | 31,96 |

Nguồn đối chiếu là [bảng thời gian đã đo](../../../results/revision_20261216_icisn/latency_budget/latency_budget_table.json). Giới hạn 250 ms của bộ giải và thời gian quyết định đo bên ngoài là hai đại lượng khác nhau. Một giá trị P95 vượt 250 ms chưa đủ để kết luận bộ giải vi phạm cài đặt.

**2. Mục 5.2, dòng 210, trang 7–8. Đang so P95 với trung bình.**

Cặp 3,14 ms của Local MLP và 3,64 ms của Graph PPO lấy từ hai cột khác nhau. So P95 thì dùng 3,14 và 4,15 ms. So trung bình thì dùng 2,60 và 3,64 ms. Tỷ số 5,5 là 20,03/3,64 của RH-MILP so với Graph PPO. Nên bỏ tỷ số này nếu đã giữ đủ hai mốc thời gian ở Bảng 1.

**3. Mục 5.2, dòng 210. “Matched Local MLP” gợi ý đã chứng minh tương đương.**

CI chứa 0 cho biết chưa xác lập được chiều chênh lệch ở mức tin cậy đã chọn. Muốn khẳng định tương đương cần định nghĩa trước mức khác biệt chấp nhận được và kiểm định phù hợp. Bài hiện tại chỉ cần ghi rằng CI Graph trừ MLP chứa 0 trong cả chín cấu hình. Tách phép kiểm tra giữ chung tập đích ngày 01/12 khỏi kết quả 9/9.

**4. Mục 5.2 và Conclusion, dòng 206 và 234. Hành vi giảm chuyển liên kết chỉ rõ khi thiếu bốn tín hiệu phụ.**

Khi đã có bốn tín hiệu phụ, số lượt khởi tạo tăng nhẹ từ 55,9 lên 59,3, tỷ lệ chờ tăng từ 13,3% lên 14,0% và các CI hành vi chứa 0. Cụm “with fewer starts and more ready links” đang nằm sau hai mức tăng, dễ bị hiểu là đúng cho cả hai. Gắn trực tiếp hành vi đó với trường hợp thiếu tín hiệu phụ. Phân biệt việc tắt đầu vào quan sát và việc tắt độ trễ vật lý. Độ trễ vật lý trong cả bốn ô đều là 20 giây.

### P1 — Sáu điểm về phương pháp và cách kể kết quả

**5. Abstract và Introduction, dòng 26, 31–35.** Abstract đưa ra “four supplementary cues” trước khi giải thích chúng. Người đọc chưa biết vì sao hai trường hợp khác nhau. Liệt kê ngắn bốn đầu vào. Đổi “A switch today” thành “A switch in the current slot”. Thay “nearby routes saturate” bằng “traffic may shift to already congested routes” vì bão hòa không tất yếu. Đưa câu hỏi nghiên cứu lên trước danh sách đóng góp.

**6. Mục 2–3, dòng 45, 61, 74, 80.** Phân biệt cạnh được chọn, cạnh đang thu nhận và cạnh sẵn sàng. Với trễ 31 giây và khe 10 giây, mô hình làm tròn thành bốn khe nên không còn khe đầy đủ cho payload trong W = 4. Cụm “delays exceed the window” thiếu chính xác vì 31 giây vẫn ngắn hơn 40 giây. Phải diễn đạt theo số khe sau lượng tử hóa. Bỏ liên từ “so” giữa giải mã tham lam và mục tiêu huấn luyện có chiết khấu vì giới hạn của greedy không tự suy ra lựa chọn mục tiêu PPO.

**7. Mục 4 và 5.1, dòng 84, 115, 134–136.** Cụm “Myopic MILP, no ATP” có thể khiến độc giả nghĩ Myopic được miễn chi phí ATP. Nêu rõ nó bỏ qua ATP khi tối ưu rồi chịu cùng ATP khi đánh giá. Thay “maximal decoding forbids leaving feasible ports idle” bằng điều kiện chính xác hơn là không còn hai đầu cuối rảnh có thể nối bằng một cạnh khả thi. Một matching cực đại vẫn có thể để lẻ một số đầu cuối. Gắn nhãn cho tham số quang, nhất là góc phân kỳ 100 microradian và jitter 10 microradian.

**8. Mục 5.1 và Bảng 2–3, dòng 138, 169, 184, 206.** Giữ quy ước ghép trace và lấy mẫu seed độc lập giữa các chính sách huấn luyện riêng. Nêu ngoại lệ BC và cách bootstrap theo cửa sổ cho hai MILP. Không cần khẳng định cùng nhãn seed chắc chắn không tạo liên hệ. Kết quả bỏ seed 2/5 và 3/5 đã đúng theo hai quy ước. Chỉ cần nêu một lần trong Results. Ghi rõ hiệu ứng chính +764,0 Gbit là trung bình hai chênh lệch có điều kiện. Mức +10,1% so sánh hai ô chéo và không phải hiệu ứng riêng của ATP.

**9. Mục 5.2–5.3, dòng 212–215.** “40 path changes” đếm khe có khác biệt về kết nối hoặc đường đã chọn, không đếm số lần đổi tuyến của luồng đang truyền. Thêm điều kiện giữ chuỗi hành động nền cố định. Đổi “varying budgets at fixed W isolates” sang giả định tương lai vì chưa có phép quét riêng ngân sách. Khi nói thứ hạng Graph–MLP đảo ở 40–50 giây, ghi rõ cả hai dùng trọng số huấn luyện tại 20 giây.

**10. Mục 5.3 và Hình 4, dòng 217–229.** Tách tập năm trace và tập mở rộng mười trace. Ở 128 vệ tinh, 9.028,2 Gbit thuộc tập năm trace, còn +339,9 Gbit và P95 20,27 ms thuộc tập mười trace. Không ghép chúng thành cùng một phép đo. Tỷ lệ phục vụ giảm từ 38,14% xuống 6,12% trong điều kiện giữ hai gateway. Chỉ kết luận chính sách chạy được ở quy mô lớn hơn, chưa có bằng chứng đáp ứng được nhu cầu khi mạng tăng trưởng.

## 3. Bản sửa tiếng Anh đề xuất cho main.tex

Các đoạn dưới đây thay phần văn bản được chỉ định. Giữ nguyên môi trường bảng, hình, phương trình, nhãn và tài liệu tham khảo. Số dòng có thể thay đổi sau mỗi lần chỉnh.

### 3.1. Thay nội dung Abstract ở dòng 26, giữ keywords

```latex
Switching a laser terminal interrupts payload transmission while the new link is acquired. We study when a scheduler benefits from observing acquisition progress in low Earth orbit networks with two laser terminals per satellite. Our graph policy selects feasible terminal pairs sequentially. On ten synthetic mesh traces, adding link age and readiness increased mean delivery by 1,292.1~Gbit per episode when four supplementary inputs were withheld (prior selection, setup delay, a price observation flag, and lagged load). With these inputs available, the estimated gain fell to 236.0~Gbit and its 95\% confidence interval included zero. The policy delivered 84.4\% of the volume achieved by a four-slot mixed-integer planner, which took 53.2 times as long per decision on average. On orbital traces with synthetic demand, both mixed-integer planners delivered more traffic than the learned policies.
```

### 3.2. Thay ba đoạn Introduction ở dòng 31, 33 và 35

```latex
Consider a satellite whose two laser communication terminals (LCTs) already carry traffic. A new neighbor offers a higher link rate. Switching to that neighbor breaks a working link and occupies both terminals of the new link during acquisition, tracking, and pointing (ATP). Traffic may shift to congested routes before the new link can carry data. The scheduler must decide whether the future gain justifies the interruption.

Fixed topologies such as +Grid~\cite{grid} provide predictable connectivity. Prior work has quantified laser inter-satellite link (LISL) setup delays~\cite{setup} and incorporated them into routing~\cite{routing}. Wang et al.~\cite{wang2024} studied joint scheduling and routing with three fixed LISLs and one dynamic LISL per satellite. Snapshot methods such as MRate~\cite{matching}, DuJo~\cite{dujo}, and DeepLaDu~\cite{deep} optimize a single time slot. With only two LCTs per satellite, even a short interruption can affect several routes. We ask whether observing acquisition progress improves scheduling when the policy already receives information about recent link use.

We model multi-slot terminal scheduling and evaluate every policy under a common fixed-path rate allocation rule. We develop a graph actor with a feasibility-masked decoder that constructs a maximal matching. A $2\times2$ experiment measures how the benefit of acquisition state varies with the other inputs. We also examine when a receding-horizon planner can anticipate payload delivery on a newly started link.
```

### 3.3. Thay đoạn sau phương trình (4), dòng 80

```latex
At evaluation time, the decoder selects the highest-scoring feasible edge at each step. This greedy procedure does not guarantee a globally optimal matching. During training, the policy samples edges sequentially and optimizes a discounted surrogate with $r_t=Y_t^*/B_0$ and $\gamma=0.99$. The critic bootstraps at the end of the recorded episode.

Let $W_t=\min(W,T-t)$ denote the remaining planning window. A link started at $t$ can first carry payload at $t+d_e$ if it remains visible and selected. Thus, $d_e<W_t$ is necessary for payload delivery within the window. With four 10~s slots, a 30~s acquisition leaves one usable slot. A longer acquisition occupies all four slots after rounding up to complete slots. Previously acquired links can still carry traffic. Both MILP planners use multipath flows internally, and we evaluate their selected links using the common fixed-path rule in~(\ref{eq:lp}).
```

### 3.4. Sửa hai câu phương pháp tại dòng 115 và 136

**Dòng 115** — Thay riêng câu bắt đầu bằng “Because each LCT”, giữ công thức log-probability phía sau.

```latex
Decoding terminates when no visible candidate edge joins two idle terminals. The resulting matching is maximal, although some terminals may remain idle. The MILP planners may leave a feasible pair unused.
```

**Dòng 136** — Thay phần bắt đầu bằng “Myopic MILP” đến trước “Mesh trains”. Giữ nguyên mô tả các baseline ở đầu đoạn.

```latex
Myopic MILP optimizes one slot using instantaneous capacities and ignores acquisition during optimization. RH-MILP models acquisition over $W$ slots ($W=4$ by default). Both planners execute only the first decision and incur the same physical acquisition delay during evaluation. We use HiGHS with time limits of 150~ms for Myopic MILP and 250~ms for RH-MILP, with a 1\% relative gap target. A secondary reward of $10^{-6}C_{e,t}$ favors selected links, with a factor of 1.5 for retained links in the first slot. We compare $W=4$ and $W=6$ under the same 250~ms budget. The actor observes a visibility fraction over 12 slots by default, whereas RH-MILP receives per-slot visibility and rate forecasts.
```

### 3.5. Thay đoạn Statistical and runtime protocol, dòng 138

```latex
\noindent\textbf{Statistical and runtime protocol.}
We measure delivered volume per episode in Gbit. Following~\cite{agarwal2021}, we quantify uncertainty using bootstrap intervals. For learned policies, we resample test traces jointly across methods and training seeds independently across separately trained policies (50,000 replicates, seed 0). We pair BC-only and BC+PPO by their shared post-cloning checkpoint. We also repeat the factorial analysis with shared seed indices. For comparisons between the two MILP planners, we resample paired differences across the ten windows within each setting. We report individual 95\% intervals without adjustment for multiple comparisons.

We evaluate three gateway rules over 1--3 December 2026 using the same orbital windows within each day. The rules use cumulative visibility, initial-slot visibility, or fixed source satellites $\{0,12\}$. Table~\ref{tab:main} combines reference delivery measurements with a separate single-threaded timing benchmark on an Intel Core i7-13620H. After one warm-up episode, we timed 600 slots per baseline and 3,000 slots per learned policy across five seeds. Full-step timing includes ATP updates, routing, and observation construction.
```

### 3.6. Thay bốn đoạn Results tại dòng 206–212

```latex
\noindent\textbf{Acquisition state and switching behavior.}
Table~\ref{tab:2x2} compares policies with and without explicit acquisition age and readiness. The mean gain was 1,292.1~Gbit when the four supplementary inputs were withheld and 236.0~Gbit when they were available. Only the first interval excluded zero. Averaging these two contrasts gave a main effect of 764.0~Gbit (95\% CI $[264.8,1344.1]$). The interaction was $-1056.2$~Gbit ($[-2183.9,-25.3]$). Its interval included zero in two of five leave-one-seed-out analyses under independent seed resampling and three of five under shared resampling. The main-effect interval remained positive throughout.

Without the supplementary inputs, policies observing acquisition state initiated 48.9 links per episode on average, compared with 112.6 otherwise. The fraction of selected link-slots spent acquiring fell from 24.2\% to 11.5\%, and the mean number of ready links per slot rose from 10.34 to 12.21. With the supplementary inputs enabled, the intervals for all three behavioral changes included zero. The price observation flag already conveys prior readiness, which may partly explain the smaller incremental gain. The experiment does not identify the contribution of each supplementary input.

\noindent\textbf{Delivery and decision time.}
On the mesh, Graph PPO delivered 84.4\% of the volume achieved by four-slot RH-MILP (Table~\ref{tab:main}). RH-MILP took 207.05~ms per decision on average, compared with 3.89~ms for Graph PPO. At an illustrative 5~ms threshold, Graph PPO's observed 95th percentile was below the threshold for scheduling alone (4.63~ms) and above it for the full step (7.87~ms). These desktop measurements do not establish a worst-case latency bound.

\noindent\textbf{Orbital traces.}
On the nominal TLE benchmark, Myopic MILP delivered 0.21\% less traffic on average than RH-MILP and required 8.76 versus 20.03~ms per decision. Both MILP planners ranked ahead of the other four methods in mean delivery across all nine day--gateway settings. Graph PPO delivered 9.4\% to 26.4\% less traffic than RH-MILP. Its two-way intervals relative to Local MLP included zero in every setting. Paired intervals for RH-MILP minus Myopic MILP included zero in eight of the nine settings. The settings share orbital windows and derive from a single TLE catalog.

\noindent\textbf{Sensitivity checks.}
The 12-slot policy delivered 78.1~Gbit more on average than the 4-slot policy ($[-438.9,592.0]$~Gbit). This comparison varied the actor's preview length while RH-MILP retained per-slot capacity forecasts. Completing a fixed sequence of mesh RH-MILP decisions to maximal matchings increased mean delivery by 52.5~Gbit (0.44\%). Reachability or selected paths differed in 40 of 600 slots. This replay did not test a learned policy with an optional stopping action. Table~\ref{tab:paired} shows no established delivery gain from PPO fine-tuning after behavioral cloning or from length normalization.
```

Nếu thay cả đoạn, phần so với biến thể bỏ sáu đầu vào vẫn có ở Bảng 3. Muốn giữ 10,1% thì thêm một câu “The full policy delivered 10.1\% more traffic than the variant with all six inputs disabled.” Không dùng con số này để mô tả riêng hai biến ATP.

### 3.7. Thay hai đoạn mục 5.3, dòng 215–217

```latex
\noindent\textbf{Planning horizon.}
Under the same 250~ms solver budget, four-slot RH-MILP delivered more traffic on average at the tested delays from 0 to 30~s. Six-slot RH-MILP led at 40 and 50~s, when a fresh link could no longer transmit within four slots (Fig.~\ref{fig:delay}). At 30~s, the six-slot planner reached its time limit in 459 of 600 decisions. Varying the solver budget at a fixed horizon would help assess how solution quality affected delivery.

Starting from an empty topology at 40 and 50~s, HiGHS selected no links with $W=4$ when we removed the secondary capacity reward. Starting a link and remaining idle offered the same immediate in-window payload. With the reward enabled, some links were retained long enough to transmit after replanning. The learned policies also changed rank at long delays. Graph PPO trailed Local MLP at 40 and 50~s with both policies trained at 20~s. This comparison combines longer acquisition times with a shift in the delay input.

\noindent\textbf{Transfer to larger meshes.}
In the five-trace sweep (Fig.~\ref{fig:scale}), Graph PPO required 17.16~ms per decision at $S=128$, compared with 41.29~ms for MRate and 37.57~ms for Duration. With two gateways throughout, the fraction of demand served fell from 38.14\% at $S=16$ to 6.12\% at $S=128$. In the extended ten-trace sample, Graph PPO achieved higher mean delivery than Local MLP at all four sizes, but every two-way interval included zero. At $S=128$, the mean difference was 339.9~Gbit ($[-537.5,1256.2]$~Gbit), and decision-time P95 was 20.27~ms for Graph PPO and 16.93~ms for Local MLP.
```

### 3.8. Thay Conclusion ở dòng 234

```latex
Explicit acquisition state provided the largest observed delivery gain when four supplementary link inputs were withheld. In that setting, policies initiated fewer links and maintained more ready links. With those inputs available, the incremental gain remained uncertain. On the mesh, Graph PPO required less decision time than four-slot RH-MILP and delivered 84.4\% of its volume. Extending the planning horizon improved mean delivery at 40 and 50~s, when a fresh link could not transmit within four slots. On the simulated orbital traces, the two MILP planners led in mean delivery, and the two-way intervals did not establish an advantage for graph message passing. Future work should test heterogeneous acquisition delays and independent orbital epochs.
```

## 4. Dàn trang, kiểm tra cuối và nhu cầu chạy lại

**Bảng 2 (dòng 169).** Thay “Direct ATP switch” bằng “Effect of observing acquisition age and readiness”. Chữ “switch” dễ bị hiểu là thao tác đổi liên kết. Trong chú thích, ghi rõ trễ thiết lập vật lý được giữ ở 20 giây trong cả bốn ô.

**Bảng 3 (dòng 184).** Giải thích rằng một lượt thắng là một trace có chênh lệch trung bình qua seed dương. Nêu CI 95% hai chiều và quy ước Graph PPO trừ đối chứng. Có thể đổi “No congestion fdbk.” thành “No congestion feedback” nếu vừa cột.

**Hình 3–4 (trang 9).** Sau khi rút gọn mục 5.2, kiểm tra lại vị trí hai hình. Tránh để hình nằm giữa hai số cùng một câu so sánh. Nếu đủ diện tích, ưu tiên tăng cỡ chữ trục và chú giải Hình 3. Trong chú thích Hình 4, ghi rõ bộ năm trace là tập con của bộ mười trace mở rộng. Không cần lặp số ở S = 16 trong chú thích nếu đã giải thích khác biệt mẫu.

**Trước khi nộp.** Kiểm tra lại độ dài PDF và các tham chiếu sau khi áp dụng. Các đoạn trên được viết cho nguồn hiện tại nhưng chưa được chèn hoặc biên dịch, nên không thể khẳng định bố cục sau sửa vẫn đúng 10 trang.

**Có cần chạy lại?** Không cần huấn luyện thêm để bảo vệ kết luận trong các đoạn gợi ý. Nếu muốn khẳng định MILP phù hợp với một ngân sách cụ thể, phải đo cùng kịch bản, cùng phạm vi thời gian và chính sách xử lý khi quá hạn. Nếu muốn quy mức giảm ở 30 giây cho giới hạn giải, cần quét ngân sách khi cố định W. Nếu muốn khẳng định GNN vượt MLP ổn định, cần tăng bằng chứng độc lập giữa các lần huấn luyện. Ba hướng này đều tùy thuộc vào việc có giữ các tuyên bố mạnh tương ứng hay không.

**Phạm vi** — Chỉ đánh giá bài và kết quả thực nghiệm. Đối chiếu với [thí nghiệm 2 × 2](../../../results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json), [đánh giá TLE](../../../results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json), [thử nghiệm quy mô](../../../results/revision_20261216_icisn/scale_paired/scale_paired_summary.json) và [quét ATP](../../../results/revision_20261215_091643/E06/e06_atp_sweep.json). Đây là hướng dẫn biên tập độc lập. Không thay đổi bản thảo hay chạy lại thí nghiệm.
