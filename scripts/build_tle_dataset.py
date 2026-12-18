"""Build a multi-window, well-connected Starlink TLE train/val/test trace suite.

Filters 2 adjacent planes from a raw Starlink TLE catalog, places gateways on
top-degree satellites (no isolated gateways), and exports disjoint time windows
into train/, val/, and test/ folders.

Usage:
    python scripts/build_tle_dataset.py \
        --src data/raw/starlink.tle \
        --out-dir data/processed/starlink_suite \
        --per-plane 12
"""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from leo_graph_rl.orbits import from_tle
from filter_starlink_plane import filter_two_planes


def build_suite(
    src_tle: str | Path = "data/raw/starlink.tle",
    out_dir: str | Path = "data/processed/starlink_suite",
    per_plane: int = 12,
    start_utc: str = "2026-12-01T00:00:00Z",
    slots: int = 60,
    slot_seconds: float = 10.0,
    step_minutes: int = 45,
    n_train: int = 16,
    n_val: int = 6,
    n_test: int = 10,
    max_range_km: float = 3500.0,
    mount_mode: str = "intra_inter_split",
    channel_model: str = "fso_gaussian",
    traffic_model: str = "geo_hotspot",
    gateway_mode: str = "top_degree",
    overwrite: bool = False,
) -> None:
    out_root = Path(out_dir)
    existing_npz = [
        p
        for split_name in ("train", "val", "test")
        for p in (out_root / split_name).glob("*.npz")
    ]
    if existing_npz and not overwrite:
        raise FileExistsError(
            f"Refusing to overwrite {len(existing_npz)} existing .npz files in {out_root}; "
            "pass --overwrite to replace."
        )

    filtered_tle = out_root / f"starlink_2planes_{2 * per_plane}.tle"
    filter_two_planes(src_tle, filtered_tle, per_plane=per_plane)

    t0 = datetime.fromisoformat(start_utc.replace("Z", "+00:00")).astimezone(timezone.utc)
    total = n_train + n_val + n_test
    # Stratified interleaved assignment across the 24h orbital rotation with zero overlap
    schedule: list[str] = ["train"] * total
    if n_val > 0:
        for k in range(n_val):
            schedule[int((k + 0.5) * total / n_val)] = "val"
    if n_test > 0:
        free = [idx for idx, s in enumerate(schedule) if s == "train"]
        for k in range(n_test):
            schedule[free[int((k + 0.5) * len(free) / n_test)]] = "test"

    for split_name in ("train", "val", "test"):
        split_dir = out_root / split_name
        split_dir.mkdir(parents=True, exist_ok=True)
        if overwrite:
            for old_f in split_dir.glob("*.npz"):
                old_f.unlink()

    counters = {"train": 0, "val": 0, "test": 0}
    for window_idx, split_name in enumerate(schedule):
        split_dir = out_root / split_name
        k = counters[split_name]
        counters[split_name] += 1
        ts = t0 + timedelta(minutes=window_idx * step_minutes)
        ts_str = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        tr = from_tle(
            filtered_tle,
            ts_str,
            num_satellites=2 * per_plane,
            horizon=slots,
            slot_seconds=slot_seconds,
            max_range_km=max_range_km,
            mount_mode=mount_mode,
            gateway_mode=gateway_mode,
            num_gateways=2,
            channel_model=channel_model,
            traffic_model=traffic_model,
        )
        dst = split_dir / f"{split_name}_{k:02d}_{ts.strftime('%H%MZ')}.npz"
        tr.save(dst)
        gws = np.flatnonzero(tr.gateway_gbps[0] > 0).tolist()
        mean_c = float(tr.capacity_gbps[tr.visible > 0].mean())
        print(f"[{split_name:5s}] {dst.name}: S={tr.num_satellites}, E={tr.num_edges}, "
              f"vis={tr.visible.mean():.3f}, mean_cap={mean_c:.2f}G, gateways={gws}")


def main():
    p = argparse.ArgumentParser(description="Build disjoint train/val/test Starlink TLE trace suite")
    p.add_argument("--src", default="data/raw/starlink.tle")
    p.add_argument("--out-dir", default="data/processed/starlink_suite")
    p.add_argument("--per-plane", type=int, default=12)
    p.add_argument("--start-utc", default="2026-12-01T00:00:00Z")
    p.add_argument("--slots", type=int, default=60)
    p.add_argument("--step-minutes", type=int, default=45)
    p.add_argument("--n-train", type=int, default=16)
    p.add_argument("--n-val", type=int, default=6)
    p.add_argument("--n-test", type=int, default=10)
    p.add_argument("--max-range-km", type=float, default=3500.0)
    p.add_argument("--mount-mode", default="intra_inter_split",
                   choices=["along_track", "horizontal_gimbal", "intra_inter_split"])
    p.add_argument("--channel-model", default="fso_gaussian", choices=["fso_gaussian", "inverse_square"])
    p.add_argument("--traffic-model", default="geo_hotspot", choices=["geo_hotspot", "sinusoid"])
    p.add_argument("--gateway-mode", default="top_degree", choices=["top_degree", "slot0_degree", "fixed"])
    p.add_argument("--overwrite", action="store_true", help="Allow replacing existing .npz files in out-dir")
    args = p.parse_args()
    build_suite(
        src_tle=args.src,
        out_dir=args.out_dir,
        per_plane=args.per_plane,
        start_utc=args.start_utc,
        slots=args.slots,
        step_minutes=args.step_minutes,
        n_train=args.n_train,
        n_val=args.n_val,
        n_test=args.n_test,
        max_range_km=args.max_range_km,
        mount_mode=args.mount_mode,
        channel_model=args.channel_model,
        traffic_model=args.traffic_model,
        gateway_mode=args.gateway_mode,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()
