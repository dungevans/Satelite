# Phản biện chi tiết theo phương án B · Đặt kết quả mesh và TLE cạnh nhau

**Bản được đọc** · [main_gpt.tex](../main_gpt.tex) và [main_gpt.pdf](../main_gpt.pdf), bản 00:46 ngày 18/12/2026. Các số dòng bên dưới theo bản gốc có SHA-256 bắt đầu bằng `a43e106c4fae`. [Phương án B đã chọn](PHUONG_AN_SUA_BAI_KHONG_TRAIN_2026-12-18.md) giữ tiêu đề, thay trọng tâm của phần kết quả. Toàn bộ đề xuất dùng kết quả đã lưu. Bản thảo gốc được giữ nguyên.

**Khuyến nghị phản biện · Sửa lớn về lập luận và cách trình bày.** Tôi sẽ yêu cầu sửa trước khi nộp. Bài đã có dữ liệu để trả lời một câu hỏi có giá trị cho lập lịch liên kết laser. Khoảng cách còn lại nằm ở cách định nghĩa phép so sánh, trình bày kết quả trái chiều và giới hạn suy luận. Có thể hoàn tất hướng này bằng biên tập, không cần huấn luyện, chạy suy luận hay mô phỏng thêm.

[Xem trước bản PDF sau khi ghép 19 khối LaTeX](XEM_TRUOC_PHUONG_AN_B_2026-12-18.pdf) · [Đối chiếu với PDF gốc](../main_gpt.pdf)

**Cách dùng** · Đọc mục 1–2 để chốt luận điểm. Mục 3–8 có các khối LaTeX thay trực tiếp, mỗi khối ghi dòng đầu và cuối, tính cả hai đầu. Nếu sửa bằng số dòng, nên làm từ cuối file lên đầu. Mục 9–11 dùng để tự phản biện và kiểm tra bản PDF sau khi sửa.

## 1. Quyết định khoa học cần chốt trước khi sửa câu chữ

### 1.1. Câu hỏi mà tiêu đề hứa trả lời

*When Does Acquisition State Help Schedule Laser Inter-Satellite Links in LEO Networks?* là tiêu đề phù hợp. Để trả lời chữ *when*, tôi muốn nhìn thấy ngay hai điều kiện quan sát và hai môi trường. Câu hỏi cụ thể nên là **khi giữ trễ thiết lập ở 20 s, việc cung cấp trực tiếp tuổi liên kết và khả năng sẵn sàng cho chính sách học làm thay đổi lượng dữ liệu chuyển được như thế nào, tùy theo bốn đầu vào còn lại?**

Trong bản hiện tại, Bảng 1 chỉ đưa mesh. Người đọc phải tự ghép kết quả TLE ở dòng 252 với bảng này, sau khi đi qua hai bảng so sánh khác. Điều đó làm phát hiện âm trông giống một ngoại lệ ở cuối bài. Đưa cả hai môi trường vào cùng Bảng 1, cùng chiều so sánh, cùng đơn vị và cùng cách tạo khoảng tin cậy (KTC).

**Thông điệp nên còn lại sau khi đọc bài** · Khi bỏ bốn đầu vào phụ, biến thể có trạng thái ATP trực tiếp chuyển nhiều hơn 14,3% trên mesh và ít hơn 13,4% trên mười cửa sổ TLE danh định. Với đủ bốn đầu vào phụ, cả hai KTC của phần thay đổi gia tăng đều chứa 0. Các quan sát hành vi trên mesh hỗ trợ một cách giải thích khả dĩ. Dữ liệu TLE chưa xác định nguyên nhân suy giảm.

### 1.2. Thứ tự đóng góp nên thể hiện

| Mức | Nội dung giữ lại | Bằng chứng và giới hạn |
|---|---|---|
| Chính | So sánh bốn cấu hình quan sát trong từng môi trường, đặt kết quả hai môi trường cạnh nhau | Bảng 1. Các chính sách được học riêng. Bài có thể nói về hiệu năng đạt được dưới quy trình học đã dùng. |
| Giải thích | Kiểm tra số lần bắt đầu liên kết, tỷ phần khe đang thiết lập và số liên kết sẵn sàng | Mục 5.2. Ba đại lượng cùng thay đổi theo hướng phù hợp trên mesh. Trên TLE chưa thấy mô hình hành vi tương tự. |
| Đối chiếu thực dụng | Lượng dữ liệu và thời gian quyết định của Graph PPO đầy đủ, heuristic, Local MLP và hai MILP | Bảng 2–3. Hạn chế kết luận về lợi ích của GNN và bảo đảm thời gian thực. |
| Bổ trợ | Thử trễ bằng 0, thay ngày và gateway, quét chân trời và chuyển quy mô | Mục 5.3–5.4. Mỗi kiểm tra có đối tượng, mẫu và giới hạn riêng. |

**Không gộp các câu hỏi sau.** Bảng này là ghi chú cho tác giả, không cần chèn vào bài.

| Câu hỏi | Thứ thay đổi | Thứ giữ nguyên | Kết luận cho phép |
|---|---|---|---|
| Thêm trạng thái ATP trực tiếp có ích không? | Hai kênh quan sát và chính sách được học tương ứng | Trễ vật lý 20 s, bộ test và trạng thái bật/tắt của nhóm phụ trong từng hàng | Chênh lệch về lượng dữ liệu giữa hai cấu hình học |
| Bỏ trễ vật lý thì sao? | Trễ 20 → 0 s, có hoặc không quyết định lại | Mười cửa sổ TLE, hai terminal mỗi vệ tinh, trọng số học đã có | Mức cải thiện trong các nhánh đã thử |
| Hiệu năng có phụ thuộc cấu hình TLE không? | Ngày và cách chọn gateway, có thể thay cả cầu | Sáu phương pháp chung được so trong từng cấu hình | Độ ổn định của thứ hạng sáu phương pháp |
| Lập kế hoạch nhìn được bao xa? | Trễ, chân trời và ảnh hưởng của ngân sách solver | Cách lượng tử hóa trễ và quy tắc thực thi | Điều kiện cần để một liên kết mới có khe truyền trong cửa sổ |

Ký hiệu **phương án B** trong tài liệu này chỉ cách viết bài. **Nhánh B** trong phép kiểm tra A/B/C là lập lịch lại ở trễ bằng 0. Hai chữ B hoàn toàn độc lập.

## 2. Kiểm toán lập luận và số liệu chính

### 2.1. Khóa chiều so sánh trước khi viết

Gọi $Y_{ab}$ là lượng dữ liệu trung bình theo episode trong **một** môi trường, đơn vị Gbit. Chỉ số đầu $a$ cho biết có cung cấp cả tuổi và cờ sẵn sàng hay không. Chỉ số sau $b$ cho biết có cung cấp đồng thời bốn đầu vào phụ hay không. Giá trị 1 là bật, 0 là che đầu vào. Ký hiệu này chỉ dùng trong bản review để tránh nhầm với $Y_t^*$ trong hàm mục tiêu theo khe.

