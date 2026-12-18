# Phản biện độc lập bản thảo, mã nguồn và ANSWER_REVIEW 02

**Bản đọc ngày 17/12/2026** — [Phản hồi 02](ANSWER_REVIEW_2026-12-17_02.md), [main.tex](../main.tex) lúc 00 giờ 10 và [main.pdf](../main.pdf) lúc 00 giờ 11. Số dòng theo bản này. Mọi đường dẫn mã và kết quả dưới đây tính từ leo_graph_rl_env.

## 1. Kết luận của reviewer

**Nghiêng về Weak Accept sau khi chỉnh cách trình bày bằng chứng.** Tôi đánh giá cao việc tác giả kiểm tra cả các trường hợp bất lợi cho phương pháp. Bản 02 đã trả lời đủ 10 mục. Tôi chưa đồng ý với trạng thái “đã xử lý triệt để” cho toàn bộ phản biện. Điểm yếu còn lại tập trung vào cách chọn khoảng tin cậy, diễn giải tương tác và vài câu kết luận mạnh hơn dữ liệu.

**Đóng góp đáng dẫn dắt bài** là giá trị của việc cung cấp trực tiếp tiến độ thu nhận liên kết cho chính sách lập lịch, tùy thuộc những tín hiệu khác mà chính sách đã nhận. Phát hiện thứ hai là khi thời gian thu nhận chiếm hết cửa sổ, cách xử lý các nghiệm đồng hạng có thể quyết định liệu bộ lập kế hoạch có khởi tạo liên kết hay không. Graph PPO là một triển khai khả thi. Dữ liệu hiện tại chưa xác lập ưu thế riêng của GNN.

## 2. Tôi đã kiểm tra những gì?

| Kiểm tra | Kết quả |
|---|---|
| Chạy lại bộ test bằng pytest | 62/62 đạt, gồm ba test mới về mặt nạ, preview và gateway |
| Nạp 25 best_model.pt của bốn ô và Graph-4 | Các cờ che đặc trưng phù hợp từng nhóm. Năm checkpoint Y00 đều có hide_atp=True dù config.json cũ thiếu khóa này |
| Chạy lại suy luận với seed 2026, trace 50000 | Y10 đạt 9.815,886 Gbit và Graph-4 đạt 9.234,909 Gbit, khớp CSV tương ứng |
| Kiểm tra tập scaling | 400 dòng episode, 24.000 dòng thời gian từng khe. Tính lại trung bình Graph và MLP ở cả bốn quy mô khớp bản 02 |
| Đối chiếu JSON TLE | Hai MILP đứng đầu về trung bình trong cả chín cấu hình đã đánh giá. CI Graph − MLP chứa 0 cả chín cấu hình |
| PDF và log hiện có | 10 trang, 38/38 font nhúng, không thấy cảnh báo tràn dòng hoặc tham chiếu thiếu. Hình 3 và 4 đã ở trang 9 trước Conclusion |

Tôi đọc mã hiện tại, không có lịch sử Git tại thư mục dự án để xác nhận từng thay đổi hoặc chứng minh mọi tệp cũ bất biến. Tôi không huấn luyện lại, không chạy lại toàn bộ MILP/TLE và không đo lại độ trễ phần cứng. Các nhận xét về thứ hạng TLE và replay dựa trên kết quả lưu sẵn. Hai phép suy luận nói trên là kiểm tra mẫu.

## 3. Phân tích mới từ CSV gốc — Kết quả nào bền vững?

Tôi ghép bốn ma trận 5 seed × 10 trace, tính từng tương phản trên cùng cặp seed và trace, rồi bootstrap hai chiều 50.000 lần với NumPy default_rng(0). Mỗi lần kiểm tra độ nhạy loại một seed khỏi cả bốn ô, giữ 10 trace và lấy mẫu lại bốn seed còn lại. Khoảng dưới đây là CI 95% dùng chung chỉ số seed, đơn vị Gbit mỗi episode.

| Dữ liệu | Hiệu ứng chính ATP trực tiếp | Tương tác |
|---|---:|---:|
| Đủ 5 seed | [266,4 đến 1.430,2] | [−2.441,3 đến −55,8] |
| Bỏ 2026 | [205,4 đến 1.614,5] | [−2.900,7 đến −48,6] |
| Bỏ 2027 | [194,3 đến 1.546,5] | [−2.919,5 đến −198,4] |
| Bỏ 2028 | [318,1 đến 1.635,8] | [−2.880,7 đến 56,3] |
| Bỏ 2029 | [187,8 đến 906,8] | [−964,4 đến 128,3] |
| Bỏ 2030 | [293,7 đến 1.640,1] | [−2.849,5 đến 94,5] |

