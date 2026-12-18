# Phản biện bản Springer LNCS — 15/12/2026

**Bản đọc** — `docs/springer/main.tex`, bản 23 giờ 44, 226 dòng. Các số dòng dưới đây trỏ tới bản này.

**Bài báo** — Learning to Schedule Laser Inter-Satellite Links under Acquisition Delays in Dynamic LEO Networks

**Khuyến nghị nếu nộp ngay** — Borderline, nghiêng về Weak Reject nếu hội nghị yêu cầu chứng minh đóng góp mới về phương pháp truyền thông quang. Bài có kết quả thực nghiệm đáng công bố về lập lịch mạng. Hai điểm ảnh hưởng mạnh nhất đến quyết định là mô tả chưa đủ để tái lập đối chứng MILP và khoảng cách giữa mô hình TLE với cách người đọc có thể hiểu về mạng quang thực tế. Phần lớn có thể xử lý bằng dữ liệu và mã hiện có.

## 1. Kết quả nào thực sự thuyết phục?

- **Trên mesh**, mô hình đầy đủ chuyển được nhiều hơn 10,1% so với biến thể bỏ đồng thời sáu đầu vào. Phép tính 913,3 / 9.052,1 là đúng. Khoảng tin cậy hai chiều 95% của chênh lệch là [92,4, 1.939,2] Gbit. Đây là bằng chứng tốt nhất cho thiết kế trạng thái, nhưng độ lớn hiệu ứng còn bất định.
- **Về thời gian lập kế hoạch**, phương trình (2) và điều kiện W ≥ d + 1 nhất quán. Với khe 10 giây, W = 4 vẫn dành được một khe truyền cho liên kết mới khi ATP bằng 30 giây. Ở 40 và 50 giây, liên kết phải chờ sang các lần lập kế hoạch sau. Đây là cơ chế vật lý rõ nhất của bài.
- **Về chi phí tính toán**, số liệu gốc cho tỷ số RH-MILP/Graph PPO trên mesh bằng 53,25 khi chỉ đo quyết định và 31,59 khi tính cả bước môi trường. Abstract làm tròn hợp lý. Tỷ lệ khối lượng truyền 84,4% cũng đúng. Bài đã phân biệt hai lần đo ở dòng 134.
- **Về kiến trúc**, khoảng tin cậy Graph PPO trừ Local MLP chứa 0 ở cả hai bộ dữ liệu. Kết luận thận trọng ở dòng 186 là hợp lý. Không có cơ sở kết luận hai phương pháp tương đương hoặc GNN vượt trội một cách nhất quán.

**Thông điệp nên đặt ở trung tâm** — Khi thời gian ATP chiếm nhiều khe, giá trị của thông tin lịch sử và khả năng nhìn trước phụ thuộc vào môi trường. Bài thuyết phục nhất khi trình bày được điều kiện mà mỗi phương pháp có lợi.

## 2. Những vấn đề chính cần giải quyết trước khi nộp

### 2.1. Myopic MILP và RH-MILP khác nhau ở nhiều điều kiện

**Vị trí** — Dòng 79, 132, 151–152 và 184. Đối chiếu `src/leo_graph_rl/milp.py`, dòng 354–395.

Cụm “Myopic MILP (1-slot)” dễ khiến người đọc hiểu đây là RH-MILP với W = 1. Trong mã, Myopic đặt `ignore_atp=True` khi tối ưu rồi chịu ATP khi đánh giá trong môi trường chung. RH-MILP mô hình hóa ATP ngay khi tối ưu. Giới hạn thời gian mặc định tương ứng là 150 và 250 ms. Cả hai dùng luồng đa đường nội bộ, sau đó được đánh giá qua cùng LP đường cố định.

**Hệ quả** — Chênh lệch giữa hai hàng trong Bảng 1 không đo riêng tác dụng của việc kéo dài cửa sổ. Để phân tích tác động của W, ưu tiên phép so sánh W = 4 và W = 6 có cùng mô hình ATP và ngân sách thời gian.

**Cần bổ sung** — Một đoạn mô tả mục tiêu MILP, trạng thái đầu cửa sổ, dự báo được dùng, cách chọn hành động đầu tiên và cách áp dụng ATP khi đánh giá. Nêu rõ Myopic bỏ qua ATP ở bước tối ưu. Nếu giữ kết luận mô tả hiện tại, chưa cần chạy thêm W = 1.

### 2.2. Vì sao bộ lập kế hoạch vẫn khởi tạo liên kết khi chưa thể truyền?