| Bộ thử | Bốn đầu vào phụ | Tắt ATP trực tiếp | Bật ATP trực tiếp | Bật trừ tắt, Gbit [KTC 95%] | Thay đổi tương đối [KTC 95%] |
|---|---|---:|---:|---:|---:|
| Mesh | Tắt | Y00 = 9.052,1 | Y10 = 10.344,2 | +1.292,1 [497,7 đến 2.278,2] | +14,3% [5,2% đến 27,9%] |
| Mesh | Bật | Y01 = 9.729,4 | Y11 = 9.965,4 | +236,0 [−331,5 đến 882,0] | +2,4% [−3,3% đến 9,4%] |
| TLE danh định | Tắt | Y00 = 2.804,4 | Y10 = 2.428,2 | −376,2 [−811,9 đến −60,3] | −13,4% [−27,9% đến −2,2%] |
| TLE danh định | Bật | Y01 = 2.689,1 | Y11 = 2.668,1 | −21,0 [−231,9 đến 171,1] | −0,8% [−8,8% đến 6,7%] |

- **Hiệu ứng theo hàng** dùng $\Delta_b=Y_{1b}-Y_{0b}$. Phần trăm tương ứng là $100(Y_{1b}/Y_{0b}-1)$. Mẫu số luôn là ô tắt ATP trực tiếp trong chính hàng đó. Tính tỷ số từ các trung bình chưa làm tròn cho từng lần bootstrap.
- **Tương tác trong một môi trường** dùng $I=\Delta_1-\Delta_0$, đơn vị Gbit. Dùng số gốc nên trên mesh nhận −1.056,2 Gbit, dù trừ hai số đã làm tròn trong bảng sẽ cho −1.056,1. Không trừ các cận KTC để tạo KTC mới.
- **So với mô hình đầy đủ** ở Bảng 3 là $Y_{11}$ trừ đối chứng. Trên TLE, +239,9 Gbit là $Y_{11}-Y_{10}$, tức thêm bốn đầu vào phụ khi đã có ATP trực tiếp. −376,2 Gbit là $Y_{10}-Y_{00}$, tức thêm ATP trực tiếp khi nhóm phụ bị che. Hai số cùng đúng.
- **So giữa hai môi trường** chỉ mô tả dấu của các ước lượng ở hai bộ thử. Mesh và TLE khác cả số vệ tinh, quỹ đạo, cầu, cách chọn gateway, khởi tạo BC và ngân sách PPO. Không ghép cửa sổ mesh với TLE theo chỉ số, không gán sự đảo dấu cho riêng hình học quỹ đạo.

### 2.2. Reviewer sẽ hỏi tương tác có vững không

Có một KTC loại 0 và một KTC chứa 0 chưa đủ kết luận hai hiệu ứng khác nhau. Cần nhìn trực tiếp vào KTC của $I$. Tôi đề xuất ưu tiên hai hiệu ứng theo hàng và giữ một đoạn ngắn về độ nhạy.

| Đại lượng | Kết quả | Giới hạn cần ghi nhớ |
|---|---|---|
| Tương tác mesh | −1.056,2 Gbit [−2.183,9 đến −25,3] | Khi bỏ lần lượt một seed, 2/5 KTC chứa 0 với cách lấy seed độc lập và 3/5 với cách dùng chung seed. |
| Tương tác TLE | +355,2 Gbit [−15,8 đến 824,7] | Dùng chung chỉ số seed cho KTC [75,4 đến 725,3]. Kết luận phụ thuộc cách lấy mẫu. Giữ cách lấy độc lập làm phân tích chính. |
| TLE, nhóm phụ tắt | Chênh lệch trung bình vẫn âm trong 5/5 lần bỏ một seed | Với seed độc lập, 4/5 KTC nằm trọn dưới 0. Bỏ seed 2028 cho −321,9 Gbit [−837,6 đến 22,0]. |
| Độ phân tán trên TLE | SD giữa năm trung bình theo seed tăng từ 126,5 lên 382,4 Gbit khi đi từ Y00 sang Y10 | Chỉ mô tả độ phân tán mẫu. Năm seed chưa đủ để giải thích cơ chế bất ổn khi học. |

**Quyết định biên tập** · Có thể bỏ dòng hiệu ứng trung bình gộp +764,0 Gbit trên mesh. Nó cho hai trạng thái nhóm phụ trọng số bằng nhau, trong khi câu hỏi bài báo quan tâm từng trạng thái. Nếu giữ, trình bày đối xứng với TLE và giải thích vì sao dùng trọng số bằng nhau. Không chọn cách resample theo KTC thuận lợi hơn.

## 3. Trang đầu · Nêu đóng góp trước khi nêu tốc độ

### 3.1. Tiêu đề và Abstract · Dòng 14–27 · Ưu tiên cao

Giữ tiêu đề, tên tác giả và keywords. Câu cuối Abstract đang gộp thứ hạng MILP, hai điều kiện quan sát và nguyên nhân tỷ lệ phục vụ thấp. Nên đưa hai kết quả trái dấu vào hai câu liền nhau, cùng cách ghi dấu và KTC. Đặt tên **full policy** cạnh 84,4% để độc giả hiểu đây là Y11. Mức +14,3% thuộc phép so sánh Y10 với Y00. Nếu cần rút thêm, chuyển số tốc độ về mục 5.3 trước khi bỏ kết quả âm.

**Thay dòng 25**

```latex
A laser terminal cannot carry traffic while acquiring a new peer. We ask when a graph scheduler benefits from observing acquisition progress in low Earth orbit networks with two terminals per satellite. At a fixed 20~s setup time, we train separate policies with and without link age and readiness. We also vary access to four inputs covering prior selection, setup delay, price availability and lagged load. With these inputs withheld, adding age and readiness changed mean delivery by $+14.3\%$ on ten synthetic mesh traces (95\% confidence interval $[5.2\%,27.9\%]$). On ten simulated orbital windows with synthetic demand, the change was $-13.4\%$ ($[-27.9\%,-2.2\%]$). When the four inputs were available, both intervals for this change included zero. On the mesh, the full policy delivered 84.4\% of a four-slot planner's volume at 3.89 versus 207.05~ms per decision. Both mixed-integer planners led in mean delivery on the orbital benchmark.
```

### 3.2. Introduction · Dòng 30–34 · Ưu tiên cao

Tình huống ở dòng 30 hữu ích vì giải thích tại sao tốc độ cao chưa đủ để đổi liên kết. Giữ phần tài liệu liên quan ở dòng 32. Đoạn kết Introduction phải chuyển từ chi phí thiết lập sang giá trị gia tăng của thông tin quan sát. Tránh cụm *delivery gains* trước khi biết chiều kết quả. Không cần liệt kê thêm ba đóng góp độc lập về mạng nơ-ron, tối ưu và khả năng mở rộng.

