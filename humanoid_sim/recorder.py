"""
Render canh MuJoCo + ve bang thong tin + ghi video MP4. Chi lo hien thi, khong dieu khien robot.
"""

import math
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw

from humanoid_sim.screen_ui import load_font

W_MAIN, H_MAIN = 720, 544
W_CAM, H_CAM = 480, 300
W_OUT, H_OUT = W_MAIN + W_CAM, H_MAIN


class Recorder:
    def __init__(self, model, data, out_path: Path, fps: int):
        self.model, self.data = model, data
        self._main_r = mujoco.Renderer(model, H_MAIN, W_MAIN)
        self._cam_r = mujoco.Renderer(model, H_CAM, W_CAM)
        for renderer, shadow in ((self._main_r, True), (self._cam_r, False)):
            renderer.scene.flags[mujoco.mjtRndFlag.mjRND_REFLECTION] = False   # nhanh hon ~4 lan
            renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = shadow
        self._cam = mujoco.MjvCamera()
        self._writer = imageio.get_writer(str(out_path), fps=fps, codec="libx264", quality=8,
                                          macro_block_size=16)
        self.n_frames = 0

    # ---- goc nhin chinh ----
    def set_view(self, view: dict):
        c = self._cam
        c.lookat[:] = view["lookat"]
        c.distance, c.azimuth, c.elevation = view["distance"], view["azimuth"], view["elevation"]

    def get_view(self) -> dict:
        c = self._cam
        return dict(lookat=c.lookat.copy(), distance=c.distance, azimuth=c.azimuth, elevation=c.elevation)

    def close(self):
        self._writer.close()

    # ---- mot khung hinh ----
    def frame(self, caption: str, status: str, events: list, detection=None, minimap=None,
              save_to: Path | None = None):
        """detection = (4 diem 3D, nhan); minimap = (course, path, xy, yaw)."""
        mujoco.mj_forward(self.model, self.data)
        self._main_r.update_scene(self.data, self._cam)
        main = Image.fromarray(self._main_r.render())
        self._cam_r.update_scene(self.data, camera="head_cam")
        cam = Image.fromarray(self._cam_r.render())
        self._draw_camera_overlay(ImageDraw.Draw(cam), detection)

        canvas = Image.new("RGB", (W_OUT, H_OUT), (16, 18, 24))
        canvas.paste(main, (0, 0))
        canvas.paste(cam, (W_MAIN, 0))
        d = ImageDraw.Draw(canvas)
        x0, y0 = W_MAIN + 14, H_CAM + 10
        d.text((x0, y0), "Unitree G1 - kiểm thử MHU (mô phỏng)", fill=(150, 170, 200), font=load_font(15))
        d.text((x0, y0 + 22), caption, fill=(255, 210, 90), font=load_font(19))
        d.text((x0, y0 + 50), status, fill=(210, 210, 210), font=load_font(15))
        n_log = 2 if minimap else 4
        for i, line in enumerate(events[-n_log:]):
            d.text((x0, y0 + 76 + 19 * i), f"• {line}", fill=(170, 200, 170), font=load_font(14))
        if minimap:
            top = y0 + 76 + 19 * n_log
            canvas.paste(_draw_minimap(W_CAM - 28, H_OUT - top - 8, *minimap), (x0, top))

        self._writer.append_data(np.asarray(canvas))
        if save_to:
            canvas.save(save_to)
        self.n_frames += 1

    def _draw_camera_overlay(self, d, detection):
        if detection:
            corners, label = detection
            pts = [self._project(p) for p in corners]
            d.polygon(pts, outline=(255, 40, 40))
            d.line(pts + [pts[0]], fill=(255, 40, 40), width=3)
            d.text((pts[0][0], pts[0][1] - 22), label, fill=(255, 80, 80), font=load_font(18))
        d.rectangle((0, 0, 190, 26), fill=(0, 0, 0))
        d.text((8, 4), "Camera đầu robot", fill="white", font=load_font(16))

    def _project(self, p: np.ndarray):
        """Diem 3D -> pixel tren anh camera dau."""
        cid = self.model.camera("head_cam").id
        pos, R = self.data.cam_xpos[cid], self.data.cam_xmat[cid].reshape(3, 3)
        rel = R.T @ (p - pos)
        depth = -rel[2]
        f = (H_CAM / 2) / math.tan(math.radians(self.model.cam_fovy[cid]) / 2)
        return W_CAM / 2 + f * rel[0] / depth, H_CAM / 2 - f * rel[1] / depth


def _draw_minimap(w: int, h: int, course, path, xy, yaw) -> Image.Image:
    """Ban do nhin tu tren: dai duong, vat can, duong lap (xanh), vi tri va huong robot."""
    pad = 4
    scale = min((w - 2 * pad) / (course.x_max - course.x_min), (h - 2 * pad) / (2 * course.half_width))

    def pt(x, y):
        return (pad + (x - course.x_min) * scale, h / 2 - y * scale)

    im = Image.new("RGB", (w, h), (24, 26, 32))
    d = ImageDraw.Draw(im)
    d.rectangle([pt(course.x_min, course.half_width), pt(course.x_max, -course.half_width)],
                fill=(40, 43, 52), outline=(230, 200, 60))
    for o in course.obstacles:
        if o.kind == "circle":
            (cx, cy), r = pt(o.x, o.y), o.size[0] * scale
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 115, 25))
        else:
            d.rectangle([pt(o.x - o.size[0], o.y + o.size[1]), pt(o.x + o.size[0], o.y - o.size[1])],
                        fill=(140, 96, 52))
    if path is not None:
        d.line([pt(*p) for p in path[::5]], fill=(60, 230, 110), width=2)
    gx, gy = pt(*course.goal)
    d.rectangle([gx - 4, gy - 4, gx + 4, gy + 4], outline=(60, 230, 110))
    rx, ry = pt(*xy)
    d.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=(80, 160, 255))
    d.line([(rx, ry), (rx + 14 * math.cos(yaw), ry - 14 * math.sin(yaw))], fill=(255, 255, 255), width=2)
    return im
