# Kế hoạch chạy bổ sung cho main_gpt.tex

**Ngày 17/12/2026 · Đối tượng là [bản thảo](../main_gpt.tex) và [PDF 10 trang](../main_gpt.pdf).**

## 1. Quyết định chạy

Nếu chỉ còn thời gian cho một thí nghiệm, hãy hoàn tất **ô Y10 trên TLE ngày 01/12/2026**. Đây là phép thử trực tiếp cho câu hỏi của bài. Khi bỏ bốn đầu vào phụ, việc cung cấp tuổi liên kết và trạng thái sẵn sàng có giúp tăng lượng dữ liệu chuyển được trên mạng có quỹ đạo thực và lưu lượng giả lập hay không?

| Thứ tự | Việc cần làm | Khối lượng | Đầu ra chính |
|---|---|---|---|
| Đã xong | Tính KTC cho hai mức tăng tương đối trên mesh, kiểm tra dữ liệu TLE và tổng hợp chỉ số đã lưu | Không huấn luyện | Phần 2 và phụ lục A |
| P0 | Bổ sung Y10 với BC và PPO, giữ ATP vật lý 20 s | 5 lần huấn luyện, 50 episode test | `Y10/seed_*/best_model.pt` và `Y10/eval_seed_*/per_trace.csv` |
| P0 | Ghép bốn ô, bootstrap hai chiều và kiểm tra độ nhạy theo seed | Phân tích CSV, không train | `tle_factorial.json` |
| P1 | Đo tỷ lệ đích có đường đi, kiểm tra độ nhạy với ATP bằng 0 | Chạy lại suy luận và hai MILP trên cùng 10 cửa sổ | `tle_delay.csv` |
| Tùy chọn | Tách ảnh hưởng vật lý khỏi thay đổi quyết định bằng cách phát lại cùng lịch | Dùng chính các lịch P1, không train | Cột `fixed_zero_gbit` trong `tle_delay.csv` |