**Thay dòng 34**

```latex
Does observing acquisition progress improve delivery beyond what a scheduler can learn from past decisions and routing feedback? We vary two groups of inputs in a $2\times2$ design and compare delivery, link starts and readiness on a dynamic mesh and on orbital traces. We separately examine the effect of removing physical setup delay.
```

**Tiêu chí đạt** · Đến cuối trang 1, độc giả phải phân biệt được hai thao tác che thông tin và thay trễ vật lý, biết trường hợp nào có kết quả âm và hiểu vì sao cần ma trận 2×2.

## 4. Mô hình và phương pháp · Làm rõ chính sách thực sự biết gì

### 4.1. Phần 2–3 · Dòng 38–88 · Giữ phần cốt lõi

1. **Giữ phương trình cập nhật tuổi ở dòng 44–50.** Với $d_e=2$, cạnh mới được chọn ở $t$ chỉ có thể truyền sớm nhất ở $t+2$ nếu giữ liên tục và còn nhìn thấy. Cờ sẵn sàng nếu chọn dùng tuổi đầu khe. Biến $a_{e,t}$ còn phụ thuộc hành động. Nhầm hai biến sẽ khiến reviewer nghi ngờ actor được nhìn trước kết quả của chính quyết định đang chọn.
2. **Giữ sự phân biệt giữa lập kế hoạch và đánh giá ở dòng 61–86.** MILP cho phép luồng đa đường bên trong bài toán lập kế hoạch. Sau quyết định đầu tiên, tất cả phương pháp đều qua cùng cập nhật ATP, chọn một đường ngắn nhất trên mỗi cặp nguồn–đích có đường và LP phân bổ tốc độ. Vì vậy 84,4% phải viết là tỷ lệ so với lượng chuyển được của RH-MILP khi thực thi, tránh gọi là phần trăm tối ưu.
3. **Giữ ví dụ 31 s ở dòng 88.** Với khe 10 s, $d_e=\lceil31/10\rceil=4$. Nếu còn bốn khe, số khe tải tối đa bằng 0. Điều kiện $W_t>d_e$ là cần cho cạnh mới, chưa bảo đảm có cầu, đường khả dụng hay tốc độ phân bổ dương. Đã giải thích tốt tại đây nên Conclusion có thể dành cho kết quả chính.
4. **Giữ mô tả thông tin dự báo.** Actor có tỷ lệ khe nhìn thấy trong cửa sổ tối đa 12 khe. RH-MILP dùng chuỗi dự báo nhìn thấy và tốc độ theo từng khe trong chân trời riêng, cố định cầu hiện tại. Cùng quy tắc đánh giá không bảo đảm hai phương pháp có cùng thông tin đầu vào.

### 4.2. Phần 4 · Dòng 92–98 · Tại sao phải xét đồng thời hai nhóm?

Bốn đầu vào phụ gồm lựa chọn trước, trễ chuẩn hóa, cờ đã quan sát giá và tải trễ một khe. Delay là hằng số trong từng thí nghiệm trễ đồng nhất. Cờ quan sát giá cho biết cạnh đã sẵn sàng ở khe trước. Cả bốn ô đều giữ giá, điểm đường vòng, tốc độ, khả năng nhìn thấy và thông tin nhìn trước. Vì vậy tránh các cụm *memoryless*, *no feedback*, *without ATP cost* khi mô tả Y00.

**Ví dụ giúp reviewer hiểu ngay.** Giả sử cạnh mới bắt đầu ở $t$, còn nhìn thấy và được giữ. Trong hai lần ra quyết định sau, riêng bốn đầu vào phụ trùng nhau trong khi khả năng truyền khác nhau.

| Quan sát đầu khe | $t+1$ | $t+2$ |
|---|---:|---:|
| Được chọn ở khe trước | 1 | 1 |
| Trễ chia 5 | 2/5 | 2/5 |
| Cờ giá ở khe trước | 0 | 0 |
| Tải ở khe trước | 0 | 0 |
| Tuổi chuẩn hóa | 1/3 | 2/3 |
| Sẵn sàng nếu giữ | 0 | 1 |

Đây là ví dụ về phần thông tin bổ sung. Các đầu vào khác của actor có thể thay đổi giữa hai khe. Ví dụ này không chứng minh toàn bộ quan sát bị trùng hoặc chính sách sẽ sử dụng tuổi một cách có lợi. Ở trễ cố định, cờ sẵn sàng là ngưỡng của tuổi. Thiết kế hiện có chỉ đo được tác động chung của hai kênh đó.

**Thay dòng 96**

```latex
\noindent\textbf{Supplementary inputs.} We group previous selection $c_{e,t-1}$, scaled delay $d_e/5$, the price observation flag $a_{e,t-1}$ and previous load. With $d_e=2$, a link started at $t$ and retained has identical values for these inputs at $t+1$ and $t+2$, yet can first transmit at $t+2$.
```

### 4.3. Hình 2 và học bắt chước · Dòng 123 và 148–154

Hình 2 hiện rộng 45% chiều rộng dòng. Ưu tiên để người đọc thấy được actor chọn cặp terminal, critic phục vụ huấn luyện. Giữ nhãn và chú thích, thay chiều rộng.

**Thay dòng 123**

```latex
\includegraphics[width=0.68\linewidth]{architecture.pdf}
```

Câu *the five nonmaximal matchings out of 960* sai với ít nhất một lần chạy. [Log Y10 seed 2029](../../../results/tle_extension_3Oe2fIQb/Y10/seed_2029/train.log) ghi `n=960, empty=0, nonmax=6`. Các seed khác của Y10 ghi 5. Số 960 xuất phát từ 16 cửa sổ × 60 khe. Ghi quy tắc hoàn tất mọi matching chưa cực đại và giữ nguyên công thức BC. Cần phân biệt *maximal* (không thêm được cạnh hợp lệ) với *maximum* (đạt cực trị của mục tiêu). Không giả định mọi lần chạy có chuỗi quyết định của teacher giống hệt nhau.

**Thay dòng 148**

```latex
For orbital runs with behavioral cloning (BC), four-slot RH-MILP supplies 960 teacher decisions from 16 training windows. We deterministically complete any nonmaximal teacher matching. Given teacher ordering $e_1,\ldots,e_m$, BC rewards probability mass on all remaining targets $\mathcal R_j$ at step $j$.
```

## 5. Mục 5.1 · Giao thức đủ rõ để đọc đúng kết quả

### 5.1. Dữ liệu và checkpoint · Dòng 158–171

Giữ mô tả dao động hình sin, phân tách train/validation/test, tham số quang và điều kiện nhìn thấy. Danh mục TLE được dùng để mô phỏng hình học, còn cầu do mô hình sinh. Cụm *measured Starlink traffic* sẽ khiến bài vượt quá dữ liệu. Gateway danh định chọn theo bậc tích lũy toàn cửa sổ. Nên mô tả đây là bước cấu hình kịch bản ngoại tuyến và phân biệt nó với các tín hiệu mà actor nhận tại từng khe.

