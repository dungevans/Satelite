"""Use Gymnasium when available; a tiny local shim enables offline smoke tests.

The shim is NOT a Gymnasium replacement and should not be used as an external API.
All packaged installations declare Gymnasium as a real dependency.
"""
from __future__ import annotations
try:
    import gymnasium as gym
    from gymnasium import spaces
    GYMNASIUM_INSTALLED = True
except ImportError:
    import numpy as np
    GYMNASIUM_INSTALLED = False

    class _Space:
        def __init__(self, shape=None, dtype=None):
            self.shape, self.dtype = shape, dtype
    class Box(_Space):
        def __init__(self, low, high, shape, dtype=np.float32):
            super().__init__(shape, dtype)
            self.low, self.high = low, high
    class MultiBinary(_Space):
        def __init__(self, n):
            super().__init__((n,), np.int8)
    class Dict(_Space):
        def __init__(self, spaces):
            super().__init__()
            self.spaces = spaces
    class _Spaces:
        Box, MultiBinary, Dict = Box, MultiBinary, Dict
    spaces = _Spaces()
    class _Env:
        def reset(self, *, seed=None, options=None):
            self.np_random = np.random.default_rng(seed)
    class _Gym:
        Env = _Env
    gym = _Gym()
