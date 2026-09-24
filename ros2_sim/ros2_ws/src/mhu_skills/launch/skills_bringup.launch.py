"""
Bat mock_mhu_node + 2 skill action server (tap_element, press_hardkey).

Gia dinh UR5e MoveIt 2 (move_group + RViz + ros2_control mock hardware) DA
duoc bat truoc do bang:
    ros2 launch ur_robot_driver ur_control.launch.py ur_type:=ur5e \
        robot_ip:=0.0.0.0 use_fake_hardware:=true
    ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur5e \
        use_mock_hardware:=true launch_rviz:=true

(hoac dung script scripts/start_stack.sh de lam ca 3 buoc theo dung thu tu)

Chay file nay o mot terminal khac trong CUNG container:
    ros2 launch mhu_skills skills_bringup.launch.py
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription(
        [
            Node(package="mhu_skills", executable="mock_mhu_node", name="mock_mhu_node", output="screen"),
            Node(package="mhu_skills", executable="tap_element_server", name="tap_element_server", output="screen"),
            Node(package="mhu_skills", executable="press_hardkey_server", name="press_hardkey_server", output="screen"),
            # Chi de quan sat/demo: ve cac diem "nut" da hieu chuan trong RViz
            # (muc 8.5), khong lien quan logic skill.
            Node(package="mhu_skills", executable="pose_markers_node", name="pose_markers_node", output="screen"),
        ]
    )
