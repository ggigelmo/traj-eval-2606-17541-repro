# Verbatim excerpts from arXiv 2606.17541v2, "Offline Preference-Based Trajectory Evaluation" (F. Diaz)

Source: https://arxiv.org/abs/2606.17541v2 (text extracted from the PDF; formulas as extracted).

---
## 3 Preference-Based Trajectory Evaluation

We are interested in broadening the systematization of performance beyond binary success to include richer trajectory information. We represent a trajectory as a function $f:\mathbb{Z}^{+}\rightarrow[0,1]$, where $f(t)$ is the normalized return at discrete time step $t$ and a return of $1$ indicates task success. We consider domains where incremental rewards are non-negative and, as a result, $f(t)$ is nondecreasing in $t$. The time-to-return is a function $g:[0,1]\rightarrow\mathbb{Z}^{+}\cup\{\infty\}$, where $g(R)$ is the first time at which the agent achieves a return of at least $R$; if $R$ is never reached, $g(R)=\infty$.

An evaluation metric is defined as $\mu(f)\in[0,1]$. At an instance level, success rate (SR) systematizes performance as (binary) task completion, $\mu_{\mathrm{SR}}(f)=\slIndicatorFn\left[g(1)<\infty\right]$; time and partial progress are both excluded. Partial return (PR) systematizes performance as the progress made toward task completion, $\mu_{\mathrm{PR}}(f)=\max_{t}\left(f(t)\right)$; partial progress is included but time is still excluded. The most common evaluation metric that considers both time and task completion is the power law discounted success rate (SPL), $\mu_{\mathrm{SPL}}(f,k)=g(1)^{-k}$; this assumes a power law relationship between time and utility.

Recent work in information retrieval has introduced preference-based measures as more sensitive, metric-free methods for evaluation [27, 10]. Given two trajectories $f$ and $f^{\prime}$, we define an evaluation preference as $\Delta(f,f^{\prime})\in[-1,1]$, where $\Delta>0$ indicates that $f$ is preferred, $\Delta<0$ indicates $f^{\prime}$ is preferred, and $\Delta=0$ indicates indifference. An evaluation metric can be represented as a preference by computing $\Delta(f,f^{\prime})=\mu(f)-\mu(f^{\prime})$.

Although we can derive a preference from a metric, we can also directly design evaluation preferences that consider alternative systematizations. In what follows, we will introduce several evaluation preferences that capture composite success and temporal preference systematizations and, as a result, do not require a precise relationship between measured time and success.

(a) Lexicographic Return

(b) Return-Paired Preference

(c) Interval-Paired Preference

Figure 2: Trajectory preferences based on time to return. Evaluation operates by comparing pairs of trajectories and aggregating preferences within trajectories. 2(a) Lexicographic Return ($\mathrm{LR}$) derives a preference from the time to reach the highest non-tied return. 2(b) Return-Paired Preference ($\mathrm{RPP}$) integrates time-to-return across all return levels. 2(c) Interval-Paired Preference ($\mathrm{IPP}$) compares the time between return levels or sub-goals. 

#### Lexicographic Return (LR).

The most conservative way to design a temporal preference reproduces $\Delta_{\mu_{\mathrm{SR}}}$ when it is not zero and otherwise breaks ties based on time-to-return. The lexicographic return preference (LR) follows this logic by comparing two trajectories $f$ and $f^{\prime}$ starting at the highest return level $R=1$ (i.e., ‘success’). If $f$ is successful (i.e., $g(R)<\infty$) while $f^{\prime}$ is not (i.e., $g^{\prime}(R)=\infty$), we say $f\succ f^{\prime}$. If $g(R)=g^{\prime}(R)$, we back off to the highest return level one system reaches before the other,

$\displaystyle\Delta_{\mathrm{LR}}=\slSgnFn\left[g^{\prime}(R^{*})-g(R^{*})\right]$

(1)

where $R^{*}=\max\{R\in[0,1]:g(R)\neq g^{\prime}(R)\}$. If no such $R^{*}$ exists, $\Delta_{\mathrm{LR}}=0$. Figure 2(a) provides an example of computing LR for two trajectories. LR systematizes performance as relative temporal priority at the highest return difference. LR can be adopted in cases where a conservative alignment with success rate is desired, with ties broken by time or, if those are tied, lower return levels. LR is equivalent to ‘lexicographic recall’ in the information retrieval literature [11].

