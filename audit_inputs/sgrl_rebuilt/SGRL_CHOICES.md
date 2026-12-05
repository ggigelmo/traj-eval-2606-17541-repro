# SGRL — rebuilt, not exact

The paper's SGRL dataset (Appendix B.1 of 2606.17541) was never released (no code or data link; none on Papers with Code).
Everything below is a rebuild from the Appendix B.1 text. **Every SGRL number in this repo is labelled "rebuilt, not exact".**

## Followed exactly as written
| Paper text | Implementation (`code/sgrl/sgrl.py`, `code/sgrl/train.py`) |
|---|---|
| Taxi-v3, MiniGrid DoorKey-5x5-v0, MiniGrid FourRooms | `Taxi-v3`, `MiniGrid-DoorKey-5x5-v0`, `MiniGrid-FourRooms-v0` (gymnasium 1.0.0, minigrid 3.0.0) |
| up to 100 instances; seeds from 0 upward; keep first seed whose task tuple is new | `build_instances`: Taxi 100, FourRooms 100, **DoorKey 48 (space exhausted — matches the paper's 48)** |
| tuples: Taxi (row, col, passenger, destination); DoorKey (agent pos, heading, key pos, door pos, locked, goal pos); FourRooms (agent pos, heading, goal pos, goal room) | `task_tuple`; asserted on every evaluation reset |
| uniform random policy over the legal action set | Taxi: uniform over `action_mask`; MiniGrid: uniform over the 7 actions |
| oracle: shortest path over Taxi's transition graph; BFS over (x, y, heading) emitting turn/forward/pickup/toggle for MiniGrid | `TaxiOracle` (BFS over `P`), `MiniGridOracle` (BFS with deterministic simulation; state also tracks carried key / door open) |
| Taxi: action-masked PPO, DQN, QRDQN, one-hot factored obs, 200k/200k/50k steps, 3 seeds | `MaskablePPO`, `DQN`, `QRDQN` (sb3 / sb3-contrib 2.5.0), 19-dim one-hot (5+5+5+4) |
| DoorKey/FourRooms: PPO and A2C, CNN on the partial-view image, 500k / 2M steps, 2 seeds; weak PPO 100k / 500k with 32-dim features | `PPO`, `A2C` with a 3-layer 2x2-conv extractor (128-dim; 32-dim for weak PPO) |
| every learner duplicated as a potential-based shaped variant (Taxi: toward passenger then destination; MiniGrid: next subgoal in the chain) | `Shaped` wrapper, F = 0.99*Phi(s') - Phi(s) |
| one rollout per instance; budget 100 (Taxi) / 150 (MiniGrid) | `rollout` |
| offline subgoal detector, equal credit per subgoal (Taxi pickup, drop-off; DoorKey key, door, goal; FourRooms goal room, goal cell) | `detect`: 1/2 per Taxi/FourRooms subgoal, 1/3 per DoorKey subgoal |

## Choices the paper leaves open (ours)
1. **Policy count / checkpoints.** "one seed-per-checkpoint" is ambiguous. We save DoorKey PPO/A2C at 1/3, 2/3, 3/3 of budget and weak PPO at the end
   (2 + 8x3 + 4x1 = **30 systems, = paper**); FourRooms every run at 1/2 and 2/2 (2 + 12x2 = **26, = paper**); Taxi final checkpoint only
   (2 + 18 = **20 vs paper 18**; no grouping gives 18 from 3 algos x 3 seeds x 2 shaping without dropping runs, so none are dropped).
2. **Hyperparameters** not stated: SB3 defaults, except MiniGrid PPO (8 envs, n_steps 128, batch 256, 4 epochs, lr 2.5e-4, ent 0.01), A2C ent 0.01 (8 envs),
   DQN/QRDQN exploration_fraction 0.3, learning_starts 1000. Masking is applied to PPO only (DQN/QRDQN act unmasked, as SB3 does not mask them).
3. **Training episodes** use the environments' default time limits (Taxi 200, DoorKey 250, FourRooms 100) and fresh random seeds; evaluation uses the fixed instance set.
4. **Learned-policy rollouts are stochastic** (sampled actions, torch seed 1000+seed); oracle is deterministic; random uses numpy seed 0.
5. **Shaping potentials**: Taxi Phi = stage - Manhattan(taxi, target)/8; DoorKey Phi = stage - Manhattan(agent, key|door|goal)/(W+H);
   FourRooms Phi = [in goal room] - Manhattan(agent, goal)/(W+H). Scale 1.0.
6. **Subgoals already satisfied at reset** (FourRooms agent starting in the goal room) are credited at t = 1.
7. Taxi drop-off is detected from the successful terminal transition (reward 20) — the only way the logged state reveals it.
8. Time index t = number of actions taken; f(t) is the return-jump trace; SR = all subgoals done; PR = fraction of subgoals done; SPL = 1/g(1).
9. CPU only (Modal, 2 cores per run); torch 2.5.1 CPU; results are not bit-identical to any GPU run.
