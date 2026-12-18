"""Self-contained PPO + GAE for ordered matching decisions and slot rewards."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import torch
from torch import nn
from .policy import GraphActorCritic
from .env import ATPLaserEnv
from typing import Callable


@dataclass
class StepRecord:
    obs: dict
    choices: list[int]
    old_log_prob: float
    value: float
    reward: float
    terminated: bool
    truncated: bool
    bootstrap_value: float = 0.0
    adv: float = 0.0
    ret: float = 0.0


def advantages(records: list[StepRecord], gamma: float = 0.99, gae_lambda: float = 0.95):
    """Cut GAE across episode boundaries; bootstrap V(next_obs) on time-limit truncation."""
    adv = 0.0
    for i in range(len(records) - 1, -1, -1):
        rec = records[i]
        if rec.terminated:
            nxt = 0.0
            gae_cont = 0.0
        elif rec.truncated or i == len(records) - 1:
            nxt = rec.bootstrap_value
            gae_cont = 0.0
        else:
            nxt = records[i + 1].value
            gae_cont = 1.0
        delta = rec.reward + gamma * nxt - rec.value
        adv = delta + gamma * gae_lambda * gae_cont * adv
        rec.adv = adv
        rec.ret = adv + rec.value
    return records


def collect(model: GraphActorCritic, env: ATPLaserEnv | Callable[[int], ATPLaserEnv], episode_seeds: list[int],
            gamma: float = 0.99, gae_lambda: float = 0.95):
    history = []
    stats = []
    model.eval()
    for seed in episode_seeds:
        episode_env = env(seed) if callable(env) else env
        obs, _ = episode_env.reset(seed=seed)
        total_reward = 0.0
        gbits = 0.0
        starts = 0
        while True:
            c, choices, logp, val, _ = model.sample(obs)
            next_obs, reward, terminated, truncated, info = episode_env.step(c)
            bootstrap_val = 0.0
            if truncated and not terminated:
                bootstrap_val = model.value(next_obs)
            history.append(
                StepRecord(
                    obs=obs,
                    choices=choices,
                    old_log_prob=logp,
                    value=val,
                    reward=reward,
                    terminated=bool(terminated),
                    truncated=bool(truncated),
                    bootstrap_value=bootstrap_val,
                )
            )
            gbits += info['delivered_gbit']
            starts += info['starts']
            total_reward += reward
            obs = next_obs
            if terminated or truncated:
                break
        stats.append(dict(seed=seed, delivered_gbit=gbits,
                          total_reward=total_reward, starts=starts))
    advantages(history, gamma, gae_lambda)
    return history, stats


def update_ppo(model: GraphActorCritic, optimizer: torch.optim.Optimizer,
               data: list[StepRecord], epochs: int = 3, minibatch: int = 32,
               clip: float = 0.2, vf_coef: float = 0.5, ent_coef: float = 0.005,
               max_grad_norm: float = 0.5, target_kl: float | None = 0.03,
               seed: int = 0, ratio_mode: str = 'length_norm'):
    if not data:
        raise ValueError('Empty PPO rollout')
    if ratio_mode not in ('length_norm', 'joint'):
        raise ValueError("ratio_mode must be 'length_norm' or 'joint'")
    device = next(model.parameters()).device
    old_log = torch.tensor([d.old_log_prob for d in data], device=device, dtype=torch.float32)
    old_val = torch.tensor([d.value for d in data], device=device, dtype=torch.float32)
    returns = torch.tensor([d.ret for d in data], device=device, dtype=torch.float32)
    adv = torch.tensor([d.adv for d in data], device=device, dtype=torch.float32)
    adv = (adv - adv.mean()) / (adv.std(unbiased=False) + 1e-8)
    # Number of stochastic edge picks per slot (normalizes ratio & entropy across constellation sizes).
    seq_lens = torch.tensor([max(1, len(d.choices) - (1 if model.force_maximal else 0)) for d in data],
                            device=device, dtype=torch.float32)
    rng = np.random.default_rng(seed)
    stats = []
    model.train()
    stop_early = False
    for _ in range(epochs):
        order = rng.permutation(len(data))
        for chunk in np.array_split(order, max(1, int(np.ceil(len(order) / minibatch)))):
            indices = list(map(int, chunk))
            # One disjoint-union graph forward per minibatch.
            lp, entropy, values = model.evaluate_batch([data[i].obs for i in indices],
                                                       [data[i].choices for i in indices])
            idx = torch.tensor(indices, device=device)
            lens = seq_lens[idx]
            raw_delta_lp = lp - old_log[idx]
            delta_lp = raw_delta_lp if ratio_mode == 'joint' else (raw_delta_lp / lens)
            ratio = torch.exp(torch.clamp(delta_lp, min=-10.0, max=10.0))
            with torch.no_grad():
                approx_kl = float(((ratio - 1.0) - delta_lp).mean().item())
                joint_ratio = torch.exp(torch.clamp(raw_delta_lp, min=-10.0, max=10.0))
                joint_approx_kl = float(((joint_ratio - 1.0) - raw_delta_lp).mean().item())
            objective = torch.minimum(ratio * adv[idx], torch.clamp(ratio, 1.0 - clip, 1.0 + clip) * adv[idx])
            v_clipped = old_val[idx] + torch.clamp(values - old_val[idx], -clip, clip)
            v_loss = 0.5 * torch.maximum((values - returns[idx]) ** 2, (v_clipped - returns[idx]) ** 2).mean()
            ent_mean = (entropy / lens).mean()
            loss = -objective.mean() + vf_coef * v_loss - ent_coef * ent_mean
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.actor_parameters(), max_grad_norm)
            nn.utils.clip_grad_norm_(model.critic_parameters(), max_grad_norm)
            optimizer.step()
            stats.append([float(loss.item()),
                          float(((ratio - 1.0).abs() > clip).float().mean().item()),
                          approx_kl,
                          joint_approx_kl])
            if target_kl is not None and approx_kl > target_kl:
                stop_early = True
                break
        if stop_early:
            break
    arr = np.array(stats)
    return dict(loss=float(arr[:, 0].mean()),
                clip_fraction=float(arr[:, 1].mean()),
                approx_kl=float(arr[:, 2].mean()),
                joint_approx_kl=float(arr[:, 3].mean()))
