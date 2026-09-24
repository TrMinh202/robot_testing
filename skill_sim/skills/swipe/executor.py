"""
Executor cho skill Swipe (muc 5 bao cao): "Vuot mo trung tam thong bao,
chuyen trang". Day la vi du mot skill THAT SU MOI (khac TapElement/
PressHardKey ve ban chat chuyen dong), theo dung dinh nghia interface
chuan muc 6.3: execute()/cancel()/feedback()/result() ke thua tu BaseSkill.
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class SwipeExecutor(BaseSkill):
    id = "skill.swipe"
    name = "Swipe"
    version = "1.0"

    def execute(self, direction: str, start: str = "top_edge", distance: str = "full") -> SkillResult:
        self._cancelled = False
        print(f"  -> execute Swipe(direction={direction!r}, start={start!r})")

        self._set_state(SkillState.LOCATING)  # xac dinh vung man hinh de dat ngon tay
        before = self.execution_layer.snapshot()
        if self._cancelled:
            return self._fail("CANCELLED")

        self._set_state(SkillState.APPROACHING)
        self._set_state(SkillState.TOUCHING)  # "TOUCHING" o day la luot ngon tay tren man hinh
        swiped = self.execution_layer.swipe(direction, start)

        self._set_state(SkillState.VERIFYING)
        after = self.execution_layer.snapshot()
        changed = before != after

        if swiped and changed:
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
