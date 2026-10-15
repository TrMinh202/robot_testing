"""
Sinh quy dao di bo (dong hoc) cho humanoid bam theo mot duong da lap truoc.

Day KHONG phai dieu khien di bo dong luc hoc: khong co can bang, ZMP hay mo
phong ma sat. Cach lam: chia duong thanh chuoi diem dat chan luan phien trai/phai
(buoc dau nua buoc, sau do moi chan tien 2L), ban chan nhac len theo nua sin,
than di theo trung diem hai chan roi lam muot, tay vung nguoc chan. Sau do
HumanoidMHU giai IK hai chan de chan bam dung cac diem dat chan.
"""

import math

import numpy as np

from humanoid_sim.navigation import heading_at


def _smoothstep5(u):
    return u * u * u * (10 - 15 * u + 6 * u * u)          # min-jerk, van toc 0 o hai dau


def _lerp_angle(a, b, u):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + u * d


def _blend(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def generate_gait(path: np.ndarray, fps: int, lat: float, x_off: float, step_len: float = 0.22,
                  t_step: float = 0.55, t_swing: float = 0.45, lift: float = 0.07,
                  z_stand: float = 0.79, z_walk: float = 0.745, t_in: float = 0.7,
                  t_out: float = 0.9) -> dict:
    """lat = nua khoang cach hai chan (m), x_off = lech x cua chan so voi khung chau khi dung."""
    seg = np.hypot(*np.diff(path, axis=0).T)
    s_arr = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(s_arr[-1])
    head = np.unwrap([heading_at(path, i) for i in range(len(path))])

    def pos(s):
        return np.array([np.interp(s, s_arr, path[:, 0]), np.interp(s, s_arr, path[:, 1])])

    def hdg(s):
        return float(np.interp(s, s_arr, head))

    def foot_xy(s, side):                     # side: +1 trai, -1 phai
        h = hdg(s)
        fwd = np.array([math.cos(h), math.sin(h)])
        left = np.array([-math.sin(h), math.cos(h)])
        return pos(s) + side * lat * left + x_off * fwd

    # ---- chuoi buoc: (chan, s_truoc, s_moi) ----
    steps, s_hold = [], {1: 0.0, -1: 0.0}
    k = 0


    while True:
        side = 1 if k % 2 == 0 else -1
        s_new = min((k + 1) * step_len, total)
        steps.append((side, s_hold[side], s_new))
        s_hold[side] = s_new
        k += 1
        if s_hold[1] >= total - 1e-9 and s_hold[-1] >= total - 1e-9:
            break

    t_walk_end = t_in + (len(steps) - 1) * t_step + t_swing
    t_end = t_walk_end + t_out
    n = int(math.ceil(t_end * fps)) + 1
    ts = np.arange(n) / fps

    feet = {1: np.zeros((n, 3)), -1: np.zeros((n, 3))}
    yaws = {1: np.zeros(n), -1: np.zeros(n)}
    sway = np.zeros(n)
    step_idx = np.zeros(n, dtype=int)
    for i, t in enumerate(ts):
        for side in (1, -1):
            p, yaw, z = foot_xy(0.0, side), hdg(0.0), 0.0
            for j, (sd, s0, s1) in enumerate(steps):
                if sd != side:
                    continue
                t0 = t_in + j * t_step
                if t >= t0 + t_swing:
                    p, yaw, z = foot_xy(s1, side), hdg(s1), 0.0
                elif t >= t0:
                    u = (t - t0) / t_swing
                    e = _smoothstep5(u)
                    p = (1 - e) * foot_xy(s0, side) + e * foot_xy(s1, side)
                    yaw = _lerp_angle(hdg(s0), hdg(s1), e)
                    z = lift * math.sin(math.pi * u)
                    sway[i] += -side * 0.035 * math.sin(math.pi * u)   # than nghieng ve chan trụ
                    step_idx[i] = j + 1
                    break
            feet[side][i] = [p[0], p[1], z]
            yaws[side][i] = yaw

    yaw_mid = 0.5 * (yaws[1] + yaws[-1])
    fwd = np.column_stack([np.cos(yaw_mid), np.sin(yaw_mid)])
    left = np.column_stack([-np.sin(yaw_mid), np.cos(yaw_mid)])
    pel_xy = 0.5 * (feet[1][:, :2] + feet[-1][:, :2]) - x_off * fwd + sway[:, None] * left

    # lam muot (trung binh truot 1 buoc) de than khong dung-khung theo tung buoc
    w = max(3, int(t_step * fps) | 1)
    pad = w // 2
    kernel = np.ones(w) / w
    sm = np.column_stack([np.convolve(np.pad(pel_xy[:, c], pad, mode="edge"), kernel, mode="valid")
                          for c in range(2)])
    sm[:, 0] += 0  # (giu nguyen) diem cuoi = diem chan cuoi vi da pad theo canh
    pel_xy = sm

    blend = np.array([min(_blend(t / t_in), _blend((t_end - t) / t_out)) for t in ts])
    bob = 0.006 * np.cos(2 * math.pi * (ts - t_in) / t_step)
    pel_z = z_stand + blend * (z_walk + bob - z_stand)

    # tay vung nguoc chan: chan trai ra truoc -> tay trai ra sau
    rel_l = np.einsum("ij,ij->i", feet[1][:, :2] - pel_xy, fwd)
    rel_r = np.einsum("ij,ij->i", feet[-1][:, :2] - pel_xy, fwd)
    arm = blend * 0.5 * (rel_l - rel_r) / step_len

    return {
        "t": ts, "pelvis_xy": pel_xy, "pelvis_z": pel_z, "yaw": yaw_mid,
        "foot_l": feet[1], "foot_r": feet[-1], "foot_yaw_l": yaws[1], "foot_yaw_r": yaws[-1],
        "arm": arm, "step": step_idx, "n_steps": len(steps), "duration": t_end,
    }