**Vị trí** — Dòng 79 và 198. Đối chiếu `milp.py`, dòng 108–114.

Tại 40 và 50 giây, W = 4 vẫn tạo trung bình 119,2 và 125,0 lượt khởi tạo mỗi episode. Điều này phù hợp với phương trình (2). Tuy nhiên, mã còn cộng vào mục tiêu một phần thưởng nhỏ tỷ lệ với dung lượng liên kết được chọn, hệ số 10⁻⁶ và nhân 1,5 cho liên kết đã giữ ở bước đầu. Vì vậy, khi nhiều phương án có cùng lưu lượng trong cửa sổ, việc chọn thêm liên kết vẫn có thể được ưu tiên.

**Cần sửa** — Công bố thành phần phụ này cạnh mô tả MILP. Phân biệt khả năng khởi tạo, khả năng thấy payload trong cửa sổ và lợi ích thực tế sau khi lập kế hoạch lại. Không suy ra bộ giải đã dự đoán được lợi ích ngoài cửa sổ. Cũng chưa thể quy toàn bộ số lượt khởi tạo cho phần thưởng nhỏ khi chưa có phép thử tắt nó.

### 2.3. Mô hình FSO và gateway chưa đủ rõ để tái lập

**Vị trí** — Dòng 54–55, 60, 73 và 130. Đối chiếu `src/leo_graph_rl/orbits.py`, hàm `fso_gaussian_capacity_gbps` và nhánh `top_degree`.

“Gaussian FSO outage rates” mơ hồ giữa tốc độ truyền ứng với ngưỡng outage và quá trình mất liên kết ngẫu nhiên. Hàm trong mã tính cận dưới tốc độ theo khoảng cách, độ lệch hướng và xác suất outage mục tiêu. Với cùng tham số và khoảng cách, hàm trả về cùng tốc độ. Người đọc cần phân biệt đại lượng này với mất khả kiến và thời gian chờ ATP.

Trong chế độ chọn gateway theo độ khả kiến, mã xếp hạng vệ tinh theo tổng khả kiến liên kết trong cả cửa sổ và ưu tiên các vệ tinh không kề nhau. Nguồn cấp được gán cho vệ tinh đã chọn. Hình 1 có thể khiến độc giả tưởng mô phỏng cả liên kết từ trạm mặt đất, quá trình handover và suy hao feeder.

**Cần bổ sung** — Nêu quy tắc chuyển khoảng cách thành tốc độ, các tham số quang chính, xác suất outage mục tiêu, ý nghĩa góc 60°, nguồn và epoch của TLE. Mô tả gateway là cách gán nguồn lưu lượng ở mức mạng. Phân biệt thông tin dùng để tạo kịch bản trước mô phỏng với thông tin cấp cho chính sách ở từng khe. Nêu giả định dung lượng đối xứng theo từng chiều và hai đầu cuối trên mỗi vệ tinh.

### 2.4. Cần giải thích cơ chế bằng đối chứng mạnh hơn

**Vị trí** — Bảng 1–2 và dòng 184–188.

Trên mesh, Graph PPO có tỷ lệ chờ ATP 14,0%, cao hơn Grid 10,1%, nhưng lượng dữ liệu trung bình vẫn cao hơn. RH-MILP chờ tới 32,0% mà có lượng truyền cao nhất trong bảng. Trên TLE, Grid chờ 4,2% trong khi Myopic chờ 5,4% và chuyển được nhiều dữ liệu hơn đáng kể. Vì vậy, tỷ lệ chờ thấp không đủ để dự đoán hiệu quả. Một liên kết chỉ có ích khi nó tạo được đường đi đáp ứng nhu cầu.

**Cần sửa** — Đưa một cặp so sánh trên vào phần thảo luận thay cho chuỗi số P95. Dùng cách diễn đạt giả thuyết đối với lợi ích của kết nối đúng vị trí vì bảng chưa đo trực tiếp nguyên nhân. Nêu thêm rằng trên TLE, Local MLP có trung bình nhỉnh hơn Graph PPO và ra quyết định nhanh hơn. Lý do dùng GNN cần dựa vào bằng chứng bổ sung, chẳng hạn xu hướng chuyển sang mạng lớn ở Hình 4, kèm giới hạn năm trace mỗi kích thước.

### 2.5. Phép loại bỏ đặc trưng có giao nhau

**Vị trí** — Dòng 83, 132 và 186. Đối chiếu `src/leo_graph_rl/env.py`, dòng 182–203 và 249.