**Nhận xét quan trọng nhất.** Hiệu ứng chính +764,0 Gbit có CI dương ở cả năm phép kiểm tra. Tương tác âm ở cả năm ước lượng theo từng seed, nhưng riêng seed 2029 có tương tác −3.675,2 Gbit. Khoảng tin cậy chứa 0 trong ba lần bỏ seed. Kết quả này cho thấy độ bất định về cường độ tương tác, chưa bác bỏ ước lượng trên đủ năm seed. Không loại seed 2029 khỏi kết quả chính. Kiểm tra hậu nghiệm này cũng không thay thế một tập kiểm thử mới.

Để người đọc hiểu hiệu ứng, hãy so cùng một thao tác bật ATP trong hai điều kiện.

| Nhóm bốn biến bổ sung | Tắt ATP trực tiếp | Bật ATP trực tiếp | Chênh lệch và CI dùng chung seed |
|---|---:|---:|---:|
| Tắt | 9.052,1 | 10.344,2 | +1.292,1 [440,0 đến 2.597,7] |
| Bật | 9.729,4 | 9.965,4 | +236,0 [−159,3 đến 726,2] |

Hiệu ứng chính là trung bình của hai mức tăng trên. Tương tác là 236,0 trừ 1.292,1, làm tròn từ dữ liệu gốc thành −1.056,2 Gbit. Bản thảo đang đặt +1.292,1 cạnh −378,9, trong khi số thứ hai đo thao tác thêm bốn biến lúc ATP đã bật. So sánh này đổi yếu tố giữa chừng và làm người đọc khó hiểu cơ chế.

## 4. Những vấn đề cần sửa trong bài và bản 02

### P0 — Sửa trước khi nộp

**1. Quy ước CI chưa nhất quán giữa phương pháp, Bảng 2 và phần kết quả.** Dòng 137 ghi ghép seed cho các tương phản 2 × 2. Dòng 191 dùng CI độc lập cho tương tác [−2.183,9 đến −25,3] và hiệu ứng có điều kiện [497,7 đến 2.278,2]. Dòng mới trong Bảng 2 dùng CI độc lập [−919,9 đến 116,7] cho Y11 − Y10. Nếu theo phương pháp đã viết, hai CI đầu phải là các số dùng chung seed ở mục 3, CI cuối là [−1.041,5 đến 175,8]. Với Y11 − Y00, CI cũ [92,4 đến 1.939,2] khác cả CI chung [265,6 đến 1.721,2] và CI độc lập mới [86,7 đến 1.932,1]. Khác biệt giữa các lần bootstrap chưa tự nó chứng minh sai số liệu. Cần ghi rõ nguồn, loại ghép và dùng cùng quy tắc cho cùng một tương phản. Cùng nhãn seed chưa đủ để bảo đảm mọi nguồn ngẫu nhiên khớp. Giải thích cơ sở ghép và báo phương án còn lại như kiểm tra độ nhạy. Có thể xử lý bằng dữ liệu sẵn có.

**2. Câu về preview vừa mơ hồ về dấu vừa suy diễn nguyên nhân.** Trang 8 ghi Graph-4 “diff +78.1 vs. 12 slots”. Trong preview4_summary.json, phép trừ là Graph-12 trừ Graph-4. CI chứa 0 chưa đủ để loại trừ vai trò của dự báo. Bản 02 mục 5 cũng cần sửa. Gợi ý dùng câu sau.

> The 12-slot policy delivered 78.1 Gbit more on average than the 4-slot policy (95% CI, −438.9 to 592.0 Gbit). This comparison varied the actor’s preview length while RH-MILP retained access to per-slot capacity forecasts.

**3. Phần trăm 10,1% và 9,2% đang lẫn chiều.** Abstract dùng đúng mẫu số của biến thể bị bỏ sáu đầu vào. Trang 8 viết “Removing ... dropped ... (+10.1%)”. Khi bỏ từ mô hình đầy đủ, mức giảm là 913,3 / 9.965,4 ≈ 9,2%. Nên giữ một chiều xuyên suốt là mô hình đầy đủ cao hơn biến thể bỏ sáu biến 10,1%. Tách con số này khỏi +764,0 Gbit vì hai đại lượng trả lời hai câu hỏi khác nhau.

**4. Kết luận về khả năng thay thế giữa hai nhóm đầu vào còn mạnh.** Cụm “indicating substitutability” và “chứng minh ... thay thế chức năng” trong bản 02 nên chuyển sang mô tả mức tăng nhỏ hơn khi có bốn biến. Trong nhóm này, độ trễ là hằng số ở bài thử 20 giây và cờ quan sát vẫn tiết lộ readiness ở khe trước. Chưa biết biến cụ thể nào tạo ra tương tác. Y10 có trung bình cao nhất nhưng CI Y11 − Y10 chứa 0, nên cũng chưa thể gọi Y10 là cấu hình tốt nhất một cách chắc chắn.

