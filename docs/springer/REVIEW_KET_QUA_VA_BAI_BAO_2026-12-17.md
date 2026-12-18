# Phản biện kết quả thực nghiệm và bản thảo ICISN

**Bản đọc** — [main.pdf](main.pdf) và [main.tex](main.tex), 10 trang, ngày 17/12/2026 lúc 00 giờ 39. Các số liệu dưới đây tính theo Gbit mỗi episode 60 khe, trừ khi có ghi đơn vị khác.

## 1. Đánh giá chung

**Khuyến nghị cá nhân là Weak Accept sau khi chỉnh sửa.** Bài có đủ dữ liệu cho một nghiên cứu thực nghiệm về lập lịch liên kết laser trong mạng LEO. Điểm có giá trị nhất là kết quả về điều kiện để thông tin thu nhận liên kết giúp ích cho bộ lập lịch. Bài còn thiếu một đoạn giải thích kết nối giữa thông tin đầu vào, hành vi chuyển liên kết và lượng dữ liệu thực sự truyền được.

Tôi sẽ tổ chức bài quanh câu hỏi **khi nào bộ lập lịch cần biết trực tiếp một liên kết đã được giữ bao lâu và khi nào nó có thể truyền?** Câu hỏi này liên kết mô hình ATP ở phương trình (2), thiết kế trạng thái ở mục 4.1, Bảng 3 và thí nghiệm về độ dài cửa sổ ở Hình 3.

Ba đóng góp có thể bảo vệ được là mô hình lập lịch nhiều khe với hai đầu cuối mỗi vệ tinh, chính sách tuần tự chọn cặp đầu cuối khả thi và bằng chứng thực nghiệm về vai trò của thông tin ATP cùng giới hạn của cửa sổ lập kế hoạch. Kiến trúc GNN là một cách triển khai có kết quả khả quan trên mesh. Chưa có bằng chứng ổn định về ưu thế riêng của GNN so với MLP.

## 2. Đọc kết quả theo cơ chế truyền thông

### 2.1. Bảng 3 là kết quả quan trọng nhất

Hai biến trực tiếp là tuổi giữ liên kết và trạng thái sẵn sàng nếu tiếp tục giữ. Bốn tín hiệu bổ sung gồm lựa chọn trước đó, độ trễ thiết lập đã chuẩn hóa, cờ quan sát giá và tải liên kết trễ. Trong cả bốn cấu hình, mô phỏng vẫn áp dụng cùng độ trễ vật lý 20 giây. Tắt đầu vào ATP chỉ thay đổi thông tin chính sách được cung cấp.

| ATP trực tiếp | Bốn tín hiệu phụ | Lượng truyền | Lượt khởi tạo | Tỷ lệ chờ ATP | Liên kết sẵn sàng mỗi khe |
|---|---|---:|---:|---:|---:|
| Tắt | Tắt | 9.052,1 | 112,56 | 24,19% | 10,34 |
| Bật | Tắt | 10.344,2 | 48,94 | 11,49% | 12,21 |
| Tắt | Bật | 9.729,4 | 55,94 | 13,25% | 11,81 |
| Bật | Bật | 9.965,4 | 59,26 | 13,96% | 11,79 |

**Khi thiếu bốn tín hiệu phụ**, thêm thông tin ATP trực tiếp đi kèm với lượng truyền tăng 1.292,1 Gbit, tương đương khoảng 14,3% so với 9.052,1 Gbit. CI 95% hai chiều của chênh lệch là [497,7 đến 2.278,2] Gbit. Số lượt khởi tạo giảm 63,62 mỗi episode. Tỷ lệ chờ giảm 12,70 điểm phần trăm. Trung bình có thêm 1,87 liên kết sẵn sàng trong mỗi khe. Số cặp nguồn–đích có đường đi tăng từ 7,74 lên 9,73. Đây là bằng chứng phù hợp với giả thuyết chính sách tránh được một phần chuyển đổi tốn kém.

**Khi đã có bốn tín hiệu phụ**, thêm hai biến ATP chỉ làm trung bình tăng 236,0 Gbit, khoảng 2,4%, với CI [−331,5 đến 882,0]. Số lần khởi tạo lại tăng nhẹ từ 55,94 lên 59,26. Các CI của chênh lệch hành vi đều chứa 0. Do đó không thể viết rằng quan sát trực tiếp ATP luôn giúp giảm chuyển mạch.

