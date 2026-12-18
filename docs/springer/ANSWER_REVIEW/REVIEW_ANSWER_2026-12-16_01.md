# Phản biện kế hoạch ANSWER_REVIEW_2026-12-16_01

**Đối tượng** — File kế hoạch ngày 16/12/2026, bản 17 giờ 52, đối chiếu với REVIEW_ICISN_2027_2026-12-16.md và mã nguồn hiện tại.

**Kết luận** — Kế hoạch đã trả lời đủ 10 mục ở mức đề xuất. Tôi đồng ý với hướng sửa bản thảo, nhưng đề nghị chỉnh thiết kế kiểm chứng trước khi chạy hàng loạt. Ba ưu tiên là đo tác động theo thời gian của việc ép matching cực đại, tách thay đổi gateway khỏi thay đổi nhu cầu và bảo đảm biến thể 2 × 2 dùng cùng mặt nạ khi huấn luyện, chọn checkpoint và đánh giá.

Tại thời điểm đọc, chưa có thư mục results/revision_20261216_icisn/. Bản 01 nên giữ tên “kế hoạch”. Chỉ chuyển một mục sang “đã xử lý” trong bản 02 khi có thay đổi cụ thể hoặc bằng chứng tương ứng. Không cần chạy mọi thí nghiệm để trả lời đủ 10 nhận xét.

## 1. Đánh giá từng phản hồi

| Mục gốc | Đánh giá | Điều kiện để khép lại |
|---|---|---|
| 1. Myopic và RH-MILP | Đồng ý | Ghi Myopic thấp hơn khoảng 0,21% về lượng truyền trung bình, kèm thời gian quyết định. Tránh tuyên bố tương đương thống kê. |
| 2. Công trình liên quan | Đồng ý có điều kiện | Đối chiếu nội dung có thể xác minh. Nêu rõ khác biệt về bài toán, mục tiêu và quyền chọn đường. |
| 3. Graph và MLP ở quy mô lớn | Ưu tiên cao | Ghép đúng từng seed và trace. Phân biệt tập 10 trace với tập 5 trace cũ trong Hình 4. |
| 4. Ma trận 2 × 2 | Cần chỉnh trước khi train | Khóa bốn cột, kiểm tra xuyên suốt vòng đời checkpoint và giới hạn diễn giải ở nhóm đặc trưng. |
| 5. Preview 4 khe | Có ích cho phân tích độ nhạy | Chỉ so Graph-4 với Graph-12 để đánh giá độ dài dự báo của actor. Graph-4 và RH-4 vẫn khác nội dung dự báo. |
| 6. Matching cực đại | Cần thiết kế lại | Đo trên hai quỹ đạo trạng thái ATP qua nhiều khe. Tách tác động tức thời khỏi tác động tích lũy. |
| 7. TLE và gateway | Cần thiết kế lại | Bảo vệ dữ liệu gốc, giữ mốc giờ ghép cặp, kiểm tra thay đổi nhu cầu và tránh gọi hai ngày liên tiếp là mẫu độc lập. |
| 8. Huấn luyện tại 40 giây | Có thể hoãn | Nếu chỉ dùng trọng số 20 giây, kết luận về chuyển giao ngoài điều kiện huấn luyện. Một lần train ở 40 giây chưa kiểm chứng được 50 giây. |
| 9. Ngân sách P95 | Có thể làm ngay ở hai bộ chính | So riêng thời gian quyết định và cả bước. Lọc theo P95 quan sát, không gọi là bảo đảm deadline. |
| 10. Điều kiện biên và hình | Đồng ý | Dùng d ≥ W cho liên kết mới khởi tạo ở đầu cửa sổ đầy đủ. Nếu còn H khe thực tế thì dùng d ≥ H. Sửa dẫn chiếu Duration và kiểm tra vị trí hình trên PDF. |

## 2. Ba điểm có thể làm sai kết luận thực nghiệm

### 2.1. Khối 1A.2 — Bổ sung cạnh ở một khe có thể tạo kết quả 0 theo thiết kế

