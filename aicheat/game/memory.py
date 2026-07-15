import pymem
import pymem.process
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class GDMemoryReader:
    def __init__(self):
        self.pm = None
        self.base_address = None
        self.is_mock = False
        
    def attach(self) -> bool:
        try:
            self.pm = pymem.Pymem("GeometryDash.exe")
            self.base_address = pymem.process.module_from_name(self.pm.process_handle, "GeometryDash.exe").lpBaseOfDll
            return True
        except pymem.exception.ProcessNotFound:
            logger.warning("Geometry Dash process not found.")
            return False
        except Exception as e:
            logger.error(f"Error attaching to GD: {e}")
            return False

    def detach(self):
        if self.pm:
            self.pm.close_process()
            self.pm = None
            self.base_address = None

    def is_attached(self) -> bool:
        if self.pm is None:
            return False
        try:
            # Check if process is still running
            pymem.process.module_from_name(self.pm.process_handle, "GeometryDash.exe")
            return True
        except:
            self.detach()
            return False

    def _read_pointer_chain(self, offsets: list[int]) -> Optional[int]:
        if not self.is_attached() or not offsets:
            return None
            
        try:
            addr = self.base_address + offsets[0]
            for offset in offsets[1:]:
                addr = self.pm.read_int(addr)
                if addr == 0:
                    return None
                addr += offset
            return addr
        except Exception as e:
            logger.debug(f"Error reading pointer chain: {e}")
            return None

    def _get_player_object_addr(self) -> Optional[int]:
        # Typical 2.2 offsets: GameManager -> PlayLayer -> PlayerObject
        # These will likely need updating for different versions
        game_manager_offset = 0x3222D0
        play_layer_offset = 0x198
        player_object_offset = 0x878
        
        addr = self._read_pointer_chain([game_manager_offset, play_layer_offset, player_object_offset])
        return addr

    def is_in_level(self) -> bool:
        return self._get_player_object_addr() is not None

    def get_player_x(self) -> Optional[float]:
        addr = self._get_player_object_addr()
        if addr:
            try:
                return self.pm.read_float(addr + 0x67C)
            except:
                pass
        return None

    def get_player_y(self) -> Optional[float]:
        addr = self._get_player_object_addr()
        if addr:
            try:
                return self.pm.read_float(addr + 0x680)
            except:
                pass
        return None

    def get_player_y_velocity(self) -> Optional[float]:
        addr = self._get_player_object_addr()
        if addr:
            try:
                return self.pm.read_double(addr + 0x7C0)
            except:
                pass
        return None

    def get_is_dead(self) -> Optional[bool]:
        addr = self._get_player_object_addr()
        if addr:
            try:
                val = self.pm.read_bytes(addr + 0x76E, 1)
                return val[0] != 0
            except:
                pass
        return None

    def get_is_on_ground(self) -> Optional[bool]:
        addr = self._get_player_object_addr()
        if addr:
            try:
                val = self.pm.read_bytes(addr + 0x7A0, 1)
                return val[0] != 0
            except:
                pass
        return None

    def get_level_progress(self) -> Optional[float]:
        # This is a placeholder as the exact offset depends on the version
        # Could calculate based on player_x / level_length
        return None

    def get_player_state(self) -> Optional[Dict]:
        addr = self._get_player_object_addr()
        if not addr:
            return None
            
        try:
            state = {
                "x": self.pm.read_float(addr + 0x67C),
                "y": self.pm.read_float(addr + 0x680),
                "y_velocity": self.pm.read_double(addr + 0x7C0),
                "is_dead": self.pm.read_bytes(addr + 0x76E, 1)[0] != 0,
                "is_on_ground": self.pm.read_bytes(addr + 0x7A0, 1)[0] != 0
            }
            return state
        except Exception as e:
            logger.debug(f"Error reading full state: {e}")
            return None

class MockGDMemoryReader(GDMemoryReader):
    def __init__(self):
        super().__init__()
        self.is_mock = True
        self.mock_x = 0.0
        self.mock_y = 15.0
        
    def attach(self) -> bool:
        return True
        
    def detach(self):
        pass
        
    def is_attached(self) -> bool:
        return True
        
    def is_in_level(self) -> bool:
        return True
        
    def get_player_x(self) -> float:
        self.mock_x += 1.0465
        return self.mock_x
        
    def get_player_y(self) -> float:
        return self.mock_y
        
    def get_player_y_velocity(self) -> float:
        return 0.0
        
    def get_is_dead(self) -> bool:
        return False
        
    def get_is_on_ground(self) -> bool:
        return True
        
    def get_level_progress(self) -> float:
        return min(100.0, self.mock_x / 100.0)
        
    def get_player_state(self) -> Dict:
        return {
            "x": self.get_player_x(),
            "y": self.get_player_y(),
            "y_velocity": self.get_player_y_velocity(),
            "is_dead": self.get_is_dead(),
            "is_on_ground": self.get_is_on_ground()
        }
