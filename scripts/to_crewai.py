#!/usr/bin/env python3
"""Convert a bot.yaml into CrewAI config (classic agents.yaml + tasks.yaml from routines).

Usage: python scripts/to_crewai.py bots/linkedin-job-manager -o out/crewai
"""
import argparse
from pathlib import Path

import yaml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bot_dir")
    ap.add_argument("-o", "--out", default="out/crewai")
    a = ap.parse_args()
    bd = Path(a.bot_dir)
    bot = yaml.safe_load((bd / "bot.yaml").read_text())
    p = bot.get("persona", {})
    key = bot["id"].replace("-", "_")
    agents = {key: {
        "role": p.get("role", bot["name"]),
        "goal": p.get("goal", bot["description"]),
        "backstory": (p.get("backstory", "") + "\n\n" + bot["instructions"]).strip(),
        "verbose": True,
        "allow_delegation": False,
    }}
    tasks = {}
    for rel in bot.get("routines", []):
        r = yaml.safe_load((bd / rel).read_text())
        tasks[r["id"].replace("-", "_")] = {
            "description": r["prompt"],
            "expected_output": "A short report as described at the end of the description.",
            "agent": key,
        }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "agents.yaml").write_text(yaml.safe_dump(agents, sort_keys=False, allow_unicode=True))
    (out / "tasks.yaml").write_text(yaml.safe_dump(tasks, sort_keys=False, allow_unicode=True))
    print("wrote", out / "agents.yaml", out / "tasks.yaml")


if __name__ == "__main__":
    main()
