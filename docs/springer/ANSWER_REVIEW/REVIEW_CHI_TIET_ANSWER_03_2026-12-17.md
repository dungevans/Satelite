# Phản biện chi tiết báo cáo ANSWER_REVIEW 03 và bài báo ICISN

**Ngày đọc** — 17/12/2026. Bản phản hồi [ANSWER_REVIEW 03](ANSWER_REVIEW_2026-12-17_03.md) lúc 00 giờ 44. Bản thảo [main.tex](../main.tex) và [main.pdf](../main.pdf) lúc 00 giờ 39. Số dòng dưới đây ứng với các bản này. [Phản biện lần trước](REVIEW_ANSWER_2026-12-17_03.md) được giữ nguyên.

## 1. Ý kiến gửi tác giả

**Khuyến nghị cá nhân cho bài báo là Weak Accept sau khi chỉnh sửa.** Bài có một câu chuyện khoa học đáng công bố về lập lịch liên kết quang khi đầu cuối bị chiếm dụng trong nhiều khe. Dữ liệu mạnh nhất cho thấy giá trị của việc quan sát trực tiếp tiến độ thu nhận phụ thuộc vào những tín hiệu còn lại mà bộ lập lịch nhận được. Bảng 3 giúp người đọc thấy rõ điều này.

**Đối với báo cáo 03, tôi đề nghị sửa trước khi coi là bản phản hồi cuối.** Báo cáo trả lời đủ các ý chính của vòng 02. Tuy nhiên, tiêu đề “Đóng toàn bộ P0, P1 và an toàn mã nguồn” đi xa hơn những gì đã kiểm tra. Có hai câu khoa học cần đính chính và hai trường hợp kiểm tra dữ liệu lưu sẵn vẫn chấp nhận sai cấu hình. Phần mềm vượt qua các test đang có, nhưng các test đó chưa bao phủ hai tình huống này.

Tôi sẽ giữ ba đóng góp theo thứ tự sau.

1. Mô hình lập lịch nhiều khe theo dõi tiến độ thu nhận trên từng cặp đầu cuối. Việc đổi kết nối làm mất thời gian truyền và có thể đổi đường đi của nhiều luồng.
2. Chính sách graph actor–critic sinh tuần tự một matching khả thi. Lợi ích của thông tin ATP được kiểm tra bằng thiết kế 2 × 2 và cần tách khỏi lợi ích riêng của message passing.
3. Phân tích điều kiện để liên kết mới bắt đầu truyền trong cửa sổ lập kế hoạch, cùng thí nghiệm chỉ ra hệ quả của việc chọn giữa các nghiệm có cùng lượng truyền dự kiến.

Điều kiện W ≥ d + 1 suy ra trực tiếp từ cách đếm khe. Giá trị khoa học nằm ở việc kiểm chứng hệ quả của nó trong quá trình lập kế hoạch lặp lại. Tôi sẽ tránh định vị điều kiện này như một định lý tối ưu mới.

## 2. Phân tích bổ sung từ dữ liệu gốc — Vì sao lượng truyền tăng?

Bảng 3 hiện trả lời được câu hỏi “tăng bao nhiêu”. Để trả lời câu hỏi về cơ chế wireless, tôi tính thêm số lần khởi tạo, tỷ lệ chờ, số liên kết sẵn sàng và số cặp nguồn–đích có đường đi từ CSV của bốn ô. Đây là phân tích hậu nghiệm. Không có mô hình nào được huấn luyện lại.

### 2.1. Bốn cấu hình thực sự khác nhau như thế nào?

Yₐᵦ dùng a cho hai đầu vào ATP trực tiếp gồm tuổi giữ và trạng thái sẵn sàng nếu tiếp tục giữ. b đại diện cho lựa chọn trước đó, độ trễ thiết lập đã chuẩn hóa, cờ quan sát giá và tải trễ. Giá trị 1 nghĩa là bật. Giá trễ và điểm nghẽn dự kiến vẫn được giữ trong bốn ô.

