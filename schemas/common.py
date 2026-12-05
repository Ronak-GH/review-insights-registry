"""Shared helpers for the schemas: loads the business rules file once."""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = Path(os.environ.get("PARTB_RULES", ROOT / "config" / "rules.yaml"))

with open(RULES_PATH, encoding="utf-8") as f:
    RULES = yaml.safe_load(f)

ASPECT_IDS = [a["id"] for a in RULES["taxonomy"]["aspects"]]
TEAM_IDS = [t["id"] for t in RULES.get("teams", [])]
RULES_BY_ID = {r["id"]: r for r in RULES.get("escalation_rules", [])}
LEVEL_RANK = {"P1": 1, "P2": 2, "P3": 3, "none": 9}   # lower = more urgent

RULE_PREFIX = "BUSINESS RULE: "   # errors with this prefix are counted as rule violations


def rule_error(msg: str) -> ValueError:
    return ValueError(RULE_PREFIX + msg)


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())
