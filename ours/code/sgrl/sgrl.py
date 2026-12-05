"""SGRL dataset REBUILT (not exact) from Appendix B.1 of 2606.17541. The original SGRL data/code were never released.
Domains: Taxi-v3, MiniGrid-DoorKey-5x5-v0, MiniGrid-FourRooms-v0. All open choices are listed in SGRL_CHOICES.md."""
import copy, json, os, collections, random
import numpy as np, gymnasium as gym
import minigrid  # noqa: registers envs
from minigrid.wrappers import ImgObsWrapper
from minigrid.core.world_object import Door, Key, Goal

DOMAINS = {'taxi': 'Taxi-v3', 'doorkey': 'MiniGrid-DoorKey-5x5-v0', 'fourrooms': 'MiniGrid-FourRooms-v0'}
BUDGET = {'taxi': 100, 'doorkey': 150, 'fourrooms': 150}
N_SUBGOALS = {'taxi': 2, 'doorkey': 3, 'fourrooms': 2}
MAX_INST = 100

# ---------------- task-defining tuples & instance sets ----------------
def fr_room(pos, W=19, H=19):
    x, y = pos; return int(x > W // 2) + 2 * int(y > H // 2)
def mg_objects(u):
    key = door = goal = None
    for i in range(u.grid.width):
        for j in range(u.grid.height):
            o = u.grid.get(i, j)
            if isinstance(o, Key): key = (i, j)
            elif isinstance(o, Door): door = (i, j, bool(o.is_locked), bool(o.is_open))
            elif isinstance(o, Goal): goal = (i, j)
    return key, door, goal
def task_tuple(domain, env, obs):
    if domain == 'taxi':
        return tuple(int(v) for v in env.unwrapped.decode(obs))
    u = env.unwrapped
    key, door, goal = mg_objects(u)
    if domain == 'doorkey':
        return (tuple(map(int, u.agent_pos)), int(u.agent_dir), key, door[:2], door[2], goal)
    return (tuple(map(int, u.agent_pos)), int(u.agent_dir), goal, fr_room(goal, u.grid.width, u.grid.height))
def make_env(domain, budget=None):
    if domain == 'taxi': return gym.make(DOMAINS[domain])
    return gym.make(DOMAINS[domain], max_steps=budget or BUDGET[domain])
def build_instances(domain, max_seed=20000):
    env = make_env(domain); seen = set(); inst = []
    for s in range(max_seed):
        obs, _ = env.reset(seed=s)
        t = task_tuple(domain, env, obs)
        if t in seen: continue
        seen.add(t); inst.append({'seed': s, 'tuple': json.loads(json.dumps(t))})
        if len(inst) >= MAX_INST: break
    return inst

# ---------------- per-step logs and offline subgoal detector ----------------
def step_log(domain, env, obs):
    if domain == 'taxi':
        r, c, p, d = env.unwrapped.decode(obs); return {'row': int(r), 'col': int(c), 'pass': int(p), 'dest': int(d)}
    u = env.unwrapped
    rec = {'pos': list(map(int, u.agent_pos)), 'room': fr_room(u.agent_pos, u.grid.width, u.grid.height)}
    if domain == 'doorkey':
        _, door, _ = mg_objects(u)
        rec |= {'carrying': (u.carrying.type if u.carrying else None), 'door_open': bool(door[3])}
    return rec
def detect(domain, logs, inst_tuple, success_flag):
    """Return-jump trace [(t, f)] with equal credit per subgoal; logs[0] is the post-reset state (t=0), logs[k] after action k."""
    n = N_SUBGOALS[domain]; times = []
    if domain == 'taxi':
        pick = next((k for k, l in enumerate(logs) if l['pass'] == 4), None)
        if pick is not None:
            times.append(pick)
            if success_flag is not None: times.append(success_flag)
    elif domain == 'doorkey':
        goal = tuple(inst_tuple[5])
        k1 = next((k for k, l in enumerate(logs) if l['carrying'] == 'key'), None)
        k2 = next((k for k, l in enumerate(logs) if l['door_open']), None) if k1 is not None else None
        k3 = next((k for k, l in enumerate(logs) if tuple(l['pos']) == goal), None) if k2 is not None else None
        times = [t for t in (k1, k2, k3) if t is not None]
    else:
        goal, groom = tuple(inst_tuple[2]), inst_tuple[3]
        k1 = next((k for k, l in enumerate(logs) if l['room'] == groom), None)
        k2 = next((k for k, l in enumerate(logs) if tuple(l['pos']) == goal), None) if k1 is not None else None
        times = [t for t in (k1, k2) if t is not None]
    # subgoal already satisfied at reset (t=0) is credited at t=1 (first decision step): documented choice
    return [(max(1, t), (i + 1) / n) for i, t in enumerate(times)]

# ---------------- reference policies ----------------
class RandomPolicy:
    def __init__(self, seed): self.rng = np.random.default_rng(seed)
    def reset(self, env, obs): pass
    def act(self, env, obs):
        if hasattr(env.unwrapped, 'action_mask') and 'Taxi' in env.spec.id:
            m = env.unwrapped.action_mask(env.unwrapped.s); return int(self.rng.choice(np.flatnonzero(m)))
        return int(self.rng.integers(env.action_space.n))
class TaxiOracle:
    """Shortest path over Taxi's known transition graph P to the successful drop-off."""
    def reset(self, env, obs):
        P = env.unwrapped.P; start = int(obs); prev = {start: None}; q = collections.deque([start]); goal = None
        while q and goal is None:
            s = q.popleft()
            for a in range(6):
                _, s2, r, done = P[s][a][0]
                if done and r == 20: prev[('T', s, a)] = (s, a); goal = ('T', s, a); break
                if s2 not in prev: prev[s2] = (s, a); q.append(s2)
        plan = []; node = goal
        while prev[node] is not None:
            s, a = prev[node]; plan.append(a); node = s
        self.plan = plan[::-1]
    def act(self, env, obs): return self.plan.pop(0) if self.plan else 0
class MiniGridOracle:
    """BFS over (x, y, heading) (+ carried key / door open for DoorKey) using deterministic simulation;
    emits left/right/forward/pickup/toggle sequences."""
    ACTS = (0, 1, 2, 3, 5)  # left, right, forward, pickup, toggle
    def reset(self, env, obs):
        u0 = env.unwrapped
        def key(u):
            _, door, _ = mg_objects(u)
            return (tuple(u.agent_pos), u.agent_dir, u.carrying.type if u.carrying else None, door[3] if door else None)
        start = copy.deepcopy(u0); prev = {key(start): None}; q = collections.deque([start]); goal = None
        while q and goal is None:
            u = q.popleft(); k = key(u)
            for a in self.ACTS:
                v = copy.deepcopy(u); _, r, term, _, _ = v.step(a); k2 = key(v)
                if term and r > 0: prev[('G',)] = (k, a); goal = ('G',); break
                if k2 not in prev and not term: prev[k2] = (k, a); q.append(v)
        plan = []; node = goal
        while node is not None and prev[node] is not None:
            k, a = prev[node]; plan.append(a); node = k
        self.plan = plan[::-1]
    def act(self, env, obs): return self.plan.pop(0) if self.plan else 6

# ---------------- observations for learned policies ----------------
class TaxiOneHot(gym.ObservationWrapper):
    """Factored one-hot: taxi row (5) + taxi col (5) + passenger loc (5) + destination (4)."""
    def __init__(self, env):
        super().__init__(env); self.observation_space = gym.spaces.Box(0, 1, (19,), np.float32)
    def observation(self, s):
        r, c, p, d = self.env.unwrapped.decode(s); v = np.zeros(19, np.float32)
        v[r] = v[5 + c] = v[10 + p] = v[15 + d] = 1; return v
    def action_masks(self): return self.env.unwrapped.action_mask(self.env.unwrapped.s).astype(bool)

# ---------------- potential-based shaping (F = gamma*Phi(s') - Phi(s)) ----------------
TAXI_LOCS = [(0, 0), (0, 4), (4, 0), (4, 3)]
def phi(domain, env):
    u = env.unwrapped
    if domain == 'taxi':
        r, c, p, d = u.decode(u.s)
        if p < 4: tr, tc = TAXI_LOCS[p]; stage = 0
        else: tr, tc = TAXI_LOCS[d]; stage = 1
        return stage - (abs(r - tr) + abs(c - tc)) / 8.0
    key, door, goal = mg_objects(u); ax, ay = u.agent_pos; norm = u.grid.width + u.grid.height
    if domain == 'doorkey':
        if door[3]: stage, tgt = 2, goal
        elif u.carrying is not None: stage, tgt = 1, door[:2]
        else: stage, tgt = 0, key
        return stage - (abs(ax - tgt[0]) + abs(ay - tgt[1])) / norm
    stage = int(fr_room(u.agent_pos, u.grid.width, u.grid.height) == fr_room(goal, u.grid.width, u.grid.height))
    return stage - (abs(ax - goal[0]) + abs(ay - goal[1])) / norm
class Shaped(gym.Wrapper):
    def __init__(self, env, domain, gamma=0.99, scale=1.0):
        super().__init__(env); self.domain, self.gamma, self.scale = domain, gamma, scale
    def reset(self, **kw):
        o, i = self.env.reset(**kw); self.p = phi(self.domain, self.env); return o, i
    def step(self, a):
        o, r, te, tr, i = self.env.step(a); p2 = 0.0 if te else phi(self.domain, self.env)
        r = r + self.scale * (self.gamma * p2 - self.p); self.p = p2; return o, r, te, tr, i
    def action_masks(self): return self.env.action_masks()

# ---------------- evaluation: one rollout per instance under the step budget ----------------
def rollout(domain, policy, inst, obs_fn=None):
    env = make_env(domain); obs, _ = env.reset(seed=inst['seed'])
    assert json.loads(json.dumps(task_tuple(domain, env, obs))) == inst['tuple'], 'instance factors mismatch'
    policy.reset(env, obs); logs = [step_log(domain, env, obs)]; success_t = None
    for t in range(1, BUDGET[domain] + 1):
        a = policy.act(env, obs_fn(env, obs) if obs_fn else obs)
        obs, r, term, trunc, _ = env.step(a); logs.append(step_log(domain, env, obs))
        if term:
            if domain == 'taxi' and r == 20: success_t = t
            break
        if trunc and domain != 'taxi': break
    return logs, success_t
def to_traj(domain, inst, logs, success_t):
    ss = detect(domain, logs, inst['tuple'], success_t)
    f = ss[-1][1] if ss else 0.0
    return {'sr': float(f >= 1.0), 'pr': float(f), 'ss': ss, 'len': len(logs) - 1}
