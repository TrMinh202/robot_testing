"""
Skill Registry (lop 2 - Skill Layer, muc 8.7 bao cao).

Registry doc file registry.yaml, nap dong (dynamic import) executor cua tung
skill da o trang thai "released", va cap phat instance skill cho Scenario
Runner theo id. Kich ban chi duoc goi skill co trong Registry -- day la diem
mau chot de "them skill moi khong anh huong skill da co": Scenario Runner
khong bao gio import truc tiep executor, no luon di qua Registry.
"""

import importlib
from pathlib import Path

import yaml


class SkillRegistry:
    def __init__(self, registry_path: str, execution_layer):
        self.registry_path = Path(registry_path)
        self.execution_layer = execution_layer
        self._entries = {}       # id -> metadata (version, status, module, class)
        self._instances = {}     # id -> instance da khoi tao (cache)
        self._load()

    def _load(self):
        with open(self.registry_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        for entry in data.get("skills", []):
            self._entries[entry["id"]] = entry

    def list_skills(self):
        return list(self._entries.values())

    def get(self, skill_id: str):
        """Tra ve instance skill (tao moi neu chua co), chi khi status = released."""
        if skill_id in self._instances:
            return self._instances[skill_id]

        entry = self._entries.get(skill_id)
        if entry is None:
            raise KeyError(f"Skill '{skill_id}' khong co trong Registry")
        if entry.get("status") != "released":
            raise RuntimeError(
                f"Skill '{skill_id}' dang o trang thai '{entry.get('status')}', "
                f"chua duoc released nen khong the dung trong kich ban"
            )

        module = importlib.import_module(entry["module"])
        cls = getattr(module, entry["class"])
        instance = cls(self.execution_layer)
        self._instances[skill_id] = instance
        return instance