Trong src/leo_graph_rl/atp.py, hàm transition xác định ready bằng lựa chọn hiện tại kết hợp với age ≥ d trước khi tăng tuổi. Ở cấu hình mặc định d = 2. Nếu cạnh vừa bổ sung chưa được giữ từ trước, nó chưa thể truyền ngay. Trường hợp hai matching chỉ khác các cạnh mới có thể cho cùng LP ở khe t dù từ t+2 trở đi lưu lượng khác nhau. Ngoại lệ cần đếm riêng là cạnh đã đủ tuổi từ trước và được bổ sung lại.

**Cách kiểm tra đề xuất**

1. Lưu chuỗi matching gốc của từng episode. Đếm số khe không cực đại, số cạnh được thêm và tuổi trước khi thêm. Ghi mẫu số riêng cho từng thuật toán và từng bộ dữ liệu.
2. Phát lại cùng chuỗi quyết định trên hai môi trường có trạng thái ban đầu giống nhau. Nhánh A dùng chuỗi gốc. Nhánh B hoàn tất từng matching bằng quy tắc cố định, chỉ thêm cạnh giữa hai cổng rảnh. Mỗi nhánh tự cập nhật tuổi, readiness và LP qua đủ 60 khe.
3. Báo cáo chênh lệch Gbit cả episode theo trace, số cạnh thêm đạt readiness và số khe có thay đổi đường đi. Khi A bằng 0, báo chênh lệch tuyệt đối và để tỷ lệ phần trăm trống.
4. Đây là phép đo tác động khi giữ cố định chuỗi quyết định nền. Để đánh giá bộ lập kế hoạch thích nghi, giải lại MILP trên trạng thái riêng của từng nhánh. Để kết luận về STOP của Graph PPO, cần một biến thể học được phép dừng sớm.

Nếu nghiệm không cực đại quá hiếm, báo mức độ xuất hiện và độ bao phủ của kiểm tra. Chưa thể suy ra ép matching cực đại luôn vô hại. Trong bảng mô tả miền hành động, thay “matching ≤ 2” bằng “mỗi LCT ghép tối đa một cạnh, mỗi vệ tinh có hai LCT, MILP được phép để trống cổng”.

### 2.2. Khối 1B.6 — Chuyển gateway làm đổi cả nhu cầu và có nguy cơ ghi đè dữ liệu

Trong src/leo_graph_rl/orbits.py, nhánh geo_hotspot đặt nhu cầu tại từng nguồn được chọn về 0. Khi đổi gateway, cùng một quỹ đạo có thể cho tổng nhu cầu và vị trí đích khác nhau. Khi đó ΔGbit bao gồm cả hiệu ứng thay đổi nhu cầu. Chỉ chia cho tổng nhu cầu vẫn chưa loại được thay đổi phân bố theo nút.

- Nếu mục tiêu là độ bền của cả kịch bản, giữ quy tắc hiện tại và ghi thêm tổng nhu cầu, tỷ lệ đáp ứng, ID gateway, số gateway thực tế và mức trùng giữa ba chế độ.
- Nếu mục tiêu là hiệu ứng riêng của vị trí nguồn, dùng cùng ma trận nhu cầu trong cả ba nhánh. Một cách kiểm soát là loại hợp các nút có thể làm nguồn trong ba nhánh khỏi tập đích của cả ba. Báo đây là kịch bản phụ có tập đích thu hẹp.
- Với slot0_degree, kiểm thử bằng hai trace giống hệt ở khe 0 nhưng khác tập cạnh tương lai. Kiểm tra cả xếp hạng và điều kiện không kề nhau. Test chỉ đổi trọng số tương lai trên cùng danh sách cạnh có thể bỏ sót lỗi.
- scripts/build_tle_dataset.py hiện cố định gateway_mode ở top_degree và xóa các tệp NPZ cũ trong thư mục split đầu ra trước khi sinh dữ liệu. Cần truyền chế độ đến from_tle, dùng thư mục riêng cho mỗi ngày và chế độ, kiểm tra đường dẫn trước khi chạy. Không dùng thư mục dữ liệu gốc làm đầu ra.
- Lịch giờ phụ thuộc tổng số cửa sổ train, val và test. Chuyển 16/6/10 thành 0/0/10 làm đổi giờ. Giữ cùng danh sách mốc UTC như ngày 01/12 hoặc giữ lịch 16/6/10 rồi lấy riêng phần test.
- Tốt nhất dùng đủ ba chế độ cho cả ngày gốc và hai ngày mới. Nếu chỉ chạy hai ngày mới, so sánh chế độ trong từng ngày rồi so sánh ngày dưới cùng chế độ. Cùng một bộ TLE lan truyền sang hai ngày tiếp theo chỉ chứng minh độ nhạy theo ngày trong mô phỏng.

