"""Nap config/button_poses.yaml (hieu chuan man hinh-robot, muc 8.5)."""

import os

import yaml
from ament_index_python.packages import get_package_share_directory


def load_pose_config():
    share = get_package_share_directory("mhu_skills")
    path = os.path.join(share, "config", "button_poses.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_pose_for_target(target: str):
    """Tra ve (position, orientation) cho mot target dang la nut man hinh."""
    cfg = load_pose_config()
    entry = cfg.get("buttons", {}).get(target)
    if entry is None:
        return None
    return entry["position"], entry["orientation"]


def get_pose_for_key(key: str):
    """Tra ve (position, orientation) cho mot target dang la phim cung."""
    cfg = load_pose_config()
    entry = cfg.get("hardkeys", {}).get(key)
    if entry is None:
        return None
    return entry["position"], entry["orientation"]


def get_ready_pose():
    cfg = load_pose_config()
    entry = cfg["ready_pose"]
    return entry["position"], entry["orientation"]