#### Return-Paired Preference (RPP).

While LR looks at a single point where two trajectories differ, return-paired preference (RPP) sweeps uniformly across all return levels and, at each level, compares the time-to-return for both trajectories. Let $[\hat{R}_{0},\ldots,\hat{R}_{K}]$ be the sorted union of all return levels achieved by either trajectory, augmented with $0$ and $1$. For each return segment $[\hat{R}_{k-1},\hat{R}_{k})$, if $g(\hat{R}_{k})<g^{\prime}(\hat{R}_{k})$, then $f\succ f^{\prime}$ for that segment. We then average those segment-level preferences, weighted by the segment width $\hat{R}_{k}-\hat{R}_{k-1}$:

$\displaystyle\Delta_{\mathrm{RPP}}=\sum_{k=1}^{K}(\hat{R}_{k}-\hat{R}_{k-1})\slSgnFn\left[g^{\prime}(\hat{R}_{k})-g(\hat{R}_{k})\right].$

(2)

where $\infty-\infty=0$. Figure 2(b) provides an example of computing RPP for two trajectories. RPP systematizes performance as cumulative temporal advantage across all return levels, assuming a uniform weighting across levels. As such, RPP is appropriate when we care about cumulative reward but are indifferent between return levels. This naturally emerges in many utility gathering tasks and, as a result, the ranking analogue from information retrieval is ‘recall-paired preference’ [10].

#### Interval-Paired Preference (IPP).

Rather than comparing the absolute time-to-return, the interval-paired preference compares the time increment required to advance from one return level to the next. This arises when rewards are accumulated as sub-goals are reached. For each segment $[\hat{R}_{k-1},\hat{R}_{k})$, let $\delta_{g}^{k}=g(\hat{R}_{k})-g(\hat{R}_{k-1})$ denote the additional time a trajectory requires to go from return $\hat{R}_{k-1}$ to $\hat{R}_{k}$, and define $\delta_{g^{\prime}}^{k}$ analogously. Then,

$\displaystyle\Delta_{\mathrm{IPP}}=\sum_{k=1}^{K}(\hat{R}_{k}-\hat{R}_{k-1})\cdot\slSgnFn\left[\delta_{g^{\prime}}^{k}-\delta_{g}^{k}\right].$

(3)

Figure 2(c) provides an example of computing IPP for two trajectories. IPP systematizes performance as local temporal efficiency at each incremental step, asking ‘at each sub-goal transition, which system was faster to advance?’ A trajectory that starts slowly but then makes faster local progress can be preferred under IPP even if it is not preferred under RPP, because IPP compares incremental transition times whereas RPP compares absolute time-to-return. The systematized concept is closer to consistency of progress than overall speed.

We note that, when intermediate rewards are missing (e.g., only success and number of steps are recorded), the three preferences are identical, by design.


---
### 4.1 Data

We evaluate across five benchmark families spanning interactive text, workspace, and software engineering settings. Each benchmark dataset contains trajectories for 12-54 models, run across all task instances. A summary of datasets can be found in Table 4 of Appendix B. AgentBoard (AB) [21] provides six task suites—ALFWorld, ScienceWorld, BabyAI, PDDL, WebShop, and Tool-Query—covering heterogeneous interactive environments with partial-progress subgoal scores across 12 evaluated systems. OpenHands-Index (OHI) [32] aggregates up to 22 systems across four code-generation benchmarks (SWE-bench, SWT-bench, SWE-bench-Multimodal, and GAIA). OHI only records terminal binary success as well as the number of steps, allowing us to demonstrate the efficacy of preference-based evaluation for trajectories lacking intermediate or partial rewards. TheAgentCompany (TAC) [45] is a suite of 175 workplace agent tasks. While TAC records partial terminal returns and step counts, it does not include intermediate rewards. Text Adventure Learning Environment Suite (TALES) [9] collects trajectories from roughly 50 systems across two text-adventure environments (Jericho and ScienceWorld). We also generated the sub-goal reinforcement learning (SGRL) dataset of trajectories derived from agents acting in a variety of traditional reinforcement learning environments (DoorKey, FourRooms, Taxi) where progress can be measured by completing sub-goals. In addition to these datasets, we assembled two auxiliary datasets to assess specific measure properties. In order to test whether a measure detects a difference between models when none exists, we include a same-model variant of TALES (TALES-AA) where we use two random trajectories from the same model for each task, treating them as having come from different models; this provides null-hypothesis data for measuring false-positive rates. We use the same tasks as SGRL to define a separate ‘oracle’ dataset (SGRL-oracle), where we have designed an optimal policy for the environment and introduced progressively more noise to provide a ground truth ordering of models (i.e., an optimal model with more interpolated noise will be inferior to a model with less noise). Full details of our datasets are provided in Appendix B.

