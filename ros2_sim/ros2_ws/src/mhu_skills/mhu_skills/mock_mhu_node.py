"""
mock_mhu_node - ban ROS 2 (service-based) cua VirtualMHU trong ban mo phong
Python thuan (xem skill_sim/execution_layer/virtual_mhu.py).

Node nay dai dien cho "man hinh MHU + phan nhan biet man hinh (camera/OCR)"
o Lop 3 (muc 7). No KHONG lien quan toi chuyen dong tay robot -- viec do do
UR5e + MoveIt 2 dam nhiem trong cac action server (tap_element_server.py,
press_hardkey_server.py). Tach lam hai vi trong he thong that, "man hinh"
(camera + xu ly anh) va "tay robot" (MoveIt2/ros2_control) la hai thanh
phan hoan toan doc lap, chi noi voi nhau qua Execution Layer.

Ngoai cac service, node con PHAT ANH man hinh len topic /mhu_screen moi
khi trang thai doi (xem screen_render.py) -- dai dien cho moi truong
"man hinh du phong" o buoc 6 (muc 8.6), de xem duoc trong RViz cung luc
voi robot di chuyen.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSProfile
from sensor_msgs.msg import Image as RosImage

from mhu_skill_interfaces.srv import (
    FindElement,
    GetSnapshot,
    PressKey,
    TapTarget,
    TriggerWarning,
)

from mhu_skills.screen_render import HEIGHT, WIDTH, image_to_rgb_bytes, render_screen


class MockMHU(Node):
    def __init__(self):
        super().__init__("mock_mhu_node")

        self.popup = ""             # "" nghia la khong co popup, khac "" la ma canh bao
        self.page = "home"          # "home" | "settings"
        self.notification_history = []

        self._elements_by_page = {
            "home": {"Cai dat"},
            "settings": {"Canh bao"},
        }

        self.create_service(TriggerWarning, "mhu/trigger_warning", self._on_trigger_warning)
        self.create_service(FindElement, "mhu/find_element", self._on_find_element)
        self.create_service(TapTarget, "mhu/tap", self._on_tap)
        self.create_service(PressKey, "mhu/press_hardkey", self._on_press_hardkey)
        self.create_service(GetSnapshot, "mhu/snapshot", self._on_snapshot)

        # Transient local: RViz mo "Image" display sau khi node da chay van
        # thay duoc khung hinh gan nhat ngay, khong phai doi lan doi trang thai ke tiep.
        screen_qos = QoSProfile(depth=1, durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)
        self._screen_pub = self.create_publisher(RosImage, "mhu_screen", screen_qos)
        self._publish_screen()

        self.get_logger().info("mock_mhu_node san sang (popup='', page='home')")

    # ---------------- Bench (ngoai pham vi skill, muc 2.1) ----------------
    def _on_trigger_warning(self, request, response):
        self.popup = request.code
        self.notification_history.append(request.code)
        response.success = True
        self.get_logger().info(f"[BENCH] Kich hoat canh bao: {request.code}")
        self._publish_screen()
        return response

    # ---------------- Nhan biet man hinh (dai dien camera+OCR) ----------------
    def _on_find_element(self, request, response):
        target = request.target
        if target.startswith("popup:"):
            code = target.split(":", 1)[1]
            response.found = self.popup == code
        elif target == "popup":
            response.found = self.popup != ""
        elif target == "HOME":
            response.found = True  # phim cung luon "thay" duoc
        elif target == "OK":
            response.found = self.popup != ""
        else:
            response.found = target in self._elements_by_page.get(self.page, set())
        return response

    def _on_tap(self, request, response):
        target = request.target
        if target == "OK" and self.popup:
            self.popup = ""
            self.get_logger().info("[MHU] Popup da dong.")
            response.success = True
        elif target == "Cai dat":
            self.page = "settings"
            self.get_logger().info("[MHU] Chuyen sang trang Cai dat.")
            response.success = True
        elif target == "Canh bao":
            self.page = "canh_bao_detail"
            self.get_logger().info("[MHU] Mo muc Canh bao trong Cai dat.")
            response.success = True
        else:
            response.success = False
        if response.success:
            self._publish_screen()
        return response

    def _on_press_hardkey(self, request, response):
        key = request.key
        if key == "HOME":
            self.page = "home"
            self.get_logger().info("[MHU] Da nhan HOME, quay ve man hinh chinh.")
            response.success = True
        elif key == "BACK" and self.page in ("settings", "canh_bao_detail"):
            self.page = "settings" if self.page == "canh_bao_detail" else "home"
            self.get_logger().info("[MHU] Da nhan BACK.")
            response.success = True
        else:
            response.success = False
        if response.success:
            self._publish_screen()
        return response

    def _on_snapshot(self, request, response):
        response.popup = self.popup
        response.page = self.page
        return response

    # ---------------- Phat anh man hinh (muc 8.6: "man hinh du phong") ----------------
    def _publish_screen(self):
        img = render_screen(self.popup, self.page, self.notification_history)
        msg = RosImage()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "mhu_screen"
        msg.height = HEIGHT
        msg.width = WIDTH
        msg.encoding = "rgb8"
        msg.is_bigendian = 0
        msg.step = WIDTH * 3
        msg.data = image_to_rgb_bytes(img)
        self._screen_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = MockMHU()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
