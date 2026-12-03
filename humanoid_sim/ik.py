"""
Dong hoc nguoc (damped least squares) cho canh tay phai va hai chan.

Ca hai bo giai tinh tren `scratch` (MjData nhap), khong lam doi trang thai that cua robot.
side: +1 = chan trai, -1 = chan phai.
"""

import math

import mujoco
import numpy as np

from humanoid_sim.robot_config import ARM_REF, CONE, LEG_JOINTS, LEG_SEED, RIGHT_ARM

DAMPING = 0.05


def _joint_info(model, names):
    """Chi so qpos, chi so dof va gioi han (lo, hi) cua mot chuoi khop."""
    qadr = np.array([model.joint(n).qposadr[0] for n in names])
    dadr = np.array([model.joint(n).dofadr[0] for n in names])
    limits = model.jnt_range[[model.joint(n).id for n in names]].T
    return qadr, dadr, limits


def _dls_step(J, error, q, q_ref, ref_gain, max_step, limits):
    """Mot buoc DLS, keo them ve q_ref trong khong gian null."""
    Jp = J.T @ np.linalg.inv(J @ J.T + DAMPING**2 * np.eye(6))
    dq = Jp @ error + (np.eye(len(q)) - Jp @ J) @ (ref_gain * (q_ref - q))
    n = np.linalg.norm(dq)
    if n > max_step:
        dq *= max_step / n
    return np.clip(q + dq, *limits)


class ArmIK:
    def __init__(self, model, scratch):
        self.model, self.scratch = model, scratch
        self.tip = model.site("right_fingertip").id
        self.qadr, self.dadr, self.limits = _joint_info(model, RIGHT_ARM)

    def solve(self, data, target, q_init, iters: int = 800, tol: float = 2e-4):
        """Dau stylus toi `target`, truc stylus huong +x. Tra ve (q, sai so vi tri m)."""
        m, d = self.model, self.scratch
        d.qpos[:] = data.qpos
        q = np.clip(q_init.copy(), *self.limits)
        w_rot = 0.4
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        ep = np.zeros(3)
        for _ in range(iters):
            d.qpos[self.qadr] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            ep = target - d.site_xpos[self.tip]
            ex = d.site_xmat[self.tip].reshape(3, 3)[:, 0]
            angle = math.acos(float(np.clip(ex[0], -1.0, 1.0)))   # lech so voi phap tuyen man hinh
            er = np.zeros(3)
            if angle > CONE:
                axis = np.cross(ex, [1.0, 0.0, 0.0])
                er = axis / (np.linalg.norm(axis) + 1e-12) * max(0.0, angle - CONE)
            if np.linalg.norm(ep) < tol and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, d, jacp, jacr, self.tip)
            J = np.vstack([jacp[:, self.dadr], w_rot * jacr[:, self.dadr]])
            error = np.concatenate([ep, w_rot * er])
            q = _dls_step(J, error, q, ARM_REF, 0.1, 0.15, self.limits)
        return q, float(np.linalg.norm(ep))


class LegIK:
    def __init__(self, model, data, scratch):
        """`data` phai dang o tu the dung (dung lam chuan huong ban chan va vi tri hai chan)."""
        self.model, self.scratch = model, scratch
        self.qadr, self.dadr, self.limits, self.site, self.R0, foot0 = {}, {}, {}, {}, {}, {}
        for side, name in ((1, "left"), (-1, "right")):
            names = [f"{name}_{j}_joint" for j in LEG_JOINTS]
            self.qadr[side], self.dadr[side], self.limits[side] = _joint_info(model, names)
            self.site[side] = model.site(f"{name}_foot").id
            self.R0[side] = data.site_xmat[self.site[side]].reshape(3, 3).copy()
            foot0[side] = data.site_xpos[self.site[side]].copy() - data.qpos[:3] * np.array([1, 1, 0])
        self.half_stance = 0.5 * (foot0[1][1] - foot0[-1][1])   # nua khoang cach hai chan
        self.x_offset = float(foot0[1][0])                      # lech x cua chan so voi chau
        self.foot_z0 = float(foot0[1][2])                       # do cao site chan khi dung

    def solve(self, data, side, target, yaw, q_init, iters: int):
        """Ban chan toi `target`, nam phang va quay theo `yaw`. Tra ve (q, sai so m).

        Chan duoi thang la diem ky di: neu khong hoi tu tu q_init thi thu lai tu LEG_SEED."""
        q, err = self._solve_from(data, side, target, yaw, q_init, iters)
        if err > 0.004:
            q2, err2 = self._solve_from(data, side, target, yaw, LEG_SEED, max(iters, 200))
            if err2 < err:
                q, err = q2, err2
        return q, err

    def _solve_from(self, data, side, target, yaw, q_init, iters):
        m, d = self.model, self.scratch
        d.qpos[:] = data.qpos
        q = np.clip(q_init.copy(), *self.limits[side])
        c, s = math.cos(yaw), math.sin(yaw)
        R_des = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ self.R0[side]
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        site, dofs = self.site[side], self.dadr[side]
        err = 0.0
        for _ in range(iters):
            d.qpos[self.qadr[side]] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            ep = target - d.site_xpos[site]
            R = d.site_xmat[site].reshape(3, 3)
            er = 0.5 * sum(np.cross(R[:, i], R_des[:, i]) for i in range(3))
            err = float(np.linalg.norm(ep))
            if err < 1e-4 and np.linalg.norm(er) < 1e-3:
                break
            mujoco.mj_jacSite(m, d, jacp, jacr, site)
            J = np.vstack([jacp[:, dofs], jacr[:, dofs]])
            q = _dls_step(J, np.concatenate([ep, er]), q, LEG_SEED, 0.2, 0.1, self.limits[side])
        return q, err