### 4.2 Evaluation Measures

As baselines, we consider success rate (SR) as well as the (partial) terminal return (PR). We adopt a reference-free version of Success weighted by Path Length (SPL) [3] by dividing the success indicator by the observed trajectory length (i.e., $k=1$). We measure the preference between two systems by averaging the paired preference between model outputs across the set of task instances, $\frac{1}{|X|}\sum_{x\in X}\Delta(f_{x},f^{\prime}_{x})$ where $X$ is the set of task instances. In order to generate a ranking of systems from pairwise preferences (see [43] for a survey), we adopt the Bradley-Terry model used in ChatBot Arena [6]. To do so, we extend the Bradley-Terry model to fractional labels, mapping each preference $\Delta(f_{x},f^{\prime}_{x})$ to a soft win fraction $(\Delta(f_{x},f^{\prime}_{x})+1)/2\in[0,1]$. We then fit a standard Bradley-Terry model by maximizing the cross-entropy likelihood. We leave the exploration of alternative aggregation methods to future work.


--- (Section 5, Sensitivity paragraph)
#### Sensitivity.

Our results show that, by converting ties into informative comparisons, trajectory-aware metrics recover signal that scalar measures discard, resulting in more detectable system differences. Tie rate. Table 2 d shows the tie rates across measures. As mentioned in Section 1, SR produces ties for 74.9% of instance comparisons, while SPL reduces ties to 63.4% by also penalizing trajectory length for successful trajectories. PR, on the other hand, mitigates this to 49.7% by using terminal progress rather than binary success. The trajectory-preference family achieves substantially lower tie rates of roughly 35%. To understand tie rate, we can look at the distribution of $\Delta$ values for different measures. Figure 4 4(a) shows the distribution of the absolute value of pairwise preference values at the instance level for each measure on AgentBoard (distributions for all benchmarks can be found in Appendix Figure 8). SR and LR concentrate nearly all of their mass at the two extremes: $|\Delta|=0$ (ties) and $|\Delta|=1$ (maximum preference), implying that individual instance comparisons carry only three values, $\{-1,0,1\}$. SPL, despite some mass in the middle, remains heavily bimodal. By contrast, PR, RPP, and IPP distribute mass across the range $(0,1)$, producing a richer set of preference magnitudes and lowering tie rates. When each instance comparison can take a range of values rather than only $\{-1,0,1\}$, the aggregate preference over many instances is more informative. Discriminative power. To address concerns that lower tie rates may be due to noise, we can compute the number of statistically significant differences detected. In general, we find that the lower tie rate in preference-based evaluation reflects greater discriminative power as demonstrated in Table 2 e. Under FDR correction, RPP detects significant differences in 78.4% of model pairs, with LR, IPP, and PR also above 70%; SPL reaches 60.2% and SR 58.5%. Under the more conservative FWER correction, both LR and RPP provide discriminative power above 60%, while PR, IPP, SR, and SPL consistently detect fewer differences. These results support the higher sensitivity exhibited by preference-based evaluation, reproducing results from information retrieval research. Figure 4(b) shows how discriminative power varies with mean task success rate. Each point represents a single benchmark task. SR’s power peaks at intermediate success rates and collapses at both extremes. When most systems either all fail or all succeed, SR cannot distinguish them. PR is able to distinguish models when they all tend to fail but, like SR, collapses as models become more successful. RPP maintains high discriminative power across the full range of task difficulty, including on the oracle domains where SR has zero power. Discriminative bias. We find that all measures achieve zero false-positive rates on same-model pairs (TALES-AA) under both FWER and FDR correction (Table 2 f), providing evidence that the increase in discriminative power is not resulting in spurious differences.


