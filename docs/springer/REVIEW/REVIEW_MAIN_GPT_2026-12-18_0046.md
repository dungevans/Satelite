# Phản biện bản thảo lúc 00:46 ngày 18/12/2026

**When Does Acquisition State Help Schedule Laser Inter-Satellite Links in LEO Networks?**

Bản đọc gồm [nguồn LaTeX](../main_gpt.tex) và [PDF 10 trang](../main_gpt.pdf). Các số dòng dưới đây áp dụng cho phiên bản này. Phạm vi là bài báo và bằng chứng thực nghiệm. Bản thảo được giữ nguyên.

## 1. Khuyến nghị của phản biện

**Sát ngưỡng chấp nhận, cần sửa phần diễn giải trước khi nộp.** Nếu phải bỏ phiếu cho bản hiện tại, tôi nghiêng về *Weak Reject*. Lý do chính là cả Abstract, `5.3 và Conclusion đều quy nguyên nhân tỷ lệ phục vụ thấp cho giới hạn kết nối với hai terminal, trong khi thí nghiệm chỉ thay đổi trễ. Nếu thu hẹp kết luận đó, đưa kết quả hai môi trường lên cùng một bảng và sửa sai lệch về dữ liệu huấn luyện, tôi nghiêng về *Weak Accept*. Đây là đánh giá cá nhân theo tiêu chí hội nghị.

**Đóng góp mạnh nhất** là phát hiện lợi ích của thông tin thu nhận liên kết thay đổi theo bối cảnh. Khi thiếu bốn đầu vào phụ, thêm tuổi và trạng thái sẵn sàng đi kèm mức tăng **14,3% trên mesh** và mức giảm **13,4% trên TLE danh định**. Khi có bốn đầu vào phụ, khoảng tin cậy ở cả hai môi trường đều chứa 0. Kết quả âm đáng giữ vì nó trả lời trực tiếp câu hỏi trong tiêu đề. Việc giới hạn kết luận về GNN, phân biệt thời gian ra quyết định và toàn bước, cũng như điều kiện lượng tử hóa ở `3 đều hợp lý.

Bài sẽ rõ hơn khi tách ba câu hỏi sau.

1. **Quan sát tiến độ ATP có giúp chính sách học được tốt hơn không?** Thí nghiệm 2×2 giữ trễ vật lý 20 s, thay đặc trưng và huấn luyện lại.
2. **Nếu loại bỏ thời gian thiết lập vật lý, lượng dữ liệu thay đổi bao nhiêu?** Thí nghiệm A/B/C dùng chính sách đầy đủ và hai MILP, xét cả lập lịch lại lẫn giữ lịch.
3. **Vì sao hai biến thể khác nhau về lượng dữ liệu trên TLE?** Cần so sánh trực tiếp hai biến thể liên quan. A/B/C không tự trả lời câu này.

## 2. Số liệu đã đối chiếu

Tôi kiểm tra 32 tệp NPZ theo manifest, bốn ma trận TLE (20 checkpoint, 200 giá trị theo seed và cửa sổ), hash của năm checkpoint Y10 với tệp đánh giá, và 70 hàng của phép thử A/B/C. Tôi tính lại các khoảng bootstrap cho thay đổi trễ, các mức tăng tương đối và các đối chiếu chính. Ngoài ra, tôi chạy lại suy luận Y10 và Y00 trên **100 episode**. Lượng dữ liệu của từng episode khớp CSV trong sai số tuyệt đối 0,00001 Gbit. Không huấn luyện lại.

Quy ước `Yab` với `a` bật hoặc tắt tuổi và cờ sẵn sàng, `b` bật hoặc tắt bốn đầu vào phụ. Bảng dưới dùng cùng một bộ chỉ số bootstrap cho bốn ô trong mỗi môi trường, ghép trace và lấy mẫu seed độc lập giữa các chính sách. Đơn vị là Gbit/episode, trừ cột cuối.

