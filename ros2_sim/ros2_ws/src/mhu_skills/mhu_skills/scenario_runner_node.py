"""
scenario_runner_node - ban ROS 2 cua Lop 1 (Scenario Runner, muc 7 & 8.8).

Doc file kich ban .yaml (dinh dang giong het skill_sim/scenarios/*.yaml ban
Python), goi lan luot tung skill qua ROS 2 Action Client, ghi log thoi diem,
dung khi mot skill tra FAILED. File nay KHONG import truc tiep
TapElementServer/PressHardKeyServer -- no chi biet ten action
("skill/tap_element", "skill/press_hardkey") va cac message chuan
(TapElement.action, PressHardKey.action). Them skill moi = them mapping
SKILL_ACTIONS ben duoi + 1 action server moi, khong sua vong lap chinh.

Chay:
    ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=<path>
"""

import datetime
import importlib
import sys
import time

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.action import ActionClient
from rclpy.node import Node

from mhu_skill_interfaces.action import PressHardKey, TapElement
from mhu_skill_interfaces.srv import TriggerWarning

# Registry (muc 8.7) o dang rut gon: id skill -> (action_name, action_type)
SKILL_ACTIONS = {
    "tap_element": ("skill/tap_element", TapElement),
    "press_hardkey": ("skill/press_hardkey", PressHardKey),
}


class ScenarioRunnerNode(Node):
    def __init__(self, scenario_path: str):
        super().__init__("scenario_runner_node")
        self._scenario_path = scenario_path
        self._trigger_client = self.create_client(TriggerWarning, "mhu/trigger_warning")
        self._action_clients = {}
        self._success = True

    def _get_action_client(self, skill_name: str):
        if skill_name not in self._action_clients:
            action_name, action_type = SKILL_ACTIONS[skill_name]
            client = ActionClient(self, action_type, action_name)
            client.wait_for_server(timeout_sec=10.0)
            self._action_clients[skill_name] = client
        return self._action_clients[skill_name]

    def run(self):
        with open(self._scenario_path, "r", encoding="utf-8") as f:
            scenario = yaml.safe_load(f)

        name = scenario.get("scenario", "SCENARIO")
        on_failure = scenario.get("on_failure", "stop_and_report")
        self.get_logger().info(f"=== Chay kich ban: {name} ===")

        for step in scenario.get("steps", []):
            t0 = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]

            if "bench" in step:
                args = step.get("args", {})
                self.get_logger().info(f"[{t0}] BENCH.{step['bench']}({args})")
                if not self._trigger_client.wait_for_service(timeout_sec=5.0):
                    self.get_logger().error("mhu/trigger_warning khong san sang")
                    self._success = False
                    return
                future = self._trigger_client.call_async(TriggerWarning.Request(**args))
                rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
                continue

            if "wait" in step:
                seconds = float(str(step["wait"]).rstrip("s"))
                self.get_logger().info(f"[{t0}] wait {step['wait']}")
                time.sleep(seconds)
                continue

            if "skill" in step:
                skill_name = step["skill"]
                args = step.get("args", {})
                self.get_logger().info(f"[{t0}] skill:{skill_name} {args}")

                client = self._get_action_client(skill_name)
                _, action_type = SKILL_ACTIONS[skill_name]
                goal_msg = action_type.Goal(**args)

                send_future = client.send_goal_async(goal_msg, feedback_callback=self._on_feedback)
                rclpy.spin_until_future_complete(self, send_future)
                goal_handle = send_future.result()

                if not goal_handle.accepted:
                    self.get_logger().error(f"Goal cho {skill_name} bi tu choi")
                    self._success = False
                    if on_failure == "stop_and_report":
                        return
                    continue

                result_future = goal_handle.get_result_async()
                rclpy.spin_until_future_complete(self, result_future)
                result = result_future.result().result

                status = "SUCCESS" if result.success else "FAILED"
                self.get_logger().info(f"    -> {status} ({skill_name})")

                if not result.success:
                    self._success = False
                    self.get_logger().error(
                        f"[!] Skill {skill_name} FAILED: {result.error_reason}"
                    )
                    if on_failure == "stop_and_report":
                        self.get_logger().info(f"=== Kich ban DUNG SOM do loi ({on_failure}) ===")
                        return
                continue

            raise ValueError(f"Buoc kich ban khong hop le: {step}")

        self.get_logger().info(
            f"=== Kich ban KET THUC: {'SUCCESS' if self._success else 'FAILED'} ==="
        )

    def _on_feedback(self, feedback_msg):
        self.get_logger().info(f"    [feedback] {feedback_msg.feedback.state}")


def main(args=None):
    rclpy.init(args=args)

    node = rclpy.create_node("scenario_runner_param_probe")
    node.declare_parameter("scenario_file", "warn_popup_ack.yaml")
    scenario_file = node.get_parameter("scenario_file").get_parameter_value().string_value
    node.destroy_node()

    if not scenario_file.startswith("/"):
        share = get_package_share_directory("mhu_skills")
        scenario_file = f"{share}/scenarios/{scenario_file}"

    runner = ScenarioRunnerNode(scenario_file)
    runner.run()
    exit_code = 0 if runner._success else 1
    runner.destroy_node()
    rclpy.shutdown()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