--- (Appendix A/B: Table 4)
Table 3: Percentage of published paper abstracts that reference binary metrics. 

| Task | Models | Instances | Avg. length | Avg. density | Partial | Interm. | License |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AgentBoard (AB) | | | | | | | GPL-2.0 |
| alfworld | 12 | 134 | 2.78 | 0.1920 | ✓ | ✓ | |
| babyai | 12 | 112 | 2.73 | 0.1336 | ✓ | ✓ | |
| pddl | 12 | 60 | 5.55 | 0.1146 | ✓ | ✓ | |
| scienceworld | 12 | 90 | 3.70 | 0.1340 | ✓ | ✓ | |
| tool-query | 12 | 60 | 3.31 | 0.9720 | ✓ | ✓ | |
| webshop | 12 | 251 | 4.58 | 0.7432 | ✓ | ✓ | |
| Openhands-Index (OHI) | | | | | | | MIT |
| gaia | 22 | 165 | 19.87 | 0.0821 | — | — | |
| swe-bench | 21 | 500 | 67.04 | 0.0169 | — | — | |
| swe-bench-mm | 21 | 103 | 87.94 | 0.0037 | — | — | |
| swt-bench | 18 | 433 | 47.74 | 0.0183 | — | — | |
| TheAgentCompany (TAC) | | | | | | | N/A |
| TAC | 16 | 175 | 26.27 | 0.0380 | ✓ | — | |
| Text Adventure Learning Environment Suite (TALES) | | | | | | | N/A |
| jericho | 54 | 55 | 36.45 | 0.0980 | ✓ | ✓ | |
| scienceworld | 53 | 30 | 32.25 | 0.2979 | ✓ | ✓ | |
| Sub-Goal Reinforcement Learning (SGRL) | | | | | | | N/A |
| doorkey | 30 | 48 | 8.23 | 0.2074 | ✓ | ✓ | |
| fourrooms | 26 | 100 | 9.13 | 0.7198 | ✓ | ✓ | |
| taxi | 18 | 100 | 10.71 | 0.1286 | ✓ | ✓ | |

Table 4: Dataset statistics. Avg. length: mean of max step index per trajectory. Avg. density: mean fraction of steps with a new return increase. Partial: any non-binary rewards present. Interm.: any trajectory has a reward between the start and final returns at an intermediate step.


---
## Appendix B Datasets

Datasets consist of agent trajectories on benchmark tasks. AgentBoard data [21] downloaded from https://huggingface.co/datasets/hkust-nlp/agentboard/resolve/main/data.tar.gz. OpenHands Index data [32] downloaded on 11 April 2026 for all runs in https://github.com/OpenHands/openhands-index-results. TheAgentCompany data [45] downloaded from https://github.com/TheAgentCompany/experiments/tree/main/evaluation/1.0.0. Text Adventure Learning Environment Suite data [9] downloaded on 11 April 2026 from https://huggingface.co/datasets/PEARLS-Lab/TALES-Trajectories. To support statistical analysis, we remove tasks with fewer than 30 task instances.

### B.1 Sub-Goal Reinforcement Learning

The sub-goal reinforcement learning data uses three gridworld-style domains: Taxi (the Gymnasium Taxi-v3 environment), DoorKey (the MiniGrid DoorKey-5x5-v0 environment, where an agent has to pick up a key, unlock a door, and reach a goal cell), and FourRooms (the MiniGrid FourRooms environment, where four rooms are connected by single-cell hallways and an agent has to reach a goal placed in another room). For each domain we construct a fixed set of up to 100 distinct task instances by iterating reset seeds from zero upward and retaining only the first seed whose post-reset state, characterized by a domain-specific task-defining tuple, is novel relative to all previously retained instances; the discriminating tuple is (taxi row, taxi column, passenger location, destination) for Taxi, (agent position, agent heading, key position, door position, door-locked flag, goal position) for DoorKey, and (agent position, agent heading, goal position, goal room) for FourRooms. Each retained seed is serialized together with its decoded state, and at evaluation time the environment is reset with the stored seed and the recorded factors are asserted to match, which keeps the set reproducible across runs. The DoorKey domain has 48 instances because we exhausted the space.

