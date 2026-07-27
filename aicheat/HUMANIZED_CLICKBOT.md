# AI-Assisted "Humanized" Clickbot for Geometry Dash

This module injects realistic human imperfections into clickbot behavior, making automated play appear more natural and less robotic. It can work with both macro playback and real-time memory-based playing.

## Features

### Human Imperfections Injected

1. **Variable Reaction Times**
   - Gaussian-distributed delays before clicking
   - Configurable base reaction time and variance
   - Affected by fatigue and recovery states

2. **Misclicks**
   - Random missed inputs (configurable probability)
   - Accidental double-clicks
   - Early jump releases

3. **Natural Mouse Jitter**
   - Micro-movements during gameplay
   - Configurable amplitude and frequency
   - Applied before clicks for visual realism

4. **Hold Duration Variations**
   - Inconsistent jump hold lengths
   - Natural variation in click timing

5. **Fatigue Simulation**
   - Performance degrades over time
   - Slower reactions as session continues
   - Configurable fatigue rate

6. **Recovery Behavior**
   - Slower reactions immediately after death
   - Simulates human "getting back in the zone"

7. **Timing Drift**
   - Cumulative timing inconsistency
   - Breaks perfect rhythm patterns

## Usage

### Basic Usage - Humanize Existing Macro

```python
from core import HumanizedClickbot, HumanizationConfig, ImperfectionLevel
from core.macro import load_macro, save_macro

# Load your perfect macro
macro = load_macro("perfect_run.json")

# Create humanizer with MEDIUM imperfection level
config = HumanizationConfig.from_preset(ImperfectionLevel.MEDIUM)
bot = HumanizedClickbot(config, fps=240)

# Convert to humanized version
humanized_data = bot.humanize_macro_actions(
    [(a.frame, a.action) for a in macro.actions]
)

# Save or use the humanized macro
```

### Using Humanized Input Handler

```python
from game import HumanizedGDInputHandler
from core import HumanizedClickbot, HumanizationConfig, ImperfectionLevel

# Create humanizer
config = HumanizationConfig.from_preset(ImperfectionLevel.MEDIUM)
bot = HumanizedClickbot(config, fps=240)

# Create input handler with humanization
handler = HumanizedGDInputHandler(bot)

# Focus Geometry Dash
if handler.focus_gd():
    # Play with humanized macro
    handler.play_humanized_macro(macro)
    
    # Or play in real-time with perfect clicks from solver
    handler.play_realtime_humanized(perfect_clicks, memory_reader)
```

### Imperfection Levels

```python
from core import ImperfectionLevel

# Available presets:
# - ImperfectionLevel.NONE      - Perfect bot, no imperfections
# - ImperfectionLevel.MINIMAL   - Nearly perfect, tiny variations
# - ImperfectionLevel.LOW       - Slight imperfections
# - ImperfectionLevel.MEDIUM    - Noticeable human-like behavior
# - ImperfectionLevel.HIGH      - Very human-like, more errors
# - ImperfectionLevel.EXTREME   - Highly inconsistent
```

### Custom Configuration

```python
from core import HumanizationConfig

# Create custom configuration
config = HumanizationConfig(
    base_reaction_time=2.0,        # Frames of base delay
    reaction_variance=1.5,         # Standard deviation
    miss_click_chance=0.02,        # 2% miss rate
    double_click_chance=0.01,      # 1% double-click rate
    early_release_chance=0.03,     # 3% early release
    hold_duration_variance=2.0,    # Hold length variation
    jitter_amplitude=1.5,          # Mouse jitter pixels
    jitter_frequency=0.1,          # Jitter occurrence rate
    timing_drift=0.005,            # Seconds drift per second
    rhythm_break_chance=0.01,      # Rhythm break probability
    fatigue_enabled=True,          # Enable fatigue
    fatigue_rate=0.0001,           # Fatigue accumulation rate
    recovery_after_death=0.3,      # Recovery slowdown
    recovery_frames=60             # Recovery duration
)

bot = HumanizedClickbot(config, fps=240)
```

### Memory-Integrated Humanizer

For advanced usage with real-time memory reading:

```python
from core import MemoryIntegratedHumanizer
from game import GDMemoryReader

# Set up memory reader
memory = GDMemoryReader()
memory.attach()

# Create memory-integrated humanizer
humanizer = MemoryIntegratedHumanizer(memory, fps=240)

# Generate humanized clicks that adapt to difficulty
humanized_clicks = humanizer.generate_humanized_run(
    perfect_clicks,
    death_points=[1234.5, 2345.6]  # Known death locations
)
```

