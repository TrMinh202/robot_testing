"""
Mo phong robot humanoid (Unitree G1 trong MuJoCo) chay lai kich ban cua bao cao.

Giong run_demo.py, chi khac Execution Layer: HumanoidMHU thay VirtualMHU.
Skill Layer (tap_element, press_hardkey, swipe) va Scenario Runner khong sua.

    python run_humanoid_demo.py                          # kich ban day du, ra video mp4
    python run_humanoid_demo.py --screen-distance 0.85   # man hinh qua xa -> robot khong cham toi
    python run_humanoid_demo.py --course                 # skill navigate_to: di bo qua dai duong co vat can toi bench, roi chay kich ban
    python run_humanoid_demo.py --blocked                # dai duong bi chan kin -> NavigateTo FAILED (NO_PATH)
    python run_humanoid_demo.py --map narrow_gate        # ban do kho hon: dense | narrow_gate | serpentine | blocked
    python run_humanoid_demo.py --snapshots             # luu them anh tai moi lan cham

Video: humanoid_sim/output/humanoid_demo.mp4
"""

import argparse
from pathlib import Path

from humanoid_sim.courses import COURSES, get_course
from humanoid_sim.humanoid_mhu import HumanoidMHU
from humanoid_sim.navigation import default_world
from skill_sim.core.registry import SkillRegistry
from skill_sim.scenario_runner.runner import ScenarioRunner

BASE_DIR = Path(__file__).parent / "skill_sim"
OUT_DIR = Path(__file__).parent / "humanoid_sim" / "output"


def main():
    ap = argparse.ArgumentParser(description="Mo phong humanoid G1 chay kich ban skill tren MHU")
    ap.add_argument("--scenario", default=None,
                    help="mac dinh: humanoid_demo.yaml, hoac humanoid_course.yaml neu co --course")
    ap.add_argument("--screen-distance", type=float, default=0.42,
                    help="khoang cach tu goc toa do robot den man hinh (m), mac dinh 0.42")
    ap.add_argument("--speed", type=float, default=1.0, help="he so toc do (>1 nhanh hon)")
    ap.add_argument("--out", default=None, help="duong dan file mp4")
    ap.add_argument("--course", action="store_true",
                    help="robot bat dau o dau dai duong co vat can; skill navigate_to dua no toi bench")
    ap.add_argument("--blocked", action="store_true",
                    help="chan kin dai duong de thay skill NavigateTo bao NO_PATH (kem --course)")
    ap.add_argument("--map", default=None, choices=sorted(COURSES),
                    help="ban do duong di bo sung (kho hon): " + ", ".join(sorted(COURSES)))
    ap.add_argument("--snapshots", action="store_true", help="luu anh png tai moi lan cham")
    args = ap.parse_args()

    use_course = args.course or args.blocked or args.map is not None
    scenario = args.scenario or ("humanoid_course.yaml" if use_course else "humanoid_demo.yaml")
    if args.map is not None:
        course = get_course(args.map)
    else:
        course = default_world(blocked=args.blocked) if use_course else None
    execution_layer = HumanoidMHU(
        screen_distance=args.screen_distance, out_path=args.out, speed=args.speed,
        snapshots_dir=str(OUT_DIR / "snapshots") if args.snapshots else None,
        course=course,
    )
    registry = SkillRegistry(BASE_DIR / "registry.yaml", execution_layer)
    runner = ScenarioRunner(registry, execution_layer)
    result = runner.run(str(BASE_DIR / "scenarios" / scenario))

    print("\n--- Log chi tiet tung buoc ---")
    for step in result.steps:
        print(f"  [{step['time']}] {step['step']:<28} -> {step['status']}")

    video = execution_layer.finish()
    print(f"\nVideo mo phong: {video}  ({execution_layer.n_frames} khung hinh)")
    raise SystemExit(0 if result.success else 1)


if __name__ == "__main__":
    main()
