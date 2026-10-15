"""
Dung canh mo phong: robot humanoid Unitree G1 (mo hinh MuJoCo Menagerie) dung
truoc bench co man hinh MHU + phim cung HOME/BACK.

Them len mo hinh G1 goc (khong sua file goc):
  - "dau chạm dẫn điện" (stylus) gan o co tay phai -> site `right_fingertip`
  - camera `head_cam` tren than (dai dien camera quan sat MHU, Lop 3 muc 7)
  - bench: khung MHU, 5 tam anh giao dien (moi trang 1 tam, bat/tat bang alpha),
    2 phim cung, tru do, san
"""

from pathlib import Path

import mujoco
import numpy as np

from humanoid_sim import screen_ui
from humanoid_sim.fetch_model import ensure_model

TIP_LOCAL = np.array([0.19, 0.0, 0.0])      # dau stylus trong he toa do co tay (m)
RIGHT_ARM = [
    "right_shoulder_pitch_joint", "right_shoulder_roll_joint", "right_shoulder_yaw_joint",
    "right_elbow_joint", "right_wrist_roll_joint", "right_wrist_pitch_joint",
    "right_wrist_yaw_joint",
]
HARDKEYS = {"HOME": -0.045, "BACK": 0.045}   # vi tri u (m) cua phim, ngay duoi man hinh
KEY_V = -0.125                               # v (m) cua hang phim so voi tam man hinh


class Bench:
    """Hinh hoc cua bench, dung chung cho dung canh va cho logic cham."""

    def __init__(self, distance: float = 0.42, y: float = -0.10, z: float = 1.02):
        self.x, self.y, self.z = distance, y, z      # x = be mat man hinh; (y, z) = tam man hinh

    def point(self, u: float, v: float, depth: float = 0.0) -> np.ndarray:
        """(u,v) tren man hinh -> toa do the gioi; depth > 0 = lui ve phia robot."""
        return np.array([self.x - depth, self.y - u, self.z + v])


def build_model(bench: Bench, work_dir: Path, course=None, path=None) -> mujoco.MjModel:
    g1_dir = ensure_model()
    spec = mujoco.MjSpec.from_file(str(g1_dir / "g1.xml"))
    spec.visual.global_.offwidth = 1280
    spec.visual.global_.offheight = 720
    spec.visual.headlight.ambient = [0.45, 0.45, 0.45]
    spec.visual.headlight.diffuse = [0.6, 0.6, 0.6]
    spec.visual.quality.offsamples = 8

    world = spec.worldbody
    box = mujoco.mjtGeom.mjGEOM_BOX
    sphere = mujoco.mjtGeom.mjGEOM_SPHERE
    cyl = mujoco.mjtGeom.mjGEOM_CYLINDER

    def solid(name, gtype, pos, size, rgba, parent=None, **kw):
        g = (parent or world).add_geom(name=name, type=gtype, pos=pos, size=size, rgba=rgba,
                                       contype=0, conaffinity=0, **kw)
        return g

    # ---- troi ----
    spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX,
                     builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT, rgb1=[0.35, 0.45, 0.6],
                     rgb2=[0.05, 0.06, 0.09], width=512, height=512)

    # ---- san ----
    tex = spec.add_texture(name="floor_tex", type=mujoco.mjtTexture.mjTEXTURE_2D,
                           builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER, rgb1=[0.22, 0.25, 0.30],
                           rgb2=[0.30, 0.34, 0.40], width=256, height=256)
    mat = spec.add_material(name="floor_mat", texrepeat=[28, 12], reflectance=0.0)
    mat.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "floor_tex"
    world.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, pos=[-4, 0, 0], size=[14, 6, 0.1],
                   material="floor_mat", contype=0, conaffinity=0)

    # ---- khung MHU + tru do ----
    bx = bench.x + 0.014
    solid("mhu_bezel", box, [bx, bench.y, bench.z - 0.025], [0.014, 0.18, 0.125], [0.08, 0.08, 0.1, 1])
    post_top = bench.z - 0.15
    solid("mhu_post", box, [bench.x + 0.05, bench.y, post_top / 2], [0.025, 0.05, post_top / 2],
          [0.45, 0.47, 0.5, 1])
    solid("mhu_base", box, [bench.x + 0.05, bench.y, 0.01], [0.16, 0.2, 0.01], [0.35, 0.37, 0.4, 1])

    # ---- phim cung ----
    for key, u in HARDKEYS.items():
        p = bench.point(u, KEY_V, depth=-0.0)
        solid(f"key_{key}", box, [p[0] - 0.004, p[1], p[2]], [0.006, 0.026, 0.014], [0.55, 0.57, 0.6, 1])

    # ---- 5 tam anh giao dien (moi trang 1 tam, chi 1 tam hien) ----
    images = screen_ui.write_page_images(work_dir)
    for i, (page, img_path) in enumerate(images.items()):
        spec.add_texture(name=f"tex_{page}", type=mujoco.mjtTexture.mjTEXTURE_2D, file=str(img_path))
        m = spec.add_material(name=f"mat_{page}", emission=1.0, specular=0.0, shininess=0.0)
        m.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = f"tex_{page}"
        # plane: phap tuyen cuc bo +z -> quay de huong ve -x (phia robot)
        world.add_geom(name=f"screen_{page}", type=mujoco.mjtGeom.mjGEOM_PLANE,
                       pos=[bench.x - 0.0004 * i, bench.y, bench.z],
                       quat=[0.5, 0.5, -0.5, -0.5],
                       size=[screen_ui.SCREEN_W / 2, screen_ui.SCREEN_H / 2, 0.01],
                       material=f"mat_{page}", rgba=[1, 1, 1, 0], contype=0, conaffinity=0)

    # ---- dau cham dan dien o co tay phai ----
    wrist = spec.body("right_wrist_yaw_link")
    wrist.add_site(name="right_fingertip", pos=TIP_LOCAL.tolist(), size=[0.004, 0, 0],
                   rgba=[1, 0.4, 0, 1])
    solid("stylus_pin", cyl, [0.17, 0, 0], [0.004, 0.02, 0], [0.9, 0.55, 0.1, 1], parent=wrist,
          quat=[0.7071, 0, 0.7071, 0])
    solid("stylus_tip", sphere, TIP_LOCAL.tolist(), [0.005, 0, 0], [1, 0.3, 0, 1], parent=wrist)

    if course is not None:
        _add_course(solid, course, path)

    # ---- camera dau ----
    spec.body("torso_link").add_camera(name="head_cam", pos=[0.08, 0, 0.42],
                                      xyaxes=[0, -1, 0, 0.45, 0, 1], fovy=62)

    return spec.compile()


