import ctypes
from ctypes import wintypes
import time
import logging

logger = logging.getLogger(__name__)

user32 = ctypes.windll.user32

# Win32 Constants
VK_SPACE = 0x20
VK_ESCAPE = 0x1B
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
INPUT_KEYBOARD = 1
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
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