**Trạng thái khi lập kế hoạch.** Chưa chạy Y10 hay phép thử TLE 0 s. Đã kiểm tra cú pháp các khối lệnh, chạy phần 3 trong thư mục tạm và chạy phụ lục A. Các bước P0 và P1 chưa được chạy xuyên suốt. Bốn sửa đổi của bản thảo đã hoàn thành, độc lập với P0 và P1. Nếu dừng ở bản hiện tại, giữ phát biểu giới hạn ở `5.3 rằng chưa kiểm chứng được hiệu ứng khi bỏ bốn đầu vào trên TLE. Không cần chạy lại mesh, mở rộng kích thước mạng, thêm kiến trúc hoặc điều chỉnh siêu tham số để tìm kết quả thuận lợi.

## 2. Những gì đã xác minh

### 2.1. Ba ô TLE có thể dùng lại

Ký hiệu `Yab` gồm `a` chỉ việc cung cấp trực tiếp trạng thái ATP và `b` chỉ nhóm bốn đầu vào phụ. Giá trị 1 nghĩa là bật. Mỗi ô chứa ma trận 5 seed huấn luyện × 10 cửa sổ test. Mỗi phần tử là Gbit trong một episode 600 s.

| Ô | Direct ATP | Bốn đầu vào phụ | Trung bình ± SD giữa 5 seed, Gbit | Thư mục từ gốc dự án |
|---|---|---|---:|---|
| Y11 | Bật | Bật | 2.668,12 ± 149,16 | `results/paper_v04/starlink_tle/graph` |
| Y01 | Tắt | Bật | 2.689,08 ± 125,17 | `results/revision_20261215_091643/E01_tle/no_atp_progress` |
| Y10 | Bật | Tắt | Chưa có | `$OUT/Y10` |
| Y00 | Tắt | Tắt | 2.804,35 ± 126,53 | `results/revision_20261215_091643/E02/no_atp` |

- Đã kiểm tra 32/32 tệp NPZ khớp manifest SHA-256 và 15/15 checkpoint cũ khớp seed, phiên bản quan sát, độ dài preview và cờ che đầu vào. Hai kiểm thử về mặt nạ và bootstrap 2×2 đã qua.
- Giữ nguồn Y11 đúng với Bảng 2. Không tự thay bằng một lần huấn luyện khác trong `E04_tle`. Y00 nằm trong `E02/no_atp`. Tên này chỉ việc ẩn sáu đầu vào. Trễ vật lý ở cả ba ô vẫn là 20 s.
- Bốn đầu vào phụ là `previous`, `delay`, `price_observed`, `edge_load`. Hai đầu vào trực tiếp là `atp_progress` và `ready_if_kept`. Cả bốn ô giữ `price` và `dual_potential`. Vì vậy không diễn giải Y00 là chính sách không có thông tin quá khứ.
- Cặp Y11 − Y01 đã cho −20,96 Gbit. Cặp Y11 − Y00 cho −136,24 Gbit nhưng thay đổi cả sáu đầu vào. Giá trị thứ hai không thay thế được Y10 − Y00.

### 2.2. Mức sử dụng gateway và khả năng kết nối

Từ `per_trace.csv` của Y11 và `results/paper_v04/starlink_tle/baselines/per_trace.csv` trên TLE danh định, đã tính các trung bình sau.

| Phương pháp | Gbit/episode | Cầu được phục vụ | Mức sử dụng gateway | Cặp nguồn–đích có đường đi |
|---|---:|---:|---:|---:|
| Graph PPO đầy đủ | 2.668,12 | 4,04% | 11,12% | 6,67% |
| Myopic MILP | 2.961,96 | 4,52% | 12,34% | 6,49% |
| RH-MILP, W = 4 | 2.968,12 | 4,54% | 12,37% | 6,45% |

Tính từng episode rồi lấy trung bình. Cột cầu dùng `served_demand_ratio`. Cột gateway dùng `mean_gateway_utilization`. Hai nguồn đều cấp 20 Gbit/s nên cũng có thể đối chiếu bằng `delivered_gbit / 24000`. Cột cuối là `1 − disconnected_commodity_fraction`. Mẫu số đếm các cặp nguồn–đích có cung và cầu dương theo khe. Một đích có đường đi từ cả hai nguồn được đếm hai lần.

**Hệ quả.** Các gateway còn dư dung lượng cấp lưu lượng khi tính trên toàn episode. Chưa thể quy tỷ lệ phục vụ khoảng 4% cho riêng ATP hoặc số gateway. Tỷ số 24.000/65.454 ≈ 36,67% là trần theo tổng cung chia tổng cầu gộp. Cột cầu trong bảng là trung bình các tỷ lệ từng episode. Để đếm đích duy nhất và tách giới hạn đường đi khỏi lưu lượng thực nhận, thực hiện P1.

## 3. Chuẩn bị cho P0

Các khối Bash dưới đây dùng cùng một terminal, chạy theo thứ tự từ gốc `leo_graph_rl_env`. Lệnh tạo thư mục mới để giữ nguyên checkpoint và CSV cũ. Nếu tiếp tục sau khi đóng terminal, đặt lại `OUT` bằng đường dẫn đã in, giữ các biến môi trường và bỏ qua bước tạo thư mục mới.

```bash
cd /home/dung/Downloads/leo_rl_env/leo_graph_rl_env
set -euo pipefail
export PY=/home/dung/miniconda3/envs/atp-pce-leo/bin/python
export PYTHONPATH="$PWD/src:$PWD"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TORCH_NUM_THREADS=1
export DATA="$PWD/data/processed/starlink_suite"
export CFG="$PWD/configs/starlink_tle.yaml"
export REV="$PWD/results/revision_20261215_091643"
export OUT
OUT=$(mktemp -d "$PWD/results/tle_extension_XXXXXXXX")
printf 'OUT=%s\n' "$OUT"
sha256sum -c "$REV/traces.sha256"
cmp "$CFG" "$REV/starlink_tle.yaml"
"$PY" -m pytest -q -p no:cacheprovider tests/test_icisn_revision.py \
  -k 'hide_recent_use or 2x2_bootstrap'
