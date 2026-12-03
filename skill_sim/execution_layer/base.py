"""
Hop dong cua Execution Layer: NHUNG HAM MA SKILL VA KICH BAN GOI.

Doi robot hoac noi bench that = viet mot lop moi ke thua ExecutionLayer va cai du cac ham
duoi day. Skill, Registry va Scenario Runner khong phai sua.
    - VirtualMHU   : mo phong logic man hinh, khong co robot
    - HumanoidMHU  : Unitree G1 trong MuJoCo (humanoid_sim/)
"""

from abc import ABC, abstractmethod


class ExecutionLayer(ABC):
    # ---- nhan biet man hinh ----
    @abstractmethod
    def find_element(self, target: str) -> bool:
        """Co thay phan tu `target` tren man hinh khong."""

    @abstractmethod
    def snapshot(self) -> dict:
        """Trang thai man hinh, dung so sanh truoc/sau thao tac."""

    # ---- thao tac: tra ve True neu MHU ghi nhan ----
    @abstractmethod
    def move_and_touch(self, target: str, press_time_ms: int) -> bool: ...

    @abstractmethod
    def swipe(self, direction: str, start: str) -> bool: ...

    @abstractmethod
    def press_hardkey(self, key: str) -> bool: ...

    # ---- di chuyen ----
    @abstractmethod
    def plan_route(self, target: str) -> dict | None:
        """Mo ta duong di, hoac None neu khong co duong."""

    @abstractmethod
    def walk_to(self, target: str) -> bool: ...

    @abstractmethod
    def at_location(self, target: str) -> bool: ...

    # ---- bench (buoc "bench:" trong kich ban) ----
    @abstractmethod
    def trigger_warning(self, code: str) -> None: ...
