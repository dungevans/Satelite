# Phản biện main.pdf — bản Springer ngày 16/12/2026

**Bản đọc** — Learning to Schedule Laser Inter-Satellite Links under Acquisition Delays in Dynamic LEO Networks, 10 trang, bản 00 giờ 17. Số trang dưới đây theo PDF.

**Đánh giá tham khảo** — Nghiêng về **Weak Accept** tại hội nghị về thuật toán lập lịch và mô phỏng mạng vệ tinh, sau khi làm rõ các điểm ở mục 2. Nếu đóng góp được định vị là chứng minh ưu thế của GNN, bằng chứng hiện có chưa đủ. Tôi đánh giá cao nhất thí nghiệm ở trang 9 vì nó giải thích được một kết quả tưởng như nghịch lý về thời gian thu nhận liên kết.

## 1. Những điểm đã thuyết phục

- **Trang 1–2.** Ví dụ chuyển đầu cuối đang phục vụ lưu lượng dẫn tự nhiên đến mô hình thời gian chờ. Abstract đã giới thiệu phương pháp trước khi báo cáo kết quả. Hai tỷ lệ 10,1% và 84,4% dùng đúng đối chứng. Mức tăng 10,1% áp dụng cho so sánh với biến thể bỏ cả nhóm đầu vào trên mesh.
- **Trang 2–4.** Phương trình (2) nhất quán với ngưỡng W ≥ d + 1. Với khe 10 giây và W = 4, liên kết mới cần 30 giây để thu nhận vẫn có thể truyền ở khe thứ tư. Phần mô hình đã tách được định tuyến đa đường nội bộ của MILP và phép đánh giá đường cố định chung.
- **Trang 6–8.** Mô tả kênh FSO, cách chọn gateway, giới hạn của TLE một ngày và sự khác biệt giữa Myopic với RH-MILP đã rõ hơn bản trước. Tỷ số 53,2 lần chỉ áp dụng cho thời gian ra quyết định trên mesh. Bài đã phân biệt với thời gian cả bước mô phỏng.
- **Trang 7–9.** Điểm đáng giữ là đối chiếu tỷ lệ chờ ATP với lượng dữ liệu truyền. Trên mesh, RH-MILP chờ 32,0% số khe liên kết được chọn nhưng vẫn chuyển được nhiều dữ liệu hơn Graph PPO với 14,0%. Một liên kết sẵn sàng chỉ có giá trị khi nó hỗ trợ đường đi có nhu cầu.

## 2. Bốn vấn đề ảnh hưởng trực tiếp đến kết luận

### Ưu tiên 1 — Trang 8–9, ý nghĩa của nghiệm 0 Gbit

Khi W = 4 và ATP bằng 40 hoặc 50 giây, mọi liên kết mới đều chưa thể truyền trong cửa sổ hiện tại. Nếu bắt đầu với mạng rỗng và bỏ phần thưởng phụ, phương án để trống lẫn phương án bắt đầu thu nhận đều có thể cho cùng giá trị mục tiêu lưu lượng bằng 0. Nếu bộ giải tiếp tục chọn phương án rỗng, hệ thống sẽ không tích lũy được tiến độ ATP.

Đối chiếu với milp_tiebreak_check.json cho thấy các số trong PDF phù hợp với kết quả đã lưu.

| ATP | Số lần khởi tạo trung bình khi tắt / bật | Số lần đạt sẵn sàng khi bật | Gbit mỗi episode khi tắt / bật |
|---|---:|---:|---:|
| 40 giây | 0 / 119,2 | 73,8 | 0 / 6.080,9 |
| 50 giây | 0 / 125,0 | 63,9 | 0 / 4.775,7 |

**Cần sửa cách diễn giải.** Cụm “confirmed this mechanism” nên giới hạn ở cấu hình HiGHS, điều kiện khởi tạo và các trace đã thử. Điều kiện W ≥ d + 1 là hệ quả của mô hình. Kết quả 0 Gbit khi tắt thưởng là lựa chọn nghiệm quan sát được. Một bộ giải khác có thể chọn một matching khác cùng giá trị mục tiêu. Hệ số nhỏ cộng vào mục tiêu cũng chưa bảo đảm tối ưu từ điển tuyệt đối.

**Câu gợi ý cho trang 9**

> With an initially empty topology and no secondary capacity reward, HiGHS selected no links in our 40 s and 50 s runs. Starting a link could yield the same in-window payload as remaining idle. The secondary reward favored starts that could mature after replanning.

Đưa phát hiện này vào Conclusion sẽ tăng giá trị khoa học của bài. Chưa cần chạy lại phép bật và tắt đã hoàn thành.

### Ưu tiên 2 — Trang 7 và 9, phạm vi của kết luận về độ dài cửa sổ

