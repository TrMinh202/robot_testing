"""
HumanoidMHU = Execution Layer (Lop 3) + Robot Hardware (Lop 4) mo phong bang
robot humanoid Unitree G1 trong MuJoCo.

Ke thua VirtualMHU: toan bo logic man hinh (trang, popup, postcondition) giu
nguyen; lop nay chi them phan "robot that lam": camera nhin man hinh -> doi vi
tri phan tu sang toa do 3D -> giai IK cho canh tay phai -> tay cham/vuot/nhan
phim. Skill Layer va Scenario Runner KHONG doi gi (dung nguyen tac WHAT vs HOW,
muc 7): chi thay VirtualMHU bang HumanoidMHU khi dung execution_layer.

Chuyen dong la dong hoc (khong mo phong dong luc hoc/giu thang bang): than robot
duoc co dinh o tu the dung, chi canh tay phai di chuyen theo IK. Du de kiem
chung tam voi, hinh hoc cham, logic skill; CHUA kiem chung duoc luc cham,
dong luc hoc, do chinh xac that cua canh tay.
"""

import math
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from humanoid_sim import screen_ui
from humanoid_sim.gait import generate_gait
from humanoid_sim.navigation import World, path_stats, plan_path
from humanoid_sim.scene import HARDKEYS, KEY_V, RIGHT_ARM, Bench, build_model
from skill_sim.execution_layer.virtual_mhu import VirtualMHU

TOUCH_DEPTH = 0.005          # tam dau stylus cach be mat 5mm = ban kinh dau cham -> dang cham
PRE_DEPTH = 0.10             # diem tiep can truoc khi cham
KEY_SURFACE_DEPTH = 0.010    # mat truoc phim cung nho hon man hinh 10mm
CONE = math.radians(35)       # stylus duoc phep nghieng toi da 35 do so voi phap tuyen man hinh
REACH_TOL = 0.004            # sai so toi da de coi la "cham trung" (m)
LEG_SEED = np.array([-0.3, 0.0, 0.0, 0.6, -0.3, 0.0])   # tu the chan khuyu goi, dang di
Q_REF = np.array([-0.4, -0.1, 0.0, 0.3, 0.0, -0.4, 0.0])   # tu the canh tay thoai mai

W_MAIN, H_MAIN = 720, 544
W_CAM, H_CAM = 480, 300
W_OUT, H_OUT = W_MAIN + W_CAM, H_MAIN   


def _font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