"$PY" - <<'PY'
import os, numpy as np
from pathlib import Path
from leo_graph_rl.scenario import Trace
base = Path(os.environ["DATA"])
groups = []
for part, n in [("train",16), ("val",6), ("test",10)]:
    files = sorted((base/part).glob("*.npz"))
    assert len(files) == n, (part,len(files))
    ts = [Trace.load(f) for f in files]
    assert all(t.num_satellites == 24 and t.horizon == 60 and
               t.slot_seconds == 10 and (t.delay_slots == 2).all() for t in ts)
    groups.extend(t.label for t in ts)
    print(part, n, [t.label for t in ts] if part == "test" else "")
assert len(set(groups)) == 32
PY
cp "$CFG" "$OUT/config_frozen.yaml"
sha256sum "$CFG" src/leo_graph_rl/*.py scripts/run_icisn_checks.py > "$OUT/code.sha256"
```

**Giữ cố định** bộ TLE 30/11, ngày mô phỏng 01/12, quy tắc `top_degree` và đúng các tệp test sẵn có. Giờ bắt đầu UTC là 00:45, 03:00, 05:15, 08:15, 10:30, 12:45, 15:00, 17:15, 20:15 và 22:30. Không dựng lại dataset. Nếu kiểm tra hash, cấu hình hay ID không khớp, kiểm tra nguồn dữ liệu trước khi ghép.

## 4. P0 — Train và đánh giá đúng ô Y10

### 4.1. Chạy seed đầu tiên với đầy đủ BC

Dùng riêng `--no-recent-use` để che bốn cột. Không thêm `--no-atp-progress`, `--no-atp-observation`, `--no-dual` hoặc `--delay-surrogate`. Cờ `--quick` bỏ qua BC trong `train.py` nên không dùng để xác nhận quy trình TLE. Chạy seed 2026 đầy đủ làm lần đầu tiên trong năm seed.

Giữ actor graph 3 lớp, 64 kênh, matching cực đại, preview 12 khe, teacher RH-MILP bốn khe, 15 epoch BC cho actor và 35 cho critic. PPO dùng 80 cập nhật × 8 episode, learning rate ban đầu 0,00025, gamma 0,99 và GAE 0,95. Chọn `best_model.pt` theo validation, cho phép update 0. Kiểm tra bằng số mẫu và cấu hình trước khi chạy tiếp. Thời gian tham khảo từ Y01 là 910–1.240 giây/seed, tổng khoảng 95 phút cho năm seed chạy nối tiếp. Thời gian thực tùy tải CPU.

```bash
train_tle_y10() {
  local seed="$1"
  local dest="$OUT/Y10/seed_$seed"
  mkdir -p "$OUT/Y10"
  mkdir "$dest"
  "$PY" -u -m leo_graph_rl.train --config "$OUT/config_frozen.yaml" \
    --trace-dir "$DATA/train" --val-trace-dir "$DATA/val" \
    --seed "$seed" --device cpu --no-recent-use \
    --out "$dest" 2>&1 | tee "$dest/train.log"
  "$PY" - "$dest" "$seed" <<'PY'
import sys, json, csv
from pathlib import Path
from leo_graph_rl.evaluate import load_checkpoint
p, s = Path(sys.argv[1]), int(sys.argv[2])
run = json.loads((p/"config.json").read_text())["_run"]
_, ck = load_checkpoint(p/"best_model.pt")
assert ck["train_seed"] == s and ck["obs_version"] == 3
assert ck["hide_recent_use"] and not any(ck[k] for k in
    ("hide_atp","hide_atp_progress","hide_dual","delay_surrogate"))
assert ck["environment_config"]["preview_slots"] == 12
assert run["bc_epochs"] == 15 and run["bc_teacher"] == "rolling_milp"
assert run["bc_stats"]["n_samples"] == 960 and run["bc_val"] is not None
assert run["best_update"] == ck["training_updates"]
assert run["best_update"] in range(0,81,10)
assert len(list(csv.DictReader((p/"history.csv").open()))) == 80
print(s,run["best_update"],run["best_val"],run["bc_stats"])
PY
}
train_tle_y10 2026
```

Nếu kiểm tra lỗi, giữ lại log và xử lý nguyên nhân trước khi chạy tiếp. Thư mục đã tồn tại sẽ khiến `mkdir` dừng để tránh ghi đè. Nếu mở lại terminal, nạp lại định nghĩa hàm ở trên rồi gọi các seed còn thiếu.

### 4.2. Hoàn tất 5 seed và đánh giá

Sau khi xác nhận seed 2026 hợp lệ, chạy bốn seed còn lại. Đánh giá trên test sau khi khóa cấu hình. Giữ `evaluation.methods` chỉ gồm `graph_ppo` trong bản cấu hình nạp vào bộ nhớ. Cấu hình gốc có nhiều baseline và sẽ tạo nhiều hàng cho cùng một trace nếu chạy thẳng CLI mặc định.

```bash
for seed in 2027 2028 2029 2030
do
  train_tle_y10 "$seed"
done
"$PY" - <<'PY'
import os, hashlib, json
from pathlib import Path
from leo_graph_rl.config import load
from leo_graph_rl.evaluate import evaluate_config
out = Path(os.environ["OUT"])
cfg = load(str(out/"config_frozen.yaml"))
cfg["evaluation"]["methods"] = ["graph_ppo"]
for s in range(2026,2031):
    ck = out/f"Y10/seed_{s}/best_model.pt"
    dst = out/f"Y10/eval_seed_{s}"
    dst.mkdir(exist_ok=False)
    rows, _ = evaluate_config(cfg, checkpoint=str(ck), outdir=dst,
        trace_dir=Path(os.environ["DATA"])/"test", bootstrap_reps=2000)
    assert len(rows) == len({r["trace"] for r in rows}) == 10
    assert all(r["method"] == "graph_ppo" for r in rows)
    meta = dict(train_seed=s,checkpoint_sha256=hashlib.sha256(ck.read_bytes()).hexdigest(),
                traces=[r["trace"] for r in rows])
    (dst/"provenance.json").write_text(json.dumps(meta,indent=2))
PY
```

Trong CSV, `seed` là hạt giống đánh giá theo trace, khác với seed huấn luyện lấy từ tên thư mục. Không lấy KTC một chiều trong từng `summary.json` để kết luận về năm mô hình.

### 4.3. Ghép bốn ô và phân tích thống kê

Dùng các phép so sánh sau, tính trên Gbit/episode. Mỗi hiệu ứng là chênh lệch giữa các trung bình sau khi ghép cùng cửa sổ.

| Đại lượng | Công thức | Câu hỏi |
|---|---|---|
| Δoff, ưu tiên chính | Y10 − Y00 | Khi thiếu bốn đầu vào phụ, thông tin ATP có giúp không? |
| Δon | Y11 − Y01 | Khi có bốn đầu vào phụ, còn lợi ích nào không? |
| Hiệu ứng trung bình | (Δoff + Δon)/2 | Trung bình hai điều kiện có trọng số bằng nhau |
| Tương tác | Δon − Δoff | Hiệu ứng có giảm khi thêm bốn đầu vào phụ không? |
| Chênh lệch cho Bảng 3 | Y11 − Y10 | Mô hình đầy đủ so với cấu hình thiếu bốn đầu vào phụ |

Dùng `compute_2x2_bootstrap` trong [run_icisn_checks.py](../../../scripts/run_icisn_checks.py). Mỗi lần lặp lấy cùng chỉ số cửa sổ cho cả bốn ô. Phân tích chính lấy mẫu seed độc lập giữa các chính sách huấn luyện riêng. Phân tích độ nhạy dùng chung chỉ số seed. Mỗi phép tính dùng 50.000 lần lặp và seed bootstrap 0. Bỏ lần lượt cùng một seed huấn luyện khỏi cả bốn ô để đánh giá độ nhạy.

```bash
"$PY" - <<'PY'
import os, json, csv, hashlib, numpy as np
from pathlib import Path
from scripts.run_icisn_checks import SEEDS, _load_seed_matrix, compute_2x2_bootstrap
from leo_graph_rl.evaluate import load_checkpoint
from leo_graph_rl.scenario import Trace
out, rev, data = map(lambda key: Path(os.environ[key]), ("OUT","REV","DATA"))
roots = dict(Y11=Path("results/paper_v04/starlink_tle/graph"),
             Y01=rev/"E01_tle/no_atp_progress", Y10=out/"Y10", Y00=rev/"E02/no_atp")
expected = [Trace.load(f).label for f in sorted((data/"test").glob("*.npz"))]
assert SEEDS == list(range(2026,2031)) and len(set(expected)) == 10
mats, stats = {}, {}
for k,p in roots.items():
    names,x = _load_seed_matrix(p)
    assert names == expected, k
    mats[k] = x
    rows = []
    for s in SEEDS:
        ck = p/f"seed_{s}/best_model.pt"
        _,info = load_checkpoint(ck)
        assert info["train_seed"] == s and info["environment_config"]["preview_slots"] == 12
        flags = ("hide_atp","hide_atp_progress","hide_recent_use","hide_dual")
        assert tuple(bool(info.get(f,False)) for f in flags) == (k=="Y00",k=="Y01",k=="Y10",False)
        folder = p/f"eval_seed_{s}"
        if k == "Y10":
            meta = json.loads((folder/"provenance.json").read_text())
            assert meta["checkpoint_sha256"] == hashlib.sha256(ck.read_bytes()).hexdigest()
        with (folder/"per_trace.csv").open() as f:
            rows.extend(csv.DictReader(f))
    assert len(rows) == 50 and all(r["method"]=="graph_ppo" for r in rows)
    stats[k] = dict(mean_gbit=float(x.mean()),seed_sd=float(x.mean(1).std(ddof=1)))
    for name in ("starts","occupied_unready_fraction","avg_active_links",
                 "served_demand_ratio","mean_gateway_utilization","disconnected_commodity_fraction"):
        stats[k][name] = float(np.mean([float(r[name]) for r in rows]))
for k,ref in dict(Y11=2668.12,Y01=2689.08,Y00=2804.35).items():
    assert abs(stats[k]["mean_gbit"]-ref)<0.01, k
def effects(x):
    return compute_2x2_bootstrap(x, reps=50000, seed=0)
res = dict(seeds=SEEDS, traces=expected, cells=stats, effects=effects(mats),
           leave_one_out={s:effects({k:np.delete(x,j,axis=0) for k,x in mats.items()})
                          for j,s in enumerate(SEEDS)})
with (out/"tle_factorial.json").open("x") as f:
    json.dump(res,f,indent=2,allow_nan=False)
print(json.dumps(res["effects"],indent=2))
PY
```

**Cách đọc.** Nếu Δoff có KTC nằm trên 0, được nói rằng hiệu ứng dương cũng xuất hiện trong cấu hình TLE danh định. Nếu KTC chứa 0, ghi nhận độ bất định và tránh kết luận hai phương án tương đương. Nếu KTC nằm dưới 0, báo cáo chiều đảo và đối chiếu số lần khởi tạo, tỷ lệ đang thu nhận cùng số liên kết sẵn sàng. Muốn nói hai điều kiện khác nhau phải đọc KTC của tương tác. Nếu đổi cách lấy mẫu seed hay bỏ một seed làm KTC chạm 0, báo rõ độ nhạy. Các KTC riêng lẻ không hiệu chỉnh đa so sánh.

## 5. P1 — Kiểm tra tỷ lệ phục vụ thấp trên TLE

Chỉ làm sau P0 nếu cần lý giải cơ chế. Có thể chạy độc lập bằng thiết lập phần 3. Dùng Graph PPO đầy đủ với năm checkpoint, Myopic MILP và RH-MILP W = 4. Giữ nguyên 10 cửa sổ danh định, terminal, cung, cầu, gateway, dung lượng và cấu hình solver. Mỗi episode bắt đầu từ trạng thái rỗng.

| Nhánh | Lịch chọn cạnh | Trễ vật lý | Ý nghĩa |
|---|---|---|---|
| A | Ra quyết định lại ở 20 s | 2 khe | Đối chiếu Bảng 2 |
| B | Ra quyết định lại ở 0 s | 0 khe | Độ nhạy toàn hệ thống khi bỏ trễ |
| C | Phát nguyên 60 matching của A | 0 khe | Độ nhạy khi giữ lịch cố định |

**Bẫy kỹ thuật.** Với trace NPZ, sửa `atp_seconds` trong YAML không thay được `trace.delay_slots`. Chỉ tạo bản sao trong bộ nhớ. Nhánh B vẫn dùng trọng số học ở 20 s nên có thay đổi phân phối đầu vào. Nhánh C dùng đúng lịch A và giải lại định tuyến. Không ép chênh lệch C − A phải dương vì tập đường đi có thể đổi khi thêm liên kết sẵn sàng.

Đo tỷ lệ đích có đường đi bằng số cặp (khe, đích có cầu dương) tiếp cận được từ **ít nhất một** gateway chia tổng số cặp (khe, đích có cầu dương). Mỗi đích chỉ đếm một lần trong một khe dù có đường từ cả hai gateway. Đồng thời đo tỷ lệ nhu cầu nằm tại các đích đó, có trọng số theo Gbit/s. Đường đi tồn tại không bảo đảm LP cấp lưu lượng.

Đoạn dưới gọi lại LP để đọc tập đường đi. Không sử dụng thời gian của đoạn này làm số liệu latency. Có 70 episode cho mỗi nhánh, tổng cộng 210 episode kể cả phát lại. Để bỏ nhánh C, bỏ lần gọi có `fixed=actions`, bỏ bộ `("fixed_zero",c)` khỏi vòng lặp ghi CSV và bỏ `"fixed_zero"` khỏi danh sách nhánh ở phần 5.1.

```bash
"$PY" - <<'PY'
import os, csv, dataclasses, numpy as np
from pathlib import Path
from leo_graph_rl.config import load
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.atp import transition
from leo_graph_rl.routing import evaluate
from leo_graph_rl.scenario import Trace
from leo_graph_rl.baselines import choose
from leo_graph_rl.evaluate import load_checkpoint, env_settings
out = Path(os.environ["OUT"])
cfg = load(str(out/"config_frozen.yaml"))
files = sorted((Path(os.environ["DATA"])/"test").glob("*.npz"))
assert len(files)==10
def episode(tr, method, model, state, fixed=None):
    env = ATPLaserEnv(tr, **env_settings(cfg["environment"],state))
    obs,_ = env.reset()
    actions = []
    vol = covered = total = covered_load = 0.0
    for t in range(tr.horizon):
        if fixed is not None:
            action = fixed[t].copy()
        elif model is not None:
            action = model.sample(obs,deterministic=True)[0]
        else:
            action = choose(env,method)
        actions.append(action.copy())
        _,_,ready = transition(env.state,action,tr.delay_slots)
        route = evaluate(tr,t,ready)
        targets = set(np.flatnonzero(tr.demand_gbps[t]>0))
        seen = {d for _,d in route.paths} & targets
        covered += len(seen)
        total += len(targets)
        covered_load += sum(tr.demand_gbps[t,d] for d in seen)
        obs,_,_,_,info = env.step(action)
        assert not info["action_repaired"]
        assert np.isclose(route.throughput_gbps,info["throughput_gbps"])
        if not tr.delay_slots.any():
            assert info["atp_occupancy"] == 0
        vol += info["delivered_gbit"]
    assert len(actions)==60 and total>0
    return actions,dict(gbit=vol,reach=covered/total,
        reachable_demand=covered_load/tr.demand_gbps.sum(),
        served=vol/(tr.slot_seconds*tr.demand_gbps.sum()),
        utilization=vol/(tr.slot_seconds*tr.gateway_gbps.sum()))
runs = [("graph_ppo",s) for s in range(2026,2031)]
runs += [("myopic_milp",None),("rolling_milp_w4",None)]
rows = []
for method,s in runs:
    model,state = None,{}
    if s is not None:
        ck = Path("results/paper_v04/starlink_tle/graph")/f"seed_{s}/best_model.pt"
        model,state = load_checkpoint(ck)
        assert state["train_seed"] == s and not any(state.get(k,False) for k in
              ["hide_atp","hide_atp_progress","hide_recent_use","hide_dual"])
    for f in files:
        tr = Trace.load(f)
        assert np.all(tr.delay_slots==2)
        zero = dataclasses.replace(tr,delay_slots=np.zeros_like(tr.delay_slots))
        actions,a = episode(tr,method,model,state)
        _,b = episode(zero,method,model,state)
        _,c = episode(zero,method,model,state,fixed=actions)
        row = dict(method=method,train_seed=s,trace=tr.label)
        for tag,metrics in [("base",a),("zero",b),("fixed_zero",c)]:
            row.update({tag+"_"+k:float(v) for k,v in metrics.items()})
        rows.append(row)
assert len(rows)==70
with (out/"tle_delay.csv").open("x",newline="") as f:
    w = csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
PY
```

**Kiểm tra và báo cáo**

1. Đối chiếu từng cửa sổ và trung bình nhánh A với dữ liệu ở phần 2. Nếu chênh lệch, kiểm tra cấu hình, phiên bản thư viện, seed và giới hạn solver. Không ghi đè Bảng 2. Không gộp A từ lần chạy cũ với B và C từ lần mới nếu A không tái hiện được.
2. Đọc `zero_gbit − base_gbit` và `fixed_zero_gbit − base_gbit` theo cặp. Graph PPO dùng cùng chỉ số seed và trace giữa A, B, C vì cùng checkpoint. MILP chỉ lấy mẫu lại 10 cửa sổ. Không coi 600 khe là 600 mẫu độc lập.
3. Nếu `reachable_demand` thấp ở cả A và B, kiểm tra tính liên thông của các matching. Nếu nó cao hơn nhiều so với `served`, xem tiếp dung lượng trên các đường đi và cạnh bão hòa. Không dùng khoảng cách này để quy kết duy nhất cho một nguyên nhân.
4. Nếu cần tách giới hạn do hình học, tính thêm mức tiếp cận trên toàn bộ cạnh nhìn thấy, tốc độ dương, bỏ ràng buộc terminal. Đây là cận trên về khả năng kết nối. Không ghi nó thành thông lượng đạt được của một scheduler.

### 5.1. Tổng hợp P1 và khoảng tin cậy ghép cặp

Đoạn này giữ nguyên các cặp bằng cách lấy hiệu trước khi bootstrap. MILP có một lịch cho mỗi cửa sổ nên chỉ lấy mẫu lại theo cửa sổ. Chạy sau khi có `tle_delay.csv`.

```bash
"$PY" - <<'PY'
import os,csv,json,numpy as np
from pathlib import Path
out=Path(os.environ["OUT"])
with (out/"tle_delay.csv").open() as f:
    rows=list(csv.DictReader(f))
report={}
for m in ["graph_ppo","myopic_milp","rolling_milp_w4"]:
    r=[x for x in rows if x["method"]==m]
    seeds=sorted({x["train_seed"] for x in r})
    ts=sorted({x["trace"] for x in r})
    idx={(x["train_seed"],x["trace"]):x for x in r}
    assert len(ts)==10 and len(seeds)==(5 if m=="graph_ppo" else 1)
    assert len(idx)==len(r)==len(ts)*len(seeds)
    def matrix(k):
        return np.array([[float(idx[s,t][k]) for t in ts] for s in seeds])
    rng=np.random.default_rng(0)
    ti=rng.integers(0,10,(50000,10))
    si=rng.integers(0,len(seeds),(50000,len(seeds)))
    report[m]={}
    for metric in ("gbit","reach","reachable_demand","served","utilization"):
        a=matrix("base_"+metric)
        res={"base":float(a.mean())}
        for branch in ("zero","fixed_zero"):
            b=matrix(branch+"_"+metric)
            diff=b-a
            draws=diff[si[:,:,None],ti[:,None,:]].mean(axis=(1,2))
            res[branch]={"mean":float(b.mean()),"change":float(diff.mean()),
                         "ci95_change":np.percentile(draws,[2.5,97.5]).tolist()}
        report[m][metric]=res
    print(m,report[m]["gbit"])
with (out/"tle_delay_summary.json").open("x") as f:
    json.dump(report,f,indent=2,allow_nan=False)
PY
```

Các tỷ lệ được lưu dưới dạng số từ 0 đến 1. Nhân chênh lệch tỷ lệ với 100 khi báo cáo theo điểm phần trăm.

## 6. Khi có kết quả, sửa bản thảo ở đâu?

- **Bảng 3, hàng No supplementary inputs.** Điền Y11 − Y10, KTC hai chiều với seed độc lập. Không điền Δoff vào hàng này. Giữ dấu gạch ở những ô khác chưa đo.
- **Mục 5.3, Orbital traces.** Thay câu về phép so sánh chưa chạy bằng Δoff và KTC. Nếu đủ chỗ, thêm tương tác và kiểm tra độ nhạy. Đặt số liệu cạnh kết quả mesh tương ứng. Dùng Gbit/episode hoặc tỷ lệ có mẫu số rõ ràng.
- **Mục 5.1.** Nếu đưa P1 lên bài, ghi rõ cùng cửa sổ, chính sách học ở 20 s, trễ thay trong trace và nhánh giữ lịch. Không gộp ba nhánh thành một kết quả.
- **Abstract và Conclusion.** Chỉ mở rộng sang TLE khi phép thử tương ứng hỗ trợ kết luận. Một bộ TLE duy nhất không đại diện cho mọi cấu hình quỹ đạo. Giữ kết quả hai MILP đứng đầu nếu vẫn mô tả cùng chín thiết lập cũ.
- **Sau cùng.** Giữ log, tệp cấu hình và thống kê theo seed ngoài bài. Kiểm tra bảng theo thứ tự 1 → 2 → 3, số trang và cảnh báo sau khi biên dịch.

```bash
cd /home/dung/Downloads/leo_rl_env/leo_graph_rl_env/docs/springer
tectonic -C --keep-logs main_gpt.tex
pdfinfo main_gpt.pdf | grep Pages
grep -Ei 'warning|overfull|underfull|undefined' main_gpt.log || true
```

## Phụ lục A. Tái lập hai khoảng tin cậy đã dùng trong Abstract

Đã tính từ 20 CSV mesh bằng đúng thứ tự lấy mẫu trong `compute_2x2_bootstrap`. Mỗi lần lặp tính `100 × (mean_on / mean_off − 1)` với mẫu số lấy lại trong chính lần lặp đó. Không lấy trung bình các tỷ lệ từng trace và không chia hai cận KTC Gbit cho một mẫu số cố định.

| Nhóm phụ | Cặp | Mức tăng trung bình | KTC 95% tương đối | KTC 95% tuyệt đối, Gbit |
|---|---|---:|---:|---:|
| Tắt | Y10 so với Y00 | 14,3% | [5,2%, 27,9%] | [497,7, 2.278,2] |
| Bật | Y11 so với Y01 | 2,4% | [−3,3%, 9,4%] | [−331,5, 882,0] |

Đoạn kiểm tra sau chỉ đọc CSV, có thể chạy độc lập.

```bash
cd /home/dung/Downloads/leo_rl_env/leo_graph_rl_env
PYTHONPATH=src:. /home/dung/miniconda3/envs/atp-pce-leo/bin/python - <<'PY'
from pathlib import Path
import numpy as np
from scripts.run_icisn_checks import _load_seed_matrix
m=Path("results/paper_v04/dynamic_mesh")
roots=dict(Y11=m/"graph",
           Y01=Path("results/revision_20261215_091643/E01_mesh/no_atp_progress"),
           Y10=Path("results/revision_20261216_icisn/mesh_2x2/no_recent_use_only"),
           Y00=m/"no_atp")
x={}
for k,p in roots.items():
    names,x[k]=_load_seed_matrix(p)
    if k=="Y11":
        ref=names
    assert names==ref
rng=np.random.default_rng(0)
ti=rng.integers(0,10,(50000,10))
shared=rng.integers(0,5,(50000,5))  # Giữ thứ tự RNG giống hàm gốc
si={k:rng.integers(0,5,(50000,5)) for k in roots}
b={k:x[k][si[k][:,:,None],ti[:,None,:]].mean(axis=(1,2)) for k in roots}
for a,c in [("Y10","Y00"),("Y11","Y01")]:
    assert (b[c]>0).all()
    print(a,c,100*(x[a].mean()/x[c].mean()-1),
          np.percentile(100*(b[a]/b[c]-1),[2.5,97.5]),
          np.percentile(b[a]-b[c],[2.5,97.5]))
PY
```
