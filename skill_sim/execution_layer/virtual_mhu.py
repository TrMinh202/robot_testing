"""
VirtualMHU = mo phong Lop 3 (Execution Layer) + Lop 4 (Robot Hardware) +
man hinh MHU tren bench, dung cho moi truong "Mo phong" o buoc 6 (muc 8.6):

    "robot mo phong cham vao mot man hinh ao hien thi anh chup giao dien MHU;
     kiem tra logic, nhan dang va xu ly loi."

O day khong dung camera/OCR that; find_element() dai dien cho buoc nhan dang
(OCR / so khop mau), con move_and_touch()/swipe()/press_hardkey() dai dien cho
chuoi MoveIt 2 -> ros2_control -> dong co that (muc 8.5). Khi trien khai that,
chi can thay class nay bang mot class noi xuong camera/robot that, Skill Layer
va Scenario Runner khong doi.

VirtualMHU CHI xac nhan thao tac da duoc MHU ghi nhan (postcondition), KHONG
danh gia canh bao dung/sai -- dung nguyen tac tach biet trach nhiem o muc 6.1.
"""

import time

from skill_sim.execution_layer.base import ExecutionLayer

from skill_sim.execution_layer.base import ExecutionLayer

# Phan tu "nhin thay" duoc tren tung trang (dai dien ket qua OCR/so khop mau).
# Nut "OK" khong nam o day vi chi phu thuoc vao popup, xem find_element().
PAGE_ELEMENTS = {
    "home": {"Cai dat"},
    "settings": {"Canh bao"},
    "notifications": {"WARNING_X"},
}

# Cham phan tu -> (trang moi, thong bao)
TOUCH_ACTIONS = {
    "Cai dat": ("settings", "Chuyen sang trang Cai dat."),
    "Canh bao": ("canh_bao_detail", "Mo muc Canh bao trong Cai dat."),
}

# Phim BACK: trang hien tai -> trang truoc do
BACK_PAGES = {"settings": "home", "canh_bao_detail": "settings", "notifications": "home"}


class VirtualMHU(ExecutionLayer):
    def __init__(self):
        self.popup = None              # vd "WARNING_X" hoac None
        self.current_page = "home"
        self.notification_history = []
        self.location = "start"        # vi tri robot (skill NavigateTo)

    def _show_page(self, page: str, message: str) -> bool:
        self.current_page = page
        print(f"[MHU] {message}")
        return True

    # ---------- Di chuyen (skill NavigateTo) - ban toi gian, khong co robot that ----------
    def plan_route(self, target: str):
        """Tra ve mo ta duong di, hoac None neu khong co duong toi dich."""
        return {"target": target, "length_m": 0.0} if target == "bench" else None

    def walk_to(self, target: str) -> bool:
        self.location = target
        print(f"[MHU] (mo phong) robot da toi {target}.")
        return True

    def at_location(self, target: str) -> bool:
        return self.location == target

    # ---------- Bench: ngoai pham vi skill, mo phong tin hieu kich hoat (muc 2.1) ----------
    def trigger_warning(self, code: str):
        self.popup = code
        self.notification_history.append(code)
        print(f"[BENCH] Kich hoat tin hieu canh bao: {code}")

    # ---------- Nhan biet man hinh (dai dien camera + OCR, muc 7) ----------
    def find_element(self, target: str) -> bool:
        if target == "popup":
            return self.popup is not None
        if target.startswith("popup:"):
            return self.popup == target.removeprefix("popup:")
        if target == "HOME":           # phim cung luon "thay", khong phu thuoc man hinh
            return True
        if target == "OK":             # nut OK chi co khi dang co popup
            return bool(self.popup)
        return target in PAGE_ELEMENTS.get(self.current_page, set())

    def snapshot(self) -> dict:
        """Dai dien anh chup man hinh de so sanh truoc/sau khi cham (postcondition)."""
        return {"popup": self.popup, "page": self.current_page}

    # ---------- Thao tac tren man hinh (mo phong, muc 8.5) ----------
    def move_and_touch(self, target: str, press_time_ms: int) -> bool:
        time.sleep(press_time_ms / 1000 / 4)    # mo phong do tre chuyen dong tay that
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
