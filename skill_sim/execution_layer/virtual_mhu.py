"""Man hinh MHU ao (chi logic, khong co robot)."""
import time
from skill_sim.execution_layer.base import ExecutionLayer

PAGE_ELEMENTS = {
    "home": {"Cai dat"},
    "settings": {"Canh bao"},
    "notifications": {"WARNING_X"},
}

TOUCH_ACTIONS = {
    "Cai dat": ("settings", "Chuyen sang trang Cai dat."),
    "Canh bao": ("canh_bao_detail", "Mo muc Canh bao trong Cai dat."),
}

BACK_PAGES = {"settings": "home", "canh_bao_detail": "settings", "notifications": "home"}

class VirtualMHU(ExecutionLayer):
    def __init__(self):
        self.popup = None
        self.current_page = "home"
        self.notification_history = []
        self.location = "start"

    def _show_page(self, page: str, message: str) -> bool:
        self.current_page = page
        print(f"[MHU] {message}")
        return True

    # ---- Di chuyen ----
    def plan_route(self, target: str):
        return {"target": target, "length_m": 0.0} if target == "bench" else None

    def walk_to(self, target: str) -> bool:
        self.location = target
        print(f"[MHU] (mo phong) robot da toi {target}.")
        return True

    def at_location(self, target: str) -> bool:
        return self.location == target

    # ---- Bench: ngoai pham vi skill, mo phong tin hieu kich hoat ----
    def trigger_warning(self, code: str):
        self.popup = code
        self.notification_history.append(code)
        print(f"[BENCH] Kich hoat tin hieu canh bao: {code}")

    # ---- Nhan biet man hinh ----
    def find_element(self, target: str) -> bool:
        if target == "popup":
            return self.popup is not None
        if target.startswith("popup:"):
            return self.popup == target.removeprefix("popup:")
        if target == "HOME":
            return True
        if target == "OK":
            return bool(self.popup)
        return target in PAGE_ELEMENTS.get(self.current_page, set())

    def snapshot(self) -> dict:
        return {"popup": self.popup, "page": self.current_page}

    # ---- Thao tac tren man hinh ----
    def move_and_touch(self, target: str, press_time_ms: int) -> bool:
        time.sleep(press_time_ms / 1000 / 4)
        if target == "OK" and self.popup:
            self.popup = None
            print("[MHU] Popup da dong.")
            return True
        if target in TOUCH_ACTIONS:
            return self._show_page(*TOUCH_ACTIONS[target])
        return False

    def swipe(self, direction: str, start: str) -> bool:
        if (direction, start) == ("down", "top_edge"):
            return self._show_page("notifications", "Mo trung tam thong bao.")
        return False

    def press_hardkey(self, key: str) -> bool:
        if key == "HOME":
            return self._show_page("home", "Da nhan phim HOME, quay ve man hinh chinh.")
        if key == "BACK" and self.current_page in BACK_PAGES:
            return self._show_page(BACK_PAGES[self.current_page],
                                   "Da nhan phim BACK, quay lai man hinh truoc.")
        return False
