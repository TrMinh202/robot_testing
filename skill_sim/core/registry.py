"""
Skill Registry (lop 2, muc 8.7): doc registry.yaml va nap dong executor cua cac skill da
"released". Scenario Runner khong import truc tiep executor, luon di qua day.
"""

import importlib
from pathlib import Path

import yaml


class SkillRegistry:
    def __init__(self, registry_path: str | Path, execution_layer):
        self.execution_layer = execution_layer
        data = yaml.safe_load(Path(registry_path).read_text(encoding="utf-8"))
        self._entries = {e["id"]: e for e in data.get("skills", [])}
        self._instances = {}     # cache instance theo id

    def get(self, skill_id: str):
        if skill_id not in self._instances:
            entry = self._entries.get(skill_id)
            if entry is None:
                raise KeyError(f"Skill '{skill_id}' khong co trong Registry")
            if entry.get("status") != "released":
                raise RuntimeError(f"Skill '{skill_id}' dang o trang thai '{entry.get('status')}', "
                                   f"chua duoc released nen khong the dung trong kich ban")
            cls = getattr(importlib.import_module(entry["module"]), entry["class"])
            self._instances[skill_id] = cls(self.execution_layer)
        return self._instances[skill_id]
