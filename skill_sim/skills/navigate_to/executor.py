"""
Skill NavigateTo: lap duong tranh vat can va di toi dich da biet (vd "bench").

    Input          : target
    Preconditions  : map_available, robot_ready
    Postconditions : at_target
    Result         : SUCCESS | FAILED (NO_PATH, NOT_AT_TARGET, CANCELLED)

Skill chi biet plan_route / walk_to / at_location; lap duong va dang di la HOW o lop duoi.
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class NavigateToExecutor(BaseSkill):
    id = "skill.navigate_to"

    def execute(self, target: str = "bench") -> SkillResult:
        self._start(f"NavigateTo(target={target!r})")

        self._set_state(SkillState.LOCATING)       # lap duong
        route = self.execution_layer.plan_route(target)
        if self._cancelled:
            return self._fail("CANCELLED")
        if route is None:
            return self._fail("NO_PATH", {"target":target})
        print(f"    [route] {route}")

        self._set_state(SkillState.APPROACHING)
        self._set_state(SkillState.TOUCHING)       # o day = dang di chuyen
        self.execution_layer.walk_to(target)
        if self._cancelled:
            return self._fail("CANCELLED")

        self._set_state(SkillState.VERIFYING)
        if not self.execution_layer.at_location(target):
            return self._fail("NOT_AT_TARGET", {"target": target})
        return self._succeed("at_target", {"target": target, "route": route})
