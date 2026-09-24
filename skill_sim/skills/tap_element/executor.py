"""
Executor cho skill TapElement (muc 6.2 va 9 bao cao).

    Input          : target (text | icon | x,y), press_time
    Preconditions  : screen_visible, target_found, robot_at_ready_pose
    Execution      : find target -> map to robot pose -> approach -> touch -> retract
    Postconditions : screen_changed (so sanh anh truoc/sau khi cham)
    Result         : SUCCESS | FAILED (+ ly do loi)
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class TapElementExecutor(BaseSkill):
    id = "skill.tap_element"
    name = "TapElement"
    version = "1.0"

    MAX_TIMEOUT_S = 5

    def execute(self, target: str, press_time_ms: int = 100) -> SkillResult:
        self._cancelled = False
        print(f"  -> execute TapElement(target={target!r}, press_time_ms={press_time_ms})")

        # --- Precondition: target_found (nhan biet man hinh, dai dien camera+OCR) ---
        self._set_state(SkillState.LOCATING)
        found = self.execution_layer.find_element(target)
        if self._cancelled:
            return self._fail("CANCELLED")
        if not found:
            return self._fail("TARGET_NOT_FOUND", {"target": target})

        before = self.execution_layer.snapshot()

        # --- Execution: approach -> touch (dai dien MoveIt2 + ros2_control) ---
        self._set_state(SkillState.APPROACHING)
        self._set_state(SkillState.TOUCHING)
        touched = self.execution_layer.move_and_touch(target, press_time_ms)
        if self._cancelled:
            return self._fail("CANCELLED")

        # --- Postcondition: screen_changed ---
        self._set_state(SkillState.VERIFYING)
        after = self.execution_layer.snapshot()
        changed = before != after

        if touched and changed:
            self._state = SkillState.DONE
            self._result = SkillResult(True, detail={"before": before, "after": after})
            print("    [result] SUCCESS (screen_changed)")
        else:
            self._fail("SCREEN_NOT_CHANGED", {"before": before, "after": after})
        return self._result

    def _fail(self, reason: str, detail: dict | None = None) -> SkillResult:
        self._state = SkillState.DONE
        self._result = SkillResult(False, reason, detail or {})
        print(f"    [result] FAILED: {reason}")
        return self._result