Dòng 158 hiện nói chung mọi cấu hình đều có mười trace. Hình 4 dùng năm. Nên giới hạn câu này vào phép so sánh chính và làm rõ 20 s tương ứng hai khe.

**Thay dòng 158**

```latex
Episodes span 60 slots of 10~s with nominal setup of 20~s ($d_e=2$). Each factorial cell uses five training seeds (2026--2030) and ten common test traces per benchmark. We omit feeder-link attenuation and handover.
```

**Phát hiện từ checkpoint** · [train.py](../../../src/leo_graph_rl/train.py) đưa checkpoint bước 0 vào tập chọn khi có BC và validation. Tôi đối chiếu trường `_run.best_update` của 20 cấu hình TLE với bốn nhóm CSV đánh giá. Trung bình từng nhóm CSV khớp bốn ô của Bảng 1. Số bước theo thứ tự seed 2026, 2027, 2028, 2029, 2030 như sau.

| Nhóm | Các bước được chọn trên validation | Chọn bước 0 |
|---|---|---:|
| [Y00](../../../results/revision_20261215_091643/E02/no_atp/) | 10, 40, 50, 10, 10 | 0/5 |
| [Y10](../../../results/tle_extension_3Oe2fIQb/Y10/) | 50, **0**, 80, 60, 40 | 1/5 |
| [Y01](../../../results/revision_20261215_091643/E01_tle/no_atp_progress/) | 70, **0**, 20, 60, **0** | 2/5 |
| [Y11](../../../results/paper_v04/starlink_tle/graph/) | 50, 40, 20, 10, 20 | 0/5 |

**Hệ quả** · Có 3/20 trường hợp chọn checkpoint sau BC, trước cập nhật PPO đầu tiên. Đây là kết quả của quy tắc chọn mô hình đã dùng. Giữ nguyên các seed đó khi báo cáo. Không nên gọi toàn bộ kết quả là hiệu ứng thuần của cập nhật PPO. Trong bài chỉ cần ghi quy tắc và số lần chọn bước 0. Bảng trên để tác giả đối chiếu.

**Thay dòng 171**

```latex
\noindent\textbf{Training.} Mesh and orbital runs use 150 and 80 updates, four and eight episodes per update, and initial learning rates of $5\times10^{-4}$ and $2.5\times10^{-4}$, respectively. Rate scales are 20 and 12~Gbit/s and reward scales $B_0$ are 20 and 10~Gbit/s, respectively. We select checkpoints by validation delivery. Runs with BC also admit the pre-PPO checkpoint, selected in 3 of 20 orbital factorial runs. We mask the specified inputs throughout training and evaluation. The congestion ablation masks price, its flag, bypass score and load.
```

### 5.2. Đơn vị thống kê và thời gian · Dòng 173–175

Năm seed cùng được đánh giá trên mười trace tạo cấu trúc hai chiều. Không dùng 50 kết quả như 50 quan sát độc lập. Ở mỗi lần bootstrap, dùng chung chỉ số trace cho các chính sách trong một môi trường, lấy seed độc lập giữa các chính sách học riêng, tính cả bốn trung bình và các hiệu từ cùng bốn ô. Kiểm tra dùng chung seed là phân tích độ nhạy. Cặp checkpoint BC và quá trình PPO tiếp nối có liên hệ trực tiếp, cần ghép seed. Giữ cụm *individual 95%* vì nhiều phép so sánh được báo cáo và chưa hiệu chỉnh đa kiểm định.

**Thay dòng 173**

```latex
\noindent\textbf{Uncertainty.} We report individual 95\% bootstrap confidence intervals (CIs) without multiplicity adjustment~\cite{agarwal2021}. For two-way CIs (50,000 replicates, seed 0), we resample test traces jointly within each benchmark and training seeds independently across separately trained policies. Each factorial replicate uses the same four cell means for all contrasts. Relative changes use the ratio of means minus one. We also check shared seed draws. We pair seeds for BC and its PPO continuation, and resample only windows for planner comparisons.
```

Đo thời gian và can thiệp trễ đang nằm cùng một đoạn. Tách hai đoạn, ghi đúng phạm vi đo và định nghĩa tỷ lệ phục vụ. Nhánh C cố định matching, nên vẫn tính lại trạng thái sẵn sàng, đường đi và phân bổ khi đổi trễ. Nhánh B với Graph PPO dùng trọng số học ở 20 s. Kết quả B chịu cả thay đổi môi trường lẫn phản ứng của chính sách đã học.

**Thay dòng 175**

```latex
\noindent\textbf{Timing.} On an Intel Core i7-13620H in single-threaded mode, we time 600 decisions per baseline and 3,000 per learned policy after one warm-up episode. Neural decision time includes the forward pass and decoding. A full step also includes acquisition updates, routing and observation construction.

\noindent\textbf{Zero-delay check.} On the ten nominal orbital windows we compare 20~s setup (A) with two zero-delay conditions. We either reschedule (B), retaining the learned weights trained at 20~s, or replay A's 60 matchings and recompute routing and allocation (C). We average the fraction of demand served per episode. We pair windows across conditions and also pair seeds for Graph PPO.
```

## 6. Mục 5.2 · Viết lại phần kết quả trung tâm

### 6.1. Bảng 1 và phần diễn giải · Dòng 177–198 · Ưu tiên cao nhất

**Điểm mạnh nên tận dụng** · Tôi đọc các file `per_trace.csv`, ghép theo tên trace trong từng bộ và lấy trung bình năm seed cho mỗi cấu hình. Khi che nhóm phụ, $Y_{10}-Y_{00}$ dương trên **10/10** trace mesh và âm trên **9/10** cửa sổ TLE. Trên mesh, chênh lệch nằm trong khoảng +899,7 đến +1.804,0 Gbit. Trên TLE, cửa sổ 17:15 UTC là ngoại lệ với +3,9 Gbit, trong khi 08:15 UTC cho −842,1 Gbit. Không cần đưa bốn con số cực trị vào bài. Một câu về 10/10 và 9/10 giúp độc giả biết trung bình có bị một cửa sổ chi phối về dấu hay không.

Các tỷ lệ đếm này là mô tả trên tập test đã quan sát. Mỗi trace dùng lại cùng các chính sách. Không xem đây là 20 phép thử độc lập hay bằng chứng suy rộng ra mọi ngày. Ngay cả trên mesh khi bật nhóm phụ, 9/10 trung bình theo trace dương nhưng KTC hai chiều vẫn chứa 0. Đây là lý do cần báo cáo cả độ bất định giữa seed.

