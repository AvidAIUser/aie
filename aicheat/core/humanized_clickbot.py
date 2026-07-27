"""
Humanized Clickbot for Geometry Dash
=====================================
This module injects realistic human imperfections into clickbot behavior:
- Variable reaction times (Gaussian distributed delays)
- Slight misclicks (random missed inputs)
- Natural mouse jitter (micro-movements)
- Inconsistent hold durations
- Fatigue simulation (performance degrades over time)

Can work with memory reading for real-time adjustments or macro playback.
"""

import random
import numpy as np
import time
from dataclasses import dataclass, field
from typing import List, Optional, Callable, Tuple
from enum import Enum


class ImperfectionLevel(Enum):
    """Preset levels of humanization"""
    NONE = "none"           # Perfect bot
    MINIMAL = "minimal"     # Nearly perfect, tiny variations
    LOW = "low"             # Slight imperfections
    MEDIUM = "medium"       # Noticeable human-like behavior
    HIGH = "high"           # Very human-like, more errors
    EXTREME = "extreme"     # Highly inconsistent


@dataclass
class HumanizationConfig:
    """Configuration for human-like behavior parameters"""
    
    # Reaction time settings (in frames at target FPS)
    base_reaction_time: float = 2.0  # Base delay before clicking
    reaction_variance: float = 1.5   # Standard deviation of reaction time
    min_reaction_time: float = 0.5   # Minimum possible reaction
    max_reaction_time: float = 8.0   # Maximum possible reaction
    
    # Misclick probability
    miss_click_chance: float = 0.02  # 2% chance to completely miss a click
    double_click_chance: float = 0.01  # 1% chance to accidentally double-click
    early_release_chance: float = 0.03  # 3% chance to release jump early
    
    # Hold duration variations
    hold_duration_variance: float = 2.0  # Frames of variation in hold length
    min_hold_duration: int = 1  # Minimum frames to hold click
    
    # Mouse jitter (for visual realism if mouse movement is tracked)
    jitter_amplitude: float = 1.5  # Pixels of random movement
    jitter_frequency: float = 0.1  # How often jitter occurs (0-1)
    
    # Timing inconsistency
    timing_drift: float = 0.005  # Seconds of drift per second of playback
    rhythm_break_chance: float = 0.01  # Chance to break consistent rhythm
    
    # Fatigue simulation
    fatigue_enabled: bool = True
    fatigue_rate: float = 0.0001  # How quickly performance degrades
    max_fatigue_penalty: float = 0.5  # Maximum penalty from fatigue
    
    # Recovery behavior
    recovery_after_death: float = 0.3  # Slower reactions right after restarting
    recovery_frames: int = 60  # How long recovery effect lasts
    
    @classmethod
    def from_preset(cls, level: ImperfectionLevel) -> 'HumanizationConfig':
        """Create config from preset level"""
        presets = {
            ImperfectionLevel.NONE: cls(
                reaction_variance=0.0,
                miss_click_chance=0.0,
                double_click_chance=0.0,
                early_release_chance=0.0,
                hold_duration_variance=0.0,
                jitter_amplitude=0.0,
                timing_drift=0.0,
                rhythm_break_chance=0.0,
                fatigue_enabled=False
            ),
            ImperfectionLevel.MINIMAL: cls(
                reaction_variance=0.3,
                miss_click_chance=0.005,
                double_click_chance=0.002,
                early_release_chance=0.005,
                hold_duration_variance=0.5,
                jitter_amplitude=0.3,
                timing_drift=0.001,
                rhythm_break_chance=0.002,
                fatigue_enabled=False
            ),
            ImperfectionLevel.LOW: cls(
                reaction_variance=0.8,
                miss_click_chance=0.01,
                double_click_chance=0.005,
                early_release_chance=0.01,
                hold_duration_variance=1.0,
                jitter_amplitude=0.7,
                timing_drift=0.002,
                rhythm_break_chance=0.005,
                fatigue_enabled=True,
                fatigue_rate=0.00005
            ),
            ImperfectionLevel.MEDIUM: cls(
                reaction_variance=1.5,
                miss_click_chance=0.02,
                double_click_chance=0.01,
                early_release_chance=0.03,
                hold_duration_variance=2.0,
                jitter_amplitude=1.5,
                timing_drift=0.005,
                rhythm_break_chance=0.01,
                fatigue_enabled=True,
                fatigue_rate=0.0001
            ),
            ImperfectionLevel.HIGH: cls(
                reaction_variance=2.5,
                miss_click_chance=0.04,
                double_click_chance=0.02,
                early_release_chance=0.05,
                hold_duration_variance=3.5,
                jitter_amplitude=2.5,
                timing_drift=0.008,
                rhythm_break_chance=0.02,
                fatigue_enabled=True,
                fatigue_rate=0.0002
            ),
            ImperfectionLevel.EXTREME: cls(
                reaction_variance=4.0,
                miss_click_chance=0.08,
                double_click_chance=0.04,
                early_release_chance=0.10,
                hold_duration_variance=5.0,
                jitter_amplitude=4.0,
                timing_drift=0.012,
                rhythm_break_chance=0.05,
                fatigue_enabled=True,
                fatigue_rate=0.0005
            )
        }
        return presets[level]


