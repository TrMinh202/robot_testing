"""Cac ban do duong di bo sung (chon bang --map)."""
from humanoid_sim.navigation import Obstacle, World

def dense_course() -> World:
    xs = [-6.5, -5.85, -5.2, -4.55, -3.9, -3.25, -2.6, -1.95]
    obs = []
    for i, x in enumerate(xs):
        if i % 2 == 0:
            obs.append(Obstacle("circle", x, 0.50, (0.22,)))
        else:
            obs.append(Obstacle("box", x, -0.50, (0.2, 0.26)))
    return World(obstacles=obs)

def narrow_gate_course() -> World:
    return World(obstacles=[
        Obstacle("box", -5.6, 0.50, (0.15, 0.55)),
        Obstacle("box", -5.6, -0.95, (0.15, 0.17)),
        Obstacle("box", -3.4, -0.50, (0.15, 0.55)),
        Obstacle("box", -3.4, 0.95, (0.15, 0.17)),
        Obstacle("circle", -4.5, 0.0, (0.25,)),
        Obstacle("box", -1.8, 0.45, (0.15, 0.50)),
        Obstacle("box", -1.8, -0.95, (0.15, 0.17)),
    ])

def serpentine_course() -> World:
    return World(obstacles=[
        Obstacle("box", -6.0, -0.40, (0.12, 0.60)),
        Obstacle("box", -4.4, 0.40, (0.12, 0.60)),
        Obstacle("box", -2.8, -0.40, (0.12, 0.60)),
        Obstacle("circle", -1.6, -0.60, (0.22,)),
    ])

def blocked_course() -> World:
    w = World(obstacles=[
        Obstacle("circle", -5.8, 0.45, (0.22,)),
        Obstacle("box", -4.4, -0.50, (0.28, 0.30)),
    ])
    w.obstacles += [Obstacle("box", -3.2, y, (0.2, 0.42)) for y in (-0.8, 0.0, 0.8)]
    return w

COURSES = {
    "dense": dense_course,
    "narrow_gate": narrow_gate_course,
    "serpentine": serpentine_course,
    "blocked": blocked_course,
}

def get_course(name: str) -> World:
    if name not in COURSES:
        raise KeyError(f"Khong co ban do '{name}'. Cac ban do bo sung: {', '.join(COURSES)}")
    return COURSES[name]()
