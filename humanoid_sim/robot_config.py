"""Thong so rieng cua robot (Unitree G1). Doi robot thi sua o day."""
import math
import numpy as np
from humanoid_sim.fetch_model import ensure_model

def model_path():
    return ensure_model() / "g1.xml"

# ---- ten khop / link trong mo hinh ----
RIGHT_ARM = [f"right_{j}_joint" for j in
             ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow",
              "wrist_roll", "wrist_pitch", "wrist_yaw")]
LEG_JOINTS = ("hip_pitch", "hip_roll", "hip_yaw", "knee", "ankle_pitch", "ankle_roll")
WRIST_LINK = "right_wrist_yaw_link"
TORSO_LINK = "torso_link"
STAND_KEYFRAME = "stand"

# ---- hinh hoc ----
TIP_LOCAL = np.array([0.19, 0.0, 0.0])  # dau stylus so voi co tay (m)
PELVIS_HEIGHT = 0.79

# ---- tu the tham chieu cho IK ----
ARM_REF = np.array([-0.4, -0.1, 0.0, 0.3, 0.0, -0.4, 0.0])
LEG_SEED = np.array([-0.3, 0.0, 0.0, 0.6, -0.3, 0.0])

# ---- thao tac cham ----
TOUCH_DEPTH = 0.005  # ban kinh dau cham (m)
PRE_DEPTH = 0.10  # diem tiep can (m)
REACH_TOL = 0.004  # sai so cham toi da (m)
CONE = math.radians(35)
