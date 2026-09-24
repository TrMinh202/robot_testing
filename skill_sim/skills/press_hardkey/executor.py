"""
Executor cho skill PressHardKey (bang "Tap nho skill co tham so" muc 5):
    Tham so : key: HOME, BACK, VOL+...
    Mo ta   : Nhan phim cung tren MHU hoac tren bench
    Do kho  : Thap

Day chinh la vi du "them mot skill moi" theo dung quy trinh 8 buoc o muc 8:
skill nay dung lai toan bo BaseSkill, VirtualMHU va SkillRegistry co san --
KHONG sua Scenario Runner, KHONG sua executor cua TapElement. Chi can:
  1) them thu muc skills/press_hardkey/ (buoc 2, 4)
  2) khai bao 1 dong trong registry.yaml (buoc 7)
  3) goi "skill: press_hardkey" trong file kich ban (buoc 8)
"""

from skill_sim.core.base_skill import BaseSkill, SkillResult, SkillState


class PressHardKeyExecutor(BaseSkill):
    id = "skill.press_hardkey"
    name = "PressHardKey"
    version = "1.0"

    def execute(self, key: str) -> SkillResult:
        self._cancelled = False
        print(f"  -> execute PressHardKey(key={key!r})")

        self._set_state(SkillState.LOCATING)  # xac dinh vi tri phim tren bench
        if self._cancelled:
            return self._fail("CANCELLED")

        before = self.execution_layer.snapshot()

        self._set_state(SkillState.APPROACHING)
        self._set_state(SkillState.TOUCHING)
        pressed = self.execution_layer.press_hardkey(key)

        self._set_state(SkillState.VERIFYING)
        after = self.execution_layer.snapshot()
        changed = before != after

        if pressed and changed:
            self._state = SkillState.DONE
            self._result = SkillResult(True, detail={"before": before, "after": after})
            print("    [result] SUCCESS (key_registered)")
        else:
            self._fail("KEY_NOT_REGISTERED", {"key": key, "before": before, "after": after})
        return self._result

    def _fail(self, reason: str, detail: dict | None = None) -> SkillResult:
        self._state = SkillState.DONE
        self._result = SkillResult(False, reason, detail or {})
        print(f"    [result] FAILED: {reason}")
        return self._result