**Cách bố trí** · Bảng chỉ có năm cột. Bỏ SD khỏi Bảng 1 để dành chỗ cho KTC chênh lệch. Bảng 2 tiếp tục có SD cho các chính sách đầy đủ. Dùng *Change* thay *Gain* cho cột cuối để dấu âm tự nhiên. Giữ `\label{tab:2x2}` và dẫn Bảng 2 ở cuối mục này trước khi nhắc Bảng 3.

**Thay dòng 177–198**

```latex
\subsection{When Does Observing Acquisition Progress Help?}
\begin{table}[htbp]
\centering\footnotesize
\caption{Mean delivery at 20~s setup (Gbit per episode, five seeds, ten traces). Each row reports On minus Off with a two-way CI. TLE uses 1 December.}
\label{tab:2x2}
\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrr@{}}
\toprule
Benchmark & Supplementary & \multicolumn{2}{c}{Direct ATP state} & Change \\
\cmidrule(lr){3-4}
 & inputs & Off & On & Mean [95\% CI] \\
\midrule
Mesh & Withheld  & 9052.1 & 10344.2 & $+1292.1\;[497.7,2278.2]$ \\
Mesh & Available & 9729.4 & 9965.4 & $+236.0\;[-331.5,882.0]$ \\
\midrule
TLE & Withheld  & 2804.4 & 2428.2 & $-376.2\;[-811.9,-60.3]$ \\
TLE & Available & 2689.1 & 2668.1 & $-21.0\;[-231.9,171.1]$ \\
\bottomrule
\end{tabular*}
\end{table}

With supplementary inputs withheld, adding age and readiness changed mean delivery by $+14.3\%$ on the mesh and $-13.4\%$ on orbital traces (Table~\ref{tab:2x2}). Seed-averaged changes were positive on all ten mesh traces and negative on nine of ten orbital windows. With those inputs available, the changes were $+2.4\%$ and $-0.8\%$, respectively, and both CIs included zero.

\noindent\textbf{Switching.} With supplementary inputs withheld on the mesh, starts fell from 112.6 to 48.9 per episode, acquisition share fell from 24.2\% to 11.5\% and ready links rose from 10.34 to 12.21 per slot. On orbital traces, all three CIs for these changes included zero. The SD of seed-level mean delivery rose from 126.5 to 382.4~Gbit.

\noindent\textbf{Sensitivity.} The orbital change with supplementary inputs withheld remained negative in all five leave-one-seed-out estimates. Four of the five CIs excluded zero. Omitting seed 2028 gave $[-837.6,22.0]$~Gbit. We define the interaction as the change with supplementary inputs available minus the change with them withheld. It was $-1056.2$~Gbit on the mesh ($[-2183.9,-25.3]$) and $+355.2$~Gbit on orbital traces ($[-15.8,824.7]$). The mesh CI included zero in two of five seed omissions. Shared seed draws moved the orbital CI to $[75.4,725.3]$~Gbit.

Table~\ref{tab:main} uses full Graph PPO as the reference. Mean delivery peaked with only the direct group on the mesh and with neither group on orbital traces.
```

### 6.2. Ba điều không nên suy ra từ Bảng 1

1. **“More information hurts scheduling.”** Phép so sánh bao gồm quá trình tối ưu, khởi tạo, chọn checkpoint và khả năng học từ đầu vào. Một chính sách có thể học cách bỏ qua đầu vào. Mức giảm −13,4% mô tả kết quả đạt được ở bộ thử và quy trình này. Nó không chứng minh giá trị tối ưu của bài toán bị giảm khi cho thêm thông tin.
2. **“The price flag replaces ATP.”** Cờ giá có liên quan tới trạng thái trước đó. Cả bốn biến bị che cùng lúc, nên thí nghiệm chưa định lượng đóng góp riêng của cờ giá. Ví dụ hai khe ở mục 4.2 cho thấy nhóm phụ vẫn để lại trường hợp không phân biệt được.
3. **“Fewer starts always improve throughput.”** RH-MILP trên mesh có tỷ phần thiết lập 32,0% nhưng lượng dữ liệu cao nhất. Một liên kết mới đủ giá trị có thể bù chi phí thiết lập. Nhận xét về giảm số lần khởi tạo chỉ áp dụng cho cặp mô hình và điều kiện đang xét.

### 6.3. Nếu reviewer đòi giải thích kết quả âm trên TLE

Một cạnh sẵn sàng có thể ở xa gateway, có dung lượng thấp hoặc không nằm trên bất kỳ đường nào được LP cấp lưu lượng. Vì thế số cạnh sẵn sàng toàn mạng gần như giữ nguyên vẫn tương thích với lượng chuyển giảm. Trong phép so sánh Y00 → Y10, số lần bắt đầu tăng 21,76 → 25,24 và số cạnh sẵn sàng tăng 12,35 → 12,40. KTC của hai thay đổi đều chứa 0. Không khẳng định chính sách chuyển liên kết quá thường xuyên.

[Phân tích hậu kiểm đã có](REVIEW_MAIN_GPT_2026-12-18_0046.md) ghi dung lượng khả dụng trên các cạnh sẵn sàng đi ra khỏi tập gateway giảm từ 3.559,3 còn 3.053,2 Gbit/episode. Hướng này hợp lý về mặt truyền thông vì lưu lượng phải rời nguồn. Đại lượng đó phụ thuộc chính lịch được chọn, và KTC chênh lệch chứa 0 khi bỏ seed 2028. Tôi đề nghị giữ ở ghi chú phản biện. Nếu cần thêm một câu ở cuối đoạn *Switching behavior*, dùng câu dưới và ghi rõ là hậu kiểm.

> An exploratory analysis found lower aggregate capacity on ready links leaving the gateways, although the interval for this difference included zero when seed 2028 was omitted.

## 7. Mục 5.3 · Tách so sánh thuật toán khỏi thí nghiệm quan sát

### 7.1. Bảng 2 và Bảng 3 · Dòng 200–247

Bảng 2 đang để đậm tên Graph PPO dù phương pháp này không dẫn đầu về lượng dữ liệu. Ghi rõ đây là biến thể đầy đủ, giữ nguyên số liệu. Cột *Starts* chỉ xuất hiện ở phía TLE, nên ghi rõ trong caption. Phần diễn giải ngay sau Bảng 1 đã có số liệu hành vi trên mesh.

**Thay dòng 202**

```latex
\caption{Volume (Gbit per episode, neural mean $\pm$ SD over five seeds), acquisition share, mean decision time per slot and starts per orbital episode. TLE uses 1 December.}
```

**Thay dòng 220**

```latex
Graph PPO (full) & $9965.4\pm435.5$ & 14.0\% & 3.89 & $2668.1\pm149.2$ & 24.1 & 5.6\% & 3.64 \\
```