**5. Conclusion ghép sai đối tượng và khái quát quá rộng.** Câu đầu gắn việc giảm thời gian với đặc trưng ATP, trong khi benchmark so sánh Graph PPO và RH-MILP. Ở câu sau, d ≥ W chỉ ngăn liên kết mới truyền trong cửa sổ. Liên kết đã sẵn sàng vẫn có thể phục vụ. Sự phụ thuộc vào tie-break đã được kiểm tra tại 40 và 50 giây với mạng ban đầu rỗng và HiGHS. Dùng Wₜ = min(W,T−t) để tránh ký hiệu H đã dùng cho 64 kênh. Viết rõ CI của chênh lệch chứa 0, tránh “differences crossed zero”.

### P1 — Cải thiện độ chặt và tính dễ đọc

**6. Kết quả scaling đang ghép nhầm tên đối chứng.** Trang 9 đặt 9.028,2 so với 8.513,6 và 8.393,8 ngay sau khi nêu MRate và Duration. Hai số lưu lượng sau thuộc Local MLP và Grid. Tách câu tốc độ và câu lưu lượng, ghi tên từng phương pháp. Cụm “due to MLP seed variance” cũng quá mạnh. Cả hai mô hình đều thay đổi theo seed. Chỉ cần nêu SD của MLP lớn hơn và CI hai chiều chứa 0. Trong mã, Graph và MLP ghép theo trace, lấy lại seed độc lập. Nêu rõ điều này khi dùng chữ “paired”.

**7. Tránh biến thiếu bằng chứng thành kết luận không có hiệu ứng.** Dòng 191 ghi “gave no gain” cho PPO sau BC và chuẩn hóa ratio. Hai chênh lệch trung bình so với BC-only và PPO từ đầu lần lượt dương 38,2 và 317,2 Gbit. Nên dùng “The two-way intervals did not establish a delivery gain.” Khôi phục nhãn post hoc cho kết quả chọn checkpoint update > 0 và giải thích việc loại update 0 làm đổi dấu.

**8. TLE và thời gian tính toán cần đúng phạm vi.** Trong run_icisn_checks.py, hàm _eval_tle_traces so sáu phương pháp, thiếu DuJo, Persistence và ATP lookahead của Bảng 1. Nên viết “among the six methods evaluated across all nine settings”. Chín cấu hình có dùng chung ngày và cửa sổ. 58.595,6 Gbit là tổng nhu cầu trung bình mỗi episode của đối chứng giảm tập đích ngày 01/12. Các ngưỡng P95 là bốn mốc rời rạc. Trên TLE, 29,48 ms là P95 của RH-MILP, 150 và 250 ms là hai mức ngân sách được xét. Trang 7 nên ghi lại rằng lưu lượng và thời gian được lấy từ hai lần đánh giá riêng.

**9. Cấu trúc bài còn quá tải.** Trang 8 đưa 2 × 2, preview, checkpoint, replay, BC và chuẩn hóa vào một đoạn. Trang 9 lại nhóm tie-break, độ trễ và scaling. Tôi sẽ thay phần liệt kê bốn ô bằng bảng nhỏ ở mục 3, giữ hai câu cho preview và replay, để các chi tiết về checkpoint trong phản hồi 02. Hình 4 đã đặt đúng trang nhưng hai đồ thị cạnh nhau ở 0,75 chiều rộng khiến chú giải nhỏ. Hai hình cũng ngắt câu giữa trang 8 và 9. Abstract nên viết “three-layer graph actor with a separate one-layer critic” cho đúng kiến trúc và ưu tiên hiệu ứng có điều kiện thay vì liệt kê nhiều tỷ lệ.