| Cấu hình | Gbit/episode | Lượt khởi tạo/episode | Tỷ lệ chờ ATP | Liên kết sẵn sàng/khe | Cặp nguồn–đích có đường đi/khe |
|---|---:|---:|---:|---:|---:|
| Y00, tắt cả hai nhóm | 9.052,1 | 112,56 | 24,19% | 10,34 | 7,74 |
| Y10, chỉ bật nhóm ATP trực tiếp trong hai nhóm | 10.344,2 | 48,94 | 11,49% | 12,21 | 9,73 |
| Y01, chỉ bật bốn tín hiệu phụ trong hai nhóm | 9.729,4 | 55,94 | 13,25% | 11,81 | 9,21 |
| Y11, bật cả hai nhóm | 9.965,4 | 59,26 | 13,96% | 11,79 | 9,10 |

Tỷ lệ chờ là trung bình tỷ lệ số khe liên kết được chọn nhưng chưa sẵn sàng trên từng episode. Một cặp có đường đi vẫn có thể nhận tốc độ bằng 0 khi LP phân bổ dung lượng. Không thể đồng nhất số cặp có đường đi với số luồng thực sự được phục vụ.

### 2.2. Chênh lệch khi bật cùng hai đầu vào ATP trực tiếp

Bảng dưới ghi ước lượng trung bình và CI 95% hai chiều. Đơn vị của tỷ lệ chờ là **điểm phần trăm**. Ghép cùng trace giữa các ô và lấy mẫu seed độc lập theo quy ước chính của bản 03.

| Chỉ số | Bốn tín hiệu phụ tắt, Y10 − Y00 | Bốn tín hiệu phụ bật, Y11 − Y01 |
|---|---:|---:|
| Lượng truyền, Gbit | +1.292,1 [497,7 đến 2.278,2] | +236,0 [−331,5 đến 882,0] |
| Lượt khởi tạo | −63,62 [−105,90 đến −23,70] | +3,32 [−11,06 đến 17,78] |
| Tỷ lệ chờ ATP | −12,70 [−21,24 đến −4,53] | +0,71 [−2,60 đến 4,06] |
| Liên kết sẵn sàng/khe | +1,87 [0,67 đến 3,13] | −0,03 [−0,62 đến 0,54] |
| Cặp có đường đi/khe | +2,00 [0,89 đến 3,34] | −0,11 [−0,84 đến 0,58] |

**Diễn giải.** Khi thiếu bốn tín hiệu phụ, chính sách có ATP trực tiếp khởi tạo ít liên kết hơn, dành ít khe liên kết cho thu nhận hơn và duy trì nhiều liên kết sẵn sàng hơn. Xu hướng này phù hợp với giả thuyết chính sách tránh được một phần chuyển đổi tốn kém. Khi đã có bốn tín hiệu phụ, cả năm khoảng chênh lệch đều chứa 0. Vì cờ quan sát giá phản ánh readiness ở khe trước, một phần thông tin có thể trùng nhau. Chưa đủ căn cứ để khẳng định cờ này là nguyên nhân duy nhất hoặc lượng truyền tăng hoàn toàn do giảm số lượt khởi tạo.

**Nên đưa gì vào bài 10 trang?** Chỉ thêm hai câu dưới Bảng 3, lược bớt các số BC và checkpoint đã nằm ở Bảng 2. Không cần chèn thêm toàn bộ bảng trên.

> In an exploratory analysis without the four supplementary inputs, explicit acquisition state reduced mean link starts from 112.6 to 48.9 per episode and the share of selected link-slots spent acquiring from 24.2% to 11.5%. With the supplementary inputs enabled, the intervals for both changes included zero.

