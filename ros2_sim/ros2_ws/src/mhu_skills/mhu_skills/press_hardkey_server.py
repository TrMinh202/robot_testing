"""
press_hardkey_server - Action server cho skill PressHardKey qua MoveIt 2.
Xem tap_element_server.py de biet giai thich chung ve chuoi thuc thi va ve
quyet dinh giu kien truc 2-server-doc-lap (thay vi gop chung, da thu va bi
treo o buoc goi MoveIt2 that - xem ghi chu chi tiet trong tap_element_server.py).
Khac voi TapElement: khong co buoc "target_found" bang camera/OCR, vi phim
cung luon o mot vi tri co dinh (Phuong an A, muc 8.3).
"""

import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node

from mhu_skill_interfaces.action import PressHardKey
from mhu_skill_interfaces.srv import GetSnapshot, PressKey

from mhu_skills.pose_config import get_pose_for_key, get_ready_pose
from pymoveit2 import MoveIt2
from pymoveit2.robots import ur as ur5e_params


class PressHardKeyServer(Node):
    def __init__(self):
        super().__init__("press_hardkey_server")
        cb_group = ReentrantCallbackGroup()

        self._press_client = self.create_client(PressKey, "mhu/press_hardkey", callback_group=cb_group)
        self._snapshot_client = self.create_client(GetSnapshot, "mhu/snapshot", callback_group=cb_group)

        for client, name in [
            (self._press_client, "mhu/press_hardkey"),
            (self._snapshot_client, "mhu/snapshot"),
        ]:
            while not client.wait_for_service(timeout_sec=2.0):
                self.get_logger().info(f"Dang cho service {name}...")

        self._moveit2 = MoveIt2(
            node=self,
            joint_names=ur5e_params.joint_names(),
            base_link_name=ur5e_params.base_link_name(),
            end_effector_name=ur5e_params.end_effector_name(),
            group_name=ur5e_params.MOVE_GROUP_ARM,
            callback_group=cb_group,
        )

        self._server = ActionServer(
            self,
            PressHardKey,
            "skill/press_hardkey",
            execute_callback=self._execute,
            goal_callback=self._on_goal,
            cancel_callback=self._on_cancel,
            callback_group=cb_group,
        )
        self.get_logger().info("press_hardkey_server san sang (skill.press_hardkey v1.0)")

    def _on_goal(self, goal_request):
        return GoalResponse.ACCEPT

    def _on_cancel(self, goal_handle):
        self.get_logger().info("[cancel] press_hardkey nhan lenh dung khan cap")
        return CancelResponse.ACCEPT

    def _call(self, client, request, timeout_sec=5.0):
        """Xem giai thich chi tiet trong tap_element_server.py._call()."""
        future = client.call_async(request)
        deadline = time.monotonic() + timeout_sec
        while not future.done():
            if time.monotonic() > deadline:
                return None
            time.sleep(0.01)
        return future.result()

    def _execute(self, goal_handle):
        key = goal_handle.request.key
        result = PressHardKey.Result()
        feedback = PressHardKey.Feedback()

        def send_state(state):
            feedback.state = state
            goal_handle.publish_feedback(feedback)
            self.get_logger().info(f"    [feedback] skill.press_hardkey: {state}")

        self.get_logger().info(f"  -> execute PressHardKey(key={key!r})")

        pose = get_pose_for_key(key)
        if pose is None:
            result.success = False
            result.error_reason = "NO_CALIBRATED_POSE_FOR_KEY"
            goal_handle.abort()
            return result
        position, orientation = pose

        send_state("LOCATING")
        before = self._call(self._snapshot_client, GetSnapshot.Request())

        send_state("APPROACHING")
        self._moveit2.move_to_pose(position=position, quat_xyzw=orientation, cartesian=False)
        self._moveit2.wait_until_executed()

        if goal_handle.is_cancel_requested:
            goal_handle.canceled()
            result.success = False
            result.error_reason = "CANCELLED"
            return result

        send_state("TOUCHING")
        pressed = self._call(self._press_client, PressKey.Request(key=key))

        ready_pos, ready_ori = get_ready_pose()
        self._moveit2.move_to_pose(position=ready_pos, quat_xyzw=ready_ori, cartesian=False)
        self._moveit2.wait_until_executed()

        send_state("VERIFYING")
        after = self._call(self._snapshot_client, GetSnapshot.Request())
        changed = (before.popup, before.page) != (after.popup, after.page)

        if pressed is not None and pressed.success and changed:
            result.success = True
            result.error_reason = ""
            goal_handle.succeed()
            self.get_logger().info("    [result] SUCCESS (key_registered)")
        else:
            result.success = False
            result.error_reason = "KEY_NOT_REGISTERED"
            goal_handle.abort()
            self.get_logger().info("    [result] FAILED: KEY_NOT_REGISTERED")
        return result


def main(args=None):
    rclpy.init(args=args)
    node = PressHardKeyServer()
    executor = rclpy.executors.MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
