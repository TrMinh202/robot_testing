"""
pose_markers_node - phat MarkerArray de HIEN THI truc quan trong RViz cac
diem "nut" da hieu chuan trong config/button_poses.yaml (muc 8.5 bao cao:
"hieu chuan man hinh-robot"). Moi diem ve mot qua cau + chu ten ben tren, de
xac nhan bang mat thuong robot co cham dung vi tri hay khong khi chay
kich ban (khong anh huong logic skill - chi phuc vu quan sat/demo).

Mau: nut man hinh (buttons) = mau xanh duong; phim cung (hardkeys) = mau
cam; vi tri san sang (ready_pose) = mau xam.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSProfile
from geometry_msgs.msg import Point
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker, MarkerArray

from mhu_skills.pose_config import load_pose_config


def _color(r, g, b, a=1.0):
    c = ColorRGBA()
    c.r, c.g, c.b, c.a = r, g, b, a
    return c


class PoseMarkersNode(Node):
    def __init__(self):
        super().__init__("pose_markers_node")
        qos = QoSProfile(depth=1, durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)
        self._pub = self.create_publisher(MarkerArray, "button_markers", qos)
        self._timer = self.create_timer(1.0, self._publish_once)
        self._published = False

    def _publish_once(self):
        # Chi can publish 1 lan that (transient local giu lai cho RViz moi
        # ket noi sau), nhung phat lai vai lan dau de chac chan RViz kip
        # nhan trong luc dang khoi dong.
        cfg = load_pose_config()
        markers = MarkerArray()
        idx = 0

        def add(name, position, color, label_color):
            nonlocal idx
            sphere = Marker()
            sphere.header.frame_id = "base_link"
            sphere.ns = "button_points"
            sphere.id = idx
            idx += 1
            sphere.type = Marker.SPHERE
            sphere.action = Marker.ADD
            sphere.pose.position = Point(x=position[0], y=position[1], z=position[2])
            sphere.pose.orientation.w = 1.0
            sphere.scale.x = sphere.scale.y = sphere.scale.z = 0.04
            sphere.color = color
            markers.markers.append(sphere)

            text = Marker()
            text.header.frame_id = "base_link"
            text.ns = "button_labels"
            text.id = idx
            idx += 1
            text.type = Marker.TEXT_VIEW_FACING
            text.action = Marker.ADD
            text.pose.position = Point(x=position[0], y=position[1], z=position[2] + 0.06)
            text.pose.orientation.w = 1.0
            text.scale.z = 0.035
            text.color = label_color
            text.text = name
            markers.markers.append(text)

        for name, entry in cfg.get("buttons", {}).items():
            add(f'"{name}"', entry["position"], _color(0.2, 0.5, 1.0), _color(1.0, 1.0, 1.0))
        for name, entry in cfg.get("hardkeys", {}).items():
            add(f"[{name}]", entry["position"], _color(1.0, 0.55, 0.0), _color(1.0, 1.0, 1.0))
        ready = cfg.get("ready_pose")
        if ready:
            add("(ready)", ready["position"], _color(0.6, 0.6, 0.6, 0.6), _color(0.8, 0.8, 0.8))

        self._pub.publish(markers)
        self.get_logger().info(f"Da phat {len(markers.markers)//2} diem marker (button_markers)")


def main(args=None):
    rclpy.init(args=args)
    node = PoseMarkersNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