| Môi trường | Bốn đầu vào phụ | ATP trực tiếp tắt | ATP trực tiếp bật | Bật trừ tắt, KTC 95% | Tỷ lệ thay đổi, KTC 95% |
|---|---|---:|---:|---:|---:|
| Mesh | Tắt | 9.052,1 | 10.344,2 | +1.292,1 [497,7, 2.278,2] | +14,3% [5,2%, 27,9%] |
| Mesh | Bật | 9.729,4 | 9.965,4 | +236,0 [−331,5, 882,0] | +2,4% [−3,3%, 9,4%] |
| TLE | Tắt | 2.804,4 | 2.428,2 | −376,2 [−811,9, −60,3] | −13,4% [−27,9%, −2,2%] |
| TLE | Bật | 2.689,1 | 2.668,1 | −21,0 [−231,9, 171,1] | −0,8% [−8,8%, 6,7%] |

**Đề xuất thay Bảng 1** bằng bốn hàng trên, chỉ giữ một cột KTC cho chênh lệch tuyệt đối nếu thiếu chỗ. Tỷ lệ phần trăm đã có ở Abstract. Bảng 3 hiện trình bày các hiệu Y11 trừ từng đối chứng. Không đọc hàng “No supplementary inputs” (+239,9 Gbit) thành hiệu ứng quan sát ATP khi thiếu đầu vào phụ. Hàng ấy là Y11 − Y10, còn câu hỏi chính cần Y10 − Y00.

## 3. Những vấn đề có thể thay đổi quyết định phản biện

### 3.1. Kết luận về giới hạn hai terminal vượt quá thiết kế thí nghiệm

**Ưu tiên cao nhất · Trang 1, 8, 10 · Dòng 25, 254, 284.**

Trong cả ba nhánh A/B/C, mỗi vệ tinh đều có hai terminal. Khi loại bỏ trễ, tỷ lệ cầu được phục vụ tăng từ 4,04% lên 4,18% hoặc 4,21% với Graph PPO. Với hai MILP, mức cao nhất khoảng 4,74%. Thay đổi trung bình nằm trong khoảng **+0,14 đến +0,22 điểm phần trăm**. Đây là bằng chứng tốt rằng riêng việc bỏ trễ chưa khắc phục mức phục vụ thấp trong các cấu hình đã thử.

Các KTC của chênh lệch Gbit khi bỏ trễ đều nằm trên 0. Nên nói trễ vẫn gây tổn thất đo được, với tác động nhỏ trên thang tỷ lệ phục vụ tuyệt đối. Không có nhánh nào thay số terminal, cách phân cổng, tốc độ quang, vị trí gateway hoặc quy tắc định tuyến trong khi giữ các yếu tố khác cố định. Do đó, dữ liệu chưa cho phép kết luận giới hạn hai terminal là nguyên nhân chính.

