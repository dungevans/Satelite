"""Configuration helpers with explicit fixed/train/test parameters."""
from __future__ import annotations
from pathlib import Path
import yaml


def load(path:str|Path):
    with open(path,'r',encoding='utf-8') as file:
        config=yaml.safe_load(file)
    if not isinstance(config,dict):raise ValueError('YAML root must be mapping')
    for name in ['scenario','environment','network','ppo','evaluation']:
        if name not in config:raise ValueError(f'Missing config section {name}')
    return config
