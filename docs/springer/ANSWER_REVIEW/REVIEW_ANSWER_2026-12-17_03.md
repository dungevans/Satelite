# Phản biện ANSWER_REVIEW 03 — 17/12/2026

Đối tượng gồm [phản hồi 03](ANSWER_REVIEW_2026-12-17_03.md) lúc 00 giờ 44, [bản thảo](../main.tex) và [PDF](../main.pdf) lúc 00 giờ 39, các hàm kiểm chứng trong scripts/run_icisn_checks.py và kết quả lưu trong results/. Đối chiếu với [phản biện 02](REVIEW_ANSWER_2026-12-17_02.md).

## 1. Kết luận

**Nghiêng về Weak Accept cho bài nghiên cứu lập lịch mạng.** Bảng 3 là thay đổi giá trị nhất. Người đọc có thể thấy cùng một thao tác bật hai biến tiến độ ATP mang lại mức tăng trung bình 1.292,1 Gbit khi thiếu bốn tín hiệu phụ và 236,0 Gbit khi đã có chúng. Khoảng tin cậy của trường hợp thứ hai chứa 0. Đây là phát hiện nên đặt ở trung tâm bài.

Bản 03 đã xử lý phần lớn phản biện 02. Tôi chưa đồng ý với cụm “đóng toàn bộ” vì còn hai điểm có thể khiến người đọc hiểu sai kết quả và một lỗ hổng kiểm tra nguồn gốc dữ liệu đã tái hiện được. Chưa thấy bằng chứng các số liệu hiện tại bị sai vì lỗ hổng này.

## 2. Kiểm tra độc lập

- Chạy lại pytest trên toàn dự án, 65/65 test đạt. Trong đó có sáu test thuộc tests/test_icisn_revision.py.
- Nạp và kiểm tra đủ 20 best_model.pt của bốn ô, năm seed mỗi ô. Phiên bản quan sát, seed, các cờ che đặc trưng và preview qua kiểm tra của bản 03.
- Đọc CSV của bốn ô rồi chạy lại compute_2x2_bootstrap với 50.000 lần lấy mẫu, seed 0. Toàn bộ trường effects khớp mesh_2x2_summary.json. Đây là kiểm tra tái lập từ dữ liệu đã lưu bằng hàm hiện tại.
- Tính thêm năm lần bỏ từng seed cho cả hai cách bootstrap. Thử hai trường hợp cố ý cung cấp sai thông tin cho hàm kiểm tra cache, chỉ đọc dữ liệu sẵn có.
- PDF có 10 trang, 38/38 font nhúng. Log hiện tại không có cảnh báo đã dò. Kiểm tra trực quan riêng trang 8–9 cho thấy Bảng 2–3 và Hình 3–4 đúng vị trí nêu trong bản 03. Chưa kiểm tra lại trực quan toàn bộ 10 trang, chưa biên dịch lại, huấn luyện lại hay chạy lại các bộ MILP/TLE.

## 3. Hai điểm khoa học cần sửa trước khi nộp

### A. Con số 3/5 phải gắn với đúng cách lấy mẫu

Mục 5.1 chọn lấy mẫu seed độc lập làm phương pháp chính. Mục 5.2 và phản hồi P0.4 ghi CI tương tác chứa 0 trong 3/5 lần bỏ seed nhưng không nói rõ đây là phân tích dùng chung seed từ bản 02. Khi bỏ cùng nhãn seed ở cả bốn ô, sau đó lấy mẫu lại các seed còn lại theo từng quy ước, hai kết quả khác nhau.

| Seed bỏ khỏi cả bốn ô | CI 95% tương tác, lấy mẫu độc lập (Gbit) | CI 95% tương tác, dùng chung seed (Gbit) |
|---|---:|---:|
| Không bỏ | [−2.183,9 đến −25,3] | [−2.441,3 đến −55,8] |
| 2026 | [−2.582,2 đến −92,0] | [−2.900,7 đến −48,6] |
| 2027 | [−2.651,5 đến −183,0] | [−2.919,5 đến −198,4] |
| 2028 | [−2.490,4 đến −26,3] | [−2.880,7 đến 56,3] |
| 2029 | [−1.186,7 đến 390,8] | [−964,4 đến 128,3] |
| 2030 | [−2.418,8 đến 158,6] | [−2.849,5 đến 94,5] |

