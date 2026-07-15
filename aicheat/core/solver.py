import random
import numpy as np
from dataclasses import dataclass
from typing import List, Callable

from core.physics import PhysicsSimulator, PlayerState
from core.objects import get_object_info, ObjectType, OrbKind, GameMode

# ===========================================================================
# Shared result container
# ===========================================================================
@dataclass
class Individual:
    clicks: List[bool]
    fitness: float = 0.0
    distance: float = 0.0
    completed: bool = False
    death_tick: int = 0
    orb_hits: int = 0


# ===========================================================================
# Classic genetic algorithm (kept as an optional fallback / comparison)
# ===========================================================================
class GeneticSolver:
    def __init__(self, physics: PhysicsSimulator, population_size=200, mutation_rate=0.03,
                 elite_fraction=0.1, progress_callback=None):
        self.physics = physics
        self.population_size = population_size
        self.mutation_rate = mutation_rate
        self.elite_fraction = elite_fraction
        self.progress_callback = progress_callback
        self.should_stop = False
        self.base_ticks = 300
        self.tick_lookahead = 200
        self.current_max_ticks = self.base_ticks

    def _initialize_population(self) -> List[Individual]:
        return [Individual(clicks=list(np.random.choice([True, False], size=10000, p=[0.05, 0.95])))
                for _ in range(self.population_size)]

    def _evaluate(self, individual: Individual):
        dist, comp, ticks = self.physics.simulate(individual.clicks, max_ticks=self.current_max_ticks)
        individual.distance = dist
        individual.completed = comp
        individual.death_tick = ticks
        individual.fitness = dist + (1_000_000 if comp else 0)

    def _select(self, population: List[Individual]) -> Individual:
        tournament = np.random.choice(population, size=5, replace=False)
        return max(tournament, key=lambda ind: ind.fitness)

    def _crossover(self, p1, p2) -> Individual:
        min_death = min(p1.death_tick, p2.death_tick)
        point = max(1, min_death - np.random.randint(5, 30) if min_death > 30 else min_death // 2)
        child = np.copy(p1.clicks)
        child[point:] = p2.clicks[point:]
        return Individual(clicks=list(child))

    def _mutate(self, individual: Individual) -> Individual:
        child = np.copy(individual.clicks)
        mask = np.random.rand(len(child)) < (self.mutation_rate / 3)
        child = np.logical_xor(child, mask)
        if individual.death_tick > 0:
            s = max(0, individual.death_tick - 60)
            e = min(len(child), individual.death_tick + 10)
            for _ in range(np.random.randint(1, 5)):
                idx = np.random.randint(s, e)
                child[idx] = not child[idx]
        return Individual(clicks=list(child))

    def _evolve(self, population: List[Individual]) -> List[Individual]:
        population.sort(key=lambda ind: ind.fitness, reverse=True)
        elite = population[:int(self.population_size * self.elite_fraction)]
        new_pop = list(elite)
        while len(new_pop) < self.population_size:
            new_pop.append(self._mutate(self._crossover(self._select(population), self._select(population))))
        return new_pop

    def solve(self, max_generations=1000) -> Individual:
        self.should_stop = False
        population = self._initialize_population()
        best_overall = None
        max_death = 0
        for gen in range(max_generations):
            if self.should_stop:
                break
            for ind in population:
                if ind.fitness == 0.0:
                    self._evaluate(ind)
            best = max(population, key=lambda ind: ind.fitness)
            if best_overall is None or best.fitness > best_overall.fitness:
                best_overall = best
            current_max = max(ind.death_tick for ind in population)
            if current_max > max_death:
                max_death = current_max
                self.current_max_ticks = max_death + self.tick_lookahead
            if self.progress_callback:
                self.progress_callback(gen, best.fitness, best.distance, 0.0, 0, best.completed)
            if best.completed:
                return best
            for ind in population:
                ind.fitness = 0.0
            population = self._evolve(population)
        return best_overall

    def stop(self):
        self.should_stop = True


# ===========================================================================
# RobustSolver - planner seed + iterative local search (ILS)
#
# The local search NEVER gets permanently stuck: every improving move extends
# the furthest point reached, and a "basin hop" perturbation escapes local
# optima. This reliably drives the death point to the end of the level.
# ===========================================================================
class RobustSolver:
    def __init__(self, physics: PhysicsSimulator, population_size=200, mutation_rate=0.03,
                 progress_callback=None, max_iterations=600, restart_threshold=18):
        self.physics = physics
        self.population_size = population_size
        self.mutation_rate = mutation_rate
        self.progress_callback = progress_callback
        self.should_stop = False
        self.max_iterations = max_iterations
        self.restart_threshold = restart_threshold
        self.end_x = physics.end_x
        self.length = self._estimate_length()

    # ----------------------------------------------------------- utilities
    def _estimate_length(self) -> int:
        max_x = max((o.x for o in self.physics.level.objects), default=100.0)
        frames = int(max_x / self.physics.initial_state.speed) + 180
        return max(600, frames)

    def _evaluate(self, clicks: List[bool], start: int = 0,
                  state: PlayerState | None = None) -> Individual:
        s = state if state is not None else self.physics.reset()
        death = len(clicks)
        for i in range(start, len(clicks)):
            s = self.physics.step(s, clicks[i])
            if s.is_dead:
                death = i
                break
        completed = s.x > self.end_x
        fitness = s.x + 250.0 * s.orb_hits + (2_000_000.0 if completed else 0.0)
        return Individual(clicks=clicks, fitness=fitness, distance=s.x,
                          completed=completed, death_tick=death, orb_hits=s.orb_hits)

    def _state_at(self, clicks: List[bool], frame: int) -> PlayerState:
        s = self.physics.reset()
        for i in range(min(frame, len(clicks))):
            s = self.physics.step(s, clicks[i])
        return s

    # --------------------------------------------------------- initial plan
    def _should_click_for_pickup(self, state: PlayerState, obj, info) -> bool:
        """Return True when the player is approaching a pickup and should pulse a click."""
        if not info or info.type not in (ObjectType.ORB, ObjectType.PAD):
            return False
        if state.last_click:
            return False

        size = 18.0 if state.is_mini else 30.0
        cx, cy = state.x, state.y + size / 2
        dx = obj.x - state.x
        dy = obj.y - cy
        if dx <= 0:
            return False

        # Calculate trigger radius matching physics simulator
        r = max(info.trigger_radius, info.hitbox_width / 2 + size / 2 + 5.0)
        
        # Use distance-based triggering for orbs
        if info.type == ObjectType.ORB:
            dist_sq = dx * dx + dy * dy
            # Click when approaching orb within trigger range
            horizon = max(r * 1.5, state.speed * 20.0)
            if dx > horizon:
                return False
            if abs(dy) > r + 20.0:
                return False
            # Click when close enough to activate on next frame
            # But NOT too early - only when within optimal range
            return dx < r * 1.1 and abs(dy) < r * 0.9

        if info.type == ObjectType.PAD:
            return dx < state.speed * 8.0 and abs(dy) < 55.0
        return True

    def _reactive(self, state: PlayerState) -> bool:
        """Heuristic controller: good enough to seed the search."""
        mode = state.game_mode
        size = 18.0 if state.is_mini else 30.0
        cx, cy = state.x, state.y + size / 2
        gd = state.gravity_direction

        # Prefer clicking when we are approaching a nearby pickup.
        for obj in self.physics.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if self._should_click_for_pickup(state, obj, info):
                return True

        # Collect any orb we are overlapping (rising edge handled by physics).
        # Use same trigger radius calculation as physics simulator
        for obj in self.physics.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if info and info.type == ObjectType.ORB:
                dx, dy = state.x - obj.x, cy - obj.y
                r = max(info.trigger_radius, info.hitbox_width / 2 + size / 2 + 5.0)
                if dx * dx + dy * dy <= r * r:
                    return True

        if mode in (GameMode.CUBE, GameMode.ROBOT, GameMode.BALL, GameMode.SPIDER):
            if state.is_on_ground:
                # Jump if a block or spike is just ahead at body height.
                # React early enough to clear the obstacle's full width
                # (player half-width + obstacle half-width).
                # Hazards are always deadly; solids only matter if they are a
                # step UP (taller than the floor we're standing on) - the flat
                # floor itself must NOT trigger a jump.
                ground_under = self.physics.check_ground_at(state, state.x)
                for obj in self.physics.get_nearby_objects(state):
                    info = get_object_info(obj.id)
                    if not info or info.type not in (ObjectType.SOLID, ObjectType.HAZARD):
                        continue
                    dx = obj.x - state.x
                    if 4.0 < dx < state.speed * 30.0:
                        if info.type == ObjectType.HAZARD:
                            return True
                        oy = obj.y + info.hitbox_height / 2
                        if oy > ground_under + 10.0:  # a step up -> jump
                            return True
                # Jump if we are about to run off a ledge: standing on a real
                # block now, but no block ahead.
                ground_under = self.physics.check_ground_at(state, state.x)
                ground_ahead = self.physics.check_ground_at(state, state.x + state.speed * 12)
                if ground_under > -500.0 and ground_ahead <= -500.0:
                    return True
            return False

        # Ship / Wave / UFO / Swing: steer toward open space.
        above_block = None
        below_block = None
        for obj in self.physics.get_nearby_objects(state):
            info = get_object_info(obj.id)
            if not info or info.type not in (ObjectType.SOLID, ObjectType.HAZARD):
                continue
            dx = obj.x - state.x
            if -10.0 < dx < state.speed * 18.0:
                oy = obj.y
                if oy > cy:
                    above_block = oy if above_block is None else min(above_block, oy)
                else:
                    below_block = oy if below_block is None else max(below_block, oy)
        if above_block is not None and below_block is None:
            return gd > 0  # go up
        if below_block is not None and above_block is None:
            return gd < 0  # go down
        return False

    def plan_initial(self) -> List[bool]:
        clicks: List[bool] = [False] * self.length
        state = self.physics.reset()
        for i in range(self.length):
            click = self._reactive(state)
            state = self.physics.step(state, click)
            clicks[i] = click
            if state.is_dead:
                break
        return clicks

    def _plan_from_state(self, state: PlayerState, length: int) -> List[bool]:
        clicks: List[bool] = []
        for _ in range(length):
            click = self._reactive(state)
            state = self.physics.step(state, click)
            clicks.append(click)
            if state.is_dead:
                break
        return clicks + [False] * max(0, length - len(clicks))

    def _restart_from(self, ind: Individual, frame: int) -> Individual:
        prefix_state = self._state_at(ind.clicks, frame)
        suffix = self._plan_from_state(prefix_state, max(1, self.length - frame))
        cand = list(ind.clicks)
        cand[frame:] = suffix
        return self._evaluate(cand, start=frame, state=prefix_state)

    # ------------------------------------------------------------- solving
    def solve(self) -> Individual:
        self.should_stop = False
        random.seed(1337)  # reproducible searches
        clicks = self.plan_initial()
        best = self._evaluate(clicks)
        if best.completed:
            self._report(0, best, True)
            return best

        no_improve = 0
        for it in range(self.max_iterations):
            if self.should_stop:
                break

            D = best.death_tick
            ws = max(0, D - 120)
            prefix = self._state_at(best.clicks, ws)

            candidate = best
            # 1) Try inserting a click (with various hold lengths) near death.
            for f in range(ws, min(self.length, D + 20)):
                for hold in (1, 3, 6, 10, 15):
                    cand = list(best.clicks)
                    if f > 0:
                        cand[f - 1] = False  # ensure a rising edge
                    for k in range(hold):
                        if f + k < self.length:
                            cand[f + k] = True
                    res = self._evaluate(cand, ws, prefix)
                    if res.fitness > candidate.fitness:
                        candidate = res
            # 2) Try removing a wrongly-timed click near death.
            for f in range(ws, min(self.length, D + 5)):
                if best.clicks[f]:
                    cand = list(best.clicks)
                    for k in range(8):
                        if f + k < self.length:
                            cand[f + k] = False
                    res = self._evaluate(cand, ws, prefix)
                    if res.fitness > candidate.fitness:
                        candidate = res
            # 3) Try flipping a short window (handles "shouldn't have clicked").
            for f in range(ws, min(self.length, D + 5)):
                cand = list(best.clicks)
                for k in range(6):
                    if f + k < self.length:
                        cand[f + k] = not cand[f + k]
                res = self._evaluate(cand, ws, prefix)
                if res.fitness > candidate.fitness:
                    candidate = res

            if candidate.fitness > best.fitness + 1e-6:
                best = candidate
                no_improve = 0
            else:
                no_improve += 1

            self._report(it, best, best.completed)
            if best.completed:
                return best

            # Basin hop: escape a local optimum by replanning from the last strong state.
            if no_improve >= self.restart_threshold:
                frame = max(0, min(best.death_tick, self.length - 60))
                best = self._restart_from(best, frame)
                no_improve = 0

        return best

    def _perturb(self, ind: Individual) -> Individual:
        best = ind
        for attempt in range(3):
            cand = list(ind.clicks)
            band = random.randint(0, max(0, self.length - 200))
            for i in range(band, min(self.length, band + 200)):
                if random.random() < 0.03 * (attempt + 1):
                    cand[i] = not cand[i]
            if ind.death_tick > 0:
                start = max(0, ind.death_tick - 30)
                end = min(self.length, ind.death_tick + 40)
                for i in range(start, end):
                    if random.random() < 0.15:
                        cand[i] = not cand[i]
            res = self._evaluate(cand)
            if res.fitness > best.fitness:
                best = res
        return best

    def _report(self, it, best, completed):
        if self.progress_callback:
            max_x = max((o.x for o in self.physics.level.objects), default=self.end_x)
            reach = min(1.0, best.distance / max(1.0, max_x))
            self.progress_callback(it, best.fitness, best.distance, reach,
                                   best.orb_hits, completed)

    def stop(self):
        self.should_stop = True
