"""Generate a frozen trace from user-provided TLEs; traffic/rates are surrogates."""
from __future__ import annotations
import argparse
from leo_graph_rl.orbits import from_tle

p=argparse.ArgumentParser()
p.add_argument('--tle',required=True,help='2-line or 3-line TLE file supplied by the user')
p.add_argument('--start-utc',required=True,help='e.g. 2025-07-16T16:00:00Z')
p.add_argument('--satellites',type=int,default=12)
p.add_argument('--slots',type=int,default=48)
p.add_argument('--slot-seconds',type=float,default=10)
p.add_argument('--atp-seconds',type=float,default=20)
p.add_argument('--out',default='data/processed/tle_trace.npz')
p.add_argument('--no-earth-occlusion',action='store_true')
p.add_argument('--mount-mode',default='intra_inter_split',choices=['along_track','horizontal_gimbal','intra_inter_split'])
a=p.parse_args()
trace=from_tle(a.tle,a.start_utc,num_satellites=a.satellites,
    horizon=a.slots,slot_seconds=a.slot_seconds,atp_seconds=a.atp_seconds,
    check_earth_occlusion=not a.no_earth_occlusion,mount_mode=a.mount_mode)
trace.save(a.out)
print(f'Wrote {a.out}; sat={trace.num_satellites}, candidate_links={trace.num_edges}, '
      f'visible_fraction={trace.visible.mean():.3f}')
print('WARNING: supply, demand and link capacities are currently synthetic/surrogate!')
