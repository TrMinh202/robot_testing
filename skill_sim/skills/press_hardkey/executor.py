"""Skill PressHardKey: nhan phim cung."""
from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState

class PressHardKeyExecutor(BaseSkill):
    id = "skill.press_hardkey"

    def execute(self, key: str) -> SkillResult:
        self._start(f"PressHardKey(key={key!r})")

        self._set_state(SkillState.LOCATING)
        if self._cancelled:
            return self._fail("CANCELLED")

        return self._act_and_verify(
            lambda: self.execution_layer.press_hardkey(key),
            "key_registered", "KEY_NOT_REGISTERED", {"key": key})
