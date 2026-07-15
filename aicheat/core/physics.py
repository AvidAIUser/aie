import math
import copy
from dataclasses import dataclass, field
from typing import List, Tuple
from core.level_parser import LevelData
from core.objects import get_object_info, ObjectType, GameMode, OrbKind

@dataclass
class PlayerState:
    x: float
    y: float
    y_velocity: float
    game_mode: GameMode
    speed: float
    is_mini: bool
    gravity_direction: int  # 1 = down, -1 = up
    is_on_ground: bool = True
    is_dead: bool = False
    rotation: float = 0.0
    last_click: bool = False
    orb_hits: int = 0  # number of orbs/pads collected (used by the solver)


class PhysicsSimulator:
    def __init__(self, level: LevelData):
        self.level = level
        self.fps = 240
        self.ground_y = 15.0  # top surface of the default floor
        # Spawn the player on the first real ground block (level geometry does
        # not necessarily start at x=0).
        self.spawn_x, self.spawn_y = self._compute_spawn()
        self.initial_state = PlayerState(
            x=self.spawn_x, y=self.spawn_y, y_velocity=0.0,
            game_mode=GameMode.CUBE, speed=1.0465, is_mini=False,
            gravity_direction=1, is_on_ground=True, is_dead=False,
            rotation=0.0, last_click=False, orb_hits=0
        )
        self._build_spatial_grid()
        self._parse_metadata()
        self.end_x = self._compute_end_x()

    # ------------------------------------------------------------------ grid
    def _build_spatial_grid(self):
        self.grid: dict[int, list] = {}
        for obj in self.level.objects:
            grid_x = int(obj.x // 100)
            self.grid.setdefault(grid_x, []).append(obj)

    def get_nearby_objects(self, state: PlayerState):
        grid_x = int(state.x // 100)
        objects = []
        for gx in (grid_x - 1, grid_x, grid_x + 1):
            objects.extend(self.grid.get(gx, []))
        return objects

    def _parse_metadata(self):
        meta = self.level.metadata
        speed_map = {"0": 1.0465, "1": 0.84, "2": 1.2983, "3": 1.6143, "4": 1.95}
        if "kA4" in meta:
            self.initial_state.speed = speed_map.get(meta["kA4"], 1.0465)

        mode_map = {"0": GameMode.CUBE, "1": GameMode.SHIP, "2": GameMode.BALL,
                    "3": GameMode.UFO, "4": GameMode.WAVE, "5": GameMode.ROBOT,
                    "6": GameMode.SPIDER}
        if "kA2" in meta:
            self.initial_state.game_mode = mode_map.get(meta["kA2"], GameMode.CUBE)

        if meta.get("kA3") == "1":
            self.initial_state.is_mini = True
        if meta.get("kA11") == "1":
            self.initial_state.gravity_direction = -1

    def _compute_end_x(self) -> float:
        if not self.level.objects:
            return 100.0
        return max(o.x for o in self.level.objects) + 40.0

    def _compute_spawn(self) -> tuple[float, float]:
        """Spawn the player standing on top of the first solid block, whatever
        its height. Returns (x, y_of_block_top). If no solid exists, spawns at
        the origin on the default floor."""
        best = None
        for obj in self.level.objects:
            info = get_object_info(obj.id)
            if info is None or info.type != ObjectType.SOLID:
                continue
            if best is None or obj.x < best[0]:
                top = obj.y + info.hitbox_height / 2
                best = (obj.x, top)
        if best is not None:
            return best
        return (0.0, self.ground_y)

    # ----------------------------------------------------------------- state
    def reset(self) -> PlayerState:
        return copy.copy(self.initial_state)

    def get_hitbox(self, state: PlayerState) -> Tuple[float, float, float, float]:
        size = 18.0 if state.is_mini else 30.0
        return (state.x - size / 2, state.x + size / 2, state.y, state.y + size)

    # ------------------------------------------------------------- collisions
    def check_hazard(self, state: PlayerState) -> bool:
        pl, pr, pb, pt = self.get_hitbox(state)
        for obj in self.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type != ObjectType.HAZARD:
                continue
            hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
            hb, ht = obj.y - info.hitbox_height / 2, obj.y + info.hitbox_height / 2
            if pl < hr and pr > hl and pb < ht and pt > hb:
                return True
        return False

    def check_solid_death(self, state: PlayerState) -> bool:
        """A solid kills you only when you hit it from the side/underneath.
        Landing cleanly on top (or resting under a ceiling) is NOT lethal."""
        pl, pr, pb, pt = self.get_hitbox(state)
        land_tol = 14.0  # how far below the top surface still counts as "landing"
        for obj in self.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type != ObjectType.SOLID:
                continue
            hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
            hb, ht = obj.y - info.hitbox_height / 2, obj.y + info.hitbox_height / 2
            if pl < hr and pr > hl and pb < ht and pt > hb:
                # resting on top?
                if pb >= ht - 22:  # landing on top
                    continue
                # resting under a ceiling?
                if pt <= hb + land_tol:
                    continue
                return True
        return False

    def check_ground(self, state: PlayerState) -> float:
        pl, pr, pb, pt = self.get_hitbox(state)
        highest_ground = -1e6
        for obj in self.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type != ObjectType.SOLID:
                continue
            hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
            hb, ht = obj.y - info.hitbox_height / 2, obj.y + info.hitbox_height / 2
            if pl < hr and pr > hl and pb >= ht - 22.0:
                if ht > highest_ground:
                    highest_ground = ht
        return highest_ground

    def check_ground_at(self, state: PlayerState, x: float) -> float:
        """Top surface height of any solid whose footprint covers world-x ``x``
        (used by the planner to detect pits). Returns a very low value when
        there is no solid there, so a real gap can be distinguished from the
        default floor."""
        size = 18.0 if state.is_mini else 30.0
        highest = -1e6
        grid_x = int(x // 100)
        for gx in (grid_x - 1, grid_x, grid_x + 1):
            for obj in self.grid.get(gx, []):
                info = get_object_info(obj.id)
                if not info or info.type != ObjectType.SOLID:
                    continue
                hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
                if hl <= x <= hr:
                    ht = obj.y + info.hitbox_height / 2
                    if ht <= state.y + size + 40.0 and ht > highest:
                        highest = ht
        return highest

    def check_ceiling(self, state: PlayerState) -> float | None:
        pl, pr, pb, pt = self.get_hitbox(state)
        lowest_ceiling = float('inf')
        for obj in self.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type != ObjectType.SOLID:
                continue
            hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
            hb, ht = obj.y - info.hitbox_height / 2, obj.y + info.hitbox_height / 2
            if pl < hr and pr > hl and pt <= hb + 5.0:
                if hb < lowest_ceiling:
                    lowest_ceiling = hb
        return lowest_ceiling if lowest_ceiling != float('inf') else None

    def _apply_ground_ceiling(self, state: PlayerState):
        size = 18.0 if state.is_mini else 30.0
        ground = self.check_ground(state)
        ceil = self.check_ceiling(state)
        state.is_on_ground = False
        if state.gravity_direction == 1:
            if state.y <= ground:
                state.y = ground
                state.y_velocity = 0
                state.is_on_ground = True
            if ceil is not None and state.y + size >= ceil:
                state.y = ceil - size
                state.y_velocity = 0
        else:
            if ceil is not None and state.y + size >= ceil:
                state.y = ceil - size
                state.y_velocity = 0
                state.is_on_ground = True
            if state.y <= ground:
                state.y = ground
                state.y_velocity = 0

    # --------------------------------------------------------------- portals
    def handle_portals(self, state: PlayerState):
        pl, pr, pb, pt = self.get_hitbox(state)
        for obj in self.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type not in (
                ObjectType.PORTAL_GAMEMODE, ObjectType.PORTAL_SPEED,
                ObjectType.PORTAL_GRAVITY, ObjectType.PORTAL_SIZE
            ):
                continue
            hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
            hb, ht = obj.y - info.hitbox_height / 2, obj.y + info.hitbox_height / 2
            if pl < hr and pr > hl and pb < ht and pt > hb:
                if info.type == ObjectType.PORTAL_GAMEMODE:
                    mode_map = {12: GameMode.CUBE, 13: GameMode.SHIP, 47: GameMode.BALL,
                                111: GameMode.UFO, 660: GameMode.WAVE, 745: GameMode.ROBOT,
                                1331: GameMode.SPIDER, 1933: GameMode.SWING}
                    if obj.id in mode_map:
                        state.game_mode = mode_map[obj.id]
                elif info.type == ObjectType.PORTAL_SPEED:
                    speed_map = {200: 1.0465, 201: 1.2983, 202: 1.6143,
                                 203: 1.95, 1334: 2.40}
                    if obj.id in speed_map:
                        state.speed = speed_map[obj.id]
                elif info.type == ObjectType.PORTAL_GRAVITY:
                    state.gravity_direction = 1 if obj.id == 10 else -1
                elif info.type == ObjectType.PORTAL_SIZE:
                    state.is_mini = (obj.id == 101)

    # ---------------------------------------------------------- orbs & pads
    def handle_orbs_pads(self, state: PlayerState, clicking: bool):
        size = 18.0 if state.is_mini else 30.0
        cx, cy = state.x, state.y + size / 2
        for obj in self.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type not in (ObjectType.ORB, ObjectType.PAD):
                continue

            if info.type == ObjectType.ORB:
                dx, dy = state.x - obj.x, cy - obj.y
                # Use a generous trigger radius that accounts for player movement
                # and ensures reliable orb collection
                r = max(info.trigger_radius, info.hitbox_width / 2 + size / 2 + 5.0)
                dist_sq = dx * dx + dy * dy
                # Orb activates on rising edge of click while within trigger radius
                if dist_sq <= r * r and clicking and not state.last_click:
                    self._activate_pickup(state, info)
            else:  # PAD - auto triggers on contact
                hl, hr = obj.x - info.hitbox_width / 2, obj.x + info.hitbox_width / 2
                hb, ht = obj.y - info.hitbox_height / 2, obj.y + info.hitbox_height / 2
                if cx > hl and cx < hr and cy > hb and cy < ht:
                    self._activate_pickup(state, info)

    def _activate_pickup(self, state: PlayerState, info):
        gd = state.gravity_direction
        if info.orb_kind == OrbKind.JUMP:
            if state.y_velocity < info.boost * gd:
                state.y_velocity = info.boost * gd
                state.is_on_ground = False
        elif info.orb_kind == OrbKind.GRAVITY:
            state.gravity_direction *= -1
            state.y_velocity = info.boost * state.gravity_direction
            state.is_on_ground = False
        elif info.orb_kind == OrbKind.BLACK:
            if state.y_velocity == 0:
                state.y_velocity = 10.0 * gd
            else:
                state.y_velocity = -state.y_velocity
            if abs(state.y_velocity) < 8.0:
                state.y_velocity = 8.0 * (1 if state.y_velocity >= 0 else -1)
        state.orb_hits += 1

    # --------------------------------------------------------------- stepping
    # Physics tuned so the simulation is internally consistent: at 1x speed a
    # normal cube jump has enough airtime to clear a single spike/block.
    # A lower gravity gives a floatier, longer jump (more GD-like) so the bot
    # can clear clusters of obstacles that are close together.
    BASE_GRAVITY = 0.25
    JUMP_VEL = 11.0

    def step(self, state: PlayerState, clicking: bool) -> PlayerState:
        if state.is_dead:
            return state

        g_mod = 1.35 if state.is_mini else 1.0
        gd = state.gravity_direction
        mode = state.game_mode

        if mode == GameMode.CUBE:
            state.y_velocity -= self.BASE_GRAVITY * g_mod * gd
            if state.is_on_ground and clicking:
                state.y_velocity = self.JUMP_VEL * gd * (0.8 if state.is_mini else 1.0)
                state.is_on_ground = False
        elif mode == GameMode.SHIP:
            accel = 0.5 * gd
            state.y_velocity += accel if clicking else -accel
            state.y_velocity = max(min(state.y_velocity, 8.0), -6.4)
        elif mode == GameMode.BALL:
            state.y_velocity -= self.BASE_GRAVITY * g_mod * gd
            if state.is_on_ground and clicking:
                state.gravity_direction *= -1
                state.y_velocity = 0.0
                state.is_on_ground = False
        elif mode == GameMode.UFO:
            state.y_velocity -= self.BASE_GRAVITY * g_mod * gd
            if clicking and not state.last_click:
                state.y_velocity = 5.8 * gd
        elif mode == GameMode.WAVE or mode == GameMode.SWING:
            vel = 10.0 * state.speed
            state.y_velocity = vel * gd if clicking else -vel * gd
        elif mode == GameMode.ROBOT:
            state.y_velocity -= self.BASE_GRAVITY * g_mod * gd
            if state.is_on_ground and clicking:
                state.y_velocity = 10.34 * gd
                state.is_on_ground = False
            elif not state.is_on_ground and clicking and state.y_velocity > 0:
                state.y_velocity += 0.2 * gd
        elif mode == GameMode.SPIDER:
            state.y_velocity -= self.BASE_GRAVITY * g_mod * gd
            if state.is_on_ground and clicking:
                state.gravity_direction *= -1
                state.y_velocity = 0.0
                state.is_on_ground = False

        # Integrate
        state.x += state.speed
        state.y += state.y_velocity

        # Environment response
        self._apply_ground_ceiling(state)
        self.handle_portals(state)
        self.handle_orbs_pads(state, clicking)

        if self.check_hazard(state) or self.check_solid_death(state) or state.y < -200.0:
            state.is_dead = True

        state.last_click = clicking
        return state

    # ------------------------------------------------------------- simulate
    def simulate(self, click_sequence: List[bool], max_ticks: int = -1):
        state = self.reset()
        limit = max_ticks if max_ticks > 0 else len(click_sequence)
        ticks = 0
        for i in range(limit):
            if i >= len(click_sequence):
                break
            state = self.step(state, click_sequence[i])
            ticks += 1
            if state.is_dead:
                break
        completed = state.x > self.end_x
        return state.x, completed, ticks
