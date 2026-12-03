"""
Skill TapElement (muc 6.2 va 9 bao cao).

    Input          : target (text | icon | x,y), press_time_ms
    Preconditions  : screen_visible, target_found, robot_ready
    Postconditions : screen_changed
    Result         : SUCCESS | FAILED (TARGET_NOT_FOUND, SCREEN_NOT_CHANGED, CANCELLED)
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class TapElementExecutor(BaseSkill):
    id = "skill.tap_element"

    def execute(self, target: str, press_time_ms: int = 100) -> SkillResult:
        self._start(f"TapElement(target={target!r}, press_time_ms={press_time_ms})")

        self._set_state(SkillState.LOCATING)
        found = self.execution_layer.find_element(target)
        if self._cancelled:
            return self._fail("CANCELLED")
        if not found:
            return self._fail("TARGET_NOT_FOUND", {"target": target})

        return self._act_and_verify(
            lambda: self.execution_layer.move_and_touch(target, press_time_ms),
            "screen_changed", "SCREEN_NOT_CHANGED")
