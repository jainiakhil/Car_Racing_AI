# 🏎️ Apex Drift: Neuroevolution Autonomous Racing & Deep Reinforcement Platform

<div align="center">

![Apex Drift Logo](assets/logo_clean.png)

**A high-performance autonomous racing engine powered by Deep Neuroevolution, PyTorch CUDA tensor acceleration, non-linear vehicle dynamics, and real-time sensory perception.**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.6%2Bcu124-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org)
[![CUDA](https://img.shields.io/badge/CUDA-NVIDIA%20RTX%20Accelerated-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://developer.nvidia.com/cuda-zone)
[![Pygame](https://img.shields.io/badge/Pygame-2.6.1-green?style=for-the-badge)](https://www.pygame.org)
[![Tests](https://img.shields.io/badge/Unit%20Tests-26%2F26%20Passing-brightgreen?style=for-the-badge)](#-automated-testing-suite)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

[Architecture](#-neural-network--perception-architecture) •
[Genetic Algorithm](#-neuroevolution--genetic-algorithm) •
[Physics Simulation](#-vehicle-dynamics--physics-simulation) •
[Multi-Map System](#-multi-map-system--asset-design) •
[Model Vault](#-model-vault--champion-management) •
[Installation & Usage](#-installation--quickstart)

</div>

---

## 📌 Executive Summary

**Apex Drift** demonstrates an end-to-end autonomous driving system developed from first principles. Rather than relying on imitation learning or hand-crafted heuristics, this project applies **Deep Neuroevolution (Genetic Algorithms)** to evolve a driving policy directly from sensory interaction with simulated physical environments.

A population of **100 concurrent neural agents** navigates complex circuits using a 7-beam raycasting perception array. Across generations, agents organically discover optimal racing lines, apex clipping, high-speed power-sliding (drifting), trail braking, and barrier recovery reflexes without human supervision.

Trained models can be persisted, archived, and deployed into a **Human vs. AI Head-to-Head Duel Mode** to race against human drivers in real-time.

---

## 🧠 Neural Network & Perception Architecture

```
                      SENSORY INPUT LAYER (8 Dimensions)
  [ Ray -90° ] [ Ray -60° ] [ Ray -30° ] [ Ray 0° ] [ Ray +30° ] [ Ray +60° ] [ Ray +90° ] [ Speed (v/v_max) ]
        │            │            │         │          │            │            │                 │
        └────────────┴────────────┴────┬────┴──────────┴────────────┴────────────┴─────────────────┘
                                       │
                         ┌─────────────▼─────────────┐
                         │   Dense Layer 1 (16 Neurons) │ ──► LeakyReLU (α = 0.1)
                         └─────────────┬─────────────┘
                                       │
                         ┌─────────────▼─────────────┐
                         │   Dense Layer 2 (16 Neurons) │ ──► LeakyReLU (α = 0.1)
                         └─────────────┬─────────────┘
                                       │
                         ┌─────────────▼─────────────┐
                         │    Output Layer (2 Neurons)  │
                         └──────┬─────────────┬──────┘
                                │             │
                      ┌─────────▼─────┐ ┌─────▼─────────┐
                      │ Steering (Tanh)│ │ Throttle (Sig)│
                      │ [-1.0, +1.0]  │ │ [0.0, 1.0]    │
                      └───────────────┘ └───────────────┘
```

### 1. Multi-Raycast Sensory Perception
Each agent perceives its local spatial environment via a 7-beam forward-radiating raycast sensor mounted at the vehicle's nose ($L 	imes 0.45$):
- **Ray Angles**: $\Theta = \{-90^\circ, -60^\circ, -30^\circ, 0^\circ, +30^\circ, +60^\circ, +90^\circ\}$ relative to vehicle heading.
- **Maximum Sight Distance**: $D_{\max} = 320.0	ext{ px}$.
- **Ray Marching Precision**: $\Delta d = 4.0	ext{ px}$ ray steps evaluated against sub-pixel collision barrier bitmasks.
- **Normalization**: Distances are normalized to the compact range $[0.0, 1.0]$.
- **State Representation**: $\mathbf{x} = [d_{-90}, d_{-60}, d_{-30}, d_0, d_{+30}, d_{+60}, d_{+90}, \hat{v}]^T \in \mathbb{R}^8$, where $\hat{v} = rac{v_{	ext{fwd}}}{v_{	ext{top}}}$.

### 2. Deep MLP Policy
- **Topology**: Fully connected $8 	o 16 	o 16 	o 2$ feedforward architecture (466 parameters).
- **Hidden Activations**: $	ext{LeakyReLU}(z) = \max(0.1z, z)$ to prevent dead neuron saturation during genetic drift.
- **Control Actuation**:
  - $	ext{Steering} = 	anh(z_1) \in [-1.0, 1.0]$ (Continuous proportional lateral turn).
  - $	ext{Throttle/Brake} = \sigma(z_2) \in [0.0, 1.0]$ (Continuous longitudinal acceleration).

---

## 🧬 Neuroevolution & Genetic Algorithm

```
  ┌────────────────────────────────────────────────────────────────────────┐
  │                           POPULATION (N = 100)                         │
  │  [Agent 1] [Agent 2] [Agent 3] ... [Agent 98] [Agent 99] [Agent 100]   │
  └───────────────────────────────────┬────────────────────────────────────┘
                                      │  Parallel Simulation (CUDA Batched)
                                      ▼
  ┌────────────────────────────────────────────────────────────────────────┐
  │                           FITNESS EVALUATION                           │
  │  Survival + Velocity + Sector Checkpoints + Lap Time + Drifting Bonus  │
  └───────────────────────────────────┬────────────────────────────────────┘
                                      │
                                      ▼
  ┌────────────────────────────────────────────────────────────────────────┐
  │                         SELECTION & BREEDING                           │
  │  • Top 3 Elites Preserved Unmodified                                   │
  │  • Tournament Selection (k = 5)                                        │
  │  • Uniform Parameter Crossover (P_c = 0.85)                            │
  │  • Adaptive Gaussian Mutation: W' = W + N(0, σ^2) (P_m = 0.18)         │
  └───────────────────────────────────┬────────────────────────────────────┘
                                      │
                                      ▼  Next Generation Created (t = t + 1)
```

### 1. Multi-Objective Composite Fitness Function
The evolutionary pressure guides the neural weights through a balanced multi-objective reward formulation:

$$\mathcal{F}_{	ext{total}} = \mathcal{R}_{	ext{survival}} + \mathcal{R}_{	ext{velocity}} + \mathcal{R}_{	ext{sectors}} + \mathcal{R}_{	ext{lap}} + \mathcal{R}_{	ext{drift}} - \mathcal{P}_{	ext{inactivity}} - \mathcal{P}_{	ext{collision}}$$

| Component | Mathematical Formulation | Objective |
| :--- | :--- | :--- |
| **Survival** | $+1.0 	imes \Delta t$ | Incentivizes remaining alive on track. |
| **Forward Speed** | $+(v_{	ext{fwd}} 	imes 0.15) 	imes \Delta t$ | Encourages high-velocity traversal. |
| **Sector Gate Pass** | $+1,200.0	ext{ pts}$ per gate | Enforces forward circuit progression. |
| **Lap Completion** | $+5,000.0 + \max(0, (60.0 - t_{	ext{lap}}) 	imes 100.0)$ | Rewards fast lap split times. |
| **Drifting Bonus** | $\left(rac{	heta_{	ext{slip}}}{20^\circ}ight) 	imes \left(rac{v}{100}ight) 	imes 12.0 	imes \Delta t$ | Rewards controlled high-speed power-sliding. |
| **Idle Timeout** | Elimination if $\|v\| < 15	ext{ km/h}$ for $\ge 2.0	ext{s}$ | Prunes stalled or circling agents. |
| **Barrier Collision** | Immediate termination ($\mathcal{F} = 	ext{frozen}$) | Prevents wall-riding and corner cutting. |

### 2. Genetic Operators
- **Elitism**: Top 3% of individuals are copied directly into the next generation without modification, guaranteeing monotonic progress.
- **Tournament Selection**: Parent pairs are drawn via $k=5$ tournament rounds with fitness proportional weighting.
- **Parameter Crossover**: Uniform parameter-level gene mixing ($P_c = 0.85$) between parent neural tensors.
- **Adaptive Gaussian Mutation**: Weights undergo additive Gaussian perturbation:
  $$W_{ij}^{(t+1)} = W_{ij}^{(t)} + \mathcal{N}\left(0, \sigma_m^2ight), \quad \sigma_m = 0.15 	imes \gamma^{	ext{gen}}$$
  where $\gamma = 0.995$ provides cooling exploration decay.

---

## 🚗 Vehicle Dynamics & Physics Simulation

The game features an authentic rigid-body 2D vehicle dynamics engine modeling non-linear tire mechanics:

```
                      Longitudinal Force (F_long)
                               ▲
                               │
               FL Wheel ┌──────┴──────┐ FR Wheel
                        │   ▲         │
                        │   │ Heading │
                        │   │ Vector  │
                        │             │
                        │      x Pos  │ ──► Lateral Velocity (v_lat)
                        │             │     Slip Angle: θ_slip = arctan(v_lat / v_long)
                        │             │
               RL Wheel └──────┬──────┘ RR Wheel
                               │
                               ▼
```

### 1. Lateral Slip & Drift Dynamics
- **Velocity Decomposition**: Velocity vector $\mathbf{v}$ is resolved into forward ($v_{	ext{fwd}} = \mathbf{v} \cdot \hat{\mathbf{u}}_{	ext{heading}}$) and lateral ($v_{	ext{lat}} = \mathbf{v} \cdot \hat{\mathbf{u}}_{	ext{right}}$) components.
- **Slip Angle**: $	heta_{	ext{slip}} = |rctan2(v_{	ext{lat}}, v_{	ext{fwd}})|$.
- **Drift State**: When $	heta_{	ext{slip}} > 14.0^\circ$ and speed $> 120	ext{ km/h}$, the tire grip model transitions from static adhesion to dynamic kinetic friction ($\mu_k < \mu_s$), generating progressive tire skid marks and dynamic smoke particles.

### 2. Multi-Surface Grip & Rolling Drag Matrix
Surface properties are continuously sampled under each of the 4 independent tire contact patches:

| Surface Type | Grip Multiplier ($\mu$) | Rolling Drag ($eta$) | Max Speed Ratio | Visual / Audio Feedback |
| :--- | :---: | :---: | :---: | :--- |
| **Asphalt** | `1.00` | `1.00` | `1.00` | Full grip, pitch-modulated engine audio. |
| **Curb** | `0.88` | `1.15` | `0.95` | Low grip, tire vibration rumble. |
| **Grass (Emerald)** | `0.44` | `3.80` | `0.48` | Off-road resistance, stuck wheelspin SFX. |
| **Dirt (Dust Devil)**| `0.40` | `3.90` | `0.45` | Heavy deceleration, dust plumes. |

---

## 🗺️ Multi-Map System & Asset Design

### 1. Circuits
- **Emerald Circuit (Grass Meadow)**: High-speed flowing circuit with wide 80px corridors, long straights, and high-speed sweepers. Used as the primary evolutionary training ground.
- **Dust Devil Speedway (Dirt Canyon)**: Technical desert GP circuit with steep hairpin peaks, chicanes, and 2x vehicle chassis scaling ($14 	imes 29	ext{ px}$) to provide clearance through narrow 40px hairpins.

| Circuit | Theme | Scaling | Sector Gates | Training Mode |
| :--- | :--- | :---: | :---: | :---: |
| **Emerald Circuit** | 🌿 Grass Meadow | $1.0	imes$ ($28 	imes 58	ext{ px}$) | 4 Gates | **Active** |
| **Dust Devil Speedway** | 🏜️ Dirt Canyon | $0.5	imes$ ($14 	imes 29	ext{ px}$) | 8 Gates | **Racing & Duel Mode** |

### 2. 11 Racecar Profiles
Distinct performance classes covering Balanced GT, Speed Demon, Downforce Grip, Sprint Specialist, and Hypercar Concept with individual top speed, acceleration, braking torque, steering turn-in response, and weight distribution.

### 3. Spatial Audio Engine
8 dedicated mixer channels delivering synchronized audio:
- 3-2-1-GO voice countdown sequence.
- Pitch-modulated continuous engine revs (idle $\leftrightarrow$ redline).
- Tire drift squeal proportional to slip angle and speed.
- Dynamic dual-severity barrier crash audio (heavy vs. light impacts).
- Off-road wheelspin and threshold braking screeches.

---

## 🏆 Model Vault & Champion Management

```
  saved_models/
  ├── manifest.json              # Model catalog with generation, fitness, and car stats
  ├── champion_gen25_fit4520.pth # Active champion model weights
  ├── snapshot_gen20.pth         # Auto-archived generation snapshot
  ├── snapshot_gen15.pth         # Auto-archived generation snapshot
  └── ...
```

- **Interactive Training Controls**:
  - Press **`S`** / Click `SET CHAMPION`: Instantly flags the current best-performing AI as the active Champion.
  - Press **`B`** / Click `SAVE SNAPSHOT`: Archives a timestamped checkpoint to the Model Vault.
  - Press **`1` - `9`**: Adjusts evolutionary simulation speed from $1	imes$ to $9	imes$ real-time.
  - Press **`TAB`**: Toggles live neural network activation HUD visualizer.
- **Start Menu Selector**:
  - Press **`C`**: Cycles through saved models in the Model Vault to select your opponent in **Duel Mode**.
  - Press **`M`**: Toggles circuit between Emerald Circuit and Dust Devil Speedway.
  - Press **`TAB`**: Toggles race distance (1-Lap Sprint, 3-Lap Grand Prix, Time Attack).

---

## 🧪 Automated Testing Suite

The repository includes a comprehensive 26-test automated verification suite covering vehicle dynamics, surface collision masks, audio engine, GA evolution, and race state machines:

```bash
python -m unittest discover -s tests
```

### Test Coverage Highlights:
- `TestPhysics`: Initial vectors, forward acceleration, slip angle detection, offroad drag multipliers, barrier hard containment.
- `TestTrack`: Segment intersection mathematical correctness, precision pixel mask bounds.
- `TestCar`: State resets, particle emitter lifecycle, tachometer RPM calculation.
- `TestRaceTimer`: Millisecond precision timing, sector split intervals, lap progression.
- `TestAudio`: 8-channel volume scaling, audio mute state toggling, dynamic sound trigger verification.
- `TestAgentAndEvolution`: Raycast sensor hit detection, PyTorch inference, drift fitness bonus accumulation, genetic crossover & mutation operations.
- `TestModelVault`: Champion weight serialization, metadata manifest integrity, hotkey checkpoint saving.
- `TestMultiMap`: Dynamic track loading, 2x chassis scaling, Duel mode AI victory finish conditions.

---

## 🚀 Installation & Quickstart

### Prerequisites
- Python 3.11+ (Tested on Python 3.13)
- NVIDIA GPU with CUDA drivers (Optional, CPU fallback fully supported)

### 1. Clone & Setup Environment
```bash
git clone https://github.com/jainiakhil/Car_Racing_AI.git
cd Car_Racing_AI

python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install pygame torch torchvision torchaudio numpy pillow
```

### 2. Launch Game
```bash
python main.py
```

### 3. Key Controls

| Screen / Mode | Action | Keybinding |
| :--- | :--- | :---: |
| **Start Menu** | Select Vehicle | `LEFT` / `RIGHT` or `A` / `D` |
| | Toggle Map | `M` |
| | Toggle Race Length | `TAB` |
| | Cycle AI Opponent Model | `C` |
| | Audio Settings Modal | `O` |
| | Start Human Solo Race | `SPACE` or `ENTER` |
| | Start Human vs AI Duel | `D` |
| | Start AI Evolution Training | `E` |
| **In Race** | Steer / Accelerate / Brake | `WASD` or `Arrow Keys` |
| | Handbrake / Power Drift | `SPACE` |
| | Restart Race | `R` |
| | Pause / Resume | `P` |
| | Return to Menu | `ESC` |
| **AI Training** | Simulation Speedup | `1` to `9` ($1	imes$ to $9	imes$) |
| | Set Active Champion | `S` |
| | Save Snapshot Checkpoint | `B` |
| | Toggle Neural HUD Visualizer| `TAB` |
| | Return to Menu | `ESC` |

---

## 📄 License
Distributed under the **MIT License**.
