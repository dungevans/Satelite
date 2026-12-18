"""Variable-size graph encoder + autoregressive masked matching actor/critic.

No torch_geometric or SB3 dependency: dependencies are ordinary PyTorch, NumPy,
Gymnasium for the environment, and SciPy for network evaluation.
The action distribution is over ORDERED sequential choices ending with STOP.
We keep that order in the PPO buffer so its log probability is well-defined.

v0.2 changes
------------
* Autoregressive context: after each pick, a summary S_k of the already chosen
  links (sum of learned key vectors) modulates every remaining edge logit
  (query . S_k) and the STOP logit. The policy can therefore model
  interactions between links of the same matching instead of a fixed
  per-edge score with masking only.
* ``evaluate_batch`` encodes a whole PPO minibatch as one disjoint-union
  graph and scores each recorded sequence with vectorized tensor ops.
"""
from __future__ import annotations
import math
import numpy as np
import torch
from torch import nn
from torch.distributions import Categorical
from .env import NODE_DIM, EDGE_DIM, GLOBAL_DIM

_NEG = -1e9


class _MLP(nn.Module):
    def __init__(self, d_in: int, hidden: int, d_out: int):
        super().__init__()
        self.seq = nn.Sequential(nn.Linear(d_in, hidden), nn.SiLU(), nn.Linear(hidden, d_out))

    def forward(self, x):
        return self.seq(x)


class _GraphLayer(nn.Module):
    def __init__(self, hidden: int):
        super().__init__()
        self.norm = nn.LayerNorm(hidden)
        self.message = _MLP(3 * hidden, hidden, hidden)
        self.update = _MLP(3 * hidden, hidden, hidden)
        self.gate = nn.Parameter(torch.full((1,), 0.2))
        self.edge_norm = nn.LayerNorm(hidden)
        self.edge_upd = _MLP(3 * hidden, hidden, hidden)
        self.edge_gate = nn.Parameter(torch.full((1,), 0.2))

    def forward(self, nodes, edges, endpoints, edge_mask=None, sat_ids=None, return_edges: bool = False):
        h = self.norm(nodes)
        src, dst = endpoints[0], endpoints[1]
        m = self.message(torch.cat([h[src] + h[dst], (h[src] - h[dst]).abs(), edges], dim=-1))
        if edge_mask is not None:
            w = edge_mask[:, None]
            m = m * w
        else:
            w = torch.ones((len(src), 1), device=nodes.device, dtype=nodes.dtype)
        agg = torch.zeros_like(nodes).index_add(0, src, m).index_add(0, dst, m)
        degree = torch.zeros((nodes.shape[0], 1), device=nodes.device, dtype=nodes.dtype)
        degree = degree.index_add(0, src, w).index_add(0, dst, w)
        isl_msg = agg / degree.clamp_min(1.0)
        if sat_ids is not None and len(sat_ids) > 0:
            num_sats = int(sat_ids.max().item()) + 1
            sat_sum = torch.zeros((num_sats, nodes.shape[1]), device=nodes.device, dtype=nodes.dtype).index_add(
                0, sat_ids, h
            )
            sat_cnt = torch.zeros((num_sats, 1), device=nodes.device, dtype=nodes.dtype).index_add(
                0, sat_ids, torch.ones((len(sat_ids), 1), device=nodes.device, dtype=nodes.dtype)
            )
            sat_msg = (sat_sum / sat_cnt.clamp_min(1.0))[sat_ids]
        else:
            sat_msg = h
        nodes_new = nodes + self.gate * self.update(torch.cat([h, isl_msg, sat_msg], dim=-1))
        if not return_edges:
            return nodes_new
        h_new = self.norm(nodes_new)
        e_h = self.edge_norm(edges)
        e_in = torch.cat([h_new[src] + h_new[dst], (h_new[src] - h_new[dst]).abs(), e_h], dim=-1)
        edges_new = edges + self.edge_gate * self.edge_upd(e_in) * w
        return nodes_new, edges_new


def _availability_masks(endpoints: np.ndarray, visible: np.ndarray, picks: list[int], n_nodes: int):
    """Mask before each decision k (k = 0..len(picks)) for a recorded sequence."""
    m = len(visible)
    used = np.zeros(n_nodes, dtype=bool)
    out = np.zeros((len(picks) + 1, m), dtype=bool)
    for k in range(len(picks) + 1):
        out[k] = visible & ~used[endpoints[0]] & ~used[endpoints[1]]
        if k < len(picks):
            p = picks[k]
            used[endpoints[0, p]] = True
            used[endpoints[1, p]] = True
    return out