Trang 7 viết “W = 4 vs. W = 6 isolates horizon”. Thí nghiệm thay đổi W và giữ cùng ngân sách 250 ms. Khi W tăng, kích thước bài toán và mức độ hội tụ của bộ giải cũng thay đổi. Ở 30 giây, W = 6 chạm giới hạn trong 459/600 quyết định và cho lượng truyền thấp hơn W = 4. Độc giả cần biết đây là đánh giá hai bộ lập kế hoạch trong cùng điều kiện tính toán.

**Đề xuất** — Dùng “We compare four- and six-slot horizons under the same 250 ms solver budget.” Ở trang 9, giải thích “mean gap 0.225” là khoảng cách tối ưu tương đối 22,5% nếu đúng với cách tổng hợp trong mã, nêu rõ trung bình trên tập lần giải nào. Tránh coi 0 lần thất bại là bằng chứng mọi nghiệm đều tối ưu. Chỉ cần quét ngân sách bổ sung nếu muốn quy nguyên nhân đảo thứ hạng tại 30 giây cho giới hạn thời gian.

### Ưu tiên 3 — Trang 4 và 7–8, phép loại bỏ tạo ra mức tăng 10,1% chưa được mô tả đủ

Bản PDF giải thích được hai nhóm cùng bỏ cờ quan sát và tải trễ, nhưng trang 7 chỉ gọi nhóm chính là “six inputs”. Độc giả phải tự đoán bốn biến còn lại trong danh sách 11 đặc trưng cạnh. Đây là phép thử trung tâm của Abstract nên cần tái lập được trực tiếp từ bài.

Theo env.py, sáu biến bị đặt về 0 là tuổi liên kết, trạng thái sẵn sàng nếu tiếp tục giữ, lựa chọn ở khe trước, độ trễ thiết lập, cờ quan sát giá và tải liên kết trễ. Nhóm bỏ phản hồi nghẽn gồm giá trước đó, cờ quan sát, điểm bypass và tải trễ. Cần nêu hai danh sách, thao tác đặt về 0 và quy trình huấn luyện của từng biến thể.

**Giới hạn kết luận** — Hai nhóm giao nhau nên không thể cộng các chênh lệch để phân rã đóng góp. Cụm “effects are non-additive” khẳng định mạnh hơn điều được kiểm tra. Có thể viết “The overlapping masks preclude an additive attribution of the observed differences.” Phép bỏ tuổi và readiness vẫn giữ cờ sẵn sàng của khe trước. Không nên diễn giải phép thử này như loại bỏ toàn bộ trí nhớ ATP.

### Ưu tiên 4 — Trang 4, phương trình (4) và cách đánh giá chính sách

Văn bản nói “greedy deterministic decoding” nhưng phương trình vẫn viết hành động được lấy mẫu từ π. Hai cách có thể tương thích nếu π khi đánh giá là phân phối tập trung vào hành động lựa chọn tham lam. Bài chưa định nghĩa điều đó. Hàm play trong evaluate.py sử dụng deterministic=True.

**Đề xuất** — Viết hành động đánh giá dưới dạng cₜ = DecodeGreedy(oₜ; θ), trong đó từng bước chọn cạnh khả thi có logit cao nhất. Kỳ vọng đánh giá lấy trên các kịch bản. Dành ký hiệu lấy mẫu cho pha huấn luyện. Tránh khiến độc giả hiểu rằng decoder tìm matching tối ưu toàn cục hoặc PPO tối ưu chính xác mục tiêu hữu hạn không chiết khấu.

## 3. Góc nhìn phản biện wireless và giá trị phương pháp

**Trang 6, vùng hướng của đầu cuối.** Cụm “one along-track and one transverse LCT quadrant” dễ gợi ý mỗi đầu cuối chỉ có một góc phần tư. Nhánh intra_inter_split trong orbits.py so sánh trị tuyệt đối của hai hình chiếu, nên cả hai dấu dọc và ngang đều có thể được chấp nhận. Nên diễn đạt bằng điều kiện hình học của từng cổng và tách khỏi điều kiện góc nâng 60°. Với gateway, nêu rõ số nguồn và quy tắc dự phòng nếu không chọn đủ vệ tinh không kề nhau.

**Trang 7–8, đối chứng thực dụng.** Trên TLE, Local MLP có trung bình 2.684,1 Gbit trong 2,60 ms, Graph PPO đạt 2.668,1 Gbit trong 3,64 ms. Myopic MILP đạt 2.962,0 Gbit trong 8,76 ms. Nếu mục tiêu là tối đa hóa lượng truyền trong khe 10 giây với CPU đã thử, người đọc có lý do để chọn Myopic. Bài nên nói thẳng điều kiện nào khiến tiết kiệm vài mili giây đáng giá. Không suy diễn lợi thế triển khai trên vệ tinh từ thời gian trên máy tính cá nhân.

**Trang 8–10, giá trị GNN.** Hình 4 hỗ trợ một xu hướng mô tả trên năm trace mỗi kích thước. Nó chưa đủ để xác nhận lợi ích riêng của message passing. Nên giữ kết luận thận trọng ở trang 10 và thêm một câu nêu chính sách học đổi thứ hạng với MLP khi ATP dài. Giữ nguyên trọng số huấn luyện tại 20 giây khiến ảnh hưởng của thay đổi phân phối và ảnh hưởng vật lý của ATP chưa tách biệt.