**Cách đọc ba con số dễ nhầm**

- 10,1% là mức tăng của mô hình đầy đủ so với mô hình tắt cả sáu đầu vào.
- 764,0 Gbit là hiệu ứng chính của hai biến ATP, bằng trung bình của mức tăng 1.292,1 và 236,0 Gbit tính từ số chưa làm tròn.
- −1.056,2 Gbit là tương tác, đo mức thay đổi của lợi ích ATP khi bật thêm bốn tín hiệu phụ.

Cấu hình bỏ bốn tín hiệu phụ có trung bình cao nhất, 10.344,2 Gbit. Chênh lệch đầy đủ trừ cấu hình này là −378,9 Gbit với CI [−919,9 đến 116,7]. Nên nêu kết quả này thẳng thắn. Cấu hình đầy đủ là chính sách tham chiếu được xác định từ đầu. Dùng kết quả test để chọn lại cấu hình tốt nhất sẽ làm suy yếu giá trị kiểm chứng.

### 2.2. Độ ổn định của kết luận về ATP

Với đủ năm seed, hiệu ứng chính có CI độc lập [264,8 đến 1.344,1] Gbit. Tương tác có CI [−2.183,9 đến −25,3] Gbit. Cận trên của tương tác gần 0 nên cần trình bày độ nhạy.

Khi bỏ lần lượt cùng nhãn seed khỏi bốn ô, CI của hiệu ứng chính vẫn dương trong cả năm lần với cả hai quy ước. CI của tương tác chứa 0 trong **2/5 lần với seed lấy mẫu độc lập** và **3/5 lần với seed lấy mẫu chung**. Dòng 208 chỉ ghi 3/5 trong khi dòng 137 chọn phương pháp độc lập làm chính. Cần gắn đúng tên cho từng kết quả. Năm mẫu con chồng lấn nên không thể coi đây là năm xác nhận độc lập.

**Diễn giải nên giữ** — ATP trực tiếp có hiệu ứng trung bình dương trong thiết kế mesh này. Độ lớn tác động phụ thuộc vào nhóm đặc trưng đi kèm và ước lượng mức phụ thuộc còn nhạy với seed. Cờ quan sát giá cho biết readiness trước đó, nhưng chưa thể xác định riêng cờ này giải thích bao nhiêu. Độ trễ thiết lập là hằng số trong phép thử nên bằng chứng về khả năng thích ứng với nhiều độ trễ còn hạn chế.

### 2.3. Graph PPO và MLP — Đừng dùng số trace thắng thay cho độ bất định giữa seed

| Số vệ tinh trên mesh | Graph trừ MLP, Gbit | Số trace thắng | CI 95% hai chiều |
|---:|---:|---:|---:|
| 16 | +331,9 | 8/10 | [−370,7 đến 1.125,1] |
| 32 | +520,9 | 10/10 | [−127,9 đến 1.184,1] |
| 64 | +455,8 | 9/10 | [−368,0 đến 1.439,8] |
| 128 | +339,9 | 7/10 | [−537,5 đến 1.256,2] |

Ở 32 vệ tinh, Graph thắng trên cả 10 trace sau khi lấy trung bình seed. Khoảng hai chiều vẫn chứa 0 vì nó còn xét biến động giữa các lần huấn luyện. Hai kết quả tương thích. Chênh lệch trung bình cũng không tăng đơn điệu theo quy mô. Không nên kết luận mạng càng lớn thì GNN càng hữu ích.

Ở 128 vệ tinh, P95 thời gian quyết định của Graph là 20,27 ms và MLP là 16,93 ms trong thí nghiệm mở rộng. Nếu muốn biện minh cho độ phức tạp GNN, đây là đối chứng cần đặt cạnh chênh lệch lưu lượng. So với MRate và Duration vẫn hữu ích nhưng trả lời một câu hỏi khác.

Hình 4 dùng năm trace. Tập mười trace mở rộng chứa năm trace đầu. Không so 9.028,2 Gbit của Graph trên năm trace với 8.939,8 Gbit của MLP trên mười trace. Chỉ so từng cặp trong cùng bộ. Tỷ lệ đáp ứng nhu cầu giảm từ 38,14% xuống 6,12% khi giữ hai gateway cũng giới hạn kết luận về khả năng phục vụ của mạng lớn.

### 2.4. TLE — Kết quả bất lợi cho phương pháp học cần được thảo luận rõ hơn

