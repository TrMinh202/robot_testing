"""
Interface chuan cho moi skill (muc 6.3 bao cao): execute / cancel / feedback / result,
tuong ung goal-feedback-result-cancel cua ROS 2 Action.

Skill chi viet execute(), dung cac ham tien ich _start / _set_state / _succeed / _fail.
"""

import time
from dataclasses import dataclass, field
from enum import Enum


class SkillState(Enum):
    IDLE = "IDLE"
    LOCATING = "LOCATING"        # tim phan tu / lap duong
    APPROACHING = "APPROACHING"  # tay robot tiep can
    TOUCHING = "TOUCHING"        # dang cham / nhan / vuot / di chuyen
    VERIFYING = "VERIFYING"      # kiem tra postcondition
    DONE = "DONE"
    CANCELLED = "CANCELLED"


@dataclass
class SkillResult:
    """Ket qua cuoi cung: SUCCESS | FAILED (+ ly do), theo muc 6.2/6.3."""
    success: bool
    error_reason: str = ""
    detail: dict = field(default_factory=dict)


class BaseSkill:
    """Scenario Runner chi biet interface nay, khong biet ben trong skill (WHAT vs HOW, muc 7)."""

    id = "skill.base"

    def __init__(self, execution_layer):
        self.execution_layer = execution_layer   # xem execution_layer/base.py
        self._state = SkillState.IDLE
        self._result = None
        self._cancelled = False

    # ---- 4 phuong thuc chuan (muc 6.3) ----
    def execute(self, **parameters) -> SkillResult:
        raise NotImplementedError

    def cancel(self):
        """Dung khan cap (muc 11): dat co huy, executor tu kiem tra co nay."""
        self._cancelled = True
        self._state = SkillState.CANCELLED
        print(f"    [cancel] {self.id} nhan lenh dung khan cap")

    def feedback(self):
        return self._state.value

    def result(self):
        return self._result

    # ---- tien ich dung chung ----
    def _start(self, description: str):
        self._cancelled = False
        print(f"  -> execute {description}")

    def _set_state(self, state: SkillState):
        self._state = state
        print(f"    [feedback] {self.id}: {state.value}")
        time.sleep(0.12)  # mo phong thoi gian chuyen dong tay / xu ly anh that

    def _finish(self, result: SkillResult, message: str) -> SkillResult:
        self._state = SkillState.DONE
        self._result = result
        print(f"    [result] {message}")
        return result

    def _succeed(self, condition: str, detail: dict) -> SkillResult:
        return self._finish(SkillResult(True, detail=detail), f"SUCCESS ({condition})")

    def _fail(self, reason: str, detail: dict | None = None) -> SkillResult:
        return self._finish(SkillResult(False, reason, detail or {}), f"FAILED: {reason}")

    def _act_and_verify(self, action, condition: str, reason: str,
                        extra: dict | None = None) -> SkillResult:
        """Khuon chung cua thao tac tren MHU: chup truoc -> thao tac -> chup sau -> so sanh."""
        before = self.execution_layer.snapshot()
        self._set_state(SkillState.APPROACHING)
        self._set_state(SkillState.TOUCHING)
        done = action()
        if self._cancelled:
            return self._fail("CANCELLED")

        self._set_state(SkillState.VERIFYING)
        after = self.execution_layer.snapshot()
        screens = {"before": before, "after": after}
        if done and before != after:
            return self._succeed(condition, screens)
        return self._fail(reason, {**(extra or {}), **screens})
