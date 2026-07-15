from enum import Enum
from dataclasses import dataclass

class ObjectType(Enum):
    SOLID = "SOLID"
    HAZARD = "HAZARD"
    ORB = "ORB"
    PAD = "PAD"
    PORTAL_GAMEMODE = "PORTAL_GAMEMODE"
    PORTAL_SPEED = "PORTAL_SPEED"
    PORTAL_GRAVITY = "PORTAL_GRAVITY"
    PORTAL_SIZE = "PORTAL_SIZE"
    DECORATION = "DECORATION"

class GameMode(Enum):
    CUBE = "CUBE"
    SHIP = "SHIP"
    BALL = "BALL"
    UFO = "UFO"
    WAVE = "WAVE"
    ROBOT = "ROBOT"
    SPIDER = "SPIDER"
    SWING = "SWING"

class SpeedType(Enum):
    HALF = 0.5
    NORMAL = 1.0
    DOUBLE = 2.0
    TRIPLE = 3.0
    QUADRUPLE = 4.0

class OrbKind(Enum):
    JUMP = "JUMP"         # launches the player (yellow / pink / red / dash)
    GRAVITY = "GRAVITY"   # flips gravity and boosts (blue / green / spider)
    BLACK = "BLACK"       # reverses the player's current vertical velocity

@dataclass
class ObjectInfo:
    type: ObjectType
    hitbox_width: float
    hitbox_height: float
    name: str
    # For orbs/pads: what the pickup does and how strong the boost is.
    orb_kind: OrbKind | None = None
    boost: float = 0.0
    # Distance from the player's center at which an orb is collected.
    trigger_radius: float = 0.0

OBJECT_REGISTRY: dict[int, ObjectInfo] = {}

def register_object(id: int, obj_type: ObjectType, width: float, height: float, name: str,
                    orb_kind: OrbKind | None = None, boost: float = 0.0, trigger_radius: float = 0.0):
    OBJECT_REGISTRY[id] = ObjectInfo(
        type=obj_type, hitbox_width=width, hitbox_height=height, name=name,
        orb_kind=orb_kind, boost=boost, trigger_radius=trigger_radius
    )

# ---------------------------------------------------------------------------
# Solids (landable blocks). Side contact with these is lethal.
# ---------------------------------------------------------------------------
for i in range(1, 8):
    register_object(i, ObjectType.SOLID, 30.0, 30.0, f"Basic Block {i}")

# ---------------------------------------------------------------------------
# Hazards (spikes etc.) - touching = death.
# ---------------------------------------------------------------------------
hazard_ids = [8, 9, 39, 61, 88, 89, 98, 103, 243, 244, 363, 364, 365, 366, 367, 368,
              421, 422, 423, 424, 446, 447, 667, 720, 721, 722, 768, 989, 1521,
              1705, 1706, 1707, 1708, 1709, 1710, 1711, 1712, 1713, 1714, 1715,
              1716, 1717, 1718, 1811, 1812, 1813, 1814]
for h_id in hazard_ids:
    register_object(h_id, ObjectType.HAZARD, 10.0, 14.0, f"Hazard {h_id}")

# ---------------------------------------------------------------------------
# Orbs. Collected when the player clicks while overlapping (trigger radius),
# except pads which auto-trigger on contact.
# Trigger radius ~ sum of half hitboxes so the player "touches" the orb.
# ---------------------------------------------------------------------------
register_object(36,  ObjectType.ORB, 30.0, 30.0, "Yellow Orb",  OrbKind.JUMP,    13.0, 30.0)
register_object(141, ObjectType.ORB, 30.0, 30.0, "Pink Orb",    OrbKind.JUMP,     9.0, 30.0)
register_object(1333, ObjectType.ORB, 30.0, 30.0, "Red Orb",    OrbKind.JUMP,    17.0, 30.0)
register_object(1704, ObjectType.ORB, 30.0, 30.0, "Dash Orb",   OrbKind.JUMP,    15.0, 30.0)
register_object(84,   ObjectType.ORB, 30.0, 30.0, "Blue Orb",   OrbKind.GRAVITY,  5.0, 30.0)
register_object(1022, ObjectType.ORB, 30.0, 30.0, "Green Orb",  OrbKind.GRAVITY, 13.0, 30.0)
register_object(1594, ObjectType.ORB, 30.0, 30.0, "Spider Orb", OrbKind.GRAVITY,  5.0, 30.0)
register_object(1332, ObjectType.ORB, 30.0, 30.0, "Black Orb",  OrbKind.BLACK,    0.0, 30.0)