**Cách tái lập.** Dùng năm thư mục eval_seed_2026 đến eval_seed_2030 ở mỗi nguồn dưới đây, mỗi CSV có 10 trace 50000–50009. Ghép theo ID trace. Với mỗi chỉ số, tạo bốn ma trận 5 × 10, gọi compute_2x2_bootstrap trong scripts/run_icisn_checks.py với 50.000 lần lặp, seed 0, thứ tự Y11, Y01, Y10, Y00. Đọc ci_2way_indep_seed cho hai tương phản direct_atp_given_recent_off và direct_atp_given_recent_on. Hàm gọi trường ước lượng là point_mean_gbit nên phải giữ đơn vị thật của từng chỉ số. Nhân tỷ lệ chờ với 100 khi báo cáo. Các CI riêng lẻ chưa hiệu chỉnh đa so sánh.

- Y11 lấy từ [graph](../../../results/paper_v04/dynamic_mesh/graph/).
- Y01 lấy từ [no_atp_progress](../../../results/revision_20261215_091643/E01_mesh/no_atp_progress/).
- Y10 lấy từ [no_recent_use_only](../../../results/revision_20261216_icisn/mesh_2x2/no_recent_use_only/).
- Y00 lấy từ [no_atp](../../../results/paper_v04/dynamic_mesh/no_atp/).

Các cột CSV là delivered_gbit, starts, occupied_unready_fraction, avg_active_links và avg_connected_commodities. Cách tính nằm trong [evaluate.py](../../../src/leo_graph_rl/evaluate.py), dòng 136–139.

## 3. Đánh giá từng phản hồi P0

### P0.1 — Thống nhất quy ước bootstrap

**Đạt về số liệu chính, cần giải thích rõ cách ghép.** Ba dòng của Bảng 2 đã khớp với [kết quả 2 × 2](../../../results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json). Tôi đồng ý dùng một cách lấy mẫu chính và cách còn lại để kiểm tra độ nhạy. Cụm “matching seed labels ... do not couple runs” ở main.tex dòng 137 quá tuyệt đối. Hai biến thể có thể dùng chung khởi tạo và một phần kịch bản, dù chuỗi quyết định sau đó khác nhau.

**Câu thay thế**

> We resampled test traces jointly across methods and training seeds independently across separately trained policies. For the factorial experiment, we also resampled matching seed labels jointly to assess sensitivity to this choice. BC-only and BC+PPO were paired by their shared post-cloning checkpoint.

Phân biệt đại lượng đích là lượng truyền trung bình hoặc chênh lệch lượng truyền với CI là cách thể hiện độ bất định. Thay “our primary metric is the two-way ... CI” bằng “We report mean episode delivery and quantify uncertainty with two-way bootstrap intervals.”

### P0.2 — Độ dài cửa sổ dự báo

**Đạt.** Chiều Graph-12 trừ Graph-4 đã đúng, +78,1 Gbit với CI [−438,9 đến 592,0]. Khi giữ nguyên trọng số của Graph-12 rồi thay đầu vào lúc suy luận, cả hai lượt dùng cùng checkpoint nên có thể ghép seed. Báo cáo 03 nên nói rõ ngoại lệ này nếu báo CI của phép chuyển giao. Không gộp phép chuyển giao với huấn luyện lại Graph-4.

Dữ liệu chỉ kiểm tra độ dài cửa sổ của actor. Actor nhận tỷ lệ khả kiến, còn MILP có chuỗi khả kiến và dung lượng từng khe. Chưa thể dùng phép thử này để định lượng toàn bộ giá trị của thông tin dự báo chi tiết.

### P0.3 — Mức tăng 10,1%

**Đạt về toán học, còn lỗi cấu trúc câu.** Mô hình đầy đủ cao hơn Y00 913,3 Gbit. Chia cho 9.052,1 Gbit cho 10,1%. Hiệu ứng chính 764,0 Gbit là trung bình của hai hiệu ứng có điều kiện nên không thể dùng thay thế. Abstract và dòng 208 còn “the full policy delivered ... than removing”, ghép một mô hình với một hành động.

> On the synthetic mesh, the full policy delivered 10.1% more traffic on average than the variant with all six inputs disabled.