From this fixed set of tasks we generate trajectories for a sequence of policies that span weak to strong on each domain. Two reference policies are hand-coded: a uniform random agent over the legal action set, and a deterministic oracle implemented as a planner with full environment knowledge (a shortest-path policy over Taxi’s known transition graph, and a breadth-first search over (x, y, heading) tuples that emits the relative turn/forward/pickup/toggle action sequences needed for the two MiniGrid domains). The remaining systems are learned with standard model-free RL trained from sparse environment reward, with one seed-per-checkpoint and three (Taxi) or two (DoorKey, FourRooms) random seeds: for Taxi we use action-masked PPO, DQN, and QRDQN over a factored one-hot symbolic observation (decomposed into taxi row, taxi column, passenger location, and destination index), trained for 200k, 200k, and 50k steps respectively; for DoorKey and FourRooms we use PPO and A2C with a CNN policy over the default partial-observability image observation, trained for 500k and 2M steps respectively, together with a deliberately under-budgeted “weak” PPO (100k for DoorKey, 500k for FourRooms, with a 32-dim feature extractor) to populate the lower end of the performance ladder. To probe the effect of denser learning signal on the same algorithms, each learned baseline is duplicated as a “shaped” variant that trains the same architecture and hyperparameters under a potential-based shaping reward computed from the symbolic state: the Taxi shaping rewards moving toward the passenger and then toward the destination, while the MiniGrid shapings reward progress toward the next subgoal in the canonical subgoal chain (key, door, goal for DoorKey; goal-room entry then goal cell for FourRooms). At evaluation time every policy is rolled out once per instance under a per-domain step budget (100 for Taxi, 150 for the MiniGrid domains), and we save compact per-step logs (the decoded factored state for Taxi; agent position, carried-object type, and door-open flag for DoorKey; agent position and current room identifier for FourRooms) so that hidden subgoal-progress labels can be recovered offline by a deterministic detector—pickup and successful drop-off for Taxi, key pickup, door opening, and goal arrival for DoorKey, and entering the goal room and reaching the goal cell for FourRooms—producing a return-jump trace that assigns equal credit to each subgoal of a domain.

The oracle-degradation subset keeps the same task instance set, hand-crafted oracle, and random seed fixed, and rolls out a wrapper policy that, at each step independently, replaces the oracle’s chosen action with an action drawn uniformly at random from the full action space with probability $\epsilon$; we then sweep $\epsilon$ using a two-phase calibration in which a coarse grid first brackets the value at which mean episode-return drops to roughly 80% of oracle return, after which 19 $\epsilon$ values are chosen linearly spaced from a small lower bound to that 80% crossing (approximately 0.0003 to 0.0057 for Taxi, 0.010 to 0.190 for FourRooms, and 0.025 to 0.475 for DoorKey), producing for each domain a set of twenty closely spaced systems—the oracle plus nineteen degraded variants—whose performance differences are small enough to stress the metrics under study.


---
### E.1 Tie rate

Table 8 reports the fraction of instance-level comparisons in which two system outputs receive identical scores, averaged within each benchmark. High tie rates indicate a metric with limited resolution—many pairs of systems are indistinguishable on a given instance, which weakens its ability to support fine-grained ranking.

| | AB | TAC | OHI | TALES | SGRL | Mean |
| --- | --- | --- | --- | --- | --- | --- |
| SR | 78.88 | 80.88 | 74.56 | 84.05 | 56.1 | 74.9 |
| PR | 43.49 | 49.78 | 74.56 | 27.61 | 53.08 | 49.71 |
| SPL | 75.87 | 76.01 | 36.77 | 80.73 | 47.74 | 63.42 |
| LR | 33.27 | 32.3 | 36.77 | 22.66 | 44.49 | 33.9 |
| RPP | 34.93 | 34.75 | 36.77 | 23.04 | 44.63 | 34.82 |
| IPP | 36.11 | 34.75 | 36.77 | 23.18 | 44.66 | 35.09 |

Table 8: Tie rate (% of instance comparisons with zero difference), averaged within benchmark.

