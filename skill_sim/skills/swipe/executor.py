"""Skill Swipe: vuot man hinh."""
from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState

class SwipeExecutor(BaseSkill):
    id = "skill.swipe"

    def execute(self, direction: str, start: str = "top_edge", distance: str = "full") -> SkillResult:
        self._start(f"Swipe(direction={direction!r}, start={start!r})")

        self._set_state(SkillState.LOCATING)
        if self._cancelled:
            return self._fail("CANCELLED")

        return self._act_and_verify(
            lambda: self.execution_layer.swipe(direction, start),
            "screen_changed", "SCREEN_NOT_CHANGED")
