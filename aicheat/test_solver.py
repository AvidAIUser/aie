import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.level_parser import LevelData, LevelObject
from core.physics import PhysicsSimulator
from core.solver import RobustSolver


def ground_blocks(x0, x1, y=0, step=30):
    objs = []
    x = x0
    while x <= x1:
        objs.append(LevelObject(id=1, x=float(x), y=float(y), rotation=0,
                                flipped_h=False, flipped_v=False, groups=[], properties={}))
        x += step
    return objs


class SolverTests(unittest.TestCase):
    def _run(self, name, objs, assert_orbs=None):
        lvl = LevelData(name=name, objects=objs, metadata={})
        phys = PhysicsSimulator(lvl)
        solver = RobustSolver(phys, max_iterations=400)
        sol = solver.solve()
        self.assertTrue(sol.completed, f"{name}: solver failed to complete")
        if assert_orbs is not None:
            self.assertGreaterEqual(sol.orb_hits, assert_orbs,
                                    f"{name}: expected >= {assert_orbs} orbs")
        return sol

    def test_basic_spike_level(self):
        objs = ground_blocks(-60, 2100, 0)
        objs.append(LevelObject(id=8, x=400.0, y=15.0, rotation=0, flipped_h=False,
                                flipped_v=False, groups=[], properties={}))
        self._run("spike", objs)

    def test_orb_required_gap(self):
        objs = ground_blocks(-60, 800, 0)
        objs += ground_blocks(880, 2100, 0)
        objs.append(LevelObject(id=1333, x=790.0, y=15.0, rotation=0, flipped_h=False,
                                flipped_v=False, groups=[], properties={}))
        self._run("orb-pit", objs, assert_orbs=1)

    def test_reactive_planner_clicks_for_approaching_orb(self):
        objs = ground_blocks(-60, 180, 0)
        objs.append(LevelObject(id=1333, x=150.0, y=15.0, rotation=0, flipped_h=False,
                                flipped_v=False, groups=[], properties={}))
        lvl = LevelData(name="orb-approach", objects=objs, metadata={})
        phys = PhysicsSimulator(lvl)
        solver = RobustSolver(phys, max_iterations=50)
        state = phys.reset()
        state.x = 135.0
        state.y = 15.0
        state.is_on_ground = True
        self.assertTrue(solver._reactive(state))


if __name__ == "__main__":
    unittest.main(verbosity=2)