Nên giữ câu này tại Results và ưu tiên hai hiệu ứng có điều kiện trong Abstract.

### P0.4 — Hiệu ứng chính và tương tác

**Đạt một phần.** Bảng 3 giải quyết đúng lỗi so khác thao tác ở bản 02. Tuy nhiên, dòng 46 của phản hồi 03 và dòng 208 của bài ghi 3/5 mà thiếu quy ước. Tôi đã kiểm tra hai cách trên cùng dữ liệu, bỏ lần lượt cùng nhãn seed khỏi cả bốn ô rồi lấy mẫu lại bốn seed còn lại.

| Seed loại trong kiểm tra độ nhạy | CI tương tác, seed độc lập (Gbit) | CI tương tác, seed chung (Gbit) |
|---|---:|---:|
| Không loại | [−2.183,9 đến −25,3] | [−2.441,3 đến −55,8] |
| 2026 | [−2.582,2 đến −92,0] | [−2.900,7 đến −48,6] |
| 2027 | [−2.651,5 đến −183,0] | [−2.919,5 đến −198,4] |
| 2028 | [−2.490,4 đến −26,3] | [−2.880,7 đến 56,3] |
| 2029 | [−1.186,7 đến 390,8] | [−964,4 đến 128,3] |
| 2030 | [−2.418,8 đến 158,6] | [−2.849,5 đến 94,5] |

Với seed 2029, Y00 chỉ đạt 7.238,2 Gbit, trong khi Y10 đạt 10.988,8 Gbit. Đây là một trong những lý do khiến hệ số tương tác nhạy với tập seed. Giữ seed 2029 trong kết quả chính. Không dùng năm lần bỏ seed như năm thực nghiệm độc lập vì các tập con chồng lấn.

**Câu thay thế cho cả bài và báo cáo**

> The direct-ATP main-effect interval remained above zero in every leave-one-seed-out analysis. Interaction intervals included zero in two of five omissions under independent seed resampling and three of five under shared seed resampling.

### P0.5 — Kết luận về giới hạn thời gian giải

**Chưa đóng.** Wₜ = min(W,T−t) và điều kiện d ≥ Wₜ đã chính xác cho một liên kết mới ở đầu cửa sổ. Phần còn vướng là “time limits hurt 30 s”. Quan sát W = 6 thua W = 4 đồng thời chạm giới hạn nhiều lần chưa xác lập nguyên nhân. Ngân sách giống nhau không bảo đảm chất lượng nghiệm giống nhau vì độ lớn bài toán khác nhau.

> At a 30 s acquisition delay, the six-slot planner delivered less traffic than the four-slot planner and reached the 250 ms limit in 459 of 600 decisions.

Cách diễn đạt trên đủ cho bài hiện tại. Chỉ cần quét nhiều ngân sách nếu tiếp tục muốn kiểm định tác động nhân quả của giới hạn thời gian.

## 4. Đánh giá từng phản hồi P1

| Mục | Phán quyết | Điều chỉnh cụ thể |
|---|---|---|
| P1.6, scaling | Đạt | Tên đối chứng về tốc độ và lượng truyền đã tách đúng. Hình 4 dùng năm trace, phân tích mở rộng dùng mười trace có chứa năm trace cũ. Dùng “extended sample”, tránh gọi là một sự xác nhận độc lập. |
| P1.7, huấn luyện | Đạt | BC và chuẩn hóa đã dùng cách diễn đạt phù hợp với CI chứa 0. Dòng 208 vẫn có “GNN viable, not superior”. Thay bằng “The two-way intervals did not establish an advantage for message passing.” |
| P1.8, TLE và P95 | Đạt phần lớn | Ghi rõ người thắng tại bốn ngưỡng rời rạc. Viết “RH-MILP ranked first at the 150 and 250 ms thresholds”. Cụm 5,5 lần phải nêu rõ là RH-MILP so với Graph PPO. |
| P1.9, hình thức | Đạt một phần | Bảng 3 đọc tốt. Tăng Hình 4 từ 0,75 lên 0,76 chiều rộng dòng ít tạo khác biệt. Hình 3 thu xuống 0,50 làm chú giải nhỏ. Câu cuối trang 8 dừng sau “−2.5% at”, người đọc phải đi qua hai hình mới thấy “40 s”. |
| P1.10, liên quan | Đạt về nội dung, cần sửa mô tả trong phản hồi | Dòng 52 báo đã tách câu Wang và snapshot. Dòng 33 của main.tex vẫn ghép hai ý bằng “whereas”. Nên thực sự tách câu để người đọc nhận ra khác biệt về mục tiêu, số cổng và lịch sử thu nhận. |

