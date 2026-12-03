"""
Skill Swipe (muc 5): vuot mo trung tam thong bao, chuyen trang.

    Input          : direction, start, distance
    Postconditions : screen_changed
    Result         : SUCCESS | FAILED (SCREEN_NOT_CHANGED, CANCELLED)
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class SwipeExecutor(BaseSkill):
    id = "skill.swipe"

    def execute(self, direction: str, start: str = "top_edge", distance: str = "full") -> SkillResult:
        self._start(f"Swipe(direction={direction!r}, start={start!r})")

        self._set_state(SkillState.LOCATING)   # xac dinh vung dat ngon tay
        if self._cancelled:
            return self._fail("CANCELLED")

        return self._act_and_verify(
            lambda: self.execution_layer.swipe(direction, start),
            "screen_changed", "SCREEN_NOT_CHANGED")