Hai nhóm “ATP/recent-use” và “congestion feedback” cùng loại cờ quan sát giá và tải trễ. Cờ quan sát giá được gán bằng trạng thái sẵn sàng của liên kết ở khe trước. Biến thể bỏ age/readiness vẫn giữ cờ này cùng lựa chọn trước đó. Chính sách vì thế vẫn nhận tín hiệu gián tiếp về lịch sử ATP. Ngoài ra, độ trễ thiết lập là hằng số trong thí nghiệm mặc định.

**Cần sửa** — Gọi phép thử hẹp là loại bỏ hai đầu vào trực tiếp. Nêu rõ nhóm đặc trưng chồng lấn, tránh cộng các hiệu ứng hoặc diễn giải 10,1% là lợi ích riêng của việc biết thời gian ATP. Nếu mục tiêu là đánh giá cả nhóm đầu vào, kết quả hiện có đủ để báo cáo.

### 2.6. Giới hạn thống kê và khả năng khái quát

**Vị trí** — Dòng 130–134, 138, 162, 194 và 207.

- Mười cửa sổ TLE nằm xen kẽ trong cùng một ngày. Khoảng tin cậy theo seed và cửa sổ chưa phản ánh biến thiên giữa các ngày quỹ đạo. Giới hạn kết luận ở các cửa sổ đã khảo sát.
- Chú thích Bảng 1 nên ghi rõ trung bình và SD trên năm seed huấn luyện áp dụng cho các hàng neural. Nêu cách tổng hợp các hàng đối chứng chỉ có một giá trị.
- Định nghĩa một lượt thắng ở Bảng 2 là so sánh trên một trace sau khi tổng hợp seed. Mô tả cách lấy mẫu lại hai trục và trường hợp seed độc lập. Các khoảng 95% riêng lẻ cần được hiểu theo từng phép so sánh, nhất là khi chọn kết quả nổi bật trong nhiều ablation.
- Chú thích Hình 3 đã phân biệt đúng CI theo trace. Nên thêm rằng các mô hình học được huấn luyện tại 20 giây rồi giữ nguyên trọng số khi quét ATP. Việc đảo thứ hạng tại 40–50 giây chỉ mô tả các trung bình quan sát.
- Hình 4 dùng bộ đo riêng. Tại S = 16, dữ liệu quét cho Graph PPO khoảng 9.705,1 Gbit và 3,18 ms, khác 9.965,4 Gbit và 3,89 ms ở Bảng 1. Đây chưa phải mâu thuẫn vì số trace và quy trình đo khác nhau. Ghi ngay trong chú thích để người đọc không ghép các số thành một thử nghiệm.

## 3. Lập luận toán học và khả năng tái lập thuật toán

| Vị trí | Nhận xét và đề xuất |
|---|---|
| Dòng 60–70, phương trình (3) | Định nghĩa đường dùng trong điểm nghẽn chiếu P_SP, cách chọn khi có nhiều đường đồng chi phí và cách lấy tải cho một cặp có nhiều liên kết. Phân biệt giá đối ngẫu của LP với điểm heuristic cho cạnh chưa hoạt động. |
| Dòng 73–79, phương trình (4) | Mục tiêu đánh giá hữu hạn không chiết khấu khác mục tiêu huấn luyện có chiết khấu và bootstrap. Nêu rõ mục tiêu huấn luyện là đại diện gần đúng. Định nghĩa quan sát o_t là phần thông tin cung cấp cho actor. |
| Dòng 75, 109–120 | Phân biệt sampling khi huấn luyện với chọn tất định khi đánh giá. Hàm play trong evaluate.py gọi deterministic=True. Xác suất chuỗi trong PPO phụ thuộc thứ tự sinh cạnh, trong khi nhiều chuỗi có thể cho cùng matching. |
| Dòng 85 và 99 | “do not saturate actor gradient clipping” là phát biểu mạnh về cơ chế. Nêu trực tiếp actor và critic có tham số và clipping riêng. Giải thích cách kết hợp embedding từng cạnh với pooling toàn đồ thị để sinh logit, query và key riêng cho cạnh. |
| Dòng 114–125 | Định nghĩa BC là behavioral cloning, PPO là proximal policy optimization và GAE là generalized advantage estimation khi xuất hiện lần đầu. Diễn giải loss BC là âm log tổng xác suất của các cạnh đích còn lại ở từng bước. |
| Dòng 132 | Nêu ngắn gọn quy tắc của Persistence, ATP lookahead và Duration. Cho biết DuJo được điều chỉnh thế nào để dùng cùng bộ đánh giá đường cố định. |