### Statistics and Logging

```python
# Get statistics about humanization
stats = bot.get_statistics()
print(f"Miss rate: {stats['miss_rate']:.2%}")
print(f"Double clicks: {stats['double_clicks']}")
print(f"Early releases: {stats['early_releases']}")
print(f"Session duration: {stats['session_duration']:.1f}s")

# Log imperfections
def on_imperfection(event_type, frame):
    print(f"Imperfection at frame {frame}: {event_type}")

bot.on_imperfection = on_imperfection
```

## Integration with Solver

The humanized clickbot works seamlessly with the existing solver:

```python
from core.solver import RobustSolver
from core.physics import PhysicsSimulator
from core import HumanizedClickbot, ImperfectionLevel
from game import HumanizedGDInputHandler

# Solve level perfectly
physics = PhysicsSimulator(level)
solver = RobustSolver(physics)
result = solver.solve()

# Humanize the solution
config = HumanizationConfig.from_preset(ImperfectionLevel.LOW)
bot = HumanizedClickbot(config, fps=240)
humanized_clicks = bot.humanize_clicks(result.clicks)

# Play with humanized input
handler = HumanizedGDInputHandler(bot)
handler.play_realtime_humanized(humanized_clicks, memory_reader)
```

## Configuration Reference

### HumanizationConfig Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `base_reaction_time` | float | 2.0 | Base delay in frames before clicking |
| `reaction_variance` | float | 1.5 | Standard deviation of reaction time |
| `min_reaction_time` | float | 0.5 | Minimum possible reaction time |
| `max_reaction_time` | float | 8.0 | Maximum possible reaction time |
| `miss_click_chance` | float | 0.02 | Probability of missing a click (0-1) |
| `double_click_chance` | float | 0.01 | Probability of accidental double-click |
| `early_release_chance` | float | 0.03 | Probability of releasing jump early |
| `hold_duration_variance` | float | 2.0 | Variation in hold duration (frames) |
| `jitter_amplitude` | float | 1.5 | Mouse jitter magnitude in pixels |
| `jitter_frequency` | float | 0.1 | How often jitter occurs (0-1) |
| `timing_drift` | float | 0.005 | Seconds of drift per second |
| `rhythm_break_chance` | float | 0.01 | Chance to break consistent rhythm |
| `fatigue_enabled` | bool | True | Enable fatigue simulation |
| `fatigue_rate` | float | 0.0001 | Rate of fatigue accumulation |
| `max_fatigue_penalty` | float | 0.5 | Maximum fatigue effect |
| `recovery_after_death` | float | 0.3 | Slowdown after death |
| `recovery_frames` | int | 60 | Duration of recovery effect |

## How It Works

### Click Humanization Pipeline

1. **Detect Click Sequences**: Identify start and duration of each click
2. **Apply Reaction Delay**: Add Gaussian-distributed delay before click
3. **Check for Miss**: Randomly skip click based on miss chance
4. **Calculate Hold Duration**: Add variance to hold length
5. **Check for Early Release**: Possibly shorten hold duration
6. **Generate Jitter**: Create mouse movement offsets
7. **Apply Timing Drift**: Add cumulative timing inconsistency
8. **Log Action**: Record what happened for statistics

### Fatigue System

- Tracks elapsed session time
- Gradually increases reaction variance
- Caps at maximum penalty
- Resets on session reset

### Recovery System

- Triggered on death detection
- Temporarily increases reaction times
- Decays over configured frames
- Simulates human "warm-up" period

## Files

- `core/humanized_clickbot.py` - Main humanization logic
- `game/input_handler.py` - Humanized input handler (extends GDInputHandler)
- `core/__init__.py` - Exports humanization classes
- `game/__init__.py` - Exports humanized input handler

## Notes

- **Windows Required**: The input handler uses Windows API for input injection
- **Mock Mode**: On non-Windows systems, runs in mock/logging mode
- **Thread Safety**: Use separate instances for concurrent playback
- **Performance**: Minimal overhead (~0.1ms per click processing)

## Example Output

```
Testing MEDIUM humanization over 5 runs:
============================================================
Run 1: Missed=1, Double=0, Early=1, Result clicks=23
Run 2: Missed=0, Double=0, Early=0, Result clicks=24
Run 3: Missed=0, Double=0, Early=0, Result clicks=24
Run 4: Missed=1, Double=1, Early=2, Result clicks=24
Run 5: Missed=0, Double=0, Early=0, Result clicks=24
============================================================
```

Each run produces slightly different results due to the stochastic nature of human behavior simulation.