Bảng 3 dùng mốc Y11. Bỏ dòng *No direct ATP state* vì chính là hai hàng *Available* trong Bảng 1. Hai cách lấy mẫu theo từng cặp và theo bốn ô từng cho KTC TLE hơi khác nhau dù cùng trung bình. Dùng nhất quán [kết quả bốn ô](../../../results/tle_extension_3Oe2fIQb/tle_factorial.json). Tại hàng *Neither input group*, đổi KTC từ [−364,6 đến 37,2] thành [−368,5 đến 36,2]. Tại hàng *Available* của Bảng 1 dùng [−231,9 đến 171,1]. Sai khác nhỏ do lấy mẫu Monte Carlo không thay đổi diễn giải.

**Thay dòng 237–239**

```latex
No supplementary inputs & $-378.9\;[-919.9,116.7]$ & $+239.9\;[-82.3,697.6]$ \\
Neither input group & $+913.3\;[86.7,1932.1]$ & $-136.2\;[-368.5,36.2]$ \\
```

### 7.2. Đoạn so sánh thực dụng · Dòng 249–254

Tránh biến tốc độ thành kết luận về thắng tuyệt đối. $9.965,4/11.812,2$ tương ứng 84,4% lượng dữ liệu của RH-MILP trên mesh. Thời gian trung bình 3,89 và 207,05 ms cùng là thời gian quyết định. Nếu nói về ngưỡng 5 ms, P95 chọn hành động là 4,63 ms còn P95 toàn bước là 7,87 ms. Kết luận thay đổi theo phạm vi đo. Trên TLE, thứ hạng theo trung bình không đủ chứng minh RH-MILP vượt chắc chắn Myopic MILP.

**Thay dòng 249–254**

```latex
\subsection{Delivery, Computation and Zero-Delay Checks}
\noindent\textbf{Mesh.} Full Graph PPO delivered 84.4\% of four-slot RH-MILP's volume at 3.89 versus 207.05~ms per decision (Table~\ref{tab:main}).

Grid and Local MLP were faster than Graph PPO. Both CIs for delivery differences relative to Graph PPO included zero (Table~\ref{tab:paired}). Graph PPO's observed 95th percentiles were 4.63~ms for selection and 7.87~ms per full step. Neither value guarantees a deadline.

\noindent\textbf{Orbital windows.} Both planners led in mean delivery. Myopic MILP delivered 0.21\% less than RH-MILP at 8.76 versus 20.03~ms per decision. At 20~s, full Graph PPO, Myopic MILP and RH-MILP served 4.04\%, 4.52\% and 4.54\% of demand on average. Removing setup delay raised these means by 0.14--0.22 percentage points across both rescheduling and replay. All six CIs for volume changes were positive. Terminal counts stayed fixed, so their contribution remains unresolved.
```

### 7.3. Vì sao phải thu hẹp kết luận về kết nối?

Tại các dòng 25, 254 và 284, bản gốc quy phần lớn mức phục vụ thấp cho giới hạn kết nối hai terminal. Cả ba nhánh A/B/C đều dùng hai terminal. Chưa có đối chứng thay riêng tài nguyên đó. Với dữ liệu hiện tại, kết luận chặt nhất là **bỏ trễ cải thiện lượng dữ liệu nhưng riêng thay đổi này chưa đưa tỷ lệ phục vụ trung bình lên 5%**. Không dùng từ *negligible*, vì cả sáu KTC về Gbit đều dương.

| Bộ lập lịch | A, 20 s | B, 0 s lập lịch lại | C, 0 s giữ lịch | B − A và C − A theo điểm phần trăm |
|---|---:|---:|---:|---:|
| Graph PPO đầy đủ | 4,04% | 4,18% | 4,21% | +0,14 và +0,17 |
| Myopic MILP | 4,52% | 4,74% | 4,74% | +0,22 và +0,22 |
| RH-MILP | 4,54% | 4,74% | 4,73% | +0,21 và +0,20 |

Chênh lệch được làm tròn sau khi trừ số gốc. Mức +0,14 đến +0,22 là phạm vi sáu thay đổi trung bình quan sát được. Nó không phải KTC hay giới hạn trên lý thuyết. Không so 0,22 điểm phần trăm của tỷ lệ phục vụ với 13,4% thay đổi tương đối của lượng dữ liệu để kết luận quan sát quan trọng hơn trễ vật lý.

Nếu muốn giữ số liệu kết nối ở tài liệu bổ sung, cần phân biệt ba mẫu số.

- *Reachability* đếm tỷ phần cặp (khe, đích có cầu dương) có đường từ ít nhất một gateway. Đích có hai đường từ hai nguồn vẫn chỉ đếm một lần.
- *Reachable demand* lấy tổng cầu trên các cặp có đường chia tổng cầu của episode. Mỗi đích được gán trọng số theo nhu cầu.
- *Served demand* lấy dữ liệu LP thực sự chuyển được chia tổng cầu từng episode rồi lấy trung bình các tỷ lệ. Tỷ số giữa hai tổng gộp có thể khác. Ví dụ chia trực tiếp 2.668,1 cho 65.454 ra khoảng 4,08%, còn trung bình theo episode của Graph PPO là 4,04%.

### 7.4. Đánh giá đa ngày và kiểm tra phụ · Dòng 256–260

Mười cửa sổ danh định dùng để so bốn ô và chín tổ hợp ngày × gateway dùng để xếp hạng sáu phương pháp có phần dữ liệu trùng nhau. Không mô tả chúng như hai tập xác nhận độc lập. Cả ba ngày dùng cùng danh mục quỹ đạo. Khi đổi gateway, vệ tinh được chọn làm nguồn có cầu bằng 0, nên tổng cầu và tập đích có thể đổi. So sánh các phương pháp trong từng cấu hình. Không mở rộng con số −13,4% sang cả chín cấu hình.

**Thay dòng 256–260**

```latex
\noindent\textbf{Gateway sensitivity.} On 1--3 December (one catalog, ten test windows daily), gateways followed cumulative degree, initial-slot degree or fixed IDs $\{0,12\}$. Gateways have zero demand, so we compare methods within settings. Both planners outranked MRate, Grid, Local MLP and full Graph PPO in all nine settings. All Graph PPO versus Local MLP CIs and eight of nine between-planner CIs included zero. Table~\ref{tab:2x2} covers only the nominal setting.

\noindent\textbf{Additional checks.} On the mesh, extending visibility preview from four to twelve slots changed mean delivery by $+78.1$~Gbit ($[-438.9,592.0]$). Completing a fixed RH-MILP sequence to maximal matchings added 0.44\% in volume. This replay leaves the value of a learned stop action unresolved.
```

## 8. Mục 5.4 và Conclusion · Giữ kiểm tra phụ đúng vai trò

### 8.1. Hình 3 và ảnh hưởng của chân trời · Dòng 262–272

Đây là kiểm tra bổ trợ cho chi phí vật lý. Không dùng nó làm lời giải thích trực tiếp cho chênh lệch giữa Y10 và Y00. Giữ chú thích về 3.000 lần bootstrap theo trace với trọng số học cố định ở 20 s. KTC này không có cùng phạm vi bất định với Bảng 1.