## 4. Lời văn và trình bày Springer

- **Abstract, dòng 25** — Kết quả đã chính xác nhưng quá nhiều số trước khi người đọc biết chính sách hoạt động thế nào. Thêm một câu về cách phối hợp lịch sử ATP, dự báo khả kiến và bộ giải mã có mặt nạ. Giữ 10,1%, 84,4% và một tỷ số thời gian. Để các mốc mili giây và tỷ số thứ hai ở Results.
- **Introduction, dòng 30–34** — Đổi “removes an active route” thành “breaks an active link and may disrupt routes that use it”. Một cạnh có thể đang sẵn sàng nhưng không mang lưu lượng. Làm rõ LP đánh giá mọi phương pháp, còn phản hồi trễ chỉ được dùng ở các phương pháp có đầu vào tương ứng.
- **Results, dòng 184–198** — Đây là phần nặng số liệu nhất. Tách đoạn về W = 4 và W = 6 khỏi đoạn Graph PPO đổi thứ hạng. Dùng “delivered volume” cho Gbit mỗi episode, “rate” cho Gbit/s và “decision latency” cho thời gian ra quyết định. Ghi rõ mẫu số khi nói giảm phần trăm.
- **Conclusion, dòng 210** — Câu đầu nối hai đối chứng khác nhau bằng “while cutting”, khiến người đọc dễ gán tác dụng tăng tốc cho nhóm đặc trưng. Tách thành hai câu độc lập.

> On synthetic meshes, the full policy delivered more traffic than the variant without acquisition and recent-use features. Compared with four-slot RH-MILP, it reduced mean decision time at the cost of lower delivered volume.

- **Định dạng** — Bản này đã dùng lớp llncs. Log hiện có ghi 10 trang và không thấy cảnh báo overfull. Không suy ra giới hạn trang từ tên bản thảo cũ. Hai bảng dùng scriptsize, nên ưu tiên rút gọn cột nếu khó đọc. Đường dẫn hình trỏ ra ngoài thư mục springer, vì vậy cần đóng gói hình đúng phiên bản khi chuyển dự án. Đây là nhận xét từ nguồn và log có sẵn, chưa kiểm tra trực quan từng trang PDF.

## 5. Có cần chạy lại không?

**Chưa cần huấn luyện lại để bảo vệ kết luận hẹp hiện tại.** Ưu tiên mô tả đúng MILP, kênh FSO, gateway và phép loại bỏ đặc trưng. Sau đó rút bớt số trong lời văn để dành chỗ cho cơ chế vật lý.

| Nếu muốn đưa ra kết luận mạnh hơn | Thử nghiệm nên bổ sung |
|---|---|
| Giải thích vì sao W = 4 khởi tạo nhiều liên kết khi chưa thấy payload | Chạy cùng trace ở 40 và 50 giây với thành phần thưởng phụ bật và tắt. Báo cáo số lần khởi tạo, số liên kết đạt trạng thái sẵn sàng và lượng truyền. |
| Quy sự suy giảm tại 30 giây cho giới hạn thời gian giải | Quét cùng ngân sách cho W = 4 và W = 6, ghi tỷ lệ chạm giới hạn, gap và lượng truyền. |
| Tách ảnh hưởng của ATP dài khỏi thay đổi phân phối | So sánh checkpoint huấn luyện ở 20 giây với mô hình huấn luyện tại 40 và 50 giây trên cùng tập kiểm thử. |
| Khái quát ra ngoài ngày quỹ đạo khảo sát | Dùng nhiều ngày độc lập, tách theo ngày và giữ nguyên quy tắc chọn checkpoint. |

**Thử nghiệm ưu tiên nếu chỉ đủ thời gian cho một việc** — Kiểm tra thành phần thưởng phụ của RH-MILP ở 40 và 50 giây. Phép thử này trực tiếp giải đáp điểm dễ bị phản biện nhất của Hình 3 và không cần huấn luyện lại mạng.

## Phạm vi kiểm tra

Đã đọc toàn bộ main.tex, đối chiếu có chọn lọc với mã môi trường, định tuyến và lập lịch, dữ liệu E06, scale_sweep.json, review_checks/p06_uniform_latency.json và main.log. Chưa chạy lại mô phỏng, tái tạo toàn bộ CI hay xác minh độc lập từng tài liệu tham khảo. Đây là báo cáo phản biện riêng, không thay đổi bản thảo.
