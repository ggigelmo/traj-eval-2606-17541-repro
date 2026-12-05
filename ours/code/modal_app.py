"""Modal app for 2606.17541 reproduction: SGRL rebuild (CPU) + a token AgentBoard tie-rate run.
Deploy:  modal deploy code/modal_app.py      Spawn: python code/spawn_deployed.py
CPU only. Results are written to the Modal volume 'traj-eval-repro-out' and returned to the caller."""
import modal, os, json, subprocess
APP = 'traj-eval-repro'
image = (modal.Image.debian_slim(python_version='3.13')
         .pip_install('torch==2.5.1', index_url='https://download.pytorch.org/whl/cpu')
         .pip_install('gymnasium==1.0.0', 'minigrid==3.0.0', 'stable-baselines3==2.5.0', 'sb3-contrib==2.5.0', 'numpy==2.5.5')
         .add_local_dir(os.path.join(os.path.dirname(__file__), 'sgrl'), '/root/sgrl')
         .add_local_file(os.path.join(os.path.dirname(__file__), 'table8_agentboard.py'), '/root/table8_agentboard.py')
         .add_local_dir(os.path.join(os.path.dirname(__file__), '..', 'data', 'agentboard', 'baseline_results'), '/data/ab'))
vol = modal.Volume.from_name('traj-eval-repro-out', create_if_missing=True)
app = modal.App(APP, image=image)

@app.function(cpu=2.0, memory=3072, timeout=4 * 3600, volumes={'/out': vol})
def train_one(domain: str, algo: str, shaped: bool, seed: int, scale: float = 1.0):
    import sys, torch; sys.path.insert(0, '/root/sgrl'); torch.set_num_threads(2)
    import train
    res = train.run(domain, algo, shaped, seed, '/out/sgrl', scale); vol.commit(); return res

@app.function(cpu=2.0, memory=2048, timeout=2 * 3600, volumes={'/out': vol})
def reference(domain: str):
    import sys; sys.path.insert(0, '/root/sgrl'); os.makedirs('/out/sgrl', exist_ok=True)
    import train
    res = train.reference(domain, '/out/sgrl'); vol.commit(); return res

@app.function(cpu=1.0, memory=1024, timeout=1800, volumes={'/out': vol})
def ab_token():
    """Token run: the exact AgentBoard Table 8 script on Modal (12 models, exact equality)."""
    os.makedirs('/out/ab', exist_ok=True); os.chdir('/out/ab')
    p = subprocess.run(['python', '/root/table8_agentboard.py', '/data/ab'], capture_output=True, text=True)
    vol.commit(); return {'stdout': p.stdout, 'stderr': p.stderr[-2000:], 'returncode': p.returncode}
