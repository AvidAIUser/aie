from core.level_parser import LevelData, LevelObject
from core.physics import PhysicsSimulator
from core.solver import RobustSolver


def run(name, objs):
    lvl = LevelData(name=name, objects=objs, metadata={})
    phys = PhysicsSimulator(lvl)
    solver = RobustSolver(phys, max_iterations=300)
    sol = solver.solve()
    print(name, 'completed=', sol.completed, 'dist=', round(sol.distance, 1), 'orbs=', sol.orb_hits, 'death=', sol.death_tick)

# scenario 1: orb before pit
objs = []
for x in range(-60, 801, 30):
    objs.append(LevelObject(id=1, x=float(x), y=0.0, rotation=0, flipped_h=False, flipped_v=False, groups=[], properties={}))
for x in range(880, 2101, 30):
    objs.append(LevelObject(id=1, x=float(x), y=0.0, rotation=0, flipped_h=False, flipped_v=False, groups=[], properties={}))
objs.append(LevelObject(id=1333, x=790.0, y=15.0, rotation=0, flipped_h=False, flipped_v=False, groups=[], properties={}))
run('orbpit', objs)

# scenario 2: orb before hazard
objs = []
for x in range(-60, 601, 30):
    objs.append(LevelObject(id=1, x=float(x), y=0.0, rotation=0, flipped_h=False, flipped_v=False, groups=[], properties={}))
objs.append(LevelObject(id=1333, x=350.0, y=15.0, rotation=0, flipped_h=False, flipped_v=False, groups=[], properties={}))
objs.append(LevelObject(id=8, x=500.0, y=15.0, rotation=0, flipped_h=False, flipped_v=False, groups=[], properties={}))
run('orbthenhazard', objs)
