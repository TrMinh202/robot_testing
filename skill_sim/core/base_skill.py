"""Lop goc cua moi skill: execute / cancel / feedback / result."""
import time
from dataclasses import dataclass, field
from enum import Enum

class SkillState(Enum):
    IDLE = "IDLE"
    LOCATING = "LOCATING"
    APPROACHING = "APPROACHING"
    TOUCHING = "TOUCHING"
    VERIFYING = "VERIFYING"
    DONE = "DONE"
    CANCELLED = "CANCELLED"

@dataclass
class SkillResult:
    success: bool
    error_reason: str = ""
    detail: dict = field(default_factory=dict)

class BaseSkill:
    id = "skill.base"

    def __init__(self, execution_layer):
        self.execution_layer = execution_layer
        self._state = SkillState.IDLE
        self._result = None
        self._cancelled = False

    # ---- 4 phuong thuc chuan ----
    def execute(self, **parameters) -> SkillResult:
        raise NotImplementedError

    def cancel(self):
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
        time.sleep(0.12)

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