**Thay dòng 265**

```latex
\includegraphics[width=0.72\linewidth]{fig3_atp_delay_sweep.pdf}
```

**Thay dòng 270–272**

```latex
Under the same 250~ms solver limit, four-slot RH-MILP delivered more on average at the tested delays up to 30~s, while the six-slot planner led at 40 and 50~s (Fig.~\ref{fig:delay}). At 30~s the six-slot planner reached its time limit in 459 of 600 decisions. Solver effort therefore complicates the horizon comparison.

At 40~s, a new link cannot carry payload within four slots. From an empty topology, HiGHS started no links without the secondary reward. With it, repeated replanning delivered 6,081~Gbit. Graph PPO trailed Local MLP at 40 and 50~s, where both the physical delay and the delay input differed from training.
```

Cụm *from an empty topology* rất quan trọng. Quan sát 0 Gbit mô tả một cách bộ giải chọn trong số các lịch không có tải trong cửa sổ đầu tiên. Khi có thưởng phụ, bộ giải có thể khởi động cạnh hôm nay để lần lập lịch sau tận dụng. Không suy ra mọi thuật toán có $W=d_e$ đều bắt buộc cho 0 Gbit cả episode.

### 8.2. Hình 4 · Dòng 274–281

Giữ Hình 4 với đúng nhãn năm trace 50000–50004. Dòng chữ về đối chiếu hai mô hình trên mười trace là phép kiểm tra mở rộng. Tỷ lệ được phục vụ giảm khi vẫn chỉ có hai gateway nên chưa thể diễn giải thành suy giảm riêng của kiến trúc GNN. Bỏ cặp P95 ở 128 vệ tinh nếu muốn giảm mật độ số.

**Thay dòng 281**

```latex
With two gateways, the mean fraction of demand served by Graph PPO fell from 38.14\% to 6.12\% on the five traces in Fig.~\ref{fig:scale}. In a ten-trace comparison at each size, Graph PPO delivered more on average than Local MLP, but all two-way CIs included zero. At $S=128$ the difference was $+339.9$~Gbit ($[-537.5,1256.2]$).
```

### 8.3. Conclusion · Dòng 284

Trả lời chữ *when* ngay trong hai câu đầu. Kết thúc bằng phạm vi áp dụng và ý nghĩa đối với người thiết kế bộ lập lịch. Bỏ danh sách số lặp lại từ Abstract, không đưa thêm kết quả chưa có trong thân bài. Để điều kiện $W_t>d_e$ ở mục 3 cùng ví dụ đã lượng tử hóa.

**Thay dòng 284**

```latex
With four supplementary inputs withheld, observing acquisition progress coincided with higher delivery, fewer starts and more ready links on the mesh. On nominal orbital traces, policies observing acquisition progress delivered less, without a clear shift in switching. Topology, traffic and training differed across benchmarks, leaving the cause unresolved. With supplementary inputs available, neither benchmark established an incremental gain. Even at zero delay, mean orbital demand satisfaction stayed below 5\%. These results motivate testing acquisition features alongside the feedback already available to the scheduler.
```

## 9. Bảy câu hỏi khó nên tự trả lời trước khi nộp

Các câu dưới là gợi ý khi tự rà bài hoặc chuẩn bị phản hồi reviewer. Không cần chèn cả bảy vào bản thảo.

| Reviewer có thể hỏi | Cách trả lời dựa trên dữ liệu hiện có |
|---|---|
| 1. Đóng góp mới ở đâu nếu mô hình trễ đã quen thuộc? | Bài đặt câu hỏi về lượng thông tin trực tiếp cần cung cấp cho bộ lập lịch có phản hồi định tuyến. Ma trận hai yếu tố cho thấy lợi ích đạt được thay đổi theo bối cảnh. Giữ đóng góp ở mức thực nghiệm có điều kiện. Không tuyên bố ưu tiên công bố đầu tiên nếu chưa có đối chiếu tài liệu đầy đủ. |
| 2. Vì sao vẫn báo cáo Y11 khi Y10 tốt hơn trên mesh và Y00 tốt hơn trên TLE? | Y11 có đủ đầu vào và là mốc chung dễ giải thích. Báo cáo cả bốn trung bình, nêu rõ ô cao nhất. Không chọn lại cấu hình riêng cho từng tập test rồi đem so baseline. |
| 3. Có thể coi bốn đầu vào phụ là thay thế hoàn toàn cho tiến độ ATP không? | Hai KTC chứa 0 còn bao trùm cả mức tăng và giảm có ý nghĩa vận hành. Chưa có kiểm định tương đương. Ví dụ ở $t+1,t+2$ cũng cho thấy bốn đầu vào không xác định duy nhất tuổi. |
| 4. Tại sao thêm thông tin lại cho kết quả thấp hơn trên TLE? | Đây là kết quả của chính sách được huấn luyện và chọn theo validation. Có sự phân tán theo seed và cấu trúc lưu lượng khác nhau. Ba chỉ số chuyển liên kết chưa xác định cơ chế giảm. Giữ nguyên kết quả âm và giới hạn giải thích. |
| 5. Tỷ lệ phục vụ chỉ khoảng 4% có làm vô hiệu thí nghiệm không? | Bài đang kiểm tra một cấu hình có mức phục vụ thấp. Nêu rõ số nguồn, số terminal, tải tổng hợp, định tuyến và tỷ lệ phục vụ. Điều đó giới hạn tính đại diện, song so sánh cùng cửa sổ và cùng cầu trong một cấu hình vẫn có ý nghĩa. Không suy rộng thành hiệu năng mạng Starlink thương mại. |
| 6. GNN có cần thiết không khi Local MLP nhanh hơn? | Chênh lệch lượng dữ liệu Graph PPO với Local MLP có KTC chứa 0. Giữ Graph PPO làm đối tượng nghiên cứu quan sát. Không tuyên bố message passing là nguồn gốc của mức +14,3%. |
| 7. Liệu kết luận có đổi khi dùng seed ghép cặp? | Hai hiệu ứng theo hàng khi bỏ nhóm phụ giữ hướng trong phân tích chính và kiểm tra dùng chung seed. Tương tác TLE có KTC thay đổi trạng thái chứa 0. Báo cả hai cách, phân biệt phát hiện mô tả và bằng chứng về tương tác. |

## 10. Thứ tự sửa và tiêu chí nghiệm thu

### 10.1. Nếu chỉ có một lượt sửa