### 2.3. Khối 1B.4 — Bốn biến bị loại phải có định nghĩa cố định

Bỏ lựa chọn mở “hoặc đối chiếu luôn cả nhóm history”. Ô mới phải tắt đúng previous, delay, price_observed và edge_load, giữ price và dual_potential. Delay là tham số thiết lập cố định trong bài thử 20 giây. Tên “bốn đặc trưng bổ sung” chính xác hơn “bốn biến lịch sử”. Giá trễ vẫn có thể chứa thông tin về readiness nên không gọi đây là loại bỏ toàn bộ trí nhớ.

Việc thêm cờ ở env.py chưa bảo đảm cấu hình đúng. Kiểm tra train.py ở bước tạo môi trường, validate, lưu checkpoint và evaluate.py ở play cùng bước đọc checkpoint. Một bài test hữu ích là lưu rồi nạp lại checkpoint và kiểm tra quan sát trên cùng trạng thái có tải và cờ quan sát khác 0. Không yêu cầu cả bốn giá trị phải thay đổi trên mọi khe vì một số giá trị ban đầu đã bằng 0.

Ký hiệu Yₐᵦ là Gbit của cùng một cặp seed và trace. a bật/tắt hai biến ATP trực tiếp, b bật/tắt bốn biến bổ sung. Quy ước 1 là bật.

| Đại lượng | Công thức |
|---|---|
| Hiệu ứng trung bình của hai biến trực tiếp | [(Y₁₁ − Y₀₁) + (Y₁₀ − Y₀₀)] / 2 |
| Hiệu ứng trung bình của bốn biến bổ sung | [(Y₁₁ − Y₁₀) + (Y₀₁ − Y₀₀)] / 2 |
| Tương tác theo hiệu của hai chênh lệch | (Y₁₁ − Y₀₁) − (Y₁₀ − Y₀₀) |

Kiểm tra cấu hình ba ô cũ, quy tắc chọn checkpoint, phiên bản quan sát và dữ liệu đánh giá trước khi ghép. Lấy mẫu lại hai trục seed và trace bằng cùng chỉ số cho cả bốn ô. Không lấy hiệu hai đầu mút CI đã tính riêng. Nếu có tương tác đáng kể về độ lớn, trình bày cả hai hiệu ứng có điều kiện. Mức tăng 10,1% hiện tại chỉ so Y₁₁ với Y₀₀.

## 3. Những kiểm tra giúp tiết kiệm công chạy

**Quy mô mạng.** scripts/run_paper_experiments.py dùng seed 50000 + i. Mở rộng lên 10 trace sẽ dùng lại năm trace ban đầu. Gọi đây là tập mở rộng. Hai kiến trúc cần 5 checkpoint mỗi loại, tổng cộng 10 checkpoint. Với bốn quy mô, dự kiến 400 dòng theo episode và 24.000 khe trước warm-up. Tại S = 16, kiểm tra có tái tạo được hai trung bình 9.965,4 và 9.633,5 Gbit trên cùng cấu hình. Nếu chỉ chạy lại hai mô hình học, giữ Hình 4 cũ có nhãn 5 trace và báo phép ghép cặp 10 trace riêng. make_lncs_figures.py hiện đọc scale_sweep.json cũ.