## 4. Kiểm tra trực quan PDF và lời văn

Đã xem ảnh render của cả 10 trang và phóng to hai biểu đồ trang 9. Không thấy chữ hoặc phương trình bị cắt khỏi trang. Không thấy tham chiếu hiện thành dấu hỏi. Điểm yếu chính là kích thước chữ và cách ngắt mạch đọc.

| Trang | Nhận xét trực quan | Cách xử lý |
|---|---|---|
| 1 | Tiêu đề xuống ba dòng, riêng “Networks” ở dòng cuối. “10.1% more mean volume” thiếu tự nhiên. | Cân lại ngắt dòng hoặc rút tiêu đề. Dùng “delivered 10.1% more traffic on average”. |
| 3 | Hình 1 có nhãn nhỏ, đường đứt đỏ khá mảnh. Hai đầu cuối cần chuyển chưa nổi bật so với phần minh họa mặt đất. | Phóng lớn phần vệ tinh và đánh dấu rõ cạnh hiện tại phải nhường cổng. |
| 5–6 | Hình 2 phân tách actor và critic tốt. Chữ phụ trong khối nhỏ. Số (6) và (8) xuống dòng riêng. | Tăng chữ trong sơ đồ, tách phương trình dài theo từng biểu thức để số phương trình nằm cạnh dòng cuối. |
| 6–7 | Bảng 1 chen giữa “same decoder” và phần đầu của mô tả Local MLP. Hai cột số ở giữa bảng rất sát nhau. | Kết thúc mô tả Local MLP trước chỗ ngắt trang. Ghi rõ đơn vị ms/slot và tăng khoảng cách giữa hai khối dữ liệu. |
| 7–8 | Bảng 2 ngắt câu ngay sau “ρATP =” và trước “5.4%”. Chú thích dùng “diffs”. | Giữ công thức và giá trị trên cùng dòng, đặt bảng sau một đoạn hoàn chỉnh và dùng “differences”. |
| 8–9 | Hai hình liên tiếp chen giữa “Disabling the MILP tie-breaker (…)” và “confirmed this mechanism”. | Hoàn tất đoạn về cơ chế trước khi đặt hình. Dời Hình 4 sát đoạn chuyển quy mô. |
| 9 | Hình 3 có tám đường, nhiều đường gần trùng ở 40–50 giây. Hình 4 có hai đồ thị, chữ chú giải quá nhỏ khi đọc toàn trang. | Ưu tiên W = 4, W = 6, Graph PPO, MLP và Grid ở Hình 3. Tăng bề rộng hình, giảm khoảng trắng quanh trục và dùng kiểu nét phân biệt khi in xám. |
| 9–10 | Câu về tốc độ bị ngắt sau “ran faster than”. Cặp số 17,16 và 41,29 ms đi cùng hai kích thước 64 và 128 nên khó xác định phạm vi. | Nêu riêng các số tại S = 128. Giữ nhận xét thứ hạng tại S = 64 và 128 ở câu khác. |

**Cách giảm mật độ số mà vẫn giữ bằng chứng** — Trang 8 chỉ cần một trong hai tỷ lệ 9,2% và 10,1% vì chúng cùng mô tả một chênh lệch với hai mẫu số. Nên giữ 10,1% để thống nhất với Abstract. Trang 9 giữ so sánh bật/tắt và một chỉ dấu về tiến độ liên kết. Có thể lược số khe sẵn sàng và tỷ lệ chờ nếu đã báo cáo số lượt đạt trạng thái sẵn sàng. Dùng phần diện tích tiết kiệm để làm rõ sáu biến bị bỏ và tăng độ đọc được của hình.

## 5. Thứ tự hoàn thiện

1. Sửa phạm vi diễn giải nghiệm 0 Gbit và so sánh W dưới ngân sách cố định.
2. Liệt kê chính xác các biến bị loại, thống nhất phương trình (4) với giải mã tham lam và mô tả đúng miền hướng LCT.
3. Giảm số lặp trong văn bản, xử lý ba vị trí bảng và hình cắt ngang câu, phóng lớn biểu đồ.
4. Nếu giữ kết luận trong phạm vi các kịch bản đã thử, **chưa thấy lý do bắt buộc phải huấn luyện lại**. Nếu cần bằng chứng để mở rộng kết luận, ưu tiên quét ngân sách MILP tại 30 giây hoặc thử trên những ngày quỹ đạo độc lập tùy đóng góp muốn bảo vệ.

**Phạm vi phản biện** — Đọc trực tiếp main.pdf, đối chiếu chọn lọc với tệp kết quả bật/tắt thưởng và mã mô phỏng. Chưa chạy lại mô phỏng, tái tạo bootstrap hoặc xác minh độc lập từng tài liệu tham khảo. Không sửa PDF, LaTeX hay mã nguồn.
