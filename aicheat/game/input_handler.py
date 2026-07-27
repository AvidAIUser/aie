import ctypes
from ctypes import wintypes
import time
import logging
from typing import Optional, List, Tuple

logger = logging.getLogger(__name__)

# Handle Windows-specific imports gracefully
try:
    user32 = ctypes.windll.user32
    _IS_WINDOWS = True
except AttributeError:
    # Not on Windows (e.g., Linux/Mac)
    user32 = None
    _IS_WINDOWS = False
    logger.warning("Windows not detected - input handler will run in mock mode")

# Win32 Constants
VK_SPACE = 0x20
VK_ESCAPE = 0x1B
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
INPUT_KEYBOARD = 1
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_MOVE = 0x0001
SCAN_SPACE = 0x39

# C Structs for SendInput
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD),
                ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT)]
    _fields_ = [("type", wintypes.DWORD), ("_input", _INPUT)]

class GDInputHandler:
    def __init__(self):
        self.hwnd = None

    def find_gd_window(self) -> bool:
        # Find window by title "Geometry Dash"
        self.hwnd = user32.FindWindowW(None, "Geometry Dash")
        return self.hwnd != 0

    def is_gd_focused(self) -> bool:
        if not self.hwnd:
            return False
        return user32.GetForegroundWindow() == self.hwnd

    def focus_gd(self) -> bool:
        if not self.hwnd:
            if not self.find_gd_window():
                return False
        
        # Try to bring to foreground
        user32.ShowWindow(self.hwnd, 9) # SW_RESTORE
        user32.SetForegroundWindow(self.hwnd)
        return True

    def _send_key(self, scan_code: int, keyup: bool = False):
        flags = KEYEVENTF_SCANCODE
        if keyup:
            flags |= KEYEVENTF_KEYUP
        extra = ctypes.c_ulong(0)
        ii_ = INPUT._INPUT()
        ii_.ki = KEYBDINPUT(0, scan_code, flags, 0, ctypes.pointer(extra))
        x = INPUT(INPUT_KEYBOARD, ii_)
        user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))

    def press_jump(self):
        self._send_key(SCAN_SPACE, False)
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)

    def release_jump(self):
        self._send_key(SCAN_SPACE, True)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

    def click(self):
        self.press_jump()
        time.sleep(0.01) # Short delay
        self.release_jump()

    def play_macro(self, macro, on_progress=None, stop_flag=None):
        if not self.focus_gd():
            logger.error("Could not find or focus GD window to play macro.")
            return

        logger.info(f"Starting macro playback: {len(macro.actions)} actions")
        
        # Start timing
        start_time = time.perf_counter()
        action_idx = 0
        total_actions = len(macro.actions)

        while action_idx < total_actions:
            if stop_flag and stop_flag.is_set():
                logger.info("Macro playback stopped.")
                self.release_jump() # Ensure jump is released
                return

            current_time = time.perf_counter() - start_time
            action = macro.actions[action_idx]

            # If it's time for the next action
            if current_time >= action.timestamp:
                if action.action == 'click':
                    self.press_jump()
                elif action.action == 'release':
                    self.release_jump()
                
                action_idx += 1
                
                # Report progress
                if on_progress and action_idx % 10 == 0:
                    on_progress(action_idx, total_actions)
            else:
                # Sleep a tiny bit to not max CPU, but keep tight loop
                # If the wait is long, sleep longer
                wait_time = action.timestamp - current_time
                if wait_time > 0.01:
                    time.sleep(wait_time - 0.005)
                else:
                    # Busy wait for precision
                    pass

        # Make sure released at end
        self.release_jump()
        logger.info("Macro playback finished.")
        if on_progress:
            on_progress(total_actions, total_actions)

    def restart_level(self):
        # GD restart is usually handled by dying or a quick key
        # We can simulate pressing Esc, then some time, then Enter or something, 
        # but just dying might be easier if we can control it.
        # Let's just provide Esc for now.
        pass

    def escape_level(self):
        self._send_key(VK_ESCAPE, False)
        time.sleep(0.05)
        self._send_key(VK_ESCAPE, True)

    def apply_mouse_jitter(self, jitter_offset: Tuple[float, float]):
        """Apply small mouse movement for visual realism"""
        if jitter_offset == (0.0, 0.0):
            return
        
        dx, dy = int(jitter_offset[0]), int(jitter_offset[1])
        user32.mouse_event(MOUSEEVENTF_MOVE, dx, dy, 0, 0)