**Phát hiện bổ sung về TLE.** Trong [tle_multiday_gateway.json](../../../results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json), cả chín CI hai chiều của RH-MILP trừ Graph PPO và cả chín CI của Myopic MILP trừ Graph PPO đều có cận dưới dương. Kết quả này hỗ trợ thứ hạng trung bình trong các kịch bản đã thử. Các CI là khoảng riêng lẻ, có dùng chung cửa sổ và checkpoint. Không suy ra 18 kiểm định độc lập hoặc ưu thế trên mọi quỹ đạo. Có thể thay một chuỗi số trong mục 5.2 bằng một câu ngắn.

> In each of the nine settings, the individual two-way intervals for both MILP–Graph PPO delivery differences lay above zero. The settings shared orbital windows and trained policies.

## 5. Kiểm tra sáu nội dung về code

Các vị trí dưới đây thuộc [run_icisn_checks.py](../../../scripts/run_icisn_checks.py), [build_tle_dataset.py](../../../scripts/build_tle_dataset.py) và [test_icisn_revision.py](../../../tests/test_icisn_revision.py).

### 5.1. Bảo vệ dữ liệu TLE khi ghi lại

Hàm build_suite có kiểm tra trước khi sửa NPZ. Đây là cải tiến đúng. Tuy nhiên, nhánh chạy tự động ở dòng 658–675 có thể gọi overwrite=True khi cache bị đánh giá không hợp lệ, kể cả khi người dùng không chủ động chọn --force. Nếu tăng độ nghiêm của validator mà giữ nhánh này, các bộ cũ thiếu metadata có thể bị thay thế ngay trong lần chạy thông thường.

**Điều kiện hoàn thành** — Với bộ dữ liệu cũ thiếu thông tin, chương trình báo chưa xác minh hoặc tạo thư mục mới. Phép thử cần xác nhận nội dung cũ vẫn nguyên vẹn sau khi phát hiện sai cấu hình.

### 5.2. Xác minh checkpoint và cache

Ở vòng kiểm tra bản 03, 20 checkpoint qua kiểm tra cờ và preview. Tôi tái hiện được hai trường hợp khác ở tầng đọc kết quả đã lưu.

| Đầu vào cố ý không khớp | Kết quả quan sát | Kết quả cần có |
|---|---|---|
| CSV Y10 seed 2026, nhưng cung cấp checkpoint Graph-4 seed 2026, preview 4 và mặt nạ tắt | _validate_cached_eval_csv trả True | Báo không xác minh được nguồn gốc |
| Thư mục 01/12 top_degree, yêu cầu 03/12 slot0_degree | _validate_cached_tle_suite trả True | Từ chối tái sử dụng khi chưa xác minh ngày và chế độ |

Nguyên nhân là hai nhánh ở dòng 551 và 594 chỉ kiểm tra metadata nếu có tệp. Trong thư mục kết quả đã kiểm tra không có eval_meta.json hoặc suite_meta.json. Không được gán metadata mới dựa hoàn toàn trên yêu cầu hiện tại rồi xem đó là bằng chứng nguồn gốc. Có thể đối chiếu lại bằng inference từ checkpoint trong thư mục mới khi cần.