class GraphActorCritic(nn.Module):
    """Graph or per-node (MLP baseline) actor with identical action builder."""

    def __init__(self, hidden: int = 48, encoder: str = 'graph', layers: int = 2,
                 force_maximal: bool = True, use_ar: bool = True):
        super().__init__()
        if encoder not in ('graph', 'mlp'):
            raise ValueError('encoder must be graph or mlp')
        self.hidden, self.encoder, self.layers = hidden, encoder, layers
        self.force_maximal = bool(force_maximal)
        self.use_ar = bool(use_ar)
        self.node_in = nn.Sequential(nn.Linear(NODE_DIM, hidden), nn.SiLU())
        self.edge_in = nn.Sequential(nn.Linear(EDGE_DIM, hidden), nn.SiLU())
        self.graph_layers = nn.ModuleList([_GraphLayer(hidden) for _ in range(layers if encoder == 'graph' else 0)])
        self.v_node_in = nn.Sequential(nn.Linear(NODE_DIM, hidden), nn.SiLU())
        self.v_edge_in = nn.Sequential(nn.Linear(EDGE_DIM, hidden), nn.SiLU())
        self.v_graph_layers = nn.ModuleList([_GraphLayer(hidden)] if encoder == 'graph' else [])
        ctx = 2 * hidden + GLOBAL_DIM
        self.edge_hidden = nn.Sequential(nn.Linear(3 * hidden + ctx, hidden), nn.SiLU())
        self.edge_score = nn.Linear(hidden, 1)
        self.edge_query = nn.Linear(hidden, hidden, bias=False)
        self.edge_key = nn.Linear(hidden, hidden, bias=False)
        self.stop = _MLP(ctx + hidden + 1, hidden, 1)
        self.critic = _MLP(ctx, hidden, 1)
        self._init_weights()

    def _init_weights(self):
        """Orthogonal init (CleanRL PPO standard) prevents early logit saturation."""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.orthogonal_(m.weight, gain=math.sqrt(2.0))
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
        nn.init.orthogonal_(self.edge_score.weight, gain=0.01)
        nn.init.zeros_(self.edge_score.bias)
        nn.init.orthogonal_(self.edge_query.weight, gain=0.1)
        nn.init.orthogonal_(self.edge_key.weight, gain=0.1)
        for layer in list(self.graph_layers) + list(self.v_graph_layers):
            nn.init.orthogonal_(layer.update.seq[-1].weight, gain=0.1)
            nn.init.zeros_(layer.update.seq[-1].bias)
            nn.init.orthogonal_(layer.edge_upd.seq[-1].weight, gain=0.1)
            nn.init.zeros_(layer.edge_upd.seq[-1].bias)
        nn.init.orthogonal_(self.stop.seq[-1].weight, gain=0.01)
        nn.init.zeros_(self.stop.seq[-1].bias)
        nn.init.orthogonal_(self.critic.seq[-1].weight, gain=1.0)
        nn.init.zeros_(self.critic.seq[-1].bias)

    # ------------------------------------------------------------------ encoder
    def _encode(self, obs_list: list[dict]):
        """Encode B graphs as one disjoint union. Returns per-graph pieces."""
        device = next(self.parameters()).device
        f = lambda x: torch.as_tensor(np.asarray(x), device=device, dtype=torch.float32)
        n_sizes = [int(o['node_features'].shape[0]) for o in obs_list]
        e_sizes = [int(o['edge_features'].shape[0]) for o in obs_list]
        node_off = np.concatenate([[0], np.cumsum(n_sizes)[:-1]]).astype(np.int64)
        nodes = f(np.concatenate([o['node_features'] for o in obs_list], axis=0))
        edges = f(np.concatenate([o['edge_features'] for o in obs_list], axis=0))
        ends = np.concatenate([np.asarray(o['edge_index'], dtype=np.int64) + off
                               for o, off in zip(obs_list, node_off)], axis=1)
        endpoints = torch.as_tensor(ends, device=device, dtype=torch.long)
        globals_ = f(np.stack([o['global_features'] for o in obs_list]))
        node_graph = torch.as_tensor(np.repeat(np.arange(len(obs_list)), n_sizes), device=device)
        edge_graph = torch.as_tensor(np.repeat(np.arange(len(obs_list)), e_sizes), device=device)
        edge_mask = f(np.concatenate([o['action_mask'] for o in obs_list], axis=0))
        if all('terminal_satellite' in o for o in obs_list):
            sat_chunks = []
            sat_off = 0
            for o in obs_list:
                ts = np.asarray(o['terminal_satellite'], dtype=np.int64)
                sat_chunks.append(ts + sat_off)
                sat_off += int(ts.max()) + 1 if ts.size else 0
            sat_ids = torch.as_tensor(np.concatenate(sat_chunks, axis=0), device=device, dtype=torch.long)
        else:
            sat_ids = None
        raw_nodes, raw_edges = nodes, edges
        nodes = self.node_in(raw_nodes)
        edges = self.edge_in(raw_edges)
        for layer in self.graph_layers:
            nodes, edges = layer(nodes, edges, endpoints, edge_mask=edge_mask, sat_ids=sat_ids, return_edges=True)
        b = len(obs_list)
        n_cnt = torch.as_tensor(n_sizes, device=device, dtype=torch.float32)[:, None]
        e_cnt = torch.as_tensor(e_sizes, device=device, dtype=torch.float32)[:, None]
        node_mean = torch.zeros(b, self.hidden, device=device).index_add(0, node_graph, nodes) / n_cnt
        edge_mean = torch.zeros(b, self.hidden, device=device).index_add(0, edge_graph, edges) / e_cnt
        context = torch.cat([node_mean, edge_mean, globals_], dim=1)
        src, dst = endpoints[0], endpoints[1]
        eh = self.edge_hidden(torch.cat([nodes[src] + nodes[dst], (nodes[src] - nodes[dst]).abs(),
                                         edges, context[edge_graph]], dim=1))
        base = self.edge_score(eh).squeeze(-1)
        query = self.edge_query(eh)
        key = self.edge_key(eh)
        v_nodes = self.v_node_in(raw_nodes)
        v_edges = self.v_edge_in(raw_edges)
        for layer in self.v_graph_layers:
            v_nodes, v_edges = layer(v_nodes, v_edges, endpoints, edge_mask=edge_mask, sat_ids=sat_ids, return_edges=True)
        v_node_mean = torch.zeros(b, self.hidden, device=device).index_add(0, node_graph, v_nodes) / n_cnt
        v_edge_mean = torch.zeros(b, self.hidden, device=device).index_add(0, edge_graph, v_edges) / e_cnt
        v_context = torch.cat([v_node_mean, v_edge_mean, globals_], dim=1)
        values = self.critic(v_context).squeeze(-1)
        e_off = np.concatenate([[0], np.cumsum(e_sizes)]).astype(np.int64)
        pieces = []
        for g in range(b):
            sl = slice(int(e_off[g]), int(e_off[g + 1]))
            pieces.append(dict(base=base[sl], query=query[sl], key=key[sl], context=context[g],
                               value=values[g], n=n_sizes[g]))
        return pieces

    def forward(self, obs: dict):
        """Backward-compatible single-graph forward: (edge_logits, context, value, endpoints)."""
        p = self._encode([obs])[0]
        device = p['base'].device
        endpoints = torch.as_tensor(np.asarray(obs['edge_index']), device=device, dtype=torch.long)
        return p['base'], p['context'], p['value'], endpoints

    @torch.no_grad()
    def value(self, obs: dict) -> float:
        return float(self._encode([obs])[0]['value'].item())

    # ------------------------------------------------------------- distribution
    def _step_logits(self, piece, summary, count: int, mask):
        """Logits over [edges..., STOP] given chosen-link summary S_k (shape [H])."""
        h = self.hidden
        if self.use_ar:
            logits = piece['base'] + piece['query'] @ summary / math.sqrt(h)
            eff_summary = summary
        else:
            logits = piece['base']
            eff_summary = torch.zeros_like(summary)
        frac = torch.tensor([float(count) / max(1, piece['n'] // 2)], device=logits.device)
        stop = self.stop(torch.cat([piece['context'], eff_summary, frac])).reshape(1)
        if self.force_maximal and bool(mask.any()):
            stop = torch.full_like(stop, _NEG)
        return torch.cat([logits.masked_fill(~mask, _NEG), stop])

    def _denom(self, n: int) -> float:
        return float(max(1, n // 2))

    @torch.no_grad()
    def sample(self, obs: dict, deterministic: bool = False):
        piece = self._encode([obs])[0]
        device = piece['base'].device
        m = len(piece['base']); n = piece['n']
        ends = np.asarray(obs['edge_index'], dtype=np.int64)
        visible = np.asarray(obs['action_mask']).astype(bool)
        used = np.zeros(n, dtype=bool)
        c = np.zeros(m, dtype=np.int8)
        summary = torch.zeros(self.hidden, device=device)
        choices = []; log_prob = 0.0; entropy = 0.0
        for count in range(n // 2 + 1):
            avail = visible & ~used[ends[0]] & ~used[ends[1]]
            mask = torch.as_tensor(avail, device=device)
            dist = Categorical(logits=self._step_logits(piece, summary, count, mask))
            pick = int(torch.argmax(dist.logits).item()) if deterministic else int(dist.sample().item())
            choices.append(pick)
            log_prob += float(dist.log_prob(torch.tensor(pick, device=device)).item())
            entropy += float(dist.entropy().item())
            if pick == m:
                break
            if not avail[pick]:
                raise AssertionError('Actor produced invalid action')
            c[pick] = 1
            used[ends[0, pick]] = True; used[ends[1, pick]] = True
            summary = summary + piece['key'][pick] / self._denom(n)
        else:
            raise AssertionError('Selection failed to terminate with STOP')
        return c, choices, log_prob, float(piece['value'].item()), entropy

    def _sequence_step_logits(self, piece, obs: dict, picks: list[int], include_stop_step: bool = True):
        n = piece['n']
        ends = np.asarray(obs['edge_index'], dtype=np.int64)
        masks_all = _availability_masks(ends, np.asarray(obs['action_mask']).astype(bool), picks, n)
        if any(not masks_all[k, p] for k, p in enumerate(picks)):
            raise ValueError('Recorded action violates matching mask')
        steps = len(picks) + (1 if include_stop_step else 0)
        masks_np = masks_all if include_stop_step else masks_all[:steps]
        device = piece['base'].device
        if self.use_ar:
            keys = piece['key'][picks] / self._denom(n) if picks else piece['key'][:0]
            summaries = torch.cat([torch.zeros(1, self.hidden, device=device),
                                   torch.cumsum(keys, dim=0)], dim=0)[:steps]          # [L,H]
            logits = piece['base'][None, :] + summaries @ piece['query'].T / math.sqrt(self.hidden)
        else:
            summaries = torch.zeros(steps, self.hidden, device=device)
            logits = piece['base'][None, :].expand(steps, -1)
        masks = torch.as_tensor(masks_np, device=device)
        frac = torch.arange(steps, device=device, dtype=torch.float32)[:, None] / max(1, n // 2)
        stop = self.stop(torch.cat([piece['context'][None, :].expand(steps, -1), summaries, frac], dim=1))
        if self.force_maximal:
            has_avail = masks.any(dim=1, keepdim=True)
            stop = stop.masked_fill(has_avail, _NEG)
        return torch.cat([logits.masked_fill(~masks, _NEG), stop], dim=1)

    def _score_sequence(self, piece, obs: dict, choices: list[int]):
        m = len(piece['base'])
        if not choices or choices[-1] != m:
            raise ValueError('Action sequence must terminate with STOP')
        picks = [int(x) for x in choices[:-1]]
        full = self._sequence_step_logits(piece, obs, picks, include_stop_step=True)
        dist = Categorical(logits=full)
        acts = torch.as_tensor(choices, device=piece['base'].device)
        return dist.log_prob(acts).sum(), dist.entropy().sum(), piece['value']

    def evaluate_sequence(self, obs: dict, choices: list[int]):
        return self._score_sequence(self._encode([obs])[0], obs, choices)

    def actor_parameters(self):
        """Yield parameters belonging exclusively to the actor encoder and heads."""
        for m in (self.node_in, self.edge_in, self.graph_layers,
                  self.edge_hidden, self.edge_score, self.edge_query,
                  self.edge_key, self.stop):
            yield from m.parameters()

    def critic_parameters(self):
        """Yield parameters belonging exclusively to the critic encoder and head."""
        for m in (self.v_node_in, self.v_edge_in, self.v_graph_layers, self.critic):
            yield from m.parameters()

    def evaluate_batch(self, obs_list: list[dict], choices_list: list[list[int]]):
        pieces = self._encode(obs_list)
        terms = [self._score_sequence(p, o, c) for p, o, c in zip(pieces, obs_list, choices_list)]
        return (torch.stack([t[0] for t in terms]), torch.stack([t[1] for t in terms]),
                torch.stack([t[2] for t in terms]))

    def set_bc_loss_batch(self, obs_list: list[dict], target_seqs: list[list[int]]):
        """Order-invariant set-level BC NLL over any remaining unpicked teacher edge."""
        pieces = self._encode(obs_list)
        losses = []
        for piece, obs, seq in zip(pieces, obs_list, target_seqs):
            m = len(piece['base'])
            picks = [int(x) for x in (seq[:-1] if (seq and seq[-1] == m) else seq)]
            if not picks:
                losses.append(piece['base'].sum() * 0.0)
                continue
            full = self._sequence_step_logits(piece, obs, picks, include_stop_step=False)
            log_probs = torch.log_softmax(full, dim=-1)
            step_lps = [torch.logsumexp(log_probs[k, picks[k:]], dim=0) for k in range(len(picks))]
            losses.append(-torch.stack(step_lps).mean())
        return torch.stack(losses).mean()