def _add_course(solid, course, path):
    """Dai duong di: be mat dai, hai thanh chan, vach xuat phat/dich, vat can, cham danh dau duong di."""
    box = mujoco.mjtGeom.mjGEOM_BOX
    cyl = mujoco.mjtGeom.mjGEOM_CYLINDER
    cx = 0.5 * (course.x_min + course.x_max)
    hl = 0.5 * (course.x_max - course.x_min)
    hw = course.half_width
    solid("lane", box, [cx, 0, 0.001], [hl, hw, 0.001], [0.16, 0.17, 0.2, 1])
    for sgn in (1, -1):
        solid(f"rail_{sgn}", box, [cx, sgn * (hw + 0.02), 0.03], [hl, 0.02, 0.03], [0.95, 0.8, 0.1, 1])
    solid("line_start", box, [course.start[0] - 0.4, 0, 0.002], [0.03, hw, 0.001], [0.9, 0.9, 0.9, 1])
    solid("line_goal", box, [course.goal[0] + 0.25, 0, 0.002], [0.03, hw, 0.001], [0.2, 0.9, 0.4, 1])
    for i, o in enumerate(course.obstacles):
        if o.kind == "circle":
            solid(f"obs_{i}", cyl, [o.x, o.y, 0.25], [o.size[0], 0.25, 0], [1.0, 0.45, 0.1, 1])
            solid(f"obs_{i}_band", cyl, [o.x, o.y, 0.33], [o.size[0] + 0.003, 0.03, 0], [1, 1, 1, 1])
        else:
            solid(f"obs_{i}", box, [o.x, o.y, 0.2], [o.size[0], o.size[1], 0.2], [0.55, 0.38, 0.2, 1])
    if path is not None:
        for i in range(0, len(path), 12):                    # 12 * 2cm = 24cm
            solid(f"wp_{i}", cyl, [path[i][0], path[i][1], 0.004], [0.025, 0.002, 0], [0.2, 0.95, 0.4, 1])