Dòng 790 cũng nên kiểm tra trực tiếp best_model.pt trước khi quyết định bỏ qua huấn luyện. Kiểm tra model.pt cùng sự tồn tại của best_model.pt chưa đủ xác nhận hai tệp thuộc cùng lần chạy.

### 5.3. Tính toàn vẹn ma trận

_load_seed_matrix đã kiểm tra kích thước, trùng ID, thứ tự và giá trị hữu hạn. Nên so với đúng tập ID 50000–50009 cho thí nghiệm này. Nếu cả bốn ô cùng dùng mười ID sai, kiểm tra chúng giống nhau vẫn có thể đạt. Với kiểm tra quyết định có ghi đè hoặc công bố số liệu, ưu tiên ngoại lệ rõ ràng vì chạy Python với tùy chọn tối ưu có thể bỏ qua assert.

### 5.4. Hai nhánh replay

Đính chính ở mục 5 của báo cáo 03 đúng về đơn vị và phạm vi. Lượt replay RH-MILP mesh tăng 52,5 Gbit trung bình mỗi episode với chuỗi quyết định nền cố định. Con số 40 đếm số khe có thay đổi đường hoặc cặp có thể kết nối. Dòng 210 của bài còn dùng “shortest-path dict changes”. Đề xuất thay bằng câu sau.

> The set of reachable pairs or their selected paths differed between the two replay branches in 40 of 600 slots.

Dữ liệu này chưa trả lời câu hỏi chính sách học có lợi khi được phép STOP sớm. Báo cáo đã ghi rõ giới hạn đó, nên giữ lại.

### 5.5. TLE và nhu cầu chung

Đã có đối chiếu hình học và ma trận cầu, giúp giảm nguy cơ kết luận từ hai kịch bản không đồng nhất. Khi so ba ngày, vẫn cần phân biệt bộ TLE đầu vào với ngày mô phỏng. Đối chứng giữ chung tập đích chỉ thực hiện ngày 01/12. Không dùng nó để suy ra hiệu ứng riêng của vị trí gateway trong cả ba ngày.

### 5.6. Phạm vi của 65 test

65/65 test đạt là kết quả của toàn dự án. Tệp test_icisn_revision.py chứa sáu test. Trong test chống trùng ID, tên “dup_trace” chỉ xuất hiện một lần ở dòng cuối của seed đầu. Test này có thể đạt vì ID không khớp giữa seed, chưa thực sự cô lập nhánh phát hiện trùng. Hãy dùng lại t_0 ở dòng cuối trong mọi seed và kiểm tra đúng thông báo lỗi. Thêm hai test âm tính ở mục 5.2 và một test bảo toàn tệp cũ khi cache bị từ chối.

## 6. Nội dung đề nghị thay ngay trong báo cáo 03

**Tiêu đề**

> Báo cáo 03 — Kết quả chỉnh sửa bản thảo, kiểm chứng thống kê và các giới hạn còn lại

**Đoạn mở đầu**

> Chúng tôi đã đối chiếu 10 nhận xét với bản thảo, cập nhật cách báo cáo khoảng tin cậy và bổ sung kiểm tra cho mã thực nghiệm. Kết quả chính được tính lại từ dữ liệu đã lưu. Phân tích bỏ từng seed cho thấy hiệu ứng chính của thông tin ATP ổn định hơn tương tác với bốn đầu vào bổ sung. Các tệp kết quả cũ thiếu metadata vẫn cần được xác minh trước khi tái sử dụng tự động.

**Thay câu cuối mục 4 về kiểm thử**

> Bộ kiểm thử dự án có 65 test đạt, trong đó sáu test thuộc nhóm thay đổi ICISN. Các test hiện có kiểm tra mặt nạ, preview, gateway, công thức tương tác, replay và một phần quy trình bảo vệ dữ liệu. Hai hàm xác minh cache còn chấp nhận một số bộ cũ thiếu metadata.

