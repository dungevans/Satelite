import argparse
from collections import defaultdict
from pathlib import Path


def _circ_dist(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def filter_two_planes(
    src_path: str | Path,
    out_path: str | Path,
    per_plane: int = 8,
    raan_bin_deg: float = 5.0,
) -> None:
    lines = [x.strip() for x in Path(src_path).read_text(encoding="utf-8").splitlines() if x.strip()]
    shells: dict[tuple[int, float], list[tuple[float, float, str, str, str]]] = defaultdict(list)

    i = 0
    while i < len(lines):
        if lines[i].startswith("1 ") and i + 1 < len(lines) and lines[i + 1].startswith("2 "):
            name = lines[i - 1] if i > 0 and not lines[i - 1].startswith(("1 ", "2 ")) else f"SAT_{i}"
            l1, l2 = lines[i], lines[i + 1]
            inc = float(l2[8:16])
            raan = float(l2[17:25])
            mean_anom = float(l2[43:51])
            mean_motion = float(l2[52:63])
            # Tự động gom theo (độ nghiêng làm tròn 1 độ, tốc độ vòng/ngày làm tròn 0.2)
            shell_key = (round(inc), round(mean_motion * 5.0) / 5.0)
            shells[shell_key].append((mean_anom, raan, name, l1, l2))
            i += 2
        else:
            i += 1

    if not shells:
        raise ValueError("No valid TLE pairs found in source file.")

    # Chọn shell đông vệ tinh nhất trong file TLE
    best_shell = max(shells, key=lambda k: len(shells[k]))
    sats_in_shell = shells[best_shell]
    print(f"Auto-detected largest shell: inc~{best_shell[0]} deg, mean_motion~{best_shell[1]:.1f} rev/day ({len(sats_in_shell)} sats)")

    planes: dict[int, list[tuple[float, float, str, str, str]]] = defaultdict(list)
    for item in sats_in_shell:
        bucket = int(item[1] // raan_bin_deg)
        planes[bucket].append(item)

    valid_bins = sorted(b for b, items in planes.items() if len(items) >= per_plane)
    if len(valid_bins) < 2:
        # Nếu vẫn chưa đủ, lấy 2 bucket đông vệ tinh nhất trong shell
        valid_bins = sorted(planes, key=lambda b: len(planes[b]), reverse=True)[:2]
        if len(valid_bins) < 2:
            raise ValueError("File TLE chỉ có 1 mặt phẳng quỹ đạo trong shell này.")

    n_bins = int(round(360.0 / raan_bin_deg))
    best_pair = None
    best_score = float("inf")
    for idx_a in range(len(valid_bins)):
        for idx_b in range(idx_a + 1, len(valid_bins)):
            b1, b2 = valid_bins[idx_a], valid_bins[idx_b]
            diff_bins = min(abs(b2 - b1), n_bins - abs(b2 - b1))
            if diff_bins == 0:
                continue
            ang_deg = diff_bins * raan_bin_deg
            penalty = abs(ang_deg - 10.0) - 0.1 * (len(planes[b1]) + len(planes[b2]))
            if penalty < best_score:
                best_score = penalty
                best_pair = (b1, b2)

    assert best_pair is not None
    b1, b2 = best_pair
    p1 = sorted(planes[b1], key=lambda x: x[0])
    p2 = sorted(planes[b2], key=lambda x: x[0])

    s1 = p1[:per_plane]
    center_anom = sum(x[0] for x in s1) / len(s1)
    s2 = sorted(p2, key=lambda x: _circ_dist(x[0], center_anom))[:per_plane]
    s2 = sorted(s2, key=lambda x: x[0])

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for _, _, name, l1, l2 in s1 + s2:
            fh.write(f"{name}\n{l1}\n{l2}\n")

    mean_raan1 = sum(x[1] for x in s1) / len(s1)
    mean_raan2 = sum(x[1] for x in s2) / len(s2)
    print(
        f"Wrote {len(s1) + len(s2)} satellites ({len(s1)} + {len(s2)}) to {out} | "
        f"RAAN ~ {mean_raan1:.1f} deg & {mean_raan2:.1f} deg"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Filter 2 adjacent Starlink planes automatically")
    p.add_argument("--src", default="data/raw/starlink.tle")
    p.add_argument("--out", default="data/raw/starlink_2planes.tle")
    p.add_argument("--per-plane", type=int, default=8)
    args = p.parse_args()
    filter_two_planes(args.src, args.out, per_plane=args.per_plane)