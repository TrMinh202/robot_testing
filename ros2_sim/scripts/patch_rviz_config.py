#!/usr/bin/env python3
"""
Patch file RViz mac dinh cua ur_moveit_config (ros-humble-ur-moveit-config)
de tu dong hien:
  - ButtonMarkers (MarkerArray tren /button_markers) - cac diem "nut" da
    hieu chuan trong config/button_poses.yaml (xem pose_markers_node.py).
  - MHU Screen (Image tren /mhu_screen) - man hinh MHU gia lap, phat boi
    mock_mhu_node.py (xem screen_render.py).
  - Goc nhin camera mac dinh zoom vao cum diem nut thay vi nhin xa toan canh.

Chay 1 lan luc build image (xem Dockerfile), SAU khi ros-humble-ur-moveit-config
da duoc apt install (can file goc ton tai truoc). Ghi de truc tiep len file
goc trong /opt/ros/humble/share/... -- day la container rieng cua du an nay,
khong anh huong he thong khac.
"""

import sys

import yaml

RVIZ_PATH = "/opt/ros/humble/share/ur_moveit_config/rviz/view_robot.rviz"


def main():
    with open(RVIZ_PATH) as f:
        cfg = yaml.safe_load(f)

    displays = cfg["Visualization Manager"]["Displays"]

    if not any(d.get("Name") == "ButtonMarkers" for d in displays):
        displays.append(
            {
                "Class": "rviz_default_plugins/MarkerArray",
                "Enabled": True,
                "Name": "ButtonMarkers",
                "Namespaces": {},
                "Topic": {
                    "Depth": 5,
                    "Durability Policy": "Transient Local",
                    "Filter size": 10,
                    "History Policy": "Keep Last",
                    "Reliability Policy": "Reliable",
                    "Value": "/button_markers",
                },
                "Value": True,
            }
        )

    if not any(d.get("Name") == "MHU Screen" for d in displays):
        displays.append(
            {
                "Class": "rviz_default_plugins/Image",
                "Enabled": True,
                "Name": "MHU Screen",
                "Topic": {
                    "Depth": 5,
                    "Durability Policy": "Transient Local",
                    "Filter size": 10,
                    "History Policy": "Keep Last",
                    "Reliability Policy": "Reliable",
                    "Value": "/mhu_screen",
                },
                "Value": True,
                "Max Value": 1,
                "Min Value": 0,
                "Median window": 5,
                "Normalize Range": True,
                "Transport Hint": "raw",
                "Unreliable": False,
                "Queue Size": 2,
            }
        )

    cur = cfg["Visualization Manager"]["Views"]["Current"]
    cur["Distance"] = 1.3
    cur["Focal Point"]["X"] = 0.42
    cur["Focal Point"]["Y"] = 0.0
    cur["Focal Point"]["Z"] = 0.35
    cur["Pitch"] = 0.5
    cur["Yaw"] = 0.9

    with open(RVIZ_PATH, "w") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)

    print(f"Da patch {RVIZ_PATH}: {len(displays)} displays.")


if __name__ == "__main__":
    sys.exit(main())
