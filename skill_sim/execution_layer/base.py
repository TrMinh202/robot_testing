"""Cac ham ma moi robot / bench phai cai dat."""
from abc import ABC, abstractmethod

class ExecutionLayer(ABC):
    # ---- nhan biet man hinh ----
    @abstractmethod
    def find_element(self, target: str) -> bool: ...

    @abstractmethod
    def snapshot(self) -> dict: ...

    # ---- thao tac: tra ve True neu MHU ghi nhan ----
    @abstractmethod
    def move_and_touch(self, target: str, press_time_ms: int) -> bool: ...

    @abstractmethod
    def swipe(self, direction: str, start: str) -> bool: ...

    @abstractmethod
    def press_hardkey(self, key: str) -> bool: ...

    # ---- di chuyen ----
    @abstractmethod
    def plan_route(self, target: str) -> dict | None: ...

    @abstractmethod
    def walk_to(self, target: str) -> bool: ...

    @abstractmethod
    def at_location(self, target: str) -> bool: ...

    # ---- bench ----
    @abstractmethod
    def trigger_warning(self, code: str) -> None: ...
