"""TLE/SGP4 contact-trace builder with intra/inter-plane LCT geometry, FSO channel,
and sub-satellite geographic hotspot traffic.

Channel models
--------------
* ``fso_gaussian`` (default): Gaussian-beam free-space optical lower bound with
  pointing jitter tolerance (Gu et al., DuJo, ``lisl_channel_model.py``).
* ``inverse_square``: legacy synthetic inverse-square capacity surrogate.

Traffic models
--------------
* ``geo_hotspot`` (default): sub-satellite latitude/longitude computed from
  SGP4 TEME coordinates via GMST, producing spatially correlated demand spikes
  as satellites traverse major populated land corridors (North America, Europe,
  East/South Asia, South America).
* ``sinusoid``: legacy synthetic sinusoidal placeholder.
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from pathlib import Path
import math
import numpy as np
from .scenario import Trace

EARTH_RADIUS_KM = 6378.1

# Default FSO Gaussian-beam parameters aligned with Gu et al. (DuJo, 2026)
FSO_DEFAULTS = dict(
    wavelength_m=1.55e-6,
    angular_spreading_rad=100e-6,
    peak_power_w=20.0,
    bandwidth_hz=1e9,
    responsivity_a_per_w=0.5,
    aperture_area_m2=1e-2,
    noise_current_a=3e-7,
    jitter_rad=10e-6,
    outage_epsilon=1e-3,
)

# Representative global population/demand hubs (lat_deg, lon_deg, weight)
_GEO_HUBS = (
    (40.7, -74.0, 1.0),   # US East
    (37.7, -122.4, 0.85), # US West
    (50.1, 8.7, 1.0),     # Central Europe
    (35.7, 139.7, 1.0),   # East Asia (Tokyo/Seoul/Shanghai corridor)
    (28.6, 77.2, 0.95),   # South Asia
    (-23.5, -46.6, 0.75), # South America
)


def fso_gaussian_capacity_gbps(
    distance_km: float | np.ndarray,
    *,
    wavelength_m: float = FSO_DEFAULTS["wavelength_m"],
    angular_spreading_rad: float = FSO_DEFAULTS["angular_spreading_rad"],
    peak_power_w: float = FSO_DEFAULTS["peak_power_w"],
    bandwidth_hz: float = FSO_DEFAULTS["bandwidth_hz"],
    responsivity_a_per_w: float = FSO_DEFAULTS["responsivity_a_per_w"],
    aperture_area_m2: float = FSO_DEFAULTS["aperture_area_m2"],
    noise_current_a: float = FSO_DEFAULTS["noise_current_a"],
    jitter_rad: float = FSO_DEFAULTS["jitter_rad"],
    outage_epsilon: float = FSO_DEFAULTS["outage_epsilon"],
) -> float | np.ndarray:
    """Relaxed Gaussian-beam FSO capacity lower bound (Gbps) with pointing jitter."""
    z_m = np.maximum(1.0, np.asarray(distance_km, dtype=float) * 1e3)
    w0 = wavelength_m / (math.pi * (angular_spreading_rad / 2.0))
    z_r = math.pi * (w0 ** 2) / wavelength_m
    w_z = w0 * np.sqrt(1.0 + (z_m / z_r) ** 2)
    theta_max = jitter_rad * math.sqrt(-2.0 * math.log(outage_epsilon))
    rho = theta_max * z_m
    i0 = 2.0 * peak_power_w / (math.pi * (w0 ** 2))
    intensity = i0 * ((w0 / w_z) ** 2) * np.exp(-2.0 * (rho ** 2) / (w_z ** 2))
    snr_term = ((intensity * aperture_area_m2 * responsivity_a_per_w) ** 2) / (
        2.0 * math.pi * math.e * (noise_current_a ** 2)
    )
    cap = (1.0 - outage_epsilon) * 0.5 * bandwidth_hz * np.log2(1.0 + snr_term) / 1e9
    return float(cap) if np.ndim(distance_km) == 0 else cap


def _gmst_rad(jd: float, fr: float) -> float:
    """Approximate Greenwich Mean Sidereal Time (radians) from Julian Date."""
    d_ut1 = (jd - 2451545.0) + fr
    deg = (280.46061837 + 360.98564736629 * d_ut1) % 360.0
    return math.radians(deg)


def _teme_to_latlon(pos_km: np.ndarray, gmst: float) -> tuple[np.ndarray, np.ndarray]:
    """Convert TEME Cartesian positions [S, 3] to sub-satellite (lat_deg, lon_deg)."""
    c, s = math.cos(gmst), math.sin(gmst)
    x_ecef = c * pos_km[:, 0] + s * pos_km[:, 1]
    y_ecef = -s * pos_km[:, 0] + c * pos_km[:, 1]
    z_ecef = pos_km[:, 2]
    r_xy = np.hypot(x_ecef, y_ecef)
    lat = np.degrees(np.arctan2(z_ecef, np.maximum(1e-12, r_xy)))
    lon = np.degrees(np.arctan2(y_ecef, x_ecef))
    return lat, lon


def _geo_demand_gbps(lat_deg: np.ndarray, lon_deg: np.ndarray,
                     base_gbps: float = 1.2, peak_gbps: float = 7.5,
                     sigma_deg: float = 24.0) -> np.ndarray:
    """Spatially correlated demand from proximity to populated Earth hubs."""
    total = np.zeros_like(lat_deg, dtype=float)
    denom = 2.0 * (sigma_deg ** 2)
    for h_lat, h_lon, weight in _GEO_HUBS:
        dlat = lat_deg - h_lat
        dlon = ((lon_deg - h_lon + 180.0) % 360.0) - 180.0
        dist2 = dlat ** 2 + (dlon * np.cos(np.radians(h_lat))) ** 2
        total += weight * np.exp(-dist2 / denom)
    return base_gbps + peak_gbps * np.minimum(1.2, total)


def earth_line_of_sight(a_km, b_km, earth_radius_km: float = EARTH_RADIUS_KM) -> bool:
    """Return True iff chord between two orbital positions stays outside Earth."""
    a = np.asarray(a_km, dtype=float)
    b = np.asarray(b_km, dtype=float)
    vec = b - a
    denom = float(np.dot(vec, vec))
    if denom <= 0:
        return False
    u = float(np.clip(-np.dot(a, vec) / denom, 0.0, 1.0))
    closest = a + u * vec
    return float(np.linalg.norm(closest)) > earth_radius_km


def read_tle_pairs(path: str | Path, max_satellites: int | None = None):
    lines = [x.strip() for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    items = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("1 ") and i + 1 < len(lines) and lines[i + 1].startswith("2 "):
            name = lines[i - 1] if i > 0 and not lines[i - 1].startswith(("1 ", "2 ")) else f"satellite_{len(items)}"
            items.append((name, lines[i], lines[i + 1]))
            i += 2
            if max_satellites and len(items) >= max_satellites:
                break
        else:
            i += 1
    if len(items) < 2:
        raise ValueError("Expected at least two valid TLE line pairs")
    return items


def _terminal_in_for(
    direction: np.ndarray,
    pos_unit: np.ndarray,
    vel_unit: np.ndarray,
    cross_unit: np.ndarray,
    port: int,
    for_half_angle_deg: float,
    mount_mode: str,
) -> bool:
    """Check whether a link unit direction lies inside a terminal's Field of Regard."""
    if mount_mode == "along_track":
        bore = vel_unit if port == 0 else -vel_unit
        return float(np.dot(bore, direction)) > math.cos(math.radians(for_half_angle_deg))

    max_elev_sin = math.sin(math.radians(for_half_angle_deg))
    if abs(float(np.dot(pos_unit, direction))) > max_elev_sin:
        return False

    if mount_mode == "horizontal_gimbal":
        return True

    if mount_mode == "intra_inter_split":
        along_proj = abs(float(np.dot(vel_unit, direction)))
        cross_proj = abs(float(np.dot(cross_unit, direction)))
        if port == 0:
            return along_proj > cross_proj
        return cross_proj >= along_proj

    raise ValueError(f"Unknown mount_mode: {mount_mode}")