class HumanoidMHU(VirtualMHU):
    def __init__(self, screen_distance: float = 0.42, out_path: str | None = None, fps: int = 30,
                 speed: float = 1.0, snapshots_dir: str | None = None, seed: int | None = 42,
                 course: World | None = None):
        super().__init__(seed=seed)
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
        self._ik = mujoco.MjData(self.model)
        key = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_KEY, "stand")
        mujoco.mj_resetDataKeyframe(self.model, self.data, key)
        mujoco.mj_forward(self.model, self.data)

        m = self.model
        self._tip = m.site("right_fingertip").id
        self._qadr = np.array([m.joint(j).qposadr[0] for j in RIGHT_ARM])
        self._dadr = np.array([m.joint(j).dofadr[0] for j in RIGHT_ARM])
        self._lo, self._hi = m.jnt_range[[m.joint(j).id for j in RIGHT_ARM]].T
        self._q_stand = self.data.qpos[self._qadr].copy()
        self._init_legs()
        self._screen_geoms = {p: m.geom(f"screen_{p}").id for p in screen_ui.PAGES}
        self._key_geoms = {k: m.geom(f"key_{k}").id for k in HARDKEYS}
        self._key_rgba = {k: m.geom_rgba[g].copy() for k, g in self._key_geoms.items()}

        self._main_r = mujoco.Renderer(m, H_MAIN, W_MAIN)
        self._cam_r = mujoco.Renderer(m, H_CAM, W_CAM)
        for r, shadow in ((self._main_r, True), (self._cam_r, False)):
            r.scene.flags[mujoco.mjtRndFlag.mjRND_REFLECTION] = False   # nhanh hon ~4 lan
            r.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = shadow
        self._main_cam = mujoco.MjvCamera()
        self._view_bench = dict(lookat=np.array([0.22, self.bench.y + 0.03, 0.95]), distance=1.55,
                                azimuth=38.0, elevation=-14.0)
        self._view_walk = dict(lookat=np.array([0.0, 0.0, 0.8]), distance=3.4, azimuth=60.0, elevation=-18.0)
        self._follow = False           # true khi dang di bo: camera bam theo chau
        self._apply_view(self._view_bench)
        self.hud: dict = {}
        self.base_xy = np.zeros(2)
        self.base_yaw = 0.0
        if course is not None:
            self._set_base(course.start[0], course.start[1], 0.0)
            self._follow = True
            self._apply_view(self._walk_view_for(self.base_xy))

        self.out_path = Path(out_path) if out_path else out_dir / "humanoid_demo.mp4"
        self._writer = imageio.get_writer(str(self.out_path), fps=fps, codec="libx264", quality=8,
                                          macro_block_size=16)
        self.snapshots_dir = Path(snapshots_dir) if snapshots_dir else None
        if self.snapshots_dir:
            self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        self.n_frames = 0
        self.caption = "San sang"
        self.tip_error_mm = None
        self.events: list[str] = []
        self._detect = None            # (trang, ten phan tu) camera dang "thay"
        self.touch_log: list[tuple[str, float]] = []
        self._sync_ui()
        self._hold(0.8)

    # ------------------------------------------------------------------ UI 3D
    def _ui_key(self) -> str:
        return "popup" if self.popup else self.current_page

    def _sync_ui(self):
        key = self._ui_key()
        for page, gid in self._screen_geoms.items():
            self.model.geom_rgba[gid, 3] = 1.0 if page == key else 0.0

    # ------------------------------------------------------------------ IK
    def _tip_pos(self) -> np.ndarray:
        return self.data.site_xpos[self._tip].copy()

    def _set_arm(self, q: np.ndarray):
        self.data.qpos[self._qadr] = q
        mujoco.mj_forward(self.model, self.data)

    def _solve_ik(self, p_target: np.ndarray, q_init: np.ndarray, iters: int = 800, tol: float = 2e-4):
        """DLS IK: dau stylus toi p_target, truc stylus huong +x (vuong goc man hinh)."""
        m, d = self.model, self._ik
        d.qpos[:] = self.data.qpos
        q = np.clip(q_init.copy(), self._lo, self._hi)
        lam, w_rot = 0.05, 0.4
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        ep = np.zeros(3)
        for _ in range(iters):
            d.qpos[self._qadr] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            ep = p_target - d.site_xpos[self._tip]
            ex = d.site_xmat[self._tip].reshape(3, 3)[:, 0]
            ang = math.acos(float(np.clip(ex[0], -1.0, 1.0)))     # lech so voi phap tuyen man hinh
            c = np.cross(ex, [1.0, 0.0, 0.0])
            er = c / (np.linalg.norm(c) + 1e-12) * max(0.0, ang - CONE) if ang > CONE else np.zeros(3)
            if np.linalg.norm(ep) < tol and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, d, jacp, jacr, self._tip)
            J = np.vstack([jacp[:, self._dadr], w_rot * jacr[:, self._dadr]])
            e = np.concatenate([ep, w_rot * er])
            Jp = J.T @ np.linalg.inv(J @ J.T + lam**2 * np.eye(6))
            dq = Jp @ e + (np.eye(7) - Jp @ J) @ (0.1 * (Q_REF - q))
            n = np.linalg.norm(dq)
            if n > 0.15:
                dq *= 0.15 / n
            q = np.clip(q + dq, self._lo, self._hi)
        return q, float(np.linalg.norm(ep))

    # ------------------------------------------------------------------ chuyen dong
    def _n(self, seconds: float) -> int:
        return max(2, int(round(seconds / self.speed * self.fps)))

    @staticmethod
    def _ease(t: float) -> float:
        return t * t * (3 - 2 * t)

    def _move_joints(self, q_to: np.ndarray, seconds: float, caption: str):
        q_from = self.data.qpos[self._qadr].copy()
        self.caption = caption
        for i in range(1, self._n(seconds) + 1):
            s = self._ease(i / self._n(seconds))
            self._set_arm(q_from + s * (q_to - q_from))
            self._frame()

    def _move_line(self, p_to: np.ndarray, seconds: float, caption: str) -> float:
        """Tip di thang tu vi tri hien tai den p_to; tra ve sai so cuoi (m)."""
        p_from = self._tip_pos()
        q = self.data.qpos[self._qadr].copy()
        self.caption = caption
        err = 0.0
        n = self._n(seconds)
        for i in range(1, n + 1):
            s = self._ease(i / n)
            last = i == n          # khung cuoi giai ky hon de sai so cham la that
            q, err = self._solve_ik(p_from + s * (p_to - p_from), q, iters=400 if last else 40,
                                    tol=1e-4 if last else 5e-4)
            self._set_arm(q)
            self.tip_error_mm = err * 1000
            self._frame()
        return err

    def _hold(self, seconds: float, caption: str | None = None):
        if caption:
            self.caption = caption
        for _ in range(self._n(seconds)):
            self._frame()

    def _approach(self, u: float, v: float, depth: float) -> bool:
        """Dua tay den diem tiep can truoc (u, v); False neu khong toi duoc."""
        pre = self.bench.point(u, v, depth=PRE_DEPTH)
        q, err = self._solve_ik(pre, Q_REF)
        self._move_joints(q, 1.0, "APPROACHING - đưa tay tới trước mục tiêu")
        if err > REACH_TOL:
            self.tip_error_mm = err * 1000
            self._log(f"Không với tới được ({err*1000:.0f} mm)")
            self._hold(1.0, "FAILED - ngoài tầm với của cánh tay")
            return False
        return True

    def _retract(self, u: float, v: float):
        self._move_line(self.bench.point(u, v, depth=PRE_DEPTH), 0.45, "RETRACT - rút tay")

    def _touch(self, u: float, v: float, surface_depth: float = 0.0) -> bool:
        target = self.bench.point(u, v, depth=surface_depth + TOUCH_DEPTH)
        err = self._move_line(target, 0.55, "TOUCHING - chạm xuống màn hình")
        self.touch_log.append((self.caption, err * 1000))
        return err <= REACH_TOL

    # ------------------------------------------------------------------ Bench
    def trigger_warning(self, code: str):
        super().trigger_warning(code)
        self._sync_ui()
        self._log(f"BENCH: kích hoạt cảnh báo {code}")
        self._hold(1.2, "BENCH - tín hiệu cảnh báo xuất hiện trên MHU")

    # ------------------------------------------------------------------ Lop 3: nhan biet man hinh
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

    # ------------------------------------------------------------------ Lop 3+4: chuyen dong that
    def move_and_touch(self, target: str, press_time_ms: int) -> bool:
        key = self._ui_key()
        uv = screen_ui.element_center(key, target)
        if uv is None:
            return super().move_and_touch(target, press_time_ms)
        u, v = uv
        if not self._approach(u, v, 0):
            self._detect = None
            return False
        reached = self._touch(u, v)
        if not reached:
            self._retract(u, v)
            self._detect = None
            return False
        result = super().move_and_touch(target, press_time_ms)   # logic MHU ghi nhan cham
        self._sync_ui()
        self._snapshot(f"tap_{target}")
        self._log(f"Chạm '{target}' (sai số {self.tip_error_mm:.1f} mm)")
        self._detect = None
        self._hold(max(press_time_ms / 1000, 0.4), "VERIFYING - MHU ghi nhận thao tác")
        self._retract(u, v)
        return result

    def swipe(self, direction: str, start: str) -> bool:
        starts = {"top_edge": (0.0, 0.075), "center": (0.0, 0.0), "bottom_edge": (0.0, -0.075),
                  "left_edge": (-0.12, 0.0), "right_edge": (0.12, 0.0)}
        vec = {"down": (0, -1), "up": (0, 1), "left": (-1, 0), "right": (1, 0)}
        if start not in starts or direction not in vec:
            return super().swipe(direction, start)
        u0, v0 = starts[start]
        u1, v1 = u0 + vec[direction][0] * 0.11, v0 + vec[direction][1] * 0.11
        u1, v1 = float(np.clip(u1, -0.13, 0.13)), float(np.clip(v1, -0.075, 0.075))
        if not self._approach(u0, v0, 0) or not self._touch(u0, v0):
            self._detect = None
            return False
        self._move_line(self.bench.point(u1, v1, depth=TOUCH_DEPTH), 0.7, f"SWIPING - vuốt {direction}")
        result = super().swipe(direction, start)
        self._sync_ui()
        self._snapshot(f"swipe_{direction}")
        self._log(f"Vuốt {direction} từ {start}")
        self._hold(0.5, "VERIFYING - MHU ghi nhận thao tác")
        self._retract(u1, v1)
        return result

    def press_hardkey(self, key: str) -> bool:
        if key not in HARDKEYS:
            return super().press_hardkey(key)
        u = HARDKEYS[key]
        if not self._approach(u, KEY_V, 0):
            return False
        if not self._touch(u, KEY_V, surface_depth=KEY_SURFACE_DEPTH):
            self._retract(u, KEY_V)
            return False
        gid = self._key_geoms[key]
        self.model.geom_rgba[gid] = [0.2, 0.9, 0.35, 1]
        result = super().press_hardkey(key)
        self._sync_ui()
        self._snapshot(f"key_{key}")
        self._log(f"Nhấn phím cứng {key}")
        self._hold(0.5, "VERIFYING - phím được ghi nhận")
        self.model.geom_rgba[gid] = self._key_rgba[key]
        self._retract(u, KEY_V)
        return result

    # ------------------------------------------------------------------ di bo (dong hoc)
    def _init_legs(self):
        m, d = self.model, self.data
        self._leg_q, self._leg_d, self._leg_rng, self._foot_site, self._R0, foot0 = {}, {}, {}, {}, {}, {}
        for side, name in ((1, "left"), (-1, "right")):
            joints = [f"{name}_{j}_joint" for j in
                      ("hip_pitch", "hip_roll", "hip_yaw", "knee", "ankle_pitch", "ankle_roll")]
            self._leg_q[side] = np.array([m.joint(j).qposadr[0] for j in joints])
            self._leg_d[side] = np.array([m.joint(j).dofadr[0] for j in joints])
            self._leg_rng[side] = m.jnt_range[[m.joint(j).id for j in joints]].T
            site = m.site(f"{name}_foot").id
            self._foot_site[side] = site
            self._R0[side] = d.site_xmat[site].reshape(3, 3).copy()
            foot0[side] = d.site_xpos[site].copy() - d.qpos[:3] * np.array([1, 1, 0])
        self.lat = 0.5 * (foot0[1][1] - foot0[-1][1])      # nua khoang cach hai chan
        self.x_off = float(foot0[1][0])                    # lech x cua chan so voi chau
        self.foot_z0 = float(foot0[1][2])                  # do cao site chan khi dung
        self._arm_pitch = {1: m.joint("left_shoulder_pitch_joint").qposadr[0],
                           -1: m.joint("right_shoulder_pitch_joint").qposadr[0]}
        self._arm_pitch0 = {k: float(d.qpos[v]) for k, v in self._arm_pitch.items()}

    def _set_base(self, x: float, y: float, yaw: float, z: float = 0.79):
        self.data.qpos[:3] = [x, y, z]
        self.data.qpos[3:7] = [math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)]
        self.base_xy, self.base_yaw = np.array([x, y]), yaw
        mujoco.mj_forward(self.model, self.data)

    def _leg_ik(self, side: int, target: np.ndarray, yaw: float, q_init: np.ndarray,
                iters: int, tol: float = 1e-4):
        """IK 6 khop chan: site chan toi `target`, ban chan phang va quay theo `yaw`.

        Chan duoi thang la diem ky di; neu khong hoi tu tu q_init thi thu lai tu tu the goi
        gan voi dang di (goi + khuyu), tranh ket o gioi han khop."""
        q, err = self._leg_ik_from(side, target, yaw, q_init, iters, tol)
        if err > 0.004:
            q2, err2 = self._leg_ik_from(side, target, yaw, LEG_SEED, max(iters, 200), tol)
            if err2 < err:
                q, err = q2, err2
        return q, err

    def _leg_ik_from(self, side, target, yaw, q_init, iters, tol):
        m, d = self.model, self._ik
        d.qpos[:] = self.data.qpos
        q = np.clip(q_init.copy(), *self._leg_rng[side])
        lo, hi = self._leg_rng[side]
        c, sn = math.cos(yaw), math.sin(yaw)
        R_des = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ self._R0[side]
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        site, dofs = self._foot_site[side], self._leg_d[side]
        err = 0.0
        for _ in range(iters):
            d.qpos[self._leg_q[side]] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            ep = target - d.site_xpos[site]
            R = d.site_xmat[site].reshape(3, 3)
            er = 0.5 * sum(np.cross(R[:, i], R_des[:, i]) for i in range(3))
            err = float(np.linalg.norm(ep))
            if err < tol and np.linalg.norm(er) < 1e-3:
                break
            mujoco.mj_jacSite(m, d, jacp, jacr, site)
            J = np.vstack([jacp[:, dofs], jacr[:, dofs]])
            Jp = J.T @ np.linalg.inv(J @ J.T + 0.05**2 * np.eye(6))
            dq = Jp @ np.concatenate([ep, er]) + (np.eye(6) - Jp @ J) @ (0.2 * (LEG_SEED - q))
            n = np.linalg.norm(dq)
            if n > 0.1:
                dq *= 0.1 / n
            q = np.clip(q + dq, lo, hi)
        return q, err

    def _apply_view(self, view: dict):
        c = self._main_cam
        c.lookat[:] = view["lookat"]
        c.distance, c.azimuth, c.elevation = view["distance"], view["azimuth"], view["elevation"]

    def _walk_view_for(self, xy) -> dict:
        v = dict(self._view_walk)
        v["lookat"] = np.array([xy[0] + 0.9, xy[1], 0.75])
        return v

    def _blend_view(self, to: dict, seconds: float):
        c = self._main_cam
        a = dict(lookat=c.lookat.copy(), distance=c.distance, azimuth=c.azimuth, elevation=c.elevation)
        n = self._n(seconds)
        for i in range(1, n + 1):
            e = self._ease(i / n)
            self._apply_view({k: a[k] + e * (np.asarray(to[k]) - a[k]) for k in a})
            self._frame()

    # ---- giao dien cho skill NavigateTo ----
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
        ok = self.walk_course()
        if ok:
            self.location = target
        return ok

    def at_location(self, target: str) -> bool:
        if self.course is None:
            return super().at_location(target)
        gx, gy = self.course.goal
        return self.location == target and math.hypot(self.base_xy[0] - gx, self.base_xy[1] - gy) < 0.05

    def walk_course(self) -> bool:
        """Di bo theo duong da lap toi vi tri truoc bench (duoc goi qua skill NavigateTo)."""
        if self.course is None or self.path is None:
            raise RuntimeError("Can course hop le de di bo")
        stats = path_stats(self.course, self.path)
        self._log(f"Lập đường A*: {stats['length_m']:.1f} m, cách vật cản ≥ {stats['min_clearance_m']:.2f} m")
        self.hud = {"mode": "plan"}
        self._hold(1.6, "PLANNING - lập đường tránh vật cản (chấm xanh)")

        g = generate_gait(self.path, self.fps, self.lat, self.x_off)
        n = len(g["t"])
        idxs = sorted(set(np.round(np.arange(0, n, self.speed)).astype(int).tolist() + [n - 1]))
        q_leg = {side: self.data.qpos[self._leg_q[side]].copy() for side in (1, -1)}
        self._log(f"Dáng đi: {g['n_steps']} bước, {g['duration']:.0f} s")
        self._follow = True
        worst_err = 0.0
        for k, i in enumerate(idxs):
            x, y = g["pelvis_xy"][i]
            self._set_base(x, y, float(g["yaw"][i]), float(g["pelvis_z"][i]))
            for side, foot, fyaw in ((1, g["foot_l"][i], g["foot_yaw_l"][i]),
                                     (-1, g["foot_r"][i], g["foot_yaw_r"][i])):
                tgt = np.array([foot[0], foot[1], self.foot_z0 + foot[2]])
                q_leg[side], err = self._leg_ik(side, tgt, float(fyaw), q_leg[side], 300 if k == 0 else 40)
                worst_err = max(worst_err, err)
                self.data.qpos[self._leg_q[side]] = q_leg[side]
            for side in (1, -1):             # tay vung nguoc chan: chan trai truoc -> tay trai sau
                self.data.qpos[self._arm_pitch[side]] = self._arm_pitch0[side] + side * 0.45 * g["arm"][i]
            self.hud = {"mode": "walk", "step": int(g["step"][i]), "steps": g["n_steps"],
                        "dist": float(np.hypot(*(self.course.goal - np.array([x, y])))),
                        "clear": float(self.course.clearance(x, y))}
            self.caption = f"WALKING - bước {self.hud['step']}/{g['n_steps']}"
            self._apply_view(self._walk_view_for(self.base_xy))
            self._frame()
        self._log(f"Đã tới bench (sai số bám chân {worst_err*1000:.1f} mm)")
        self.hud = {"mode": "arrived"}
        self._follow = False
        self._set_base(self.course.goal[0], self.course.goal[1], 0.0)
        self._blend_view(self._view_bench, 1.0)
        self._hold(0.5, "ARRIVED - robot đã tới vị trí trước bench")
        return True

    # ------------------------------------------------------------------ ket thuc
    def finish(self):
        """Ha tay ve tu the dung, dong file video."""
        self._detect = None
        self._move_joints(self._q_stand, 1.0, "Hoàn tất - về tư thế nghỉ")
        self._hold(0.8)
        self._writer.close()
        return self.out_path

    # ------------------------------------------------------------------ ve hinh
    def _log(self, msg: str):
        self.events.append(msg)

    def _snapshot(self, name: str):
        self.caption = "VERIFYING - MHU ghi nhận thao tác"
        if self.snapshots_dir:
            self._frame(save_to=self.snapshots_dir / f"{self.n_frames:04d}_{name}.png")

    def _project(self, p: np.ndarray):
        cid = self.model.camera("head_cam").id
        pos, R = self.data.cam_xpos[cid], self.data.cam_xmat[cid].reshape(3, 3)
        rel = R.T @ (p - pos)
        depth = -rel[2]
        f = (H_CAM / 2) / math.tan(math.radians(self.model.cam_fovy[cid]) / 2)
        return W_CAM / 2 + f * rel[0] / depth, H_CAM / 2 - f * rel[1] / depth

    def _minimap(self, w: int, h: int) -> Image.Image:
        """Ban do nhin tu tren xuong: dai duong, vat can, duong lap (xanh), vi tri + huong robot."""
        c = self.course
        pad = 4
        sc = min((w - 2 * pad) / (c.x_max - c.x_min), (h - 2 * pad) / (2 * c.half_width))

        def pt(x, y):
            return (pad + (x - c.x_min) * sc, h / 2 - y * sc)

        im = Image.new("RGB", (w, h), (24, 26, 32))
        md = ImageDraw.Draw(im)
        md.rectangle([pt(c.x_min, c.half_width), pt(c.x_max, -c.half_width)], fill=(40, 43, 52),
                     outline=(230, 200, 60))
        for o in c.obstacles:
            if o.kind == "circle":
                (cx, cy), r = pt(o.x, o.y), o.size[0] * sc
                md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 115, 25))
            else:
                md.rectangle([pt(o.x - o.size[0], o.y + o.size[1]), pt(o.x + o.size[0], o.y - o.size[1])],
                             fill=(140, 96, 52))
        if self.path is not None:
            md.line([pt(*p) for p in self.path[::5]], fill=(60, 230, 110), width=2)
        gx, gy = pt(*c.goal)
        md.rectangle([gx - 4, gy - 4, gx + 4, gy + 4], outline=(60, 230, 110))
        rx, ry = pt(*self.base_xy)
        md.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=(80, 160, 255))
        md.line([(rx, ry), (rx + 14 * math.cos(self.base_yaw), ry - 14 * math.sin(self.base_yaw))],
                fill=(255, 255, 255), width=2)
        return im

    def _frame(self, save_to: Path | None = None):
        mujoco.mj_forward(self.model, self.data)
        self._main_r.update_scene(self.data, self._main_cam)
        main = Image.fromarray(self._main_r.render())
        self._cam_r.update_scene(self.data, camera="head_cam")
        cam = Image.fromarray(self._cam_r.render())

        if self._detect:
            page, name = self._detect
            pts = [self._project(self.bench.point(u, v)) for u, v in screen_ui.element_corners(page, name)]
            cd = ImageDraw.Draw(cam)
            cd.polygon(pts, outline=(255, 40, 40))
            cd.line(pts + [pts[0]], fill=(255, 40, 40), width=3)
            cd.text((pts[0][0], pts[0][1] - 22), f"OCR: '{name}'", fill=(255, 80, 80), font=_font(18))
        cd = ImageDraw.Draw(cam)
        cd.rectangle((0, 0, 190, 26), fill=(0, 0, 0))
        cd.text((8, 4), "Camera đầu robot", fill="white", font=_font(16))

        canvas = Image.new("RGB", (W_OUT, H_OUT), (16, 18, 24))
        canvas.paste(main, (0, 0))
        canvas.paste(cam, (W_MAIN, 0))
        d = ImageDraw.Draw(canvas)
        x0, y0 = W_MAIN + 14, H_CAM + 10
        d.text((x0, y0), "Unitree G1 - kiểm thử MHU (mô phỏng)", fill=(150, 170, 200), font=_font(15))
        d.text((x0, y0 + 22), self.caption, fill=(255, 210, 90), font=_font(19))
        if self.hud.get("mode") == "walk":
            status = (f"Còn {self.hud['dist']:.1f} m tới bench  |  vật cản gần nhất "
                      f"{self.hud['clear']:.2f} m")
        else:
            err = f"{self.tip_error_mm:.1f} mm" if self.tip_error_mm is not None else "-"
            status = f"Sai số đầu chạm: {err}   |   MHU: {self._ui_key()}"
        d.text((x0, y0 + 50), status, fill=(210, 210, 210), font=_font(15))
        n_log = 2 if self.course is not None else 4
        for i, line in enumerate(self.events[-n_log:]):
            d.text((x0, y0 + 76 + 19 * i), f"• {line}", fill=(170, 200, 170), font=_font(14))
        if self.course is not None:
            mm = self._minimap(W_CAM - 28, H_OUT - (y0 + 76 + 19 * n_log) - 8)
            canvas.paste(mm, (x0, y0 + 76 + 19 * n_log))

        self._writer.append_data(np.asarray(canvas))
        if save_to:
            canvas.save(save_to)
        self.n_frames += 1