**10. Đối chiếu công trình liên quan đã tiến bộ.** [Tóm tắt IEEE của Wang và cộng sự](https://ieeexplore.ieee.org/document/10375570/) hỗ trợ mô tả ba LISL cố định, một LISL động và mục tiêu năng lượng, độ trễ. [Thông tin tác giả trên DBLP](https://dblp.org/rec/journals/tcom/WangYSH24.html) phù hợp tài liệu [4]. Nên chia câu dài ở Introduction thành hai câu và nêu trực tiếp khác biệt trong quyết định giữ hoặc chuyển cổng. Chưa xác minh toàn văn công trình này.

## 5. Review mã nguồn

**Các phần làm đúng.** env.py che đúng bốn cột, giữ hai biến ATP trực tiếp. train.py truyền cờ qua bước validation và lưu checkpoint. evaluate.py đọc lại cờ. orbits.py giới hạn cả tính điểm lẫn kiểm tra kề nhau ở khe đầu cho slot0_degree. Thiết kế phát lại hai nhánh trong run_icisn_checks.py cập nhật trạng thái ATP riêng và có kiểm tra nhánh A tái tạo Gbit gốc. Các công thức hiệu ứng chính và tương tác đúng.

| Vị trí | Rủi ro và cách sửa |
|---|---|
| scripts/run_icisn_checks.py, dòng 563–584, 698 và 475 | Tự bỏ qua khi thấy model.pt, per_trace.csv hoặc đủ 10 file NPZ. Dữ liệu cũ có thể được tái sử dụng sau khi đổi cấu hình. Kiểm tra mã băm checkpoint, tham số, danh sách trace, số dòng và phiên bản dữ liệu trước khi bỏ qua. Đây là rủi ro khi chạy lại, chưa thấy bằng chứng làm sai kết quả hiện tại. |
| scripts/build_tle_dataset.py, dòng 24, 54–59 | Vẫn xóa NPZ cũ tại thư mục đích. Script kiểm tra gọi với thư mục tách biệt, nhưng gọi trực tiếp với mặc định có thể làm mất bộ gốc. Nên mặc định từ chối ghi đè thư mục đã có dữ liệu và chỉ cho phép khi người chạy chủ động chọn ghi đè. |
| scripts/run_icisn_checks.py, dòng 65–79 và 615–626 | So thứ tự trace và preview nhưng chưa kiểm tra ID duy nhất, đủ 5 × 10, giá trị hữu hạn và đúng mặt nạ từng ô từ checkpoint. Chuyển sang dict có thể gộp các trace trùng tên. Bổ sung kiểm tra trước khi bootstrap. |
| scripts/run_icisn_checks.py, dòng 328–365 | Biến added_ever_ready_b cộng số edge-slot B sẵn sàng mà A chưa sẵn sàng. Chú thích lại nói đếm sự kiện riêng biệt. Đổi tên và chú thích. 40 là số khe có từ điển đường đi khác nhau, gồm cả thay đổi khả năng kết nối. Không gọi đó là 40 lần đổi tuyến của luồng đang truyền. |
| scripts/run_icisn_checks.py, dòng 494–498, 526–546 | Kiểm tra số lượng và mốc UTC trước khi zip, đối chiếu thêm visibility, capacity, cạnh và delay. Sau khi loại hợp gateway, so trực tiếp từng ma trận cầu giữa ba chế độ thay vì chỉ so tổng. |
| tests/test_icisn_revision.py | Ba test mới hữu ích. Nên bổ sung test nhỏ cho bootstrap 2 × 2 có tương tác biết trước, replay cạnh mới chỉ ready từ t+2 và trường hợp cache có đúng tên nhưng sai cấu hình. |

**Lưu ý bản 02 mục 6.** 11.830,49 → 11.882,99 Gbit là trung bình mỗi episode của lượt replay riêng. Bảng 1 dùng 11.812,2 Gbit cho lượt tham chiếu. Trong dữ liệu replay RH-MILP mesh, 9/10 trace tăng và một trace không đổi ở độ chính xác báo cáo. Mức tăng trung bình 52,5 Gbit không đo trực tiếp tác dụng của STOP trong RL. Từ “tổng” trong bản 02 nên đổi thành “trung bình mỗi episode”.

## 6. Đoạn kết đề xuất

> On synthetic meshes, explicit acquisition progress and readiness increased mean delivery by 1,292.1 Gbit when four supplementary inputs were withheld and by 236.0 Gbit when they were available. The latter estimate remained uncertain across training seeds. Graph PPO required less decision time than four-slot RH-MILP and delivered 84.4% of its volume. With an initially empty topology and acquisition delays of 40 or 50 s, a secondary capacity reward enabled the four-slot planner to initiate links that could mature after replanning. Across nine simulated orbital settings, the two MILP planners led in mean delivery among the six methods tested. The incremental benefit of graph message passing remained uncertain.

**Thứ tự chốt bài** — Thống nhất CI và chiều chênh lệch, chỉnh kết luận về preview và tương tác, tách tên đối chứng ở Hình 4, rồi rút gọn phần kết quả. Có thể thực hiện các sửa đổi này từ dữ liệu đã lưu. Chỉ ưu tiên thêm seed nếu muốn duy trì khẳng định mạnh về cơ chế thay thế giữa hai nhóm đặc trưng.
