"""
mock_mhu_node - ban ROS 2 (service-based) cua VirtualMHU trong ban mo phong
Python thuan (xem skill_sim/execution_layer/virtual_mhu.py).

Node nay dai dien cho "man hinh MHU + phan nhan biet man hinh (camera/OCR)"
o Lop 3 (muc 7). No KHONG lien quan toi chuyen dong tay robot -- viec do do
UR5e + MoveIt 2 dam nhiem trong cac action server (tap_element_server.py,
press_hardkey_server.py). Tach lam hai vi trong he thong that, "man hinh"
(camera + xu ly anh) va "tay robot" (MoveIt2/ros2_control) la hai thanh
phan hoan toan doc lap, chi noi voi nhau qua Execution Layer.
"""

import rclpy
from rclpy.node import Node

from mhu_skill_interfaces.srv import (
    FindElement,
    GetSnapshot,
    PressKey,
    TapTarget,
    TriggerWarning,
)


class MockMHU(Node):
    def __init__(self):
        super().__init__("mock_mhu_node")

        self.popup = ""             # "" nghia la khong co popup, khac "" la ma canh bao
        self.page = "home"          # "home" | "settings"

        self._elements_by_page = {
            "home": {"Cai dat"},
            "settings": {"Canh bao"},
        }

        self.create_service(TriggerWarning, "mhu/trigger_warning", self._on_trigger_warning)
        self.create_service(FindElement, "mhu/find_element", self._on_find_element)
        self.create_service(TapTarget, "mhu/tap", self._on_tap)
        self.create_service(PressKey, "mhu/press_hardkey", self._on_press_hardkey)
        self.create_service(GetSnapshot, "mhu/snapshot", self._on_snapshot)

        self.get_logger().info("mock_mhu_node san sang (popup='', page='home')")

    # ---------------- Bench (ngoai pham vi skill, muc 2.1) ----------------
    def _on_trigger_warning(self, request, response):
        self.popup = request.code
        response.success = True
        self.get_logger().info(f"[BENCH] Kich hoat canh bao: {request.code}")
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
        return response

    def _on_snapshot(self, request, response):
        response.popup = self.popup
        response.page = self.page
        return response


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
