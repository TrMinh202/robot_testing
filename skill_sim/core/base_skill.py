"""
Interface chuan cho moi skill, tuong ung muc 6.3 bao cao:
    execute(parameters) / cancel() / feedback() / result()

Bon phuong thuc nay tuong ung mo hinh goal-feedback-result-cancel cua ROS 2
Action va cac trang thai Running/Success/Failure cua behavior tree. O day ta
khong dung ROS 2 that (de demo chay duoc tren may khong can cai ROS), nhung
giu dung interface de sau nay thay executor bang mot ROS 2 action server that
ma khong phai sua Scenario Runner hay cac skill khac.
"""

from dataclasses import dataclass, field
from enum import Enum
import time


class SkillState(Enum):
    IDLE = "IDLE"
    LOCATING = "LOCATING"       # tim phan tu tren man hinh
    APPROACHING = "APPROACHING"  # tay robot tiep can
    TOUCHING = "TOUCHING"        # dang cham / nhan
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
    """
    Lop co so cho moi skill. Moi skill cu the (TapElement, PressHardKey, ...)
    ke thua lop nay va chi ghi de execute(). Scenario Runner (lop 1) chi biet
    toi interface nay, khong biet chi tiet ben trong tung skill -- dung
    nguyen tac "phan biet WHAT va HOW" cua muc 7.
    """

    id = "skill.base"
    name = "BaseSkill"
    version = "0.0"

    def __init__(self, execution_layer):
        # execution_layer = lop 3, cung cap nhan biet man hinh + dieu khien tay robot mo phong
        self.execution_layer = execution_layer
        self._state = SkillState.IDLE
        self._result = None
        self._cancelled = False

    # ---- 4 phuong thuc chuan (muc 6.3) ----
    def execute(self, **parameters) -> SkillResult:
        raise NotImplementedError

    def cancel(self):
        """Dung khan cap (muc 11): dat co huy, executor phai tu kiem tra co nay."""
        self._cancelled = True
        self._state = SkillState.CANCELLED
        print(f"    [cancel] {self.id} nhan lenh dung khan cap")

    def feedback(self):
        """Trang thai trung gian: LOCATING, APPROACHING, TOUCHING, VERIFYING."""
        return self._state.value

    def result(self):
        return self._result

    # ---- tien ich dung chung ----
    def _set_state(self, state: SkillState):
        self._state = state
        print(f"    [feedback] {self.id}: {state.value}")
        time.sleep(0.12)  # mo phong thoi gian chuyen dong tay / xu ly anh that