Hiệu ứng chính ATP có cận dưới dương ở cả năm lần bỏ seed theo cả hai cách. Với tương tác, kết quả 2/5 và 3/5 khác nhau ở lần bỏ 2028. Giữ cả năm seed trong kết quả chính. Tránh quy toàn bộ sự nhạy cảm cho seed 2029. Cùng nhãn seed có thể tạo một số yếu tố ngẫu nhiên chung dù các quỹ đạo học phân kỳ. Nên mô tả đây là lựa chọn cách lấy mẫu và báo độ nhạy.

**Câu đề xuất cho mục 5.2**

> After omitting each seed label in turn from all four cells, the 95% intervals for the direct-ATP main effect remained positive. Interaction intervals included zero in two of five omissions under independent seed resampling and three of five under shared seed resampling.

Nên lưu riêng bảng này trong kết quả kiểm chứng vì hàm compute_2x2_bootstrap hiện trả về các tương phản của ma trận đầu vào, còn quy trình bỏ từng seed cần được gọi riêng.

### B. Conclusion vẫn quy nguyên nhân cho giới hạn thời gian

Câu “time limits hurt 30 s” mạnh hơn bằng chứng. Tại 30 giây, W = 6 cho 9.342,6 Gbit so với 10.262,2 Gbit của W = 4. Bộ giải W = 6 chạm giới hạn 459/600 lần. Thí nghiệm chưa thay đổi riêng ngân sách thời gian trong cùng cấu hình W = 6 để định lượng ảnh hưởng nhân quả. Sửa cả P0.5 trong phản hồi 03.

> At a 30 s acquisition delay, the six-slot planner delivered less traffic than the four-slot planner and reached the 250 ms time limit in 459 of 600 decisions.

Điều kiện d ≥ Wₜ và việc giới hạn kết luận về tie-break ở HiGHS với mạng khởi tạo rỗng đã hợp lý. Không cần chạy thêm nếu chỉ mô tả điều quan sát được.

## 4. Review code — hai phép thử sai cấu hình vẫn được chấp nhận

Tôi không tìm thấy eval_meta.json hoặc suite_meta.json trong results/revision_20261216_icisn tại thời điểm kiểm tra. Hai hàm chỉ kiểm tra metadata khi tệp đã tồn tại. Vì vậy, với dữ liệu hiện hữu tôi tái hiện được các trường hợp sau.

| Hàm | Đầu vào cố ý sai | Kết quả |
|---|---|---|
| _validate_cached_eval_csv, dòng 525–568 | CSV của Y10 seed 2026, nhưng truyền checkpoint Graph-4 seed 2026, preview 4 và các cờ đều tắt | True |
| _validate_cached_tle_suite, dòng 587–624 | Thư mục 2026-12-01_top_degree nhưng yêu cầu ngày 03/12 và chế độ slot0_degree | True |

Đây là lỗi kiểm tra điều kiện tái sử dụng dữ liệu. Hai kiểm tra âm tính trên không chứng minh lần chạy gốc đã dùng nhầm file. Phần xác minh checkpoint riêng, kiểm tra kích thước và đối chiếu giữa các chế độ vẫn có ích.

**Cách sửa đề nghị**

