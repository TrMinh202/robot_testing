"""
HumanoidMHU = Execution Layer (Lop 3) + robot (Lop 4) mo phong bang Unitree G1 trong MuJoCo.

Ke thua VirtualMHU: logic man hinh giu nguyen, lop nay chi them phan "robot that lam":
camera nhin man hinh -> doi vi tri phan tu sang toa do 3D -> giai IK -> cham/vuot/nhan phim,
va di bo theo duong da lap. Skill Layer va Scenario Runner khong doi (WHAT vs HOW, muc 7).

    robot_config.py : thong so rieng cua robot      ik.py       : dong hoc nguoc tay + chan
    navigation.py   : lap duong A*                  gait.py     : sinh dang di
    scene.py        : dung canh                     recorder.py : render va ghi video

Chuyen dong la dong hoc (khong mo phong dong luc hoc / giu thang bang): du de kiem chung tam
voi, hinh hoc cham va logic skill; CHUA kiem chung luc cham va do chinh xac that.
"""

import math
from pathlib import Path

import mujoco
import numpy as np

from humanoid_sim import screen_ui
from humanoid_sim.gait import generate_gait
from humanoid_sim.ik import ArmIK, LegIK
from humanoid_sim.navigation import World, path_stats, plan_path
from humanoid_sim.recorder import Recorder
from humanoid_sim.robot_config import (ARM_REF, PELVIS_HEIGHT, PRE_DEPTH, REACH_TOL, STAND_KEYFRAME,
                                       TOUCH_DEPTH)
from humanoid_sim.scene import HARDKEYS, KEY_V, Bench, build_model
from skill_sim.execution_layer.virtual_mhu import VirtualMHU

KEY_SURFACE_DEPTH = 0.010    # mat truoc phim cung nho hon man hinh 10mm

# vuot: diem dat tay (u, v) va huong tren man hinh
SWIPE_STARTS = {"top_edge": (0.0, 0.075), "center": (0.0, 0.0), "bottom_edge": (0.0, -0.075),
                "left_edge": (-0.12, 0.0), "right_edge": (0.12, 0.0)}
SWIPE_DIRECTIONS = {"down": (0, -1), "up": (0, 1), "left": (-1, 0), "right": (1, 0)}
SWIPE_LENGTH = 0.11

WALK_VIEW = dict(distance=3.4, azimuth=60.0, elevation=-18.0)   # lookat bam theo robot


def _ease(t: float) -> float:
    return t * t * (3 - 2 * t)


