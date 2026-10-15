"""
Tai mo hinh Unitree G1 tu MuJoCo Menagerie (google-deepmind/mujoco_menagerie)
ve humanoid_sim/models/unitree_g1/. Mo hinh khong commit vao git (~38MB,
ban quyen Unitree - xem LICENSE di kem).

    python -m humanoid_sim.fetch_model
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

MODELS_DIR = Path(__file__).parent / "models"
G1_DIR = MODELS_DIR / "unitree_g1"
REPO = "https://github.com/google-deepmind/mujoco_menagerie.git"


def ensure_model() -> Path:
    if (G1_DIR / "g1.xml").exists():
        return G1_DIR
    print("Dang tai mo hinh Unitree G1 tu MuJoCo Menagerie ...")
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", REPO, tmp],
            check=True,
        )
        subprocess.run(["git", "-C", tmp, "sparse-checkout", "set", "unitree_g1"], check=True)
        shutil.copytree(Path(tmp) / "unitree_g1", G1_DIR)
    shutil.rmtree(G1_DIR / ".git", ignore_errors=True)
    return G1_DIR


if __name__ == "__main__":
    print(ensure_model())
