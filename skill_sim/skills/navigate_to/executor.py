"""
Executor cho skill NavigateTo: robot tu lap duong tranh vat can va di toi mot dich
da biet (vd "bench") roi moi thuc hien cac skill thao tac tren MHU.

    Input          : target (ten dich trong ban do)
    Preconditions  : map_available (co duong di toi dich), robot_ready
    Execution      : lap duong -> di bo theo duong
    Postconditions : at_target (execution layer xac nhan robot da toi dich)
    Result         : SUCCESS | FAILED (NO_PATH, NOT_AT_TARGET)

Skill chi biet 3 ham cua Execution Layer (plan_route / walk_to / at_location);
viec lap duong bang A*, dang di bo hay robot cu the la phan HOW o lop duoi (muc 7).
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class NavigateToExecutor(BaseSkill):
    id = "skill.navigate_to"
    name = "NavigateTo"
    version = "1.0"

    def execute(self, target: str = "bench") -> SkillResult:
        self._cancelled = False
        print(f"  -> execute NavigateTo(target={target!r})")

        # --- Precondition: map_available ---
        self._set_state(SkillState.LOCATING)       # lap duong
        route = self.execution_layer.plan_route(target)
        if self._cancelled:
            return self._fail("CANCELLED")
        if route is None:
            return self._fail("NO_PATH", {"target": target})
        print(f"    [route] {route}")

        # --- Execution: di bo theo duong ---
        self._set_state(SkillState.APPROACHING)
        self._set_state(SkillState.TOUCHING)       # "TOUCHING" o day = dang di chuyen
        self.execution_layer.walk_to(target)
        if self._cancelled:
            return self._fail("CANCELLED")

        # --- Postcondition: at_target ---
        self._set_state(SkillState.VERIFYING)
        if not self.execution_layer.at_location(target):
            return self._fail("NOT_AT_TARGET", {"target": target})
        self._state = SkillState.DONE
        self._result = SkillResult(True, detail={"target": target, "route": route})
        print("    [result] SUCCESS (at_target)")
        return self._result

    def _fail(self, reason: str, detail: dict | None = None) -> SkillResult:
        self._state = SkillState.DONE
        self._result = SkillResult(False, reason, detail or {})
        print(f"    [result] FAILED: {reason}")
        return self._result