# ---------------------------------------------------------------------------
# Pads. Auto-trigger on contact (no click needed).
# ---------------------------------------------------------------------------
register_object(35, ObjectType.PAD, 30.0, 15.0, "Yellow Pad", OrbKind.JUMP,   15.0)
register_object(67, ObjectType.PAD, 30.0, 15.0, "Purple Pad", OrbKind.JUMP,   18.0)

# ---------------------------------------------------------------------------
# Game mode portals.
# ---------------------------------------------------------------------------
register_object(12,   ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Cube Portal",   boost=12)
register_object(13,   ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Ship Portal",   boost=13)
register_object(47,   ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Ball Portal",   boost=47)
register_object(111,  ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "UFO Portal",    boost=111)
register_object(660,  ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Wave Portal",   boost=660)
register_object(745,  ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Robot Portal",  boost=745)
register_object(1331, ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Spider Portal", boost=1331)
register_object(1933, ObjectType.PORTAL_GAMEMODE, 40.0, 80.0, "Swing Portal",  boost=1933)

# Speed portals
register_object(200,  ObjectType.PORTAL_SPEED, 40.0, 80.0, "0.5x Speed Portal",  boost=200)
register_object(201,  ObjectType.PORTAL_SPEED, 40.0, 80.0, "1x Speed Portal",   boost=201)
register_object(202,  ObjectType.PORTAL_SPEED, 40.0, 80.0, "2x Speed Portal",   boost=202)
register_object(203,  ObjectType.PORTAL_SPEED, 40.0, 80.0, "3x Speed Portal",   boost=203)
register_object(1334, ObjectType.PORTAL_SPEED, 40.0, 80.0, "4x Speed Portal",   boost=1334)

# Gravity portals
register_object(10, ObjectType.PORTAL_GRAVITY, 40.0, 80.0, "Normal Gravity Portal",   boost=10)
register_object(11, ObjectType.PORTAL_GRAVITY, 40.0, 80.0, "Reverse Gravity Portal",  boost=11)

# Size portals
register_object(99,  ObjectType.PORTAL_SIZE, 40.0, 80.0, "Normal Size Portal", boost=99)
register_object(101, ObjectType.PORTAL_SIZE, 40.0, 80.0, "Mini Size Portal",   boost=101)

def is_hazard(obj_id: int) -> bool:
    info = OBJECT_REGISTRY.get(obj_id)
    return info is not None and info.type == ObjectType.HAZARD

def is_solid(obj_id: int) -> bool:
    info = OBJECT_REGISTRY.get(obj_id)
    return info is not None and info.type == ObjectType.SOLID

def is_orb(obj_id: int) -> bool:
    info = OBJECT_REGISTRY.get(obj_id)
    return info is not None and info.type == ObjectType.ORB

def is_pad(obj_id: int) -> bool:
    info = OBJECT_REGISTRY.get(obj_id)
    return info is not None and info.type == ObjectType.PAD

def is_portal(obj_id: int) -> bool:
    info = OBJECT_REGISTRY.get(obj_id)
    return info is not None and info.type in (
        ObjectType.PORTAL_GAMEMODE, ObjectType.PORTAL_SPEED,
        ObjectType.PORTAL_GRAVITY, ObjectType.PORTAL_SIZE
    )

def get_object_info(obj_id: int) -> ObjectInfo | None:
    return OBJECT_REGISTRY.get(obj_id)
