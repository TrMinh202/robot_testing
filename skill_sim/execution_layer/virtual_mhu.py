"""
VirtualMHU = mo phong Lop 3 (Execution Layer) + Lop 4 (Robot Hardware) +
man hinh MHU tren bench, dung cho moi truong "Mo phong" o buoc 6 (muc 8.6):

    "robot mo phong cham vao mot man hinh ao hien thi anh chup giao dien MHU;
     kiem tra logic, nhan dang va xu ly loi."

O day khong dung camera/OCR that; ham find_element() dai dien cho buoc nhan
dang (OCR / so khop mau) va tap()/press_hardkey() dai dien cho chuoi
MoveIt 2 -> ros2_control -> dong co that trong bao cao (muc 8.5). Khi trien
khai that, chi can thay class nay bang mot class noi xuong camera/robot that,
Skill Layer va Scenario Runner khong doi.

VirtualMHU CHI xac nhan thao tac da duoc MHU ghi nhan (postcondition), KHONG
danh gia canh bao dung/sai -- dung nguyen tac tach biet trach nhiem o muc 6.1.
"""

import random
import time


class VirtualMHU:
    def __init__(self, seed: int | None = None):
        self._rng = random.Random(seed)
        self.popup = None              # vd "WARNING_X" hoac None
        self.current_page = "home"     # "home" | "settings"
        self.notification_history = []
        self.location = "start"        # vi tri robot (skill NavigateTo)

        # cac phan tu "nhin thay" duoc tren tung trang - dai dien cho ket qua OCR/so khop mau
        self._elements_by_page = {
            "popup": {"OK"},
            "home": {"Cai dat"},
            "settings": {"Canh bao"},
            "notifications": {"WARNING_X"},
        }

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
        if target.startswith("popup:"):
            code = target.split(":", 1)[1]
            return self.popup == code
        if target == "popup":
            return self.popup is not None

        # phim cung luon "thay" duoc vi khong phu thuoc noi dung man hinh
        if target == "HOME":
            return True

        visible = self._elements_by_page.get(self.current_page, set())
        if self.current_page == "popup" or (self.popup and target == "OK"):
            visible = visible | {"OK"} if self.popup else visible
        return target in visible

    def snapshot(self) -> dict:
        """Dai dien anh chup man hinh de so sanh truoc/sau khi cham (postcondition)."""
        return {"popup": self.popup, "page": self.current_page}

    # ---------- Chuoi MoveIt2 -> ros2_control -> dong co (mo phong, muc 8.5) ----------
    def move_and_touch(self, target: str, press_time_ms: int) -> bool:
        # mo phong do tre chuyen dong tay that + xac suat nhieu nho (vd anh sang, rung)
        time.sleep(press_time_ms / 1000 / 4)
        if target == "OK" and self.popup:
            self.popup = None
            print("[MHU] Popup da dong.")
            return True
        if target == "Cai dat":
            self.current_page = "settings"
            print("[MHU] Chuyen sang trang Cai dat.")
            return True
        if target == "Canh bao":
            self.current_page = "canh_bao_detail"
            print("[MHU] Mo muc Canh bao trong Cai dat.")
            return True
        return False

    # ---------- Skill MOI: Swipe (muc 5) ----------
    def swipe(self, direction: str, start: str) -> bool:
        if direction == "down" and start == "top_edge":
            self.current_page = "notifications"
            print("[MHU] Mo trung tam thong bao.")
            return True
        return False

    def press_hardkey(self, key: str) -> bool:
        if key == "HOME":
            self.current_page = "home"
            print("[MHU] Da nhan phim HOME, quay ve man hinh chinh.")
            return True
        if key == "BACK":
            back_map = {"settings": "home", "canh_bao_detail": "settings", "notifications": "home"}
            if self.current_page in back_map:
                self.current_page = back_map[self.current_page]
                print("[MHU] Da nhan phim BACK, quay lai man hinh truoc.")
                return True
        return False