Trong chín tổ hợp ngày và gateway, hai MILP đứng đầu về trung bình trong sáu phương pháp được thử. CI riêng lẻ của từng MILP trừ Graph PPO đều nằm trên 0, còn CI Graph trừ MLP đều chứa 0. Mức hụt lượng truyền của Graph so với RH-MILP dao động khoảng 9,4–26,4% theo tổ hợp, lấy RH-MILP làm mẫu số. Khoảng dao động này giúp độc giả hiểu kết quả thực tế hơn việc chỉ nêu một cửa sổ thuận lợi.

**Phân tích bổ sung giữa hai MILP.** Tôi tính RH-MILP trừ Myopic trên từng cửa sổ giống nhau rồi bootstrap 10 cửa sổ có hoàn lại, 50.000 lần, seed 0. Đây là CI theo cửa sổ, có điều kiện trên từng ngày và cách chọn gateway. Trong bảng, số ngoài ngoặc là chênh lệch Gbit và ngoặc vuông là CI 95%.

| Ngày mô phỏng | Theo cả cửa sổ | Theo khe đầu | Nguồn cố định |
|---|---:|---:|---:|
| 01/12 | +6,2 [−8,7 đến 21,2] | +4,1 [−9,4 đến 17,5] | +39,1 [6,1 đến 74,8] |
| 02/12 | +22,8 [−0,9 đến 52,1] | +22,8 [−0,9 đến 52,1] | +16,8 [−93,2 đến 101,6] |
| 03/12 | +5,6 [−17,2 đến 28,9] | −7,9 [−28,3 đến 10,0] | −54,5 [−185,4 đến 53,7] |

Tám trong chín khoảng chứa 0. Kết quả chưa chứng minh hai MILP tương đương. Một khoảng riêng lẻ dương trong chín so sánh thăm dò cũng chưa đủ để khẳng định ưu thế ổn định. Trên bộ chính, Myopic cho trung bình thấp hơn khoảng 0,21% và quyết định nhanh hơn. Đó là một đánh đổi thực dụng đáng nêu.

**Giới hạn.** Hai bộ giải khác nhau về thời gian nhìn trước, mô hình ATP nội bộ và giới hạn thời gian giải. Không quy toàn bộ chênh lệch cho W. Các ngày là ba ngày liên tiếp từ cùng bộ TLE. Ba chế độ dùng chung cửa sổ. Thay gateway còn làm thay đổi tập đích có nhu cầu. Kiểm tra giữ chung tập đích ngày 01/12 là bằng chứng bổ sung, chưa xác nhận kết quả này cho hai ngày còn lại.

### 2.5. Hình 3 — Cửa sổ nào đủ dài để nhìn thấy lợi ích của một lần đổi liên kết?

Với khe 10 giây, W = 4 và ATP bằng 30 giây, liên kết mới vẫn có thể truyền ở khe thứ tư nếu được giữ, khả kiến và có lưu lượng. Tại 40 giây, cả bốn khe dành cho thu nhận. Tại cuối episode phải dùng số khe còn lại Wₜ = min(W,T−t). Một liên kết đã sẵn sàng từ trước vẫn có thể truyền.

| ATP | W = 4 | W = 6 | Chênh lệch W = 6 trừ W = 4 |
|---:|---:|---:|---:|
| 30 giây | 10.262,2 | 9.342,6 | −919,6 |
| 40 giây | 6.080,9 | 8.397,8 | +2.316,9 |
| 50 giây | 4.775,7 | 7.766,3 | +2.990,6 |

Trong cả bốn mức 0, 10, 20 và 30 giây, trung bình W = 4 cao hơn W = 6. Thứ hạng đảo ở đúng hai mức dài hơn mà W = 4 không còn khe truyền cho liên kết mới. Đây là kết quả đáng đưa vào Discussion. Chưa có CI ghép cặp của hiệu W = 6 trừ W = 4 theo từng mức trong bảng này, nên chỉ gọi đây là thứ hạng trung bình.

Thí nghiệm tắt phần thưởng phụ ở 40 và 50 giây cho thấy HiGHS giữ mạng rỗng trong cấu hình đã thử. Lựa chọn khởi tạo và để trống có thể cùng cho 0 Gbit trong cửa sổ. Khi bật thưởng, một số liên kết được khởi tạo và đạt readiness sau những lần lập kế hoạch tiếp theo. Đây là cách giải thích thuyết phục cho kết quả dương của W = 4 ở hai mức này.