@dataclass
class HumanizedAction:
    """A single action with humanized timing"""
    original_frame: int
    actual_frame: int
    action_type: str  # 'click', 'release', 'hold'
    intended: bool
    executed: bool
    reaction_delay: float = 0.0
    hold_duration: int = 0
    jitter_offset: Tuple[float, float] = (0.0, 0.0)


class HumanizedClickbot:
    """
    Main class for humanized clickbot behavior.
    
    Wraps around existing macro/click systems to add human imperfections.
    Can be used for both real-time memory-based playing and macro playback.
    """
    
    def __init__(self, config: Optional[HumanizationConfig] = None, fps: int = 240):
        self.config = config or HumanizationConfig()
        self.fps = fps
        self.frame_count = 0
        self.session_start_time = time.time()
        
        # State tracking
        self.is_holding = False
        self.current_hold_start = 0
        self.frames_since_last_click = 999
        self.death_frame = -1
        self.recovery_mode = False
        self.recovery_frames_remaining = 0
        
        # Statistics
        self.total_clicks = 0
        self.missed_clicks = 0
        self.double_clicks = 0
        self.early_releases = 0
        self.action_log: List[HumanizedAction] = []
        
        # Random state for reproducibility if needed
        self.rng = np.random.default_rng()
        
        # Callbacks
        self.on_imperfection: Optional[Callable] = None  # Called when imperfection occurs
        
    def _get_reaction_delay(self) -> float:
        """Calculate human-like reaction delay with variance"""
        base = self.config.base_reaction_time
        
        # Apply fatigue penalty
        fatigue_penalty = 0.0
        if self.config.fatigue_enabled:
            elapsed = time.time() - self.session_start_time
            fatigue_penalty = min(
                self.config.max_fatigue_penalty,
                self.config.fatigue_rate * elapsed * self.fps
            )
        
        # Apply recovery penalty
        recovery_penalty = 0.0
        if self.recovery_mode:
            recovery_penalty = self.config.recovery_after_death * (
                self.recovery_frames_remaining / self.config.recovery_frames
            )
        
        # Sample from Gaussian distribution
        variance = self.config.reaction_variance + fatigue_penalty + recovery_penalty
        delay = self.rng.normal(base, variance)
        
        # Clamp to reasonable bounds
        delay = np.clip(delay, self.config.min_reaction_time, self.config.max_reaction_time)
        
        return delay
    
    def _should_miss_click(self) -> bool:
        """Determine if this click should be missed"""
        return self.rng.random() < self.config.miss_click_chance
    
    def _should_double_click(self) -> bool:
        """Determine if this should accidentally double-click"""
        return self.rng.random() < self.config.double_click_chance
    
    def _should_early_release(self, intended_hold: int) -> bool:
        """Determine if jump should be released early"""
        return self.rng.random() < self.config.early_release_chance
    
    def _calculate_hold_duration(self, intended_hold: int) -> int:
        """Add variance to hold duration"""
        if intended_hold <= 0:
            return 0
            
        variance = self.rng.normal(0, self.config.hold_duration_variance)
        actual_hold = int(intended_hold + variance)
        return max(self.config.min_hold_duration, actual_hold)
    
    def _generate_jitter(self) -> Tuple[float, float]:
        """Generate small mouse jitter offsets"""
        if self.rng.random() > self.config.jitter_frequency:
            return (0.0, 0.0)
        
        dx = self.rng.normal(0, self.config.jitter_amplitude)
        dy = self.rng.normal(0, self.config.jitter_amplitude)
        return (dx, dy)
    
    def _apply_timing_drift(self, frame: int) -> float:
        """Apply cumulative timing drift"""
        return frame * self.config.timing_drift / self.fps
    
    def _break_rhythm(self, frame: int) -> bool:
        """Randomly break consistent rhythm patterns"""
        return self.rng.random() < self.config.rhythm_break_chance
    
    def humanize_clicks(self, clicks: List[bool]) -> List[bool]:
        """
        Convert perfect bot clicks to humanized version.
        
        Args:
            clicks: List of boolean values representing perfect click timing
            
        Returns:
            List of boolean values with human imperfections applied
        """
        humanized = [False] * len(clicks)
        i = 0
        
        while i < len(clicks):
            if clicks[i] and not self.is_holding:
                # Detect start of click sequence
                intended_hold = 1
                j = i + 1
                while j < len(clicks) and clicks[j]:
                    intended_hold += 1
                    j += 1
                
                # Apply human imperfections
                reaction_delay = int(self._get_reaction_delay())
                
                # Check for missed click
                if self._should_miss_click():
                    self.missed_clicks += 1
                    if self.on_imperfection:
                        self.on_imperfection('miss', i)
                    # Skip this click entirely
                    i = j
                    continue
                
                # Calculate actual timing
                actual_start = min(i + reaction_delay, len(clicks) - 1)
                actual_hold = self._calculate_hold_duration(intended_hold)
                
                # Check for early release
                if self._should_early_release(actual_hold) and actual_hold > 2:
                    actual_hold = max(1, actual_hold // 2)
                    self.early_releases += 1
                    if self.on_imperfection:
                        self.on_imperfection('early_release', i)
                
                # Apply the click
                for k in range(actual_hold):
                    if actual_start + k < len(clicks):
                        humanized[actual_start + k] = True
                
                # Check for accidental double-click
                if self._should_double_click():
                    double_click_frame = actual_start + actual_hold + self.rng.integers(1, 5)
                    if double_click_frame < len(clicks):
                        humanized[double_click_frame] = True
                        self.double_clicks += 1
                        if self.on_imperfection:
                            self.on_imperfection('double_click', i)
                
                # Log action
                action = HumanizedAction(
                    original_frame=i,
                    actual_frame=actual_start,
                    action_type='click',
                    intended=True,
                    executed=True,
                    reaction_delay=reaction_delay,
                    hold_duration=actual_hold,
                    jitter_offset=self._generate_jitter()
                )
                self.action_log.append(action)
                
                self.total_clicks += 1
                self.is_holding = True
                self.current_hold_start = actual_start
                self.frames_since_last_click = 0
                
                i = j
            elif not clicks[i] and self.is_holding:
                # Release
                self.is_holding = False
                i += 1
            else:
                i += 1
            
            self.frames_since_last_click += 1
        
        return humanized
    
    def humanize_macro_actions(self, actions: List[Tuple[int, str]]) -> List[Tuple[int, str]]:
        """
        Humanize a list of (frame, action) tuples.
        
        Args:
            actions: List of (frame, 'click'/'release') tuples
            
        Returns:
            Humanized list of actions with adjusted timing
        """
        humanized = []
        
        for frame, action in actions:
            # Apply timing drift
            drift = int(self._apply_timing_drift(frame))
            
            # Add reaction delay for clicks
            if action == 'click':
                delay = int(self._get_reaction_delay())
                
                # Check for miss
                if self._should_miss_click():
                    self.missed_clicks += 1
                    continue  # Skip this click
                
                new_frame = frame + delay + drift
                
                # Randomly break rhythm
                if self._break_rhythm(frame):
                    new_frame += self.rng.integers(-2, 3)
                
                humanized.append((new_frame, action))
                
                # Possibly add double-click
                if self._should_double_click():
                    dc_frame = new_frame + self.rng.integers(2, 6)
                    humanized.append((dc_frame, 'click'))
                    self.double_clicks += 1
                    
            elif action == 'release':
                # Releases can happen early
                if self._should_early_release(10):
                    new_frame = max(frame - 3, frame - self.rng.integers(1, 5))
                    self.early_releases += 1
                
                new_frame = frame + drift
                humanized.append((new_frame, action))
        
        # Sort by frame
        humanized.sort(key=lambda x: x[0])
        return humanized
    
    def trigger_death(self, frame: int):
        """Notify the bot of a death for recovery simulation"""
        self.death_frame = frame
        self.recovery_mode = True
        self.recovery_frames_remaining = self.config.recovery_frames
        self.is_holding = False
    
    def update_recovery(self, current_frame: int):
        """Update recovery state"""
        if self.recovery_mode:
            self.recovery_frames_remaining = max(
                0, 
                self.recovery_frames_remaining - (current_frame - self.death_frame)
            )
            if self.recovery_frames_remaining <= 0:
                self.recovery_mode = False
    
    def get_statistics(self) -> dict:
        """Get statistics about humanization"""
        total_attempts = self.total_clicks + self.missed_clicks
        return {
            'total_clicks': self.total_clicks,
            'missed_clicks': self.missed_clicks,
            'miss_rate': self.missed_clicks / max(1, total_attempts),
            'double_clicks': self.double_clicks,
            'early_releases': self.early_releases,
            'actions_logged': len(self.action_log),
            'session_duration': time.time() - self.session_start_time,
            'recovery_active': self.recovery_mode
        }
    
    def reset_session(self):
        """Reset session statistics but keep configuration"""
        self.frame_count = 0
        self.session_start_time = time.time()
        self.is_holding = False
        self.death_frame = -1
        self.recovery_mode = False
        self.recovery_frames_remaining = 0
        self.total_clicks = 0
        self.missed_clicks = 0
        self.double_clicks = 0
        self.early_releases = 0
        self.action_log.clear()
        self.rng = np.random.default_rng()


class MemoryIntegratedHumanizer(HumanizedClickbot):
    """
    Extended humanizer that integrates with GD memory reading.
    
    Uses real-time game state to make more intelligent human-like decisions.
    """
    
    def __init__(self, memory_reader, config: Optional[HumanizationConfig] = None, fps: int = 240):
        super().__init__(config, fps)
        self.memory_reader = memory_reader
        self.last_known_x = 0.0
        self.last_known_y = 0.0
        self.consecutive_deaths = 0
        self.learning_factor = 1.0
        
    def _adapt_to_difficulty(self, objects_ahead: List[dict]):
        """Adjust humanization based on upcoming obstacle density"""
        if not objects_ahead:
            return
        
        # Count obstacles in next section
        density = len(objects_ahead) / 100.0  # Objects per 100 units
        
        # Increase reaction variance in dense sections (humans get nervous)
        self.config.reaction_variance *= (1.0 + density * 0.1)
        
        # Slightly increase miss chance under pressure
        self.config.miss_click_chance *= (1.0 + density * 0.05)
    
    def _learn_from_deaths(self, death_location: float):
        """Simulate learning from repeated deaths at same spot"""
        self.consecutive_deaths += 1
        
        # Humans actually get BETTER at specific spots through practice
        # But also more nervous
        if self.consecutive_deaths >= 3:
            # Focus mode: slightly better reactions but more tense
            self.config.base_reaction_time *= 0.9
            self.config.hold_duration_variance *= 1.2
        elif self.consecutive_deaths >= 5:
            # Frustration mode: worse consistency
            self.config.reaction_variance *= 1.3
            self.config.miss_click_chance *= 1.5
    
    def reset_after_success(self):
        """Reset learning state after completing a section"""
        self.consecutive_deaths = 0
        self.learning_factor = 1.0
        # Restore base config
        self.config = HumanizationConfig.from_preset(
            self.get_current_preset_level()
        )
    
    def get_current_preset_level(self) -> ImperfectionLevel:
        """Determine current preset level from config"""
        # Simplified - in production would compare all fields
        if self.config.reaction_variance < 0.5:
            return ImperfectionLevel.MINIMAL
        elif self.config.reaction_variance < 1.0:
            return ImperfectionLevel.LOW
        elif self.config.reaction_variance < 2.0:
            return ImperfectionLevel.MEDIUM
        elif self.config.reaction_variance < 3.0:
            return ImperfectionLevel.HIGH
        else:
            return ImperfectionLevel.EXTREME
    
    def generate_humanized_run(self, perfect_clicks: List[bool], 
                                death_points: Optional[List[float]] = None) -> List[bool]:
        """
        Generate humanized clicks with adaptive difficulty.
        
        Args:
            perfect_clicks: Perfect bot clicks
            death_points: Known death locations from previous attempts
            
        Returns:
            Humanized click sequence
        """
        # Adapt based on death history
        if death_points and self.last_known_x in death_points:
            self._learn_from_deaths(self.last_known_x)
        
        # Get objects ahead if memory is available
        if self.memory_reader and self.memory_reader.is_attached():
            try:
                # Could fetch objects from parser here
                pass
            except Exception:
                pass
        
        # Generate base humanized clicks
        return self.humanize_clicks(perfect_clicks)


def create_humanized_macro(macro, imperfection_level: ImperfectionLevel = ImperfectionLevel.MEDIUM,
                           fps: int = 240) -> dict:
    """
    Utility function to convert a perfect macro to humanized version.
    
    Args:
        macro: Macro object with actions list
        imperfection_level: Desired level of humanization
        fps: Target FPS
        
    Returns:
        Dictionary with humanized macro data
    """
    config = HumanizationConfig.from_preset(imperfection_level)
    bot = HumanizedClickbot(config, fps)
    
    # Extract actions
    actions = [(a.frame, a.action) for a in macro.actions]
    
    # Humanize
    humanized_actions = bot.humanize_macro_actions(actions)
    
    # Rebuild macro structure
    humanized_data = {
        'fps': fps,
        'level_name': f"{macro.level_name} ({imperfection_level.value})",
        'actions': [
            {'frame': frame, 'action': action, 'timestamp': frame/fps}
            for frame, action in humanized_actions
        ],
        'statistics': bot.get_statistics(),
        'config': {
            'imperfection_level': imperfection_level.value,
            'reaction_variance': config.reaction_variance,
            'miss_chance': config.miss_click_chance,
            'fatigue_enabled': config.fatigue_enabled
        }
    }
    
    return humanized_data


# Example usage and testing
if __name__ == "__main__":
    print("Humanized Clickbot Module")
    print("=" * 50)
    
    # Test different imperfection levels
    test_clicks = [False] * 100
    test_clicks[10:15] = [True] * 5  # A click
    test_clicks[30:32] = [True] * 2  # Another click
    test_clicks[50:55] = [True] * 5  # Another click
    
    for level in ImperfectionLevel:
        config = HumanizationConfig.from_preset(level)
        bot = HumanizedClickbot(config, fps=240)
        result = bot.humanize_clicks(test_clicks.copy())
        stats = bot.get_statistics()
        
        print(f"\n{level.value.upper()}:")
        print(f"  Miss rate: {stats['miss_rate']:.2%}")
        print(f"  Double clicks: {stats['double_clicks']}")
        print(f"  Early releases: {stats['early_releases']}")
    
    print("\n" + "=" * 50)
    print("Module loaded successfully!")
