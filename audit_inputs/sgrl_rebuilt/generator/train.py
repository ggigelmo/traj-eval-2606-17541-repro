"""Train one SGRL learner (algo x shaping x seed) and save checkpoints; then evaluate each checkpoint once per instance.
REBUILT, NOT EXACT: hyperparameters not given in the paper are SB3 defaults or listed in SGRL_CHOICES.md."""
import json, os, sys, time, torch, numpy as np, gymnasium as gym
import torch.nn as nn
from stable_baselines3 import PPO, A2C, DQN
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import DummyVecEnv
from sb3_contrib import MaskablePPO, QRDQN
from sb3_contrib.common.wrappers import ActionMasker
from minigrid.wrappers import ImgObsWrapper
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sgrl import *

class MiniGridCNN(BaseFeaturesExtractor):
    def __init__(self, space, features_dim=128):
        super().__init__(space, features_dim); n = space.shape[0]
        self.cnn = nn.Sequential(nn.Conv2d(n, 16, 2), nn.ReLU(), nn.Conv2d(16, 32, 2), nn.ReLU(), nn.Conv2d(32, 64, 2), nn.ReLU(), nn.Flatten())
        with torch.no_grad(): k = self.cnn(torch.as_tensor(space.sample()[None]).float()).shape[1]
        self.lin = nn.Sequential(nn.Linear(k, features_dim), nn.ReLU())
    def forward(self, x): return self.lin(self.cnn(x))

SPECS = {  # (algo, total steps, checkpoint fractions, features_dim)
    ('taxi', 'ppo'): (200_000, (1.0,), None), ('taxi', 'dqn'): (200_000, (1.0,), None), ('taxi', 'qrdqn'): (50_000, (1.0,), None),
    ('doorkey', 'ppo'): (500_000, (1/3, 2/3, 1.0), 128), ('doorkey', 'a2c'): (500_000, (1/3, 2/3, 1.0), 128), ('doorkey', 'weakppo'): (100_000, (1.0,), 32),
    ('fourrooms', 'ppo'): (2_000_000, (0.5, 1.0), 128), ('fourrooms', 'a2c'): (2_000_000, (0.5, 1.0), 128), ('fourrooms', 'weakppo'): (500_000, (0.5, 1.0), 32),
}
def env_fn(domain, shaped):
    def f():
        if domain == 'taxi':
            e = TaxiOneHot(gym.make('Taxi-v3'))
            if shaped: e = Shaped(e, domain)
            return ActionMasker(e, lambda env: env.unwrapped.action_mask(env.unwrapped.s).astype(bool))
        e = gym.make(DOMAINS[domain])  # default training max_steps
        if shaped: e = Shaped(e, domain)
        return ImgObsWrapper(e)
    return f
def make_model(domain, algo, shaped, seed, fdim):
    venv = DummyVecEnv([env_fn(domain, shaped)] * (8 if algo in ('ppo', 'a2c', 'weakppo') else 1))
    venv.seed(seed)
    if domain == 'taxi':
        if algo == 'ppo': return MaskablePPO('MlpPolicy', venv, seed=seed, verbose=0)
        if algo == 'dqn': return DQN('MlpPolicy', venv, seed=seed, exploration_fraction=0.3, learning_starts=1000, verbose=0)
        return QRDQN('MlpPolicy', venv, seed=seed, exploration_fraction=0.3, learning_starts=1000, verbose=0)
    pk = dict(features_extractor_class=MiniGridCNN, features_extractor_kwargs=dict(features_dim=fdim))
    if algo in ('ppo', 'weakppo'):
        return PPO('CnnPolicy', venv, seed=seed, n_steps=128, batch_size=256, n_epochs=4, learning_rate=2.5e-4, ent_coef=0.01, policy_kwargs=pk, verbose=0)
    return A2C('CnnPolicy', venv, seed=seed, ent_coef=0.01, policy_kwargs=pk, verbose=0)
class LearnedPolicy:
    def __init__(self, model, domain, seed): self.m, self.d = model, domain; self.seed = seed
    def reset(self, env, obs): torch.manual_seed(self.seed)
    def act(self, env, obs):
        if self.d == 'taxi':
            o = TaxiOneHot(env).observation(obs)
            if isinstance(self.m, MaskablePPO):
                a, _ = self.m.predict(o, deterministic=False, action_masks=env.unwrapped.action_mask(env.unwrapped.s).astype(bool))
            else: a, _ = self.m.predict(o, deterministic=False)
            return int(a)
        a, _ = self.m.predict(obs['image'], deterministic=False); return int(a)
def evaluate(domain, policy, insts): return [to_traj(domain, i, *rollout(domain, policy, i)) for i in insts]
def run(domain, algo, shaped, seed, outdir, scale=1.0):
    total, fracs, fdim = SPECS[(domain, algo)]
    total = int(total * scale); os.makedirs(outdir, exist_ok=True)
    insts = build_instances(domain); model = make_model(domain, algo, shaped, seed, fdim)
    done = 0; out = []; t0 = time.time()
    for fr in fracs:
        tgt = int(round(total * fr)); model.learn(tgt - done, reset_num_timesteps=(done == 0)); done = tgt
        name = f"{algo}{'-shaped' if shaped else ''}-s{seed}-{int(round(fr*100))}pct"
        T = evaluate(domain, LearnedPolicy(model, domain, 1000 + seed), insts)
        rec = {'domain': domain, 'system': name, 'algo': algo, 'shaped': shaped, 'seed': seed, 'steps': done, 'train_seconds': time.time() - t0,
               'SR': float(np.mean([x['sr'] for x in T])), 'PR': float(np.mean([x['pr'] for x in T])), 'trajs': T}
        json.dump(rec, open(f'{outdir}/{domain}__{name}.json', 'w')); out.append({k: v for k, v in rec.items() if k != 'trajs'})
        print(json.dumps(out[-1]), flush=True)
    return out
def reference(domain, outdir):
    insts = build_instances(domain); res = []
    for name, P in [('oracle', TaxiOracle() if domain == 'taxi' else MiniGridOracle()), ('random', RandomPolicy(0))]:
        T = evaluate(domain, P, insts)
        rec = {'domain': domain, 'system': name, 'SR': float(np.mean([x['sr'] for x in T])), 'PR': float(np.mean([x['pr'] for x in T])), 'trajs': T}
        json.dump(rec, open(f'{outdir}/{domain}__{name}.json', 'w')); res.append({k: v for k, v in rec.items() if k != 'trajs'})
    json.dump(insts, open(f'{outdir}/{domain}__instances.json', 'w'))
    return res
if __name__ == '__main__':
    d, a, sh, s, o = sys.argv[1], sys.argv[2], sys.argv[3] == '1', int(sys.argv[4]), sys.argv[5]
    sc = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
    torch.set_num_threads(int(os.environ.get('NTHREADS', '2')))
    print(run(d, a, sh, s, o, sc))