Ở 30 giây, W = 6 chạm giới hạn 459/600 lần. Câu “time limits hurt 30 s” ở dòng 232 quy nguyên nhân khi chưa thay ngân sách độc lập. Chỉ cần nói hai hiện tượng xảy ra đồng thời. Với Graph PPO và MLP, thứ hạng đổi ở 40–50 giây còn chịu ảnh hưởng của việc dùng lại trọng số học tại 20 giây. Không suy ra ngưỡng vật lý phổ quát cho GNN từ Hình 3.

### 2.6. Độ trễ quyết định, preview và replay

- **Độ trễ.** Trên mesh, Graph giữ 84,4% lượng truyền của RH-MILP. RH-MILP mất trung bình 207,05 ms so với 3,89 ms, tỷ số khoảng 53,2. Trên TLE, tỷ số chỉ khoảng 5,5. Cả hai đều thấp so với khe 10 giây. Lợi ích là chi phí tính toán trung bình thấp hơn trên CPU đã đo. Chưa có phép đo điện năng hoặc bảo đảm thời gian thực.
- **P95.** Graph đạt 4,63 ms khi chỉ xét quyết định và 7,87 ms khi tính cả bước môi trường trên mesh. Do đó ngưỡng 5 ms cho hai kết quả khác nhau. Nên giữ ví dụ này thay cho một danh sách dài tất cả các mốc ngân sách.
- **Preview.** Graph-12 hơn Graph-4 trung bình 78,1 Gbit, CI [−438,9 đến 592,0]. Chưa xác lập được lợi ích của tăng cửa sổ từ 4 lên 12 với loại đặc trưng đang dùng. MILP có chuỗi tốc độ chi tiết nên phép so sánh chưa tách hoàn toàn tác động của thông tin.
- **Replay.** Hoàn tất matching trên chuỗi quyết định nền của RH-MILP thêm 52,5 Gbit trung bình mỗi episode trên mesh. Có 40 khe khác về khả năng kết nối hoặc đường đi. Kết quả này chưa định lượng giá trị của hành động STOP sớm trong một chính sách RL được huấn luyện riêng.
- **BC và chuẩn hóa.** Các CI chứa 0. Giữ số chính trong Bảng 2 và một câu trong phần văn bản. Chỉ giữ kiểm tra checkpoint hậu nghiệm nếu cần giải thích kết quả TLE đổi dấu.

## 3. Nhận xét cách viết theo từng phần

| Vị trí trong main.tex | Vấn đề chính | Đề nghị cụ thể |
|---|---|---|
| Abstract, dòng 26 | Có quá nhiều độ lớn hiệu ứng, khoảng và tỷ lệ trong cùng một câu. “than removing” so chính sách với thao tác. | Giữ hai hiệu ứng có điều kiện, một đánh đổi với MILP và giới hạn TLE. Chuyển 10,1% về Results. |
| Introduction, dòng 33–35 | Khoảng trống nghiên cứu bị lẫn trong danh sách phương pháp. | Sau phần liên quan, nêu câu hỏi liệu tiến độ thu nhận còn có ích khi đã có tín hiệu sử dụng ở khe trước. |
| System Model, mục 2.1–2.2 | Từ “active” có thể chỉ cạnh được chọn hoặc cạnh truyền được. | Dùng nhất quán “selected”, “acquiring”, “ready”. Nói rõ LP chỉ tạo dung lượng trên cạnh ready. |
| Problem Formulation, mục 3 | Dễ nhầm chính sách quan sát với mục tiêu huấn luyện. | Giữ phân biệt đánh giá tham lam và học có lấy mẫu. Ghi Wₜ cạnh điều kiện xuất hiện đầu tiên. |
| Method, mục 4 | Nhiều chi tiết PPO trước khi người đọc hiểu động cơ các đặc trưng. | Thêm một câu cho biết tuổi liên kết phản ánh chi phí chờ còn lại, còn tải trễ gợi ý giá trị của việc giữ đường hiện có. |
| Mục 5.1, dòng 137 | CI đang được gọi là đại lượng đích. | Gọi Gbit mỗi episode là chỉ số hiệu năng chính, CI là thước đo bất định. |
| Mục 5.2, dòng 165–210 | Số liệu lấn át câu hỏi nghiên cứu. | Đưa Bảng 3 và giải thích hành vi lên trước phần ngân sách P95. Tách một đoạn riêng cho TLE. |
| Mục 5.3, dòng 213–215 | Chú giải Hình 3 nhỏ. Câu về 40 giây bị chẻ qua hai hình giữa trang 8 và 9. | Giảm số liệt kê trong đoạn, viết trọn câu trước cụm hình và tăng kích thước chú giải. |
| Conclusion, dòng 232 | “time limits hurt 30 s” còn khẳng định nguyên nhân. | Dùng câu mô tả kết quả và số lần chạm giới hạn. Kết thúc bằng điều kiện lựa chọn phương pháp. |

