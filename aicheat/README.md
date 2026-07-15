# AiCheat — GD AI AutoPlayer

AiCheat is a standalone Python application that uses a genetic algorithm to analyze Geometry Dash levels, simulate physics, evolve optimal click sequences, and auto-play levels — all without human interaction.

## Features

- **Level Parser**: Parses GD level data from your game files.
- **Physics Simulator**: Simulates GD's physics engine at 240 TPS across all 7 game modes (Cube, Ship, Ball, UFO, Wave, Robot, Spider).
- **Genetic Algorithm Solver**: A classic GA is still available as a fallback, but the default **Robust Solver** uses a reactive planner seed plus iterative local search (ILS) that extends the furthest reachable point every iteration, so it never permanently stalls on a level.
- **Orb & Pad Engine**: Orbs are collected via a generous trigger radius and applied with correct per-type mechanics (yellow/pink/red = jump, blue/green = gravity flip, black = velocity reversal); pads auto-trigger on contact. Solids now kill on side contact and pits are lethal, so level geometry is respected.
- **Auto-Play**: Injects precise inputs directly into the GD process memory using Win32 API for perfect timing.
- **Visualizer**: Real-time canvas-based level visualization and path rendering.

## Requirements

- Windows OS
- Geometry Dash installed (Steam version)
- Python 3.10+

## Installation

1. Clone or download this repository.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Open Geometry Dash and leave it running.
2. Launch AiCheat:
   ```bash
   python main.py
   ```
3. In the AiCheat window:
   - Select a level from the left panel.
   - Click **Analyze Level** to parse its objects.
   - Click **Solve with AI** to start the genetic algorithm. You'll see progress on the right panel.
   - Once a solution is found, click **Auto-Play in GD**.
   - Quickly switch back to your Geometry Dash window and watch the AI beat the level!

## Note on Antivirus

Because AiCheat uses `pymem` and `ctypes` to read memory and inject inputs into another process (Geometry Dash), some antivirus software might flag it as a false positive. You may need to whitelist it or run it as an administrator.

## Disclaimer

This tool is created for educational and research purposes to explore AI and game mechanics. Use responsibly!