**Câu thay cho kết luận ở `5.3**

> Across the three schedulers, eliminating acquisition delay increased the mean share of demand served by 0.14–0.22 percentage points. Service remained below 5% in all cases. These experiments leave the individual contributions of terminal constraints, link capacities and routing unresolved.

Nếu muốn định lượng riêng ảnh hưởng của số terminal, cần một đối chứng thay tài nguyên terminal có mô tả vật lý rõ ràng, cùng vị trí vệ tinh, điều kiện nhìn thấy, lưu lượng, gateway và mô hình tốc độ. Nên ưu tiên phương án sửa câu ngay. Chưa cần mở rộng thí nghiệm để bảo vệ kết luận hẹp này.

### 3.2. Phân tích mới cho thấy cần xem dung lượng ra khỏi gateway

**Trang 8 · Dòng 252–254 · Phân tích hậu kiểm của phản biện, chưa có trong bản thảo.**

Tôi dựng hai phép kiểm tra trên đúng 10 cửa sổ TLE ngày 01/12. Mỗi cửa sổ có 60 khe, hai gateway và 22 đích có cầu dương.

- Khi cho phép dùng đồng thời mọi cạnh nhìn thấy có tốc độ dương, bỏ xung đột terminal và thời gian ATP, cả **22/22 đích đều có đường từ ít nhất một gateway trong 600/600 khe**. Đây là đồ thị ứng viên đã qua lọc hình học. Không thể coi nó là một lịch khả thi.
- Nếu mỗi terminal tại gateway chỉ chọn được một cạnh, ngay cả khi bỏ trễ và bỏ mọi xung đột phía nhận, dung lượng ra khỏi gateway đã đặt một trần thấp. Lấy cạnh nhanh nhất từ từng cổng ra ngoài tập gateway, cộng theo gateway, chặn bởi nguồn cung và cộng theo thời gian. Trung bình cận trên là **3.856,4 Gbit/episode**, tương ứng **6,00%** khi lấy trung bình tỷ lệ trên từng cửa sổ. Tỷ số tổng gộp là 5,89%. Cùng cách tính trung bình với bài thì dùng 6,00%.

Cụ thể, với tập nguồn $\mathcal G_t$, các terminal $P_g$ trên gateway $g$ và tập cạnh khả dụng từ cổng $p$ tới vệ tinh ngoài tập nguồn $E^{\rm out}_{p,t}$, cận trên là

$$
U=\Delta t\sum_t\sum_{g\in\mathcal G_t}
\min\left(G_{g,t},\sum_{p\in P_g}\max_{e\in E^{\rm out}_{p,t}} C_{e,t}\right).
$$

Quy ước cực đại tập rỗng bằng 0. Trong 600 khe này không có cạnh nhìn thấy giữa hai gateway. Mỗi đơn vị lưu lượng tới đích phải rời tập nguồn ít nhất một lần. Nới lỏng xung đột tại đầu nhận và mọi ràng buộc phía sau chỉ làm cận lỏng hơn. Đây là cận trên cho mô hình đã xét, không phải hiệu năng đạt được. Tổng cung tại hai nguồn là 24.000 Gbit. Các liên kết laser có thể đưa ra khỏi hai nguồn tối đa 3.856,4 Gbit trung bình mỗi episode theo cận này.

**Phép kiểm tra trực tiếp cho mức giảm 13,4%.** Thay tập cạnh khả dụng trong công thức bằng các cạnh đã chọn và sẵn sàng của từng lịch thực tế. So sánh Y10 với Y00 ở cùng trễ 20 s.

| Chỉ số | Y10 | Y00 | Y10 − Y00, KTC 95% |
|---|---:|---:|---:|
| Gbit được chuyển | 2.428,2 | 2.804,4 | −376,2 [−811,9, −60,3] |
| Dung lượng ra qua các liên kết sẵn sàng, Gbit | 3.053,2 | 3.559,3 | −506,1 [−1.218,7, −55,5] |
| Liên kết sẵn sàng ra khỏi gateway mỗi khe | 1,93 | 2,05 | −0,12 [−0,32, 0,02] |
| Tỷ lệ đích có đường đi | 13,25% | 13,09% | +0,16 điểm % [−1,99, 2,31] |
| Tỷ lệ cầu có đường đi | 13,69% | 13,99% | −0,30 điểm % [−3,27, 1,60] |

Ví dụ rõ nhất là cửa sổ **08:15 UTC**. Trung bình năm seed, Y10 tiếp cận thêm 2,16 điểm phần trăm nhu cầu nhưng chuyển ít hơn 842,1 Gbit. Dung lượng ra sẵn sàng ở gateway cũng giảm 842,1 Gbit. Đây là ví dụ minh họa cho sự khác biệt giữa tồn tại đường đi và tốc độ khả dụng.

**Cách diễn giải an toàn.** Chênh lệch về lượng dữ liệu đi cùng chênh lệch về dung lượng các cạnh ra khỏi gateway. Chỉ số này được chọn sau khi xem kết quả và phụ thuộc vào lịch. Khi bỏ seed 2028, KTC chênh lệch dung lượng gateway là [−1.354,5, 39,2] Gbit. Không diễn giải nó thành bằng chứng nhân quả hoặc quy toàn bộ mức giảm cho một yếu tố. Không được nói việc có thêm thông tin làm giảm nghiệm tối ưu. Chính sách có thể bỏ qua đầu vào dư thừa, còn quá trình học và lựa chọn checkpoint có thể cho nghiệm khác nhau.

Nếu đưa vào bài, chỉ cần một câu định nghĩa và một câu kết quả. Có thể dùng

> In an exploratory analysis, mean capacity on ready links leaving the gateways fell from 3,559 to 3,053 Gbit per episode when we added acquisition state without supplementary inputs. The fraction of reachable destinations changed by only 0.16 percentage points.

### 3.3. Mức giảm ở TLE có bằng chứng nhưng cơ chế đảo chiều còn mở

**Trang 1, 7–8, 10 · Dòng 25, 34, 194, 252, 284.**

Chênh lệch Y10 − Y00 âm ở 9/10 cửa sổ sau khi lấy trung bình seed. Với cùng nhãn seed, cả năm chênh lệch trung bình theo cửa sổ đều âm. Đó là điểm mạnh. Tuy nhiên, độ lệch chuẩn giữa seed của Y10 là 382,4 Gbit, xấp xỉ ba lần Y00. Vì vậy cần phân biệt ước lượng điểm và KTC.

- Bỏ lần lượt một seed, cả **5/5 ước lượng điểm** vẫn âm. Chỉ **4/5 KTC** với seed độc lập nằm trọn dưới 0. Bỏ seed 2028 cho −321,9 Gbit và KTC [−837,6, 22,0]. Cụm “staying negative in 4/5” hiện có thể khiến người đọc hiểu sai.
- Tương tác TLE là +355,2 Gbit với KTC chính [−15,8, 824,7]. Nếu dùng seed chung, khoảng là [75,4, 725,3]. Hiệu ứng chính trung bình hai điều kiện cũng nhạy với cách lấy mẫu, lần lượt −198,6 [−439,4, −13,0] và [−429,9, 8,8] Gbit. Giữ phương pháp chính đã định, tránh chọn KTC thuận lợi hơn.
- Hai môi trường đồng thời khác kích thước mạng, topology, lưu lượng, quy tắc gateway, kênh quang, ngân sách huấn luyện và việc dùng BC. “Dấu của ước lượng khác nhau giữa hai bộ thí nghiệm” là phát biểu được hỗ trợ. Chưa thể gán khác biệt cho riêng quỹ đạo TLE hay việc chuyển sang mạng thực.
- Tới nay, kiểm tra đa ngày và ba quy tắc gateway chỉ bao gồm sáu phương pháp ở dòng 256. Các ô Y10 và Y00 dùng trong kết quả −13,4% chỉ được so sánh trên mười cửa sổ danh định. Ghi “nominal orbital test windows” trong Abstract và Conclusion.

**Cách sửa câu ở trang 8**

> The estimated difference remained negative in all five leave-one-seed-out analyses. With independent seed resampling, four of the five 95% intervals excluded zero.

### 3.4. Mô tả số mẫu BC sai ở ít nhất một lần chạy

**Trang 5 · Dòng 148.** Câu “the five nonmaximal matchings out of 960” chỉ phù hợp với một số lần chạy. Trong [log Y10 seed 2029](../../../results/tle_extension_3Oe2fIQb/Y10/seed_2029/train.log), có 960 mẫu, 0 rỗng và **6** matching chưa cực đại. Bốn seed Y10 còn lại ghi 5. Năm lần E01 TLE cũng ghi 5. Không có cơ sở từ riêng các số đếm này để khẳng định teacher khác biệt đã gây mức giảm 13,4%.

**Câu thay thế**

> Each orbital training run uses 960 teacher decisions from 16 windows. We deterministically complete any nonmaximal teacher matching before cloning.

Nếu cần thí nghiệm kiểm tra sâu hơn, lưu cố định cùng tập minh họa của teacher và thứ tự đích BC cho các biến thể. Không cần train lại chỉ để sửa câu đếm mẫu.


## 4. Những điểm còn lại nên sửa trước khi nộp

| Vị trí | Nhận xét và hành động |
|---|---|
| Abstract, dòng 25 | Câu cuối ghép kết quả MILP, hai điều kiện đầu vào và chẩn đoán về kết nối. Tách thành các câu ngắn, đặt hai mức +14,3% và −13,4% cạnh nhau. Chỉ rõ đây là chênh lệch giữa các chính sách được huấn luyện riêng. |
| Introduction, dòng 34 | “Delivery gains” dự đoán trước chiều thay đổi. Dùng “changes in delivery”. Nêu rõ hai phép can thiệp riêng biệt vào quan sát và trễ vật lý. Đoạn tổng quan nghiên cứu cần nói người đọc học thêm được gì ngoài việc biết rằng setup gây mất lưu lượng. |
| `5.1 và `5.3, dòng 175, 254 | Định nghĩa tỷ lệ đích theo số cặp (khe, đích có cầu dương) có ít nhất một nguồn đi tới được. Định nghĩa tỷ lệ cầu có đường đi bằng tổng cầu trên các cặp ấy chia tổng cầu. Một đích được đếm một lần. Hai chỉ số khác tỷ lệ lưu lượng thực được LP phân bổ. |
| `5.3, dòng 254 và Conclusion | “Dưới 0,9 điểm phần trăm” là thay đổi trung bình quan sát được. KTC không bảo đảm ngưỡng này. Ví dụ RH-MILP khi lập lịch lại có mức tăng tỷ lệ cầu có đường đi 0,886 điểm, KTC [0,522, 1,308] điểm. Dùng trực tiếp mức thay đổi trung bình của tỷ lệ phục vụ để tránh lẫn ba đại lượng. |
| Bảng 3, dòng 237, 239 | Có hai luồng lấy mẫu bootstrap. KTC so sánh từng cặp cho Y11 − Y01 là [−230,8, 172,1], KTC từ cả ma trận là [−231,9, 171,1]. Y11 − Y00 tương ứng [−364,6, 37,2] và [−368,5, 36,2]. Tôi tái lập được cả hai. Đây là dao động Monte Carlo do thứ tự lấy chỉ số khác nhau. Nên xuất các hàng factorial từ cùng một kết quả để tránh sai khác khi cập nhật bảng. |
| `5.3, dòng 252, 254 | Cách viết “from 2804.4 to 2428.2” dùng thứ tự tắt → bật nhưng số hành vi ngay sau lại theo thứ tự bật → tắt. Thống nhất tắt → bật. Thay “the interaction crossed zero” bằng “the confidence interval for the interaction included zero”. Đổi “raised ... +92.3” thành “increased ... by 92.3 Gbit”. |
| `5.1 và `5.3 | B và C cùng dùng 0 s nhưng chỉ B quyết định lại. Chênh lệch B − C của Graph PPO là −17,8 Gbit [−96,4, 39,5]. Không kết luận phát lại tốt hơn lập lịch lại. Cả hai nhánh của Myopic MILP có cùng lượng dữ liệu ở cả 10 cửa sổ, phù hợp với việc planner bỏ qua ATP khi tối ưu. |
| Hình và bảng, trang 4, 7–9 | PDF có 10 trang, log không báo tràn dòng hoặc tham chiếu thiếu. Hình 2 và 3 đang rộng 45% dòng, chữ trong sơ đồ và chú giải rất nhỏ. Dòng 123 và 265 nên thử 65–75% sau khi rút `5.3. Dành dung lượng cho Bảng 1 hai môi trường bằng cách bỏ ba hàng ablation đã trùng ở Bảng 3 nếu không cần. Giữ Bảng 2 so sánh thuật toán. |
| `5.4, dòng 270, 281 | Thay “six slots hit the time limit” bằng “the six-slot planner reached its time limit”. Ghi “mean delivery” khi mô tả đường cong. Hình 4 dùng năm trace, phần chữ dùng mười, cần giữ phân biệt này. |
| Đơn vị thống kê | Không xem 50 cặp seed–trace là 50 quan sát độc lập. Dùng 10 cửa sổ làm đơn vị test và 5 seed làm chiều thứ hai. Bootstrap không mở rộng phạm vi suy luận sang các epoch quỹ đạo chưa quan sát. |

## 5. Đoạn thay thế gợi ý

### Abstract

> A laser terminal cannot transmit while acquiring a new peer. We ask when a learned scheduler benefits from observing acquisition progress in low Earth orbit networks with two terminals per satellite. We vary access to link age and readiness independently of four supplementary inputs covering prior selection, setup delay, price availability and recent load. Without these inputs, adding acquisition state increased mean delivery by 14.3% on ten synthetic mesh traces (95% CI [5.2%, 27.9%]) and decreased it by 13.4% on ten nominal orbital windows with synthetic demand (95% CI [−27.9%, −2.2%]). With the supplementary inputs available, both intervals for the incremental effect included zero. On the mesh, the full graph policy delivered 84.4% of a four-slot planner’s volume at 3.89 versus 207.05 ms per decision. Both mixed-integer planners led in mean delivery on the orbital benchmark. Eliminating acquisition delay increased the mean share of demand served by at most 0.22 percentage points across the three schedulers tested.

### Conclusion

> The value of observing acquisition progress varied across the two benchmarks. Without supplementary inputs, policies with explicit acquisition state started fewer links and delivered more traffic on the mesh. On the nominal orbital windows, they delivered less traffic, with no clear change in switching behavior. With supplementary inputs available, neither benchmark established an incremental gain. Eliminating physical acquisition delay improved delivery on the orbital traces, but the mean share of demand served remained below 5%. Further experiments should vary terminal resources independently of link capacity and test the feature comparison across additional orbital epochs.

### Phần nên giữ lại khi giới hạn 10 trang

1. Dùng một Bảng 1 cho bốn đối chiếu chính. Đưa kết quả TLE vào `5.2 cùng với mesh để người đọc không phải tìm câu trả lời ở hai trang khác nhau.
2. Giữ trong `5.3 một đoạn so sánh delivery–latency và một đoạn A/B/C. Đưa các KTC phụ, ba bộ số reachability và cấu hình bootstrap thay thế vào tài liệu bổ sung nếu có. Giữ một câu về độ nhạy khi bỏ seed 2028.
3. Nếu còn chỗ, ưu tiên cận dung lượng ra khỏi gateway và một ví dụ minh họa thay vì lặp toàn bộ số đo A/B/C. Phân biệt phát hiện hậu kiểm với kết quả đã xác định trước.
4. Chưa cần thêm mô hình hoặc huấn luyện lại cho bản hội nghị nếu giới hạn phát biểu như trên. Nếu chỉ dành nguồn lực cho một kiểm tra, đánh giá checkpoint Y10 và Y00 hiện có trên hai ngày tiếp theo với cùng quy tắc gateway. Báo riêng từng ngày, vì cả ba ngày vẫn dựa trên cùng catalog TLE. Nếu mục tiêu là khẳng định quan hệ nhân quả về số terminal, cần thiết kế đối chứng khác như mục 3.1.

## 6. Cách tái lập và nguồn trong dự án

Từ thư mục gốc `leo_graph_rl_env`, chạy [mã kiểm tra bổ sung](check_tle_gateway_2026_12_18.py). Script đọc checkpoint, chạy suy luận tất định, kiểm tra kết quả so với CSV và in các cận, trung bình, KTC cùng độ nhạy theo seed. Không ghi vào các thư mục thí nghiệm.

```bash
cd /home/dung/Downloads/leo_rl_env/leo_graph_rl_env
PYTHONPATH=src:. /home/dung/miniconda3/envs/atp-pce-leo/bin/python \
  docs/springer/REVIEW/check_tle_gateway_2026_12_18.py
```

- [Ma trận 2×2 trên mesh](../../../results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json) và [ma trận 2×2 trên TLE](../../../results/tle_extension_3Oe2fIQb/tle_factorial.json).
- [Thống kê hành vi và tỷ lệ thay đổi TLE](../../../results/tle_extension_3Oe2fIQb/tle_extra_stats.json).
- [Dữ liệu A/B/C từng cửa sổ](../../../results/tle_extension_3Oe2fIQb/tle_delay.csv) và [tổng hợp bootstrap](../../../results/tle_extension_3Oe2fIQb/tle_delay_summary.json).
- [Kết quả đa ngày và gateway](../../../results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json).

Các chỉ số gateway bổ sung ở mục 3.2 là kiểm tra mới phục vụ phản biện trên dữ liệu hiện có. Không đánh giá lại toàn văn các tài liệu trích dẫn hoặc quy định nộp bài của hội nghị trong vòng này.