def _select_gateways(
    edge_terms: np.ndarray,
    visibility: np.ndarray,
    s: int,
    gateway_mode: str,
    num_gateways: int,
) -> list[int]:
    """Select source gateway satellite indices under fixed, full-window, or slot-0 degree."""
    if gateway_mode == "fixed":
        return sorted({0, s // 2})
    if gateway_mode not in ("top_degree", "slot0_degree"):
        raise ValueError(f"Unknown gateway_mode: {gateway_mode!r}")

    vis_slice = visibility[:1, :] if gateway_mode == "slot0_degree" else visibility
    sat_of_term = np.repeat(np.arange(s), 2)
    vis_score = np.zeros(s, dtype=float)
    adj: dict[int, set[int]] = {i: set() for i in range(s)}
    for e, (u, v) in enumerate(edge_terms):
        a, b = int(sat_of_term[u]), int(sat_of_term[v])
        w = float(vis_slice[:, e].sum())
        vis_score[a] += w
        vis_score[b] += w
        if w > 0:
            adj[a].add(b); adj[b].add(a)
    ranked = [int(i) for i in np.argsort(-vis_score, kind="stable") if vis_score[i] > 0]
    gw_sat: list[int] = []
    for cand in ranked:
        if len(gw_sat) >= max(1, int(num_gateways)):
            break
        if all(cand not in adj[g] for g in gw_sat):
            gw_sat.append(cand)
    for cand in ranked:
        if len(gw_sat) >= max(1, int(num_gateways)):
            break
        if cand not in gw_sat:
            gw_sat.append(cand)
    return sorted(gw_sat) if gw_sat else [0]


def from_tle(
    path: str | Path,
    start_utc: str,
    num_satellites: int = 16,
    horizon: int = 60,
    slot_seconds: float = 10.0,
    max_range_km: float = 3000.0,
    for_half_angle_deg: float = 60.0,
    atp_seconds: float = 20.0,
    gateway_gbps: float = 20.0,
    capacity_ref_gbps: float = 10.0,
    reference_distance_km: float = 1000.0,
    check_earth_occlusion: bool = True,
    mount_mode: str = "intra_inter_split",
    gateway_mode: str = "top_degree",
    num_gateways: int = 2,
    channel_model: str = "fso_gaussian",
    traffic_model: str = "geo_hotspot",
) -> Trace:
    try:
        from sgp4.api import Satrec, jday
    except ImportError as exc:
        raise ImportError('Install optional TLE support: pip install -e ".[tle]"') from exc

    if channel_model not in {"fso_gaussian", "inverse_square"}:
        raise ValueError(f"Unknown channel_model: {channel_model!r}")
    if traffic_model not in {"geo_hotspot", "sinusoid"}:
        raise ValueError(f"Unknown traffic_model: {traffic_model!r}")

    selected = read_tle_pairs(path, max_satellites=num_satellites)
    sats = [Satrec.twoline2rv(l1, l2) for _, l1, l2 in selected]
    s = len(sats)
    if horizon < 1 or slot_seconds <= 0 or capacity_ref_gbps <= 0:
        raise ValueError("Invalid time/rate parameters")
    start = datetime.fromisoformat(start_utc.replace("Z", "+00:00"))
    if start.tzinfo is None:
        raise ValueError("start_utc must include UTC offset, e.g. 2026-12-01T00:00:00Z")
    start = start.astimezone(timezone.utc)

    candidates: dict[tuple[int, int], tuple[np.ndarray, np.ndarray]] = {}
    cap0 = float(capacity_ref_gbps)
    lat_hist = np.zeros((horizon, s), dtype=float)
    lon_hist = np.zeros((horizon, s), dtype=float)

    for t in range(horizon):
        ts = start + timedelta(seconds=t * slot_seconds)
        jd, fr = jday(ts.year, ts.month, ts.day, ts.hour, ts.minute, ts.second + ts.microsecond / 1e6)
        pos_list, vel_list = [], []
        for i, sat in enumerate(sats):
            err, r, v = sat.sgp4(jd, fr)
            if err != 0:
                raise RuntimeError(f"SGP4 error {err} for satellite {i} at {ts.isoformat()}")
            pos_list.append(r)
            vel_list.append(v)

        pos = np.asarray(pos_list, dtype=float)
        vel = np.asarray(vel_list, dtype=float)
        lat_hist[t], lon_hist[t] = _teme_to_latlon(pos, _gmst_rad(jd, fr))
        pos_unit = pos / np.maximum(1e-12, np.linalg.norm(pos, axis=1, keepdims=True))
        vel_unit = vel / np.maximum(1e-12, np.linalg.norm(vel, axis=1, keepdims=True))
        cross = np.cross(pos, vel)
        cross_unit = cross / np.maximum(1e-12, np.linalg.norm(cross, axis=1, keepdims=True))

        for i in range(s):
            for j in range(i + 1, s):
                dvec = pos[j] - pos[i]
                km = float(np.linalg.norm(dvec))
                if km > max_range_km or km <= 0:
                    continue
                if check_earth_occlusion and not earth_line_of_sight(pos[i], pos[j]):
                    continue
                direction = dvec / km
                for port_i in (0, 1):
                    if not _terminal_in_for(direction, pos_unit[i], vel_unit[i], cross_unit[i], port_i, for_half_angle_deg, mount_mode):
                        continue
                    for port_j in (0, 1):
                        if not _terminal_in_for(-direction, pos_unit[j], vel_unit[j], cross_unit[j], port_j, for_half_angle_deg, mount_mode):
                            continue
                        edge = (2 * i + port_i, 2 * j + port_j)
                        if edge not in candidates:
                            candidates[edge] = (np.zeros(horizon, dtype=np.int8), np.zeros(horizon, dtype=float))
                        vis, caps = candidates[edge]
                        vis[t] = 1
                        if channel_model == "fso_gaussian":
                            caps[t] = float(fso_gaussian_capacity_gbps(km))
                        else:
                            caps[t] = min(20.0, cap0 * (reference_distance_km / km) ** 2)

    if not candidates:
        raise ValueError("No feasible contact found. Try satellites from adjacent orbital planes or longer horizon.")

    edge_terms = np.asarray(sorted(candidates), dtype=np.int64)
    visibility = np.stack([candidates[tuple(e)][0] for e in edge_terms], axis=1)
    capacities = np.stack([candidates[tuple(e)][1] for e in edge_terms], axis=1)

    supply = np.zeros((horizon, s), dtype=float)
    demand = np.zeros((horizon, s), dtype=float)
    gw_sat = _select_gateways(edge_terms, visibility, s, gateway_mode, num_gateways)

    for src in gw_sat:
        supply[:, src] = gateway_gbps

    if traffic_model == "geo_hotspot":
        for t in range(horizon):
            d_t = _geo_demand_gbps(lat_hist[t], lon_hist[t])
            for src in gw_sat:
                d_t[src] = 0.0
            demand[t] = d_t
    else:
        idx = np.arange(horizon)
        for i in range(s):
            if i not in gw_sat:
                demand[:, i] = 3.0 + 2.0 * (np.sin((idx / 8.0 + i) * np.pi / 2.0) ** 2)

    delays = np.full(len(edge_terms), math.ceil(atp_seconds / slot_seconds - 1e-12), dtype=np.int64)
    return Trace(
        s,
        np.repeat(np.arange(s), 2),
        edge_terms,
        visibility,
        capacities,
        supply,
        demand,
        delays,
        slot_seconds,
        f"TLE_{Path(path).stem}_{start.strftime('%Y%m%dT%H%MZ')}",
    )