1. Khi thiếu metadata, trả về trạng thái “chưa xác minh”. Cho phép đọc dữ liệu cũ để phân tích, nhưng không tự động bỏ qua lần đánh giá mới. Không tạo metadata từ cấu hình người gọi rồi mặc nhiên xem đó là nguồn gốc của CSV cũ.
2. Sửa đồng thời nhánh xử lý khi xác minh thất bại. cmd_tle_robustness hiện gọi build_suite với overwrite=True khi cache không hợp lệ. Nếu chỉ đổi hàm kiểm tra thành False, một lần chạy thông thường có thể thay thế dữ liệu cũ. Nên dừng với thông báo rõ hoặc ghi sang thư mục mới, chỉ thay thế dữ liệu khi người chạy chủ động chọn.
3. Kiểm tra cả best_model.pt trước khi bỏ qua huấn luyện. _train_one đang xác minh model.pt nhưng chỉ kiểm tra sự tồn tại của best_model.pt. So thêm cấu hình huấn luyện và mã băm dữ liệu đầu vào. Với CSV, so đúng tập ID mong đợi và dấu vết checkpoint.
4. Thêm hai test sử dụng dữ liệu tạm theo các tình huống trên, kèm kiểm tra dữ liệu cũ còn nguyên sau khi thất bại. Test hiện có kiểm tra checkpoint và _load_seed_matrix, chưa bao phủ hai hàm vừa tái hiện lỗi.
5. Trong test_build_tle_overwrite_guard_and_cache_validation, chuỗi “dup_trace” chỉ được tạo một lần. Test hiện có thể đạt vì thứ tự ID khác nhau giữa các seed. Để kiểm tra trùng ID thật sự, đặt dòng cuối thành t_0 ở mọi seed và kiểm tra thông báo lỗi đúng nguyên nhân.

Bảo vệ ghi đè khi gọi trực tiếp build_suite đã được bổ sung đúng hướng. Hàm replay và tên chỉ số edge-slot rõ hơn. Phần trả lời 03 nên đổi “đóng toàn bộ an toàn mã nguồn” thành mô tả cụ thể những kiểm tra đã chạy và giới hạn đối với dữ liệu cũ.

## 5. Những chỉnh sửa cuối về diễn đạt và bố cục

| Vị trí | Nhận xét và phương án |
|---|---|
| Abstract, trang 1 | “the full policy delivered ... than removing” so sánh chính sách với một hành động. Dùng “The full policy delivered 10.1% more traffic than the variant without all six inputs.” Có thể bỏ cả câu này khỏi Abstract để tập trung vào kết quả có điều kiện và đưa 10,1% về Bảng 2. |
| Abstract và mục 5.2 | “53.2× lower” dễ đọc nhầm. Viết “RH-MILP took 53.2 times as long per decision as Graph PPO on the mesh.” |
| Trang 7–8 | “GNN viable, not superior” có thể bị hiểu thành đã bác bỏ ưu thế. Dùng “The two-way intervals did not establish a delivery advantage for Graph PPO over Local MLP.” |
| Trang 8 | “40 shortest-path dict changes” vẫn là ngôn ngữ mã nguồn. Dùng “The set of reachable pairs or their selected paths differed in 40 of 600 slots.” |
| Trang 8–9 | Hai hình ngắt câu ngay sau “−2.5% at”. Hình 3 chỉ rộng 0,50 dòng nên chú giải nhỏ. Kết thúc đoạn trước cụm hình hoặc chuyển cả câu sang trang 9. Giảm các số lặp lại để dành chiều rộng cho Hình 3. |
| Bản 03, P0.1 và P0.4 | Bảng 2–3 ở trang 8, phần phân tích bắt đầu trang 7. Nên dẫn theo số mục và số bảng để tránh sai khi dàn lại. |

**Cách viết ngắn cho Abstract**

> We study when a scheduler should retain an established laser link or switch to a new neighbor under multi-slot acquisition delays. On ten synthetic mesh traces, adding acquisition age and readiness increased mean delivery by 1,292.1 Gbit when four supplementary inputs were withheld. With those inputs available, the estimated increase was 236.0 Gbit and its confidence interval included zero. Graph PPO delivered 84.4% of the four-slot planner’s volume on the mesh. Across nine simulated orbital settings, the two mixed-integer planners achieved the highest mean volumes among the six methods evaluated.

Đây là đoạn gợi ý rút gọn cho phần động cơ và kết quả. Khi tích hợp, giữ câu giới thiệu actor và decoder hiện có để làm rõ phương pháp.

## 6. Khuyến nghị chốt bản

Sửa hai câu khoa học ở mục 3 và kiểm tra lại cách diễn đạt trong Abstract trước khi gửi. Xử lý kiểm tra cache trước khi chạy lại hoặc phát hành mã tái lập. Chưa có lý do từ lần rà soát này để train lại toàn bộ mô hình. Nếu cần xác minh nguồn gốc CSV cũ, ưu tiên chạy lại suy luận từ checkpoint đã kiểm tra trong thư mục mới và đối chiếu từng trace.
