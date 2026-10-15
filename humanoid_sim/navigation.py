"""
Dai duong di + chuong ngai vat + lap duong (A*) cho robot humanoid.

Ban do duoc BIET truoc (robot khong tu quet/nhan dien chuong ngai vat); day la
bo lap duong toan cuc: luoi chiem dung, phong to vat can theo ban kinh robot,
A* tim duong, rut gon duong bang line-of-sight, lam muot bang Chaikin, kiem tra
lai khong cham vat can va khong ra khoi dai duong.
"""

import heapq
import math
from dataclasses import dataclass, field

import numpy as np

ROBOT_RADIUS = 0.30      # ban kinh an toan quanh than robot (m): vai G1 rong ~0.35m + du dia
GRID = 0.05              # do phan giai luoi (m)


@dataclass
class Obstacle:
    kind: str            # "circle" (non giao thong) | "box" (thung hang)
    x: float
    y: float
    size: tuple          # circle: (r,)   box: (half_x, half_y)

    def sdf(self, px, py):
        """Khoang cach co dau tu diem den be mat vat can (am = ben trong)."""
        if self.kind == "circle":
            return np.hypot(px - self.x, py - self.y) - self.size[0]
        qx = np.abs(px - self.x) - self.size[0]
        qy = np.abs(py - self.y) - self.size[1]
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)


@dataclass
class World:
    x_min: float = -7.5
    x_max: float = 0.25
    half_width: float = 1.2
    start: tuple = (-7.0, 0.0)
    goal: tuple = (0.0, 0.0)
    obstacles: list = field(default_factory=list)

    def clearance(self, px, py):
        """Khoang cach den vat can gan nhat (m), vo cung neu khong co vat can."""
        if not self.obstacles:
            return np.full_like(np.asarray(px, dtype=float), 99.0)
        return np.min([o.sdf(px, py) for o in self.obstacles], axis=0)

    def free(self, px, py, radius=ROBOT_RADIUS):
        inside = (px >= self.x_min + 0.3) & (px <= self.x_max) & (np.abs(py) <= self.half_width - 0.2)
        return inside & (self.clearance(px, py) > radius)


def default_world(blocked: bool = False) -> World:
    """Dai duong 8m x 2.4m, 4 vat can xen ke de robot phai di ngoang ngoeo (slalom)."""
    w = World(obstacles=[
        Obstacle("circle", -5.8, 0.45, (0.22,)),
        Obstacle("box", -4.4, -0.50, (0.28, 0.30)),
        Obstacle("circle", -3.0, 0.45, (0.25,)),
        Obstacle("box", -1.7, -0.50, (0.22, 0.30)),
    ])
    if blocked:      # hang rao chan kin dai duong -> khong co duong di (de thu NO_PATH)
        w.obstacles += [Obstacle("box", -3.7, y, (0.2, 0.42)) for y in (-0.8, 0.0, 0.8)]
    return w


def _astar(world: World, start, goal):
    nx = int(round((world.x_max - world.x_min) / GRID)) + 1
    ny = int(round(2 * world.half_width / GRID)) + 1
    xs = world.x_min + GRID * np.arange(nx)
    ys = -world.half_width + GRID * np.arange(ny)
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    free = world.free(gx, gy)
    clear = world.clearance(gx, gy)

    def cell(p):
        return (int(round((p[0] - world.x_min) / GRID)), int(round((p[1] + world.half_width) / GRID)))

    s, g = cell(start), cell(goal)
    free[s] = free[g] = True
    open_ = [(0.0, s)]
    best = {s: 0.0}
    parent = {}
    moves = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    while open_:
        _, cur = heapq.heappop(open_)
        if cur == g:
            break
        for dx, dy in moves:
            nxt = (cur[0] + dx, cur[1] + dy)
            if not (0 <= nxt[0] < nx and 0 <= nxt[1] < ny) or not free[nxt]:
                continue
            # chi phi: do dai + phat khi sat vat can (de duong di thoang, khong cat sat goc)
            step = math.hypot(dx, dy) * GRID * (1.0 + 1.5 * max(0.0, 0.8 - clear[nxt]))
            cost = best[cur] + step
            if cost < best.get(nxt, 1e18):
                best[nxt] = cost
                parent[nxt] = cur
                h = math.hypot(nxt[0] - g[0], nxt[1] - g[1]) * GRID
                heapq.heappush(open_, (cost + h, nxt))
    if g not in parent and g != s:
        raise RuntimeError("Khong tim duoc duong di (vat can chan kin dai duong)")
    cells = [g]
    while cells[-1] != s:
        cells.append(parent[cells[-1]])
    return [(world.x_min + c[0] * GRID, -world.half_width + c[1] * GRID) for c in reversed(cells)]


def _segment_free(world: World, a, b, radius=ROBOT_RADIUS):
    n = max(2, int(math.dist(a, b) / 0.02))
    t = np.linspace(0, 1, n)
    px = a[0] + t * (b[0] - a[0])
    py = a[1] + t * (b[1] - a[1])
    return bool(np.all(world.free(px, py, radius)))


def _shortcut(world: World, pts):
    out, i = [pts[0]], 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and not _segment_free(world, pts[i], pts[j]):
            j -= 1
        out.append(pts[j])
        i = j
    return out


def _chaikin(pts, rounds):
    p = np.array(pts, dtype=float)
    for _ in range(rounds):
        q = 0.75 * p[:-1] + 0.25 * p[1:]
        r = 0.25 * p[:-1] + 0.75 * p[1:]
        mid = np.empty((2 * len(q), 2))
        mid[0::2], mid[1::2] = q, r
        p = np.vstack([p[:1], mid, p[-1:]])
    return p


def _resample(p, ds=0.02):
    seg = np.hypot(*np.diff(p, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    grid = np.arange(0, s[-1], ds)
    out = np.column_stack([np.interp(grid, s, p[:, 0]), np.interp(grid, s, p[:, 1])])
    return np.vstack([out, p[-1]])


def plan_path(world: World) -> np.ndarray:
    """Tra ve duong (N,2) muot, cach deu 2cm, di tu start den goal, tiep can goal theo huong +x."""
    lead_in = (world.start[0] + 0.5, world.start[1])        # buoc dau thang
    approach = (world.goal[0] - 0.9, world.goal[1])         # 0.9m cuoi di thang vao bench
    raw = _astar(world, lead_in, approach)
    pts = _shortcut(world, raw)
    pts = [world.start] + pts + [world.goal]
    for rounds in (3, 2, 1, 0):                              # lam muot, lui dan neu cham vat can
        smooth = _resample(_chaikin(pts, rounds))
        if bool(np.all(world.free(smooth[:, 0], smooth[:, 1], ROBOT_RADIUS - 0.03))):
            return smooth
    raise RuntimeError("Duong sau khi lam muot cham vat can")


def heading_at(path: np.ndarray, idx: int) -> float:
    i0, i1 = max(0, idx - 5), min(len(path) - 1, idx + 5)
    d = path[i1] - path[i0]
    return math.atan2(d[1], d[0])


def path_stats(world: World, path: np.ndarray) -> dict:
    return {
        "length_m": float(np.sum(np.hypot(*np.diff(path, axis=0).T))),
        "min_clearance_m": float(np.min(world.clearance(path[:, 0], path[:, 1]))),
        "max_lateral_m": float(np.max(np.abs(path[:, 1]))),
    }