class HumanoidMHU(VirtualMHU):
    def __init__(self, screen_distance: float = 0.42, out_path: str | None = None, fps: int = 30,
                 speed: float = 1.0, snapshots_dir: str | None = None, course: World | None = None):
        super().__init__()
        self.fps, self.speed = fps, speed
        self.bench = Bench(distance=screen_distance)
        out_dir = Path(__file__).parent / "output"
        out_dir.mkdir(exist_ok=True)

        self.course = course
        try:
            self.path = plan_path(course) if course is not None else None
        except RuntimeError:            # dai duong bi chan kin -> skill NavigateTo se bao NO_PATH
            self.path = None

        self.model = build_model(self.bench, out_dir / "ui", course, self.path)
        self.data = mujoco.MjData(self.model)
        m = self.model
        key = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_KEY, STAND_KEYFRAME)
        mujoco.mj_resetDataKeyframe(m, self.data, key)
        mujoco.mj_forward(m, self.data)

        scratch = mujoco.MjData(m)
        self.arm = ArmIK(m, scratch)
        self.legs = LegIK(m, self.data, scratch)
        self._q_stand = self.data.qpos[self.arm.qadr].copy()
        self._swing = {s: m.joint(f"{n}_shoulder_pitch_joint").qposadr[0]   # khop vung tay khi di
                       for s, n in ((1, "left"), (-1, "right"))}
        self._swing0 = {s: float(self.data.qpos[adr]) for s, adr in self._swing.items()}
        self._screen_geoms = {p: m.geom(f"screen_{p}").id for p in screen_ui.PAGES}
        self._key_geoms = {k: m.geom(f"key_{k}").id for k in HARDKEYS}

        self.out_path = Path(out_path) if out_path else out_dir / "humanoid_demo.mp4"
        self.recorder = Recorder(m, self.data, self.out_path, fps)
        self._view_bench = dict(lookat=np.array([0.22, self.bench.y + 0.03, 0.95]), distance=1.55,
                                azimuth=38.0, elevation=-14.0)
        self.recorder.set_view(self._view_bench)
        self.base_xy = np.zeros(2)
        self.base_yaw = 0.0
        if course is not None:
            self._set_base(course.start[0], course.start[1], 0.0)
            self._follow_robot()

        self.snapshots_dir = Path(snapshots_dir) if snapshots_dir else None
        if self.snapshots_dir:
            self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        self.caption = "San sang"
        self.walk_status = None        # dong trang thai khi dang di bo
        self.tip_error_mm = None
        self.events: list[str] = []
        self._detect = None            # (trang, ten phan tu) camera dang "thay"
        self._sync_ui()
        self._hold(0.8)

    @property
    def n_frames(self) -> int:
        return self.recorder.n_frames

    # ================================================================== hien thi
    def _ui_key(self) -> str:
        return "popup" if self.popup else self.current_page

    def _sync_ui(self):
        for page, gid in self._screen_geoms.items():
            self.model.geom_rgba[gid, 3] = 1.0 if page == self._ui_key() else 0.0

    def _log(self, msg: str):
        self.events.append(msg)

    def _frame(self, save_to: Path | None = None):
        status = self.walk_status
        if status is None:
            err = f"{self.tip_error_mm:.1f} mm" if self.tip_error_mm is not None else "-"
            status = f"Sai số đầu chạm: {err}   |   MHU: {self._ui_key()}"
        detection = None
        if self._detect:
            page, name = self._detect
            corners = [self.bench.point(u, v) for u, v in screen_ui.element_corners(page, name)]
            detection = (corners, f"OCR: '{name}'")
        minimap = (self.course, self.path, self.base_xy, self.base_yaw) if self.course is not None else None
        self.recorder.frame(self.caption, status, self.events, detection, minimap, save_to)

    def _n(self, seconds: float) -> int:
        """So khung hinh cho mot chuyen dong dai `seconds`."""
        return max(2, int(round(seconds / self.speed * self.fps)))

    def _hold(self, seconds: float, caption: str | None = None):
        if caption:
            self.caption = caption
        for _ in range(self._n(seconds)):
            self._frame()

    def _save_snapshot(self, name: str):
        self.caption = "VERIFYING - MHU ghi nhận thao tác"
        if self.snapshots_dir:
            self._frame(save_to=self.snapshots_dir / f"{self.n_frames:04d}_{name}.png")

    # ================================================================== canh tay
    def _set_arm(self, q: np.ndarray):
        self.data.qpos[self.arm.qadr] = q
        mujoco.mj_forward(self.model, self.data)

    def _move_joints(self, q_to: np.ndarray, seconds: float, caption: str):
        q_from = self.data.qpos[self.arm.qadr].copy()
        self.caption = caption
        n = self._n(seconds)
        for i in range(1, n + 1):
            self._set_arm(q_from + _ease(i / n) * (q_to - q_from))
            self._frame()

    def _move_line(self, p_to: np.ndarray, seconds: float, caption: str) -> float:
        """Dau stylus di thang den p_to; tra ve sai so cuoi (m)."""
        p_from = self.data.site_xpos[self.arm.tip].copy()
        q = self.data.qpos[self.arm.qadr].copy()
        self.caption = caption
        err = 0.0
        n = self._n(seconds)
        for i in range(1, n + 1):
            last = i == n          # khung cuoi giai ky hon de sai so cham la that
            q, err = self.arm.solve(self.data, p_from + _ease(i / n) * (p_to - p_from), q,
                                    iters=400 if last else 40, tol=1e-4 if last else 5e-4)
            self._set_arm(q)
            self.tip_error_mm = err * 1000
            self._frame()
        return err

    def _retract(self, u: float, v: float):
        self._move_line(self.bench.point(u, v, depth=PRE_DEPTH), 0.45, "RETRACT - rút tay")

    def _reach_and_touch(self, u: float, v: float, surface_depth: float = 0.0) -> bool:
        """Dua tay toi truoc (u, v) roi cham; False neu khong toi duoc."""
        q, err = self.arm.solve(self.data, self.bench.point(u, v, depth=PRE_DEPTH), ARM_REF)
        self._move_joints(q, 1.0, "APPROACHING - đưa tay tới trước mục tiêu")
        if err > REACH_TOL:
            self.tip_error_mm = err * 1000
            self._log(f"Không với tới được ({err*1000:.0f} mm)")
            self._hold(1.0, "FAILED - ngoài tầm với của cánh tay")
            self._detect = None
            return False
        err = self._move_line(self.bench.point(u, v, depth=surface_depth + TOUCH_DEPTH), 0.55,
                              "TOUCHING - chạm xuống màn hình")
        if err > REACH_TOL:
            self._retract(u, v)
            self._detect = None
            return False
        return True

    def _register(self, action, snapshot_name: str, message: str, hold_s: float,
                  caption: str = "VERIFYING - MHU ghi nhận thao tác") -> bool:
        """Sau khi cham: MHU xu ly thao tac -> cap nhat man hinh -> ghi log."""
        result = action()
        self._sync_ui()
        self._save_snapshot(snapshot_name)
        self._log(message)
        self._detect = None
        self._hold(hold_s, caption)
        return result

    # ================================================================== ExecutionLayer
    def trigger_warning(self, code: str):
        super().trigger_warning(code)
        self._sync_ui()
        self._log(f"BENCH: kích hoạt cảnh báo {code}")
        self._hold(1.2, "BENCH - tín hiệu cảnh báo xuất hiện trên MHU")

    def find_element(self, target: str) -> bool:
        found = super().find_element(target)
        key = self._ui_key()
        if found and screen_ui.element_center(key, target) is not None:
            self._detect = (key, target)
            self._log(f"Camera/OCR thấy '{target}'")
            self._hold(0.7, f"LOCATING - camera tìm thấy '{target}'")
        elif not found and target != "HOME":
            self._log(f"Camera/OCR KHÔNG thấy '{target}'")
            self._hold(0.7, f"LOCATING - không thấy '{target}' trên màn hình")
        return found

    def move_and_touch(self, target: str, press_time_ms: int) -> bool:
        logic = super().move_and_touch                      # MHU ghi nhan cham
        uv = screen_ui.element_center(self._ui_key(), target)
        if uv is None:
            return logic(target, press_time_ms)
        if not self._reach_and_touch(*uv):
            return False
        result = self._register(lambda: logic(target, press_time_ms), f"tap_{target}",
                                f"Chạm '{target}' (sai số {self.tip_error_mm:.1f} mm)",
                                max(press_time_ms / 1000, 0.4))
        self._retract(*uv)
        return result

    def swipe(self, direction: str, start: str) -> bool:
        logic = super().swipe
        if start not in SWIPE_STARTS or direction not in SWIPE_DIRECTIONS:
            return logic(direction, start)
        u0, v0 = SWIPE_STARTS[start]
        du, dv = SWIPE_DIRECTIONS[direction]
        u1 = float(np.clip(u0 + du * SWIPE_LENGTH, -0.13, 0.13))
        v1 = float(np.clip(v0 + dv * SWIPE_LENGTH, -0.075, 0.075))
        if not self._reach_and_touch(u0, v0):
            return False
        self._move_line(self.bench.point(u1, v1, depth=TOUCH_DEPTH), 0.7, f"SWIPING - vuốt {direction}")
        result = self._register(lambda: logic(direction, start), f"swipe_{direction}",
                                f"Vuốt {direction} từ {start}", 0.5)
        self._retract(u1, v1)
        return result

    def press_hardkey(self, key: str) -> bool:
        logic = super().press_hardkey
        if key not in HARDKEYS:
            return logic(key)
        u = HARDKEYS[key]
        if not self._reach_and_touch(u, KEY_V, surface_depth=KEY_SURFACE_DEPTH):
            return False
        gid = self._key_geoms[key]
        rgba = self.model.geom_rgba[gid].copy()
        self.model.geom_rgba[gid] = [0.2, 0.9, 0.35, 1]     # phim sang xanh khi dang nhan
        result = self._register(lambda: logic(key), f"key_{key}", f"Nhấn phím cứng {key}", 0.5,
                                "VERIFYING - phím được ghi nhận")
        self.model.geom_rgba[gid] = rgba
        self._retract(u, KEY_V)
        return result

    def plan_route(self, target: str):
        if self.course is None:
            return super().plan_route(target)
        if target != "bench":
            return None
        if self.path is None:
            self._log("Lập đường: KHÔNG có đường đi")
            self._hold(1.5, "PLANNING - không có đường đi (dải đường bị chặn)")
            return None
        stats = path_stats(self.course, self.path)
        return {"target": target, **{k: round(v, 2) for k, v in stats.items()}}

    def walk_to(self, target: str) -> bool:
        if self.course is None:
            return super().walk_to(target)
        self._walk_course()
        self.location = target
        return True

    def at_location(self, target: str) -> bool:
        if self.course is None:
            return super().at_location(target)
        gx, gy = self.course.goal
        return self.location == target and math.hypot(self.base_xy[0] - gx, self.base_xy[1] - gy) < 0.05

    # ================================================================== di bo (dong hoc)
    def _set_base(self, x: float, y: float, yaw: float, z: float = PELVIS_HEIGHT):
        self.data.qpos[:3] = [x, y, z]
        self.data.qpos[3:7] = [math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)]
        self.base_xy, self.base_yaw = np.array([x, y]), yaw
        mujoco.mj_forward(self.model, self.data)

    def _follow_robot(self):
        lookat = np.array([self.base_xy[0] + 0.9, self.base_xy[1], 0.75])
        self.recorder.set_view({**WALK_VIEW, "lookat": lookat})

    def _blend_view(self, to: dict, seconds: float):
        start = self.recorder.get_view()
        n = self._n(seconds)
        for i in range(1, n + 1):
            e = _ease(i / n)
            self.recorder.set_view({k: start[k] + e * (np.asarray(to[k]) - start[k]) for k in start})
            self._frame()

    def _walk_course(self):
        """Di bo theo duong da lap toi vi tri truoc bench."""
        if self.path is None:
            raise RuntimeError("Can course hop le de di bo")
        stats = path_stats(self.course, self.path)
        self._log(f"Lập đường A*: {stats['length_m']:.1f} m, cách vật cản ≥ {stats['min_clearance_m']:.2f} m")
        self._hold(1.6, "PLANNING - lập đường tránh vật cản (chấm xanh)")

        gait = generate_gait(self.path, self.fps, self.legs.half_stance, self.legs.x_offset,
                             z_stand=PELVIS_HEIGHT)
        n = len(gait["t"])
        frames = sorted(set(np.round(np.arange(0, n, self.speed)).astype(int).tolist() + [n - 1]))
        q_leg = {s: self.data.qpos[self.legs.qadr[s]].copy() for s in (1, -1)}
        self._log(f"Dáng đi: {gait['n_steps']} bước, {gait['duration']:.0f} s")

        worst_err = 0.0
        for k, i in enumerate(frames):
            worst_err = max(worst_err, self._pose_gait(gait, i, q_leg, iters=300 if k == 0 else 40))
            x, y = gait["pelvis_xy"][i]
            dist = float(np.hypot(*(self.course.goal - np.array([x, y]))))
            self.walk_status = (f"Còn {dist:.1f} m tới bench  |  vật cản gần nhất "
                                f"{float(self.course.clearance(x, y)):.2f} m")
            self.caption = f"WALKING - bước {int(gait['step'][i])}/{gait['n_steps']}"
            self._follow_robot()
            self._frame()

        self._log(f"Đã tới bench (sai số bám chân {worst_err*1000:.1f} mm)")
        self.walk_status = None
        self._set_base(self.course.goal[0], self.course.goal[1], 0.0)
        self._blend_view(self._view_bench, 1.0)
        self._hold(0.5, "ARRIVED - robot đã tới vị trí trước bench")

    def _pose_gait(self, gait: dict, i: int, q_leg: dict, iters: int) -> float:
        """Dat robot vao tu the o thoi diem i cua dang di; tra ve sai so bam chan lon nhat."""
        x, y = gait["pelvis_xy"][i]
        self._set_base(x, y, float(gait["yaw"][i]), float(gait["pelvis_z"][i]))
        worst = 0.0
        for side, name in ((1, "l"), (-1, "r")):
            foot = gait[f"foot_{name}"][i]
            target = np.array([foot[0], foot[1], self.legs.foot_z0 + foot[2]])
            q_leg[side], err = self.legs.solve(self.data, side, target, float(gait[f"foot_yaw_{name}"][i]),
                                               q_leg[side], iters)
            worst = max(worst, err)
            self.data.qpos[self.legs.qadr[side]] = q_leg[side]
        for side in (1, -1):             # tay vung nguoc chan: chan trai truoc -> tay trai sau
            self.data.qpos[self._swing[side]] = self._swing0[side] + side * 0.45 * gait["arm"][i]
        return worst

    # ================================================================== ket thuc
    def finish(self):
        """Ha tay ve tu the dung, dong file video."""
        self._detect = None
        self._move_joints(self._q_stand, 1.0, "Hoàn tất - về tư thế nghỉ")
        self._hold(0.8)
        self.recorder.close()
        return self.out_path