## 4. Các đoạn tiếng Anh có thể dùng trực tiếp

### Abstract

> Switching a laser terminal interrupts payload transmission while the new link is acquired. We investigate when a scheduler benefits from observing acquisition progress in low Earth orbit networks with two laser terminals per satellite. Our graph policy selects feasible terminal pairs sequentially. Across ten synthetic mesh traces, explicit acquisition age and readiness increased mean delivery by 1,292.1 Gbit when four supplementary inputs were withheld. With those inputs available, the estimated gain was 236.0 Gbit and its confidence interval included zero. The policy delivered 84.4% of the volume achieved by a four-slot mixed-integer planner, which took 53.2 times as long per decision on average. On orbital traces with synthetic demand, both mixed-integer planners delivered more traffic than the learned policies.

### Discussion ngay sau Bảng 3

> In an exploratory analysis without the four supplementary inputs, policies with explicit acquisition state initiated 48.9 links per episode on average, compared with 112.6 without it. The share of selected link-slots spent acquiring fell from 24.2% to 11.5%, and the mean number of ready links per slot rose from 10.34 to 12.21. These changes are consistent with avoiding costly reconfigurations. With the supplementary inputs enabled, the intervals for all three changes included zero.

### Discussion cho Hình 3

> Under the same 250 ms solver budget, the four-slot planner achieved higher mean delivery at delays of 0–30 s. The six-slot planner led at 40 and 50 s, when a new link could no longer carry payload within four slots. At 30 s, the six-slot planner reached its time limit in 459 of 600 decisions. Varying the solver budget at a fixed horizon would help distinguish the effect of solution quality from that of lookahead.

### Conclusion

> Explicit acquisition state provided the largest observed benefit when the scheduler lacked supplementary link-use information. The main effect remained positive in leave-one-seed-out analyses, while the interaction was sensitive to seed selection. With an initially empty topology, a secondary capacity reward allowed the four-slot planner to initiate links that became useful after replanning. On orbital traces, the two mixed-integer planners achieved the highest mean delivery among the six methods tested. The two-way intervals did not establish a delivery advantage for graph message passing over a local neural policy.

## 5. Có cần chạy thêm trước khi nộp?

**Không cần huấn luyện lại để bảo vệ các kết luận đã giới hạn ở trên.** Việc đáng làm nhất là viết lại phần kết quả theo trình tự “đầu vào → hành vi chuyển liên kết → thời gian truyền khả dụng → lượng dữ liệu”. Các dấu mũi tên mô tả trình tự giải thích cần kiểm chứng, chưa phải phân tích trung gian nhân quả.

Nếu chỉ chọn một thí nghiệm mới, tôi ưu tiên thay ngân sách giải tại 30 giây cho cả W = 4 và W = 6, giữ cùng trace, cùng quy tắc phụ và cùng trạng thái ban đầu. Báo chênh lệch ghép cặp về Gbit, tỷ lệ chạm giới hạn và gap. Việc này trực tiếp kiểm tra câu đang gây tranh cãi ở Conclusion. Nếu bỏ khẳng định nguyên nhân, có thể để thí nghiệm đó cho nghiên cứu tiếp theo.

**Phạm vi kiểm tra** — Nhận xét dựa trên bản thảo hiện có, kết quả [2 × 2](../../results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json), [scaling](../../results/revision_20261216_icisn/scale_paired/scale_paired_summary.json), [TLE](../../results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json) và [quét độ trễ](../../results/revision_20261215_091643/E06/e06_atp_sweep.json). Các chỉ số hành vi được tổng hợp từ CSV từng episode của bốn cấu hình. Phân tích phụ RH-MILP trừ Myopic dùng mảng per_trace_gbit của từng cấu hình trong JSON TLE. Những CI thăm dò chưa hiệu chỉnh cho nhiều so sánh. Không chạy lại huấn luyện hay mô phỏng.