**Phần cuối báo cáo** nên dùng bảng trạng thái “Đã kiểm chứng”, “Còn giới hạn” và “Cần sửa” thay cho chỉ nhắc làm đậm nhãn hình. Với báo cáo gửi reviewer bên ngoài, bỏ tên đường dẫn nội bộ, cờ dòng lệnh và các mốc giờ máy. Giữ các chi tiết đó ở bản lưu nội bộ.

## 7. Gợi ý viết lại phần chính của bài

### Abstract rút gọn

> Switching a laser terminal interrupts transmission while the new link is acquired. We study how a scheduler can use acquisition progress to decide whether to retain or switch links in dynamic low Earth orbit networks. Our graph policy selects feasible terminal pairs sequentially under a two-terminal limit per satellite. Across ten synthetic mesh traces, explicit acquisition age and readiness increased mean delivery by 1,292.1 Gbit when four supplementary inputs were withheld. With those inputs available, the estimated gain was 236.0 Gbit and its confidence interval included zero. The graph policy delivered 84.4% of the volume achieved by a four-slot mixed-integer planner, which took 53.2 times as long per decision on average. On orbital traces with synthetic demand, both mixed-integer planners delivered more traffic than the learned policies.

### Discussion sau Bảng 3

> The value of explicit acquisition state depended on the other inputs available to the scheduler. Without the supplementary inputs, the policy initiated fewer links and maintained more ready links when acquisition state was available. When the supplementary inputs were present, the estimated change in link starts was small and uncertain. One possible explanation is that the previous price-observation flag already conveys part of the link’s readiness history. The factorial experiment does not identify which supplementary input accounts for the difference.

### Conclusion

> On synthetic meshes, the estimated benefit of explicit acquisition state was largest when the policy lacked four supplementary inputs. The mean effect remained positive in leave-one-seed-out analyses, although the interaction was sensitive to seed selection. For a four-slot planner starting from an empty topology, a secondary capacity reward enabled link starts at acquisition delays of 40 and 50 s. A six-slot horizon improved delivery at these delays under the tested solver budget. Across nine orbital settings, the two mixed-integer planners ranked highest among the six methods evaluated. The incremental benefit of graph message passing remained uncertain.

## 8. Quyết định thực tế trước khi nộp

| Ưu tiên | Việc làm | Có cần chạy lại? |
|---|---|---|
| Trước khi gửi bài | Ghi rõ 2/5 và 3/5 theo quy ước, sửa câu nguyên nhân ở 30 giây, sửa chiều so sánh trong Abstract | Không |
| Trước khi gửi bài | Dùng một đoạn ngắn giải thích cơ chế dưới Bảng 3, bỏ số lặp, chỉnh ngắt câu trang 8–9 | Chỉ biên dịch và xem lại PDF khi sửa |
| Trước khi tái sử dụng kết quả tự động | Bắt trường hợp thiếu metadata, bảo vệ file cũ, bổ sung test cho đúng điều kiện | Chạy lại unit test |
| Khi cần chứng thực nguồn gốc dữ liệu cũ | So khớp kết quả theo từng trace từ checkpoint trong thư mục riêng | Chạy lại inference có chọn lọc |
| Nếu muốn kết luận về nguyên nhân tại 30 giây | Giữ W cố định và thay ngân sách giải trên cùng trace | Chạy thêm MILP, chưa cần huấn luyện RL |

**Phạm vi của nhận xét.** Bản chi tiết kế thừa kiểm tra của vòng 03 trên cùng phiên bản gồm pytest, xác minh checkpoint, kiểm tra PDF trang 8–9, bootstrap và hai phép thử cache. Lượt này tính thêm chỉ số hành vi và CI từ CSV, đối chiếu các CI trong JSON TLE. Tôi không huấn luyện lại, không chạy lại toàn bộ MILP, không thay code hoặc sửa bài. Điểm còn mở về cache là khả năng xác minh nguồn gốc, chưa phải bằng chứng dữ liệu công bố bị sai.
