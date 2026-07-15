import json
from dataclasses import dataclass
from typing import List, Union
import numpy as np

@dataclass
class MacroAction:
    frame: int
    action: str # 'click' or 'release'
    timestamp: float

@dataclass
class Macro:
    actions: List[MacroAction]
    fps: int
    level_name: str

def clicks_to_macro(clicks: Union[List[bool], np.ndarray], fps=240, level_name="Unknown") -> Macro:
    actions = []
    current_state = False
    for frame, click in enumerate(clicks):
        if click and not current_state:
            actions.append(MacroAction(frame=frame, action='click', timestamp=frame/fps))
            current_state = True
        elif not click and current_state:
            actions.append(MacroAction(frame=frame, action='release', timestamp=frame/fps))
            current_state = False
            
    # Ensure release at end if held
    if current_state:
        frame = len(clicks)
        actions.append(MacroAction(frame=frame, action='release', timestamp=frame/fps))
        
    return Macro(actions=actions, fps=fps, level_name=level_name)

def macro_to_clicks(macro: Macro, total_frames: int) -> List[bool]:
    clicks = [False] * total_frames
    current_state = False
    action_idx = 0
    
    for frame in range(total_frames):
        while action_idx < len(macro.actions) and macro.actions[action_idx].frame <= frame:
            current_state = macro.actions[action_idx].action == 'click'
            action_idx += 1
        clicks[frame] = current_state
        
    return clicks

def save_macro(macro: Macro, filepath: str):
    data = {
        "fps": macro.fps,
        "level_name": macro.level_name,
        "actions": [{"frame": a.frame, "action": a.action, "timestamp": a.timestamp} for a in macro.actions]
    }
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

def load_macro(filepath: str) -> Macro:
    with open(filepath, 'r') as f:
        data = json.load(f)
    actions = [MacroAction(**a) for a in data["actions"]]
    return Macro(actions=actions, fps=data.get("fps", 240), level_name=data.get("level_name", "Unknown"))

def export_plain_text(macro: Macro, filepath: str):
    with open(filepath, 'w') as f:
        f.write(f"Macro for {macro.level_name} at {macro.fps} FPS\n")
        f.write("-" * 40 + "\n")
        for a in macro.actions:
            f.write(f"Frame {a.frame}: {a.action.upper()} (T={a.timestamp:.3f}s)\n")
