"""
Scenario Runner (Lop 1, muc 7 & 8.8): doc kich ban, goi lan luot tung skill, ghi log
thoi diem, dung khi co loi.

Runner chi biet Registry va interface BaseSkill, khong import executor cu the, nen them
skill moi khong phai sua file nay (muc 9). Cac loai buoc: bench, wait, skill.
"""

import datetime
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from skill_sim.core.registry import SkillRegistry


@dataclass
class ScenarioResult:
    steps: list = field(default_factory=list)   # dict: step, time, status, detail
    success: bool = True

    def add(self, step: str, time: str, status: str, **extra):
        self.steps.append({"step": step, "time": time, "status": status, **extra})


class ScenarioRunner:
    def __init__(self, registry: SkillRegistry, execution_layer):
        self.registry = registry
        self.execution_layer = execution_layer

    def run(self, scenario_path: str) -> ScenarioResult:
        with open(scenario_path, "r", encoding="utf-8") as f:
            scenario = yaml.safe_load(f)
        on_failure = scenario.get("on_failure", "stop_and_report")
        print(f"\n=== Chay kich ban: {scenario.get('scenario', Path(scenario_path).stem)} ===")

        outcome = ScenarioResult()
        for step in scenario.get("steps", []):
            now = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if "bench" in step:
                self._run_bench(step, now, outcome)
            elif "wait" in step:
                print(f"[{now}] wait {step['wait']} (mo phong, khong sleep that trong demo)")
                outcome.add(f"wait:{step['wait']}", now, "DONE")
            elif "skill" in step:
                if not self._run_skill(step, now, outcome) and on_failure == "stop_and_report":
                    print(f"=== Kich ban DUNG SOM do loi ({on_failure}) ===")
                    return outcome
            else:
                raise ValueError(f"Buoc kich ban khong hop le: {step}")

        print(f"=== Kich ban KET THUC: {'SUCCESS' if outcome.success else 'FAILED'} ===")
        return outcome

    def _run_bench(self, step: dict, now: str, outcome: ScenarioResult):
        """Tin hieu do bench tao ra (muc 2.1), ngoai pham vi skill."""
        action, args = step["bench"], step.get("args", {})
        print(f"[{now}] BENCH.{action}({args})")
        getattr(self.execution_layer, action)(**args)
        outcome.add(f"bench:{action}", now, "DONE")

    def _run_skill(self, step: dict, now: str, outcome: ScenarioResult) -> bool:
        name, args = step["skill"], step.get("args", {})
        skill_id = name if name.startswith("skill.") else f"skill.{name}"
        print(f"[{now}] skill:{name} {args}")

        result = self.registry.get(skill_id).execute(**args)
        outcome.add(f"skill:{name}", now, "SUCCESS" if result.success else "FAILED",
                    detail=result.__dict__)
        if not result.success:
            outcome.success = False
            print(f"[!] Skill {skill_id} FAILED: {result.error_reason}")
        return result.success
