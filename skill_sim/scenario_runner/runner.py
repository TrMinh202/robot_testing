"""
Scenario Runner (Lop 1, muc 7 & 8.8).

    "Doc kich ban - Goi lan luot tung skill - Ghi log thoi diem - Dung khi co loi"

Runner nay CHI biet interface BaseSkill (execute/cancel/feedback/result) va
Registry -- khong import truc tiep bat ky executor cu the nao. Vi vay them
skill moi (vd PressHardKey, roi sau nay Swipe, ScrollTo...) khong bao gio doi
hoi sua file nay, dung tieu chi thanh cong neu o muc 9: "them mot skill moi
chi can them package, dang ky vao Registry va viet kich ban, khong phai sua
Scenario Runner hay cac skill da co."
"""

import datetime
from pathlib import Path

import yaml

from skill_sim.core.registry import SkillRegistry


class ScenarioResult:
    def __init__(self):
        self.steps = []       # list[dict]: step, status, time, detail
        self.success = True


class ScenarioRunner:
    def __init__(self, registry: SkillRegistry, execution_layer):
        self.registry = registry
        self.execution_layer = execution_layer

    def run(self, scenario_path: str) -> ScenarioResult:
        with open(scenario_path, "r", encoding="utf-8") as f:
            scenario = yaml.safe_load(f)

        name = scenario.get("scenario", Path(scenario_path).stem)
        on_failure = scenario.get("on_failure", "stop_and_report")
        print(f"\n=== Chay kich ban: {name} ===")

        outcome = ScenarioResult()

        for step in scenario.get("steps", []):
            t0 = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]

            if "bench" in step:
                # buoc bench: ngoai pham vi skill, dai dien tin hieu bench tao canh bao (muc 2.1)
                action = step["bench"]
                args = step.get("args", {})
                print(f"[{t0}] BENCH.{action}({args})")
                getattr(self.execution_layer, action)(**args)
                outcome.steps.append({"step": f"bench:{action}", "time": t0, "status": "DONE"})
                continue

            if "wait" in step:
                print(f"[{t0}] wait {step['wait']} (mo phong, khong sleep that trong demo)")
                outcome.steps.append({"step": f"wait:{step['wait']}", "time": t0, "status": "DONE"})
                continue

            if "skill" in step:
                skill_id_short = step["skill"]
                skill_id = skill_id_short if skill_id_short.startswith("skill.") else f"skill.{skill_id_short}"
                args = step.get("args", {})
                print(f"[{t0}] skill:{skill_id_short} {args}")

                skill = self.registry.get(skill_id)
                result = skill.execute(**args)

                outcome.steps.append({
                    "step": f"skill:{skill_id_short}",
                    "time": t0,
                    "status": "SUCCESS" if result.success else "FAILED",
                    "detail": result.__dict__,
                })

                if not result.success:
                    outcome.success = False
                    print(f"[!] Skill {skill_id} FAILED: {result.error_reason}")
                    if on_failure == "stop_and_report":
                        print(f"=== Kich ban DUNG SOM do loi ({on_failure}) ===")
                        return outcome
                continue

            raise ValueError(f"Buoc kich ban khong hop le: {step}")

        print(f"=== Kich ban KET THUC: {'SUCCESS' if outcome.success else 'FAILED'} ===")
        return outcome