class HumanizedGDInputHandler(GDInputHandler):
    """
    Extended input handler with humanized behavior.
    
    Wraps the base GDInputHandler to add human imperfections
    during macro playback or real-time control.
    """
    
    def __init__(self, humanizer=None):
        super().__init__()
        from core.humanized_clickbot import HumanizedClickbot, HumanizationConfig, ImperfectionLevel
        
        self.humanizer = humanizer or HumanizedClickbot(
            HumanizationConfig.from_preset(ImperfectionLevel.MEDIUM),
            fps=240
        )
        self.mouse_position = (0, 0)
        
    def press_jump_humanized(self, reaction_delay_frames: int = 0):
        """Press jump with human-like reaction delay"""
        if reaction_delay_frames > 0:
            delay_seconds = reaction_delay_frames / self.humanizer.fps
            time.sleep(delay_seconds)
        
        # Add slight variance to the press timing
        base_press_time = 0.01
        variance = self.humanizer.rng.normal(0, 0.003)
        actual_press_time = max(0.005, base_press_time + variance)
        
        self.press_jump()
        return actual_press_time
    
    def release_jump_humanized(self, early_release: bool = False):
        """Release jump with possible early release"""
        if early_release:
            # Release slightly earlier than intended
            time.sleep(0.008)  # Shorter hold
        else:
            time.sleep(0.01)  # Normal release timing
        
        self.release_jump()
    
    def click_humanized(self, apply_jitter: bool = True):
        """Perform a click with human imperfections"""
        # Get jitter offset if enabled
        jitter = (0.0, 0.0)
        if apply_jitter:
            jitter = self.humanizer._generate_jitter()
        
        # Apply mouse jitter before click
        if jitter != (0.0, 0.0):
            self.apply_mouse_jitter(jitter)
        
        # Perform click with variance
        press_time = self.press_jump_humanized()
        time.sleep(press_time)
        self.release_jump_humanized()
        
        # Return jitter for logging
        return jitter
    
    def play_humanized_macro(self, macro, stop_flag=None, on_progress=None):
        """
        Play a macro with humanized imperfections.
        
        This overrides the base play_macro to inject human behavior.
        """
        if not self.focus_gd():
            logger.error("Could not find or focus GD window to play macro.")
            return
        
        logger.info(f"Starting HUMANIZED macro playback: {len(macro.actions)} actions")
        
        # Humanize the macro actions first
        actions = [(a.frame, a.action) for a in macro.actions]
        humanized_actions = self.humanizer.humanize_macro_actions(actions)
        
        # Track statistics
        stats_callback = lambda event, frame: logger.debug(f"Imperfection: {event} at frame {frame}")
        self.humanizer.on_imperfection = stats_callback
        
        # Start timing
        start_time = time.perf_counter()
        action_idx = 0
        total_actions = len(humanized_actions)
        
        while action_idx < total_actions:
            if stop_flag and stop_flag.is_set():
                logger.info("Humanized macro playback stopped.")
                self.release_jump()
                return
            
            current_time = time.perf_counter() - start_time
            frame, action = humanized_actions[action_idx]
            target_time = frame / macro.fps
            
            # If it's time for the next action
            if current_time >= target_time:
                if action == 'click':
                    self.click_humanized(apply_jitter=True)
                elif action == 'release':
                    self.release_jump()
                
                action_idx += 1
                
                # Report progress
                if on_progress and action_idx % 10 == 0:
                    on_progress(action_idx, total_actions)
            else:
                # Sleep with timing drift consideration
                wait_time = target_time - current_time
                if wait_time > 0.01:
                    time.sleep(wait_time - 0.005)
                else:
                    pass  # Busy wait for precision
        
        # Make sure released at end
        self.release_jump()
        
        # Log final statistics
        stats = self.humanizer.get_statistics()
        logger.info(f"Humanized macro finished. Stats: {stats}")
        
        if on_progress:
            on_progress(total_actions, total_actions)
    
    def play_realtime_humanized(self, perfect_clicks: List[bool], 
                                 memory_reader=None, stop_flag=None):
        """
        Play clicks in real-time with humanization, optionally synced to memory.
        
        Args:
            perfect_clicks: List of boolean clicks from solver
            memory_reader: Optional memory reader for sync
            stop_flag: Threading flag to stop playback
        """
        if not self.focus_gd():
            logger.error("Could not focus GD for real-time play.")
            return
        
        logger.info(f"Starting REAL-TIME humanized play: {len(perfect_clicks)} frames")
        
        frame_duration = 1.0 / self.humanizer.fps
        session_start = time.perf_counter()
        
        for frame_idx, should_click in enumerate(perfect_clicks):
            if stop_flag and stop_flag.is_set():
                logger.info("Real-time play stopped.")
                self.release_jump()
                return
            
            # Check for death if memory is available
            if memory_reader and memory_reader.is_attached():
                try:
                    is_dead = memory_reader.get_is_dead()
                    if is_dead:
                        logger.info(f"Death detected at frame {frame_idx}")
                        self.humanizer.trigger_death(frame_idx)
                        self.release_jump()
                        # Wait for restart or break
                        time.sleep(0.5)
                        continue
                except Exception as e:
                    logger.debug(f"Error checking death: {e}")
            
            # Update recovery state
            self.humanizer.update_recovery(frame_idx)
            
            # Calculate target time with drift
            elapsed = time.perf_counter() - session_start
            target_time = frame_idx * frame_duration
            drift = self.humanizer._apply_timing_drift(frame_idx)
            
            # Sync timing
            if elapsed < target_time + drift:
                sleep_time = (target_time + drift) - elapsed
                if sleep_time > 0.001:
                    time.sleep(sleep_time)
            
            # Execute click if needed
            if should_click:
                # Humanize this click
                reaction_delay = int(self.humanizer._get_reaction_delay())
                
                # Check for miss
                if not self.humanizer._should_miss_click():
                    # Calculate hold duration
                    intended_hold = 1
                    # Look ahead for hold length
                    j = frame_idx + 1
                    while j < len(perfect_clicks) and perfect_clicks[j]:
                        intended_hold += 1
                        j += 1
                    
                    actual_hold = self.humanizer._calculate_hold_duration(intended_hold)
                    
                    # Check for early release
                    early = self.humanizer._should_early_release(actual_hold)
                    
                    # Apply jitter
                    jitter = self.humanizer._generate_jitter()
                    if jitter != (0.0, 0.0):
                        self.apply_mouse_jitter(jitter)
                    
                    # Press with reaction delay
                    if reaction_delay > 0:
                        time.sleep(reaction_delay * frame_duration)
                    
                    self.press_jump()
                    
                    # Hold
                    hold_time = actual_hold * frame_duration
                    if early:
                        hold_time *= 0.5
                    
                    time.sleep(hold_time)
                    self.release_jump()
                    
                    # Log action
                    action = type('HumanizedAction', (), {
                        'original_frame': frame_idx,
                        'actual_frame': frame_idx + reaction_delay,
                        'action_type': 'click',
                        'intended': True,
                        'executed': True,
                        'reaction_delay': reaction_delay,
                        'hold_duration': actual_hold,
                        'jitter_offset': jitter
                    })()
                    self.humanizer.action_log.append(action)
                    self.humanizer.total_clicks += 1
            
            self.humanizer.frame_count += 1
        
        self.release_jump()
        logger.info("Real-time humanized play completed.")
        stats = self.humanizer.get_statistics()
        logger.info(f"Final stats: {stats}")