**Preview.** configs/dynamic_mesh.yaml xác nhận 12 khe. Hàm play có mặc định 3 nếu thiếu tham số. Lưu giá trị thực tế trong từng lượt train, validation và test. Một kiểm thử phân biệt ba trường hợp là cho cạnh chỉ khả kiến ở khe thứ tư trong 12 khe đầu. Tỷ lệ ở khe đầu lần lượt phải bằng 0, 1/4 và 1/12 cho cửa sổ 3, 4 và 12.

**Độ trễ.** p06_uniform_latency.json lưu số khe, trung bình và P95 đã tổng hợp. Muốn P99 cần dữ liệu từng khe mới. Lưu ID phương pháp, seed, trace, slot, thời gian quyết định và cả bước. Không lấy trung bình P95 của nhiều episode để thay cho P95 toàn bộ khe. Ví dụ trên mesh, RH-MILP có trung bình 207,05 ms nhưng P95 là 265,83 ms nên không đạt bộ lọc 250 ms. Graph PPO có P95 quyết định 4,63 ms và P95 cả bước 7,87 ms nên kết luận ở ngưỡng 5 ms phụ thuộc phạm vi đo. Nếu chỉ đo hai mô hình học ở mạng lớn, giới hạn kết luận trong hai phương pháp đó.

**Công trình liên quan.** [Tóm tắt IEEE của Wang và cộng sự](https://ieeexplore.ieee.org/document/10375570/) xác nhận cấu hình ba LISL cố định và một LISL động, mục tiêu liên quan đến năng lượng và độ trễ truyền thông. Compressed sensing giúp giảm lượng thông tin trạng thái cần xử lý. Tránh diễn đạt “tiết kiệm tín hiệu” hoặc khẳng định chi tiết về ATP và dự báo của bài đối chiếu khi chưa xác minh toàn văn.

## 4. Khối lượng công việc và thứ tự thực hiện

Năm config.json trong results/revision_20261215_091643/E01_mesh/no_atp_progress ghi khoảng 937–1.023 giây huấn luyện mỗi seed. Với tốc độ tương tự, hai biến thể bắt buộc × năm seed cần khoảng 156–171 phút nếu chạy nối tiếp, chưa tính sinh dữ liệu và đánh giá. Mốc 60–90 phút của khối 1B phụ thuộc vào khả năng chạy song song và tài nguyên thực tế. Tách phép đo thời gian khỏi huấn luyện như kế hoạch đã nêu.

**Thứ tự tôi đề xuất**

1. Khép mục 1, 2, 10 và lập bảng P95 từ dữ liệu sẵn có. Chốt luận điểm chính là điều kiện để giữ hay đổi liên kết dưới ATP.
2. Ưu tiên mục 3 và 4 để trả lời vì sao dùng GNN và nhóm đầu vào nào có ích. Kiểm tra một seed cùng một trace trước khi mở rộng đủ năm seed.
3. Chạy mục 6 và 7 sau khi sửa thiết kế. Mục 5 là phân tích độ nhạy bổ sung. Giữ mục 8 tùy chọn nếu không tuyên bố nguyên nhân vật lý.
4. Trong bài 10 trang, chỉ đưa kết quả trực tiếp thay đổi kết luận. Giữ chi tiết còn lại ở bản phản hồi và tệp kết quả. Không dùng số lượng thí nghiệm làm tiêu chí duy nhất để chốt bài.

**Mẫu cho bản phản hồi 02** — Mỗi mục ghi nhận xét gốc, thay đổi đã thực hiện, trang và đoạn, tệp dữ liệu, kết quả định lượng cùng giới hạn còn lại. Với mục không chạy thêm, ghi rõ đã thu hẹp câu kết luận nào. Đây là cách phân biệt một phản hồi khoa học hoàn chỉnh với danh sách công việc.

**Phạm vi** — Đã đọc toàn bộ kế hoạch 01, đối chiếu mã và dữ liệu có sẵn cùng tóm tắt IEEE. Chưa chạy huấn luyện, kiểm thử hoặc mô phỏng mới. Không chỉnh sửa kế hoạch gốc, bản thảo hay mã nguồn.
