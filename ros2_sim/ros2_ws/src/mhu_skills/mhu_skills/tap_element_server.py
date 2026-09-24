"""
tap_element_server - Action server cho skill TapElement, chay tren robot that
(hoac UR5e mo phong voi mock hardware) qua MoveIt 2.

Chuoi thuc thi dung muc 8.5: Executor -> ROS 2 Action -> MoveIt 2 -> ros2_control
    - "ROS 2 Action" o day chinh la TapElement.action (mhu_skill_interfaces)
    - "MoveIt 2" duoc goi qua thu vien pymoveit2 (MoveGroupInterface python)
    - "ros2_control" va "Hardware Interface" nam trong ur_moveit_config /
      ur_robot_driver, khong lien quan gi den file nay (dung nguyen tac
      WHAT vs HOW - muc 7)

GHI CHU KIEN TRUC: ban dau da thu gop TapElement + PressHardKey vao MOT node
dung chung MOT MoveIt2 client (dung tinh than muc 8.4: "cac chuc nang dung
chung nen nam trong mot thu vien chung"). Ve mat ly thuyet dung hon va giam
duoc mot nua so lan subscribe /joint_states (~500Hz), nhung khi thu nghiem
thuc te ban gop lien tuc bi treo ngay khi goi move_to_pose that (dung o buoc
goal-accept hoac dung sau khi mot lenh chuyen dong da chay), du da thu tach
callback group (MutuallyExclusive cho MoveIt2, Reentrant cho ActionServer)
va doi RMW sang Cyclone DDS - khong xac dinh duoc nguyen nhan goc trong thoi
gian cho phep. Ban 2-server-doc-lap nay (moi skill 1 tien trinh, tu MoveIt2
rieng) la ban DA KIEM CHUNG chay dung nhieu lan lien tiep (ca kich ban thanh
cong lan kich ban loi), nen duoc giu lam ban chinh. Cai gia phai tra: moi
tien trinh dung ~90-100% mot core do xu ly /joint_states tan so cao bang
Python (chi la van de hieu nang, khong phai loi chuc nang). Neu muon toi uu
tiep, huong nen thu: giam update_rate cua ur5e_update_rate.yaml (mac dinh
500Hz) xuong ~100Hz truoc, thay vi gop node.
"""

import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node

from mhu_skill_interfaces.action import TapElement
from mhu_skill_interfaces.srv import FindElement, GetSnapshot, TapTarget

from mhu_skills.pose_config import get_pose_for_target, get_ready_pose
from pymoveit2 import MoveIt2
from pymoveit2.robots import ur as ur5e_params


class TapElementServer(Node):
    def __init__(self):
        super().__init__("tap_element_server")
        cb_group = ReentrantCallbackGroup()

        self._find_client = self.create_client(FindElement, "mhu/find_element", callback_group=cb_group)
        self._tap_client = self.create_client(TapTarget, "mhu/tap", callback_group=cb_group)
        self._snapshot_client = self.create_client(GetSnapshot, "mhu/snapshot", callback_group=cb_group)

        for client, name in [
            (self._find_client, "mhu/find_element"),
            (self._tap_client, "mhu/tap"),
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
            TapElement,
            "skill/tap_element",
            execute_callback=self._execute,
            goal_callback=self._on_goal,
            cancel_callback=self._on_cancel,
            callback_group=cb_group,
        )
        self.get_logger().info("tap_element_server san sang (skill.tap_element v1.0)")

    def _on_goal(self, goal_request):
        return GoalResponse.ACCEPT

    def _on_cancel(self, goal_handle):
        self.get_logger().info("[cancel] tap_element nhan lenh dung khan cap")
        return CancelResponse.ACCEPT

    def _call(self, client, request, timeout_sec=5.0):
        """
        Cho ket qua bang polling, KHONG goi rclpy.spin_until_future_complete
        o day: node nay da duoc mot MultiThreadedExecutor spin lien tuc trong
        main() (bat buoc de pymoveit2 hoat dong - xem docstring MoveIt2:
        "the node is never spun internally"). Neu spin them mot executor thu
        hai tren CUNG node se tranh chap wait-set va treo.
        """
        future = client.call_async(request)
        deadline = time.monotonic() + timeout_sec
        while not future.done():
            if time.monotonic() > deadline:
                return None
            time.sleep(0.01)
        return future.result()

    def _execute(self, goal_handle):
        target = goal_handle.request.target
        press_time_ms = goal_handle.request.press_time_ms or 100
        result = TapElement.Result()
        feedback = TapElement.Feedback()

        def send_state(state):
            feedback.state = state
            goal_handle.publish_feedback(feedback)
            self.get_logger().info(f"    [feedback] skill.tap_element: {state}")

        self.get_logger().info(f"  -> execute TapElement(target={target!r})")

        # ---- Precondition: target_found (nhan biet man hinh) ----
        send_state("LOCATING")
        found = self._call(self._find_client, FindElement.Request(target=target))
        if found is None or not found.found:
            return self._fail(goal_handle, result, "TARGET_NOT_FOUND")

        pose = get_pose_for_target(target)
        if pose is None:
            return self._fail(goal_handle, result, "NO_CALIBRATED_POSE_FOR_TARGET")
        position, orientation = pose

        before = self._call(self._snapshot_client, GetSnapshot.Request())

        # ---- Execution: approach + touch (MoveIt2 that) ----
        send_state("APPROACHING")
        self._moveit2.move_to_pose(position=position, quat_xyzw=orientation, cartesian=False)
        self._moveit2.wait_until_executed()

        if goal_handle.is_cancel_requested:
            goal_handle.canceled()
            result.success = False
            result.error_reason = "CANCELLED"
            return result

        send_state("TOUCHING")
        tapped = self._call(self._tap_client, TapTarget.Request(target=target))

        ready_pos, ready_ori = get_ready_pose()
        self._moveit2.move_to_pose(position=ready_pos, quat_xyzw=ready_ori, cartesian=False)
        self._moveit2.wait_until_executed()

        # ---- Postcondition: screen_changed ----
        send_state("VERIFYING")
        after = self._call(self._snapshot_client, GetSnapshot.Request())
        changed = (before.popup, before.page) != (after.popup, after.page)

        if tapped is not None and tapped.success and changed:
            result.success = True
            result.error_reason = ""
            goal_handle.succeed()
            self.get_logger().info("    [result] SUCCESS (screen_changed)")
        else:
            result.success = False
            result.error_reason = "SCREEN_NOT_CHANGED"
            goal_handle.abort()
            self.get_logger().info("    [result] FAILED: SCREEN_NOT_CHANGED")
        return result

    def _fail(self, goal_handle, result, reason):
        result.success = False
        result.error_reason = reason
        goal_handle.abort()
        self.get_logger().info(f"    [result] FAILED: {reason}")
        return result


def main(args=None):
    rclpy.init(args=args)
    node = TapElementServer()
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
