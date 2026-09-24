"""
Entry point cho ban mo phong kien truc trong bao cao
"Bao_cao_Kien_truc_Testing_Skill_Humanoid_Robot_v4_bench_MHU.docx".

Cach chay:
    python run_demo.py                        # chay kich ban mac dinh (thanh cong)
    python run_demo.py --scenario <ten_file>   # chay kich ban khac trong skill_sim/scenarios
    python run_demo.py --fail-demo             # chay kich ban co y loi de xem xu ly loi

Khong can ROS 2 / MoveIt / phan cung that: VirtualMHU (skill_sim/execution_layer)
dong vai tro Lop 3 + Lop 4 mo phong, dung cho moi truong "Mo phong" o buoc 6
(muc 8.6) truoc khi dua skill len man hinh du phong roi bench that.
"""

import argparse
from pathlib import Path

from skill_sim.core.registry import SkillRegistry
from skill_sim.execution_layer.virtual_mhu import VirtualMHU
from skill_sim.scenario_runner.runner import ScenarioRunner

BASE_DIR = Path(__file__).parent / "skill_sim"


def main():
    parser = argparse.ArgumentParser(description="Mo phong Skill Layer cho humanoid test operator")
    parser.add_argument(
        "--scenario",
        default="warn_popup_ack.yaml",
        help="Ten file kich ban trong skill_sim/scenarios (mac dinh: warn_popup_ack.yaml)",
    )
    parser.add_argument(
        "--fail-demo",
        action="store_true",
        help="Chay kich ban warn_popup_fail_demo.yaml de xem cach xu ly loi (muc 11)",
    )
    args = parser.parse_args()

    scenario_name = "warn_popup_fail_demo.yaml" if args.fail_demo else args.scenario
    scenario_path = BASE_DIR / "scenarios" / scenario_name

    # Lop 3+4 (mo phong): man hinh MHU ao + "tay robot" mo phong
    execution_layer = VirtualMHU(seed=42)

    # Lop 2: Skill Registry, nap cac skill da "released" tu registry.yaml
    registry = SkillRegistry(BASE_DIR / "registry.yaml", execution_layer)

    print("Cac skill dang co trong Registry:")
    for entry in registry.list_skills():
        print(f"  - {entry['id']}  v{entry['version']}  [{entry['status']}]")

    # Lop 1: Scenario Runner, doc file kich ban va goi lan luot tung skill
    runner = ScenarioRunner(registry, execution_layer)
    result = runner.run(str(scenario_path))

    print("\n--- Log chi tiet tung buoc ---")
    for step in result.steps:
        print(f"  [{step['time']}] {step['step']:<28} -> {step['status']}")

    exit_code = 0 if result.success else 1
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
