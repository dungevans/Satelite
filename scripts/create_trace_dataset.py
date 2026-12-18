"""Generate disjoint and fully frozen synthetic TRAIN/TEST traces."""
from pathlib import Path
import argparse
from leo_graph_rl.scenario import synthetic_trace

p=argparse.ArgumentParser()
p.add_argument('--out',default='data/processed')
p.add_argument('--train-count',type=int,default=20)
p.add_argument('--test-count',type=int,default=5)
p.add_argument('--satellites',type=int,default=8)
p.add_argument('--slots',type=int,default=24)
p.add_argument('--atp-seconds',type=float,default=20.0)
a=p.parse_args()
for split,count,offset in [('train',a.train_count,1000),('test',a.test_count,50000)]:
    folder=Path(a.out)/split
    folder.mkdir(parents=True,exist_ok=True)
    for i in range(count):
        trace=synthetic_trace(num_satellites=a.satellites,horizon=a.slots,
                              seed=offset+i,atp_seconds=a.atp_seconds)
        trace.save(folder/f'trace_{offset+i}.npz')
    print(f'Created {count} frozen {split} synthetic traces in {folder}')