| Thứ tự theo nội dung | Dòng trong bản gốc | Kết quả mong đợi |
|---|---|---|
| 1 · Sửa kết quả chính | 177–198, 202, 220, 237–239, 249–260 | Người đọc thấy cả hai dấu trong một bảng. Không còn đoạn TLE lặp ở 5.3. Các hàng so sánh có mốc đúng. |
| 2 · Đồng bộ phạm vi kết luận | 25, 34, 284 | Abstract và Conclusion cùng trả lời một câu hỏi. Xóa nhận định hai terminal là nguyên nhân chính tại cả ba vị trí gốc 25, 254, 284. |
| 3 · Đảm bảo mô tả khớp mã | 96, 148, 158, 171, 173, 175 | Ghi đúng đầu vào bị che, quy tắc BC, checkpoint bước 0, đơn vị bootstrap và hai nhánh trễ 0 s. |
| 4 · Cân đối trang | 123, 265, 270–272, 281 | Sơ đồ và chú giải đọc được, giữ đúng phạm vi Hình 4, kết luận và tài liệu tham khảo vừa trang 10. |

### 10.2. Kiểm tra sau khi ghép

- [ ] Tìm `14.3` và `13.4`. Cả hai đều gắn với điều kiện bỏ nhóm phụ và cùng chiều bật trừ tắt.
- [ ] Tìm `84.4`. Tử số là 9.965,4 Gbit của Y11 trên mesh. Mẫu số là 11.812,2 Gbit của RH-MILP bốn khe. Không dùng 10.344,2 của Y10.
- [ ] Tìm `nonmaximal`, `pre-PPO` và `leave-one-seed-out`. Không còn số cố định 5/960, không mô tả mọi checkpoint đều qua PPO, không nhầm 5/5 ước lượng với 4/5 KTC.
- [ ] Tìm `drives`, `dominates`, `equivalent`, `guarantee` và `optimal`. Mỗi từ còn lại phải phù hợp với phép đo hoặc giới hạn đã nêu.
- [ ] Kiểm tra KTC đi kèm đúng đại lượng. Dùng Gbit/episode cho chênh lệch tuyệt đối, % cho thay đổi tương đối và điểm phần trăm cho chênh lệch tỷ lệ phục vụ.
- [ ] Dẫn lần đầu theo thứ tự Bảng 1 → 2 → 3. Không để lại hàng *No direct ATP state* trùng lặp ở Bảng 3. Giữ bốn hình, ba bảng, chín phương trình đánh số và đủ tài liệu tham khảo.
- [ ] Nếu dùng trình biên dịch khác và bị tràn sang trang 11, rút đoạn *Additional checks* ở dòng 260 trước, sau đó rút câu cuối về $S=128$. Giữ Bảng 1, câu về độ nhạy seed và giới hạn của so sánh TLE. Tránh ép lề hoặc giảm cỡ chữ toàn bài.

### 10.3. Kết quả ghép thử

[Xem trước phương án B trên PDF 10 trang](XEM_TRUOC_PHUONG_AN_B_2026-12-18.pdf) · Tôi ghép 19 khối LaTeX ở mục 3–8 lên bản sao tạm của nguồn đã ghi đầu file, giữ nguyên lớp `llncs` và tài nguyên hình, biên dịch bằng Tectonic với bộ tài nguyên cục bộ. Bản xem trước dùng Hình 2 rộng 68% và Hình 3 rộng 72% chiều rộng dòng. Log cuối không có cảnh báo tràn dòng, thiếu trích dẫn hoặc tham chiếu chưa xác định. Tôi đã kiểm tra trực quan cả 10 trang.

| Trang xem trước | Nội dung nên đối chiếu |
|---|---|
| 1 | Abstract và toàn bộ Introduction. Hai mức thay đổi trái dấu xuất hiện liền nhau. |
| 2–4 | Mô hình, quy tắc sẵn sàng và ví dụ hai khe có cùng đầu vào phụ. |
| 5–6 | Hình 2, BC, checkpoint và giao thức thống kê. |
| 7 | Bảng 1, kết quả hành vi và độ nhạy. |
| 8 | Bảng 2–3, đối chiếu thời gian, trễ vật lý và gateway. |
| 9 | Hình 3–4, quét trễ và mở rộng quy mô. |
| 10 | Conclusion và 12 mục tài liệu tham khảo. |

Đây là bản xem trước để tác giả lựa chọn và tích hợp. Việc vừa 10 trang được kiểm tra với cấu hình cục bộ. Chữ trong Hình 2 và hai bảng trang 8 vẫn khá nhỏ, nên kiểm tra ở kích thước in trước khi gửi. Đợt rà này không xác minh độc lập nội dung của 12 tài liệu tham khảo hoặc quy định nộp bài mới nhất của hội nghị.

## 11. Nguồn để lần ngược khi sửa số

- **Mã mô hình** · [Quan sát và các cờ che đầu vào](../../../src/leo_graph_rl/env.py), [tuổi và trạng thái ATP](../../../src/leo_graph_rl/atp.py), [chọn checkpoint](../../../src/leo_graph_rl/train.py).
- **Bảng 1** · [Kết quả bốn ô mesh](../../../results/revision_20261216_icisn/mesh_2x2/mesh_2x2_summary.json), [bốn ô và phép bỏ từng seed trên TLE](../../../results/tle_extension_3Oe2fIQb/tle_factorial.json), [tỷ lệ và hành vi TLE](../../../results/tle_extension_3Oe2fIQb/tle_extra_stats.json).
- **CSV mesh** · [Y00](../../../results/paper_v04/dynamic_mesh/no_atp/), [Y10](../../../results/revision_20261216_icisn/mesh_2x2/no_recent_use_only/), [Y01](../../../results/revision_20261215_091643/E01_mesh/no_atp_progress/), [Y11](../../../results/paper_v04/dynamic_mesh/graph/). Các đường dẫn TLE tương ứng ở mục 5.1. Mỗi thư mục chứa `eval_seed_*/per_trace.csv`.
- **Trễ 0 s** · [Số liệu theo cửa sổ](../../../results/tle_extension_3Oe2fIQb/tle_delay.csv), [trung bình và KTC các nhánh](../../../results/tle_extension_3Oe2fIQb/tle_delay_summary.json).
- **Các kiểm tra khác** · [Chín cấu hình ngày và gateway](../../../results/revision_20261216_icisn/tle_robustness/tle_multiday_gateway.json), [đo thời gian quyết định và toàn bước](../../../results/revision_20261215_091643/review_checks/p06_uniform_latency.json), [so sánh theo quy mô](../../../results/revision_20261216_icisn/scale_paired/).

**Phạm vi kiểm tra** · Tôi đối chiếu các trung bình của tám ô, đếm dấu theo trace và tính lại KTC hai chiều của các đối chiếu chính từ CSV đã lưu với 50.000 lần lấy mẫu, seed 0. Các bước này chỉ xử lý kết quả có sẵn. Không chạy lại chính sách, bộ giải, mô phỏng quỹ đạo hay huấn luyện. Gợi ý về dung lượng ra gateway ở mục 6.3 dựa trên phân tích hậu kiểm đã lưu trước đó và không được đưa vào bản xem trước.
